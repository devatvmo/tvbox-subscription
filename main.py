#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TVBox / 影视仓 订阅源聚合治理工具（零第三方依赖）

流程：
  1. 读取 config.json 中公开分享的配置接口地址
  2. URL 规范化去重（剥离已有加速前缀，避免同一源重复）
  3. 并发测活（连通性 + 响应大小 + 耗时），GitHub 类域名自动套 ghproxy 加速前缀
  4. 前缀自动优选：主前缀失败时逐个尝试备用前缀，选成功率最高的写入结果
  5. 按健康分排序，连续失败 N 次的源降级垫底并标记失效（不直接删除）
  6. 生成多仓 urls.json / 纯文本 urls.txt / 单仓 tvbox.json / 报告 report.md / 状态 status.json

仅聚合公开分享的配置链接，不托管任何内容，请自行遵守当地法律法规。
"""

import base64
import concurrent.futures
import datetime as dt
import json
import os
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 TVBoxSourceHub/1.0")


# ---------------------------------------------------------------- 基础工具

def now_iso():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).replace(microsecond=0).isoformat()


def log(msg):
    print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def load_json(path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        if default is not None:
            return default
        raise exc


def save_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def idna_host(host):
    """中文域名转 punycode，urllib 不接受裸中文域名。"""
    try:
        host.encode("ascii")
        return host
    except UnicodeEncodeError:
        labels = host.split(".")
        return ".".join(l.encode("idna").decode("ascii") for l in labels)


def encode_url(url):
    p = urllib.parse.urlsplit(url.strip())
    host = idna_host(p.hostname or "")
    netloc = host
    if p.port:
        netloc += f":{p.port}"
    if p.username:
        netloc = f"{p.username}@{netloc}"
    path = urllib.parse.quote(p.path, safe="/%:@&=+$,~!*'()")
    return urllib.parse.urlunsplit((p.scheme, netloc, path, p.query, ""))


def strip_known_prefixes(url, prefixes):
    """剥掉 ghproxy 等加速前缀，还原成原始地址，用于去重和测活。"""
    changed = True
    while changed:
        changed = False
        for pre in prefixes:
            if url.startswith(pre) and len(url) > len(pre):
                rest = url[len(pre):]
                if rest.startswith(("http://", "https://")):
                    url = rest
                    changed = True
                    break
    return url


def canonical_url(url, accel_cfg):
    """规范化 URL 作为去重键：去前缀、统一小写 host、去默认端口、去尾斜杠、query 排序。"""
    prefixes = [accel_cfg.get("prefix", "")] + accel_cfg.get("backup_prefixes", [])
    url = strip_known_prefixes(url.strip(), [p for p in prefixes if p])
    p = urllib.parse.urlsplit(encode_url(url))
    scheme = p.scheme.lower()
    host = (p.hostname or "").lower()
    port = p.port
    netloc = host
    if port and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)):
        netloc += f":{port}"
    path = p.path.rstrip("/") or "/"
    pairs = urllib.parse.parse_qsl(p.query, keep_blank_values=True)
    query = urllib.parse.urlencode(sorted(pairs))
    return urllib.parse.urlunsplit((scheme, netloc, path, query, ""))


def host_of(url):
    try:
        return (urllib.parse.urlsplit(encode_url(url)).hostname or "").lower()
    except Exception:
        return ""


def should_accelerate(url, accel_cfg):
    if not accel_cfg.get("enabled", True):
        return False
    hosts = accel_cfg.get("apply_to_hosts", [])
    return host_of(url) in hosts


def with_prefix(url, prefix):
    prefix = (prefix or "").rstrip("/")
    return f"{prefix}/{url}" if prefix else url


# ---------------------------------------------------------------- 抓取与解析

def http_get(url, timeout, max_bytes=3 * 1024 * 1024):
    """返回 (status, text, elapsed_ms, final_url)；失败抛异常由调用方处理。"""
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json,text/plain,*/*",
        "Accept-Encoding": "identity",
    })
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        status = resp.getcode()
        raw = resp.read(max_bytes)
        elapsed = int((time.monotonic() - start) * 1000)
        final_url = resp.geturl()
    charset = "utf-8"
    ctype = resp.headers.get("Content-Type", "")
    m = re.search(r"charset=([\w-]+)", ctype, re.I)
    if m:
        charset = m.group(1)
    try:
        text = raw.decode(charset, errors="replace")
    except LookupError:
        text = raw.decode("utf-8", errors="replace")
    return status, text, elapsed, final_url


def parse_config_text(text):
    """解析配置内容，返回 (kind, payload)。kind: sites / multi / unknown。"""
    s = (text or "").strip().lstrip("\ufeff")
    candidates = [s]
    # TVBox 配置常见 base64 包裹
    try:
        pad = "=" * (-len(s) % 4)
        dec = base64.b64decode(s + pad)
        candidates.append(dec.decode("utf-8", errors="replace"))
    except Exception:
        pass
    for cand in candidates:
        try:
            data = json.loads(cand)
        except Exception:
            m = re.search(r"[\{\[].*[\}\]]", cand, re.S)
            if not m:
                continue
            try:
                data = json.loads(m.group(0))
            except Exception:
                continue
        if isinstance(data, dict):
            if isinstance(data.get("sites"), list):
                return "sites", data["sites"]
            # 多仓常见包装：{"urls":[...]}，元素为字符串或 {url,name}
            if isinstance(data.get("urls"), list):
                urls = [x for x in data["urls"] if isinstance(x, str) or (isinstance(x, dict) and x.get("url"))]
                if urls:
                    return "multi", urls
        if isinstance(data, list) and data:
            urls = [x for x in data if isinstance(x, str) or (isinstance(x, dict) and x.get("url"))]
            if urls:
                return "multi", urls
    return "unknown", []


def dedupe_sites(sites):
    """站点按 key/api 去重，靠前优先。"""
    seen = set()
    out = []
    for site in sites:
        if not isinstance(site, dict):
            continue
        key = str(site.get("key") or site.get("api") or site.get("name") or "").strip()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(site)
    return out


def site_blocked(site, exclude_keywords):
    """站点名称/标识/地址含任意关键词则过滤。"""
    if not exclude_keywords:
        return False
    haystack = " ".join(str(site.get(f, "") or "") for f in ("name", "key", "api", "type")).lower()
    return any(str(k).lower() in haystack for k in exclude_keywords)


def is_cms_site(site):
    """是否苹果CMS接口：type 0/1，且 api 是 CMS 形态（含 api.php/provide/vod 或 inc/api.php 等），排除 Spider(jar/js/插件)。"""
    if int(site.get("type", -1) or -1) not in (0, 1):
        return False
    api = str(site.get("api", "") or "").strip().lower()
    if not api.startswith(("http://", "https://")):
        return False
    # 明显是 Spider 插件/脚本的，直接排除
    if any(x in api for x in (".js", ".jar", "drpy", "catvod", "spider", "csp_", "/ext/", "/lib/")):
        return False
    # 苹果CMS 典型 API 路径特征
    cms_marks = ("api.php/provide/vod", "api.php/provide", "inc/api.php",
                 "apijson_vod", "api/xml.php", "api/vod.php", "inc/sapi.php",
                 "cjapi/", "api.php?ac=", "api.php/provide/vod/?ac=list")
    return any(m in api for m in cms_marks)


def netdisk_blocked(site, nd_cfg):
    """网盘/网盘搜索类站点白名单：命中 detect 关键词但不含任一 keep 品牌则过滤。"""
    if not nd_cfg or not nd_cfg.get("enabled", True):
        return False
    name = str(site.get("name", "") or "")
    key = str(site.get("key", "") or "")
    haystack = f"{name} {key}".lower()
    detect = [str(k).lower() for k in nd_cfg.get("detect_keywords", [])]
    if not any(d in haystack for d in detect):
        return False
    keep = [str(k).lower() for k in nd_cfg.get("keep_brands", [])]
    return not any(k in haystack for k in keep)


# ---------------------------------------------------------------- 测活

def probe_one(item, cfg, accel_cfg, state):
    """测一个源；GitHub 类域名按 主前缀→备用前缀 逐个尝试。"""
    timeout = cfg.get("timeout_seconds", 12)
    min_bytes = cfg.get("min_bytes", 128)
    origin = item["origin"]
    need_accel = should_accelerate(origin, accel_cfg)

    prefixes = ([accel_cfg.get("prefix", "")] + accel_cfg.get("backup_prefixes", [])) if need_accel else [""]
    last_err = ""
    for prefix in prefixes:
        target = with_prefix(origin, prefix) if need_accel else origin
        try:
            status, text, elapsed, final_url = http_get(target, timeout)
            if status != 200:
                last_err = f"HTTP {status}"
                continue
            if len(text.encode("utf-8", errors="ignore")) < min_bytes:
                last_err = f"响应过小({len(text)}字符)"
                continue
            kind, payload = parse_config_text(text)
            return {
                **item,
                "ok": True,
                "used_prefix": prefix,
                "url": target,
                "status": status,
                "latency_ms": elapsed,
                "size": len(text),
                "kind": kind,
                "payload": payload,
                "error": "",
            }
        except Exception as exc:
            last_err = f"{type(exc).__name__}: {str(exc)[:90]}"
            continue

    return {
        **item,
        "ok": False,
        "used_prefix": "",
        "url": with_prefix(origin, accel_cfg.get("prefix", "")) if need_accel else origin,
        "status": 0,
        "latency_ms": 0,
        "size": 0,
        "kind": "unknown",
        "payload": [],
        "error": last_err or "未知错误",
    }


# ---------------------------------------------------------------- 健康分与排序

def score_of(result, hist, max_fails):
    if not result["ok"]:
        return -1000
    fails = int(hist.get("fails", 0))
    score = 100 - fails * 25
    ms = result["latency_ms"]
    score += max(0, 20 - ms // 100)
    return score


# ---------------------------------------------------------------- 输出生成

def label_for(name, fails, ok, max_fails):
    if not ok:
        return "[失效] " + name
    if fails >= max_fails:
        return "[降级] " + name
    if fails >= 2:
        return "[观察] " + name
    return name


def generate_outputs(results, cfg, accel_cfg, state):
    out_dir = os.path.join(BASE_DIR, cfg.get("output", {}).get("dir", "output"))
    os.makedirs(out_dir, exist_ok=True)
    max_fails = cfg.get("check", {}).get("max_fails_before_dead", 3)
    items_state = state.setdefault("items", {})

    # 更新健康状态
    for r in results:
        key = r["canonical"]
        h = items_state.setdefault(key, {"fails": 0, "ok_count": 0, "last_ok": "", "last_ms": 0})
        if r["ok"]:
            h["fails"] = 0
            h["ok_count"] = h.get("ok_count", 0) + 1
            h["last_ok"] = now_iso()
            h["last_ms"] = r["latency_ms"]
        else:
            h["fails"] = h.get("fails", 0) + 1
        h["name"] = r["name"]

    # 优选加速前缀：按成功次数排序
    prefix_wins = Counter(r["used_prefix"] for r in results if r["ok"] and r["used_prefix"])
    if prefix_wins:
        state["preferred_prefix"] = prefix_wins.most_common(1)[0][0]

    ordered = sorted(results, key=lambda r: score_of(r, items_state.get(r["canonical"], {}), max_fails), reverse=True)
    alive = [r for r in ordered if r["ok"]]

    # 1) 多仓配置 urls.json —— 影视仓 / TVBox 多仓客户端直接填这个地址
    multi = [{
        "name": label_for(r["name"], items_state.get(r["canonical"], {}).get("fails", 0), True, max_fails),
        "url": r["url"],
        "comment": f"{r['latency_ms']}ms | {r['kind']}",
    } for r in alive]
    save_text(os.path.join(out_dir, "urls.json"), json.dumps(multi, ensure_ascii=False, indent=2) + "\n")

    # 2) 纯文本地址列表
    save_text(os.path.join(out_dir, "urls.txt"), "\n".join(r["url"] for r in alive) + "\n")

    # 3) 单仓配置 tvbox.json —— 把各源 sites 合并去重，靠前优先，并应用关键词过滤
    filter_cfg = cfg.get("filter", {})
    exclude_kw = filter_cfg.get("exclude_keywords", [])
    nd_cfg = filter_cfg.get("netdisk_search", {})
    sites = []
    seen_api = set()
    filtered_count = 0
    netdisk_filtered = 0
    for r in alive:
        # 多仓入口的子地址不是站点，主输出不展开（成人采集脚本才递归展开）
        if r.get("kind") != "sites":
            continue
        for site in dedupe_sites(r["payload"]):
            if site_blocked(site, exclude_kw):
                filtered_count += 1
                continue
            if netdisk_blocked(site, nd_cfg):
                netdisk_filtered += 1
                continue
            api = str(site.get("api") or "").strip()
            if api and api in seen_api:
                continue
            if api:
                seen_api.add(api)
            sites.append(site)
    save_text(os.path.join(out_dir, "tvbox.json"),
              json.dumps({"sites": sites}, ensure_ascii=False, indent=2) + "\n")

    # 4) 报告 report.md
    lines = [
        "# TVBox 订阅源可用性报告",
        "",
        f"- 生成时间：{now_iso()}",
        f"- 配置源总数：{len(results)}，可用：{len(alive)}，失效：{len(results) - len(alive)}",
        f"- 合并站点数（去重+过滤后）：{len(sites)}",
        f"- 关键词过滤掉：{filtered_count} 个（过滤词：{'、'.join(exclude_kw) if exclude_kw else '无'}）",
        f"- 网盘搜索过滤掉：{netdisk_filtered} 个（{'、'.join(nd_cfg.get('keep_brands', [])) if nd_cfg.get('enabled', True) else '未启用'}）",
        f"- 当前加速前缀：`{state.get('preferred_prefix') or accel_cfg.get('prefix', '')}`",
        "",
        "## 可用性列表（按健康分排序）",
        "",
        "| 源名称 | 状态 | 耗时 | 类型 | 地址 |",
        "| --- | --- | ---: | --- | --- |",
    ]
    for r in ordered:
        fails = items_state.get(r["canonical"], {}).get("fails", 0)
        status = label_for(r["name"], fails, r["ok"], max_fails) if r["ok"] else "失效"
        latency = f"{r['latency_ms']}ms" if r["ok"] else "-"
        lines.append(f"| {r['name']} | {status} | {latency} | {r['kind']} | `{r['url']}` |")
    lines += ["", "## 失效原因", ""]
    dead = [r for r in ordered if not r["ok"]]
    if dead:
        for r in dead:
            lines.append(f"- **{r['name']}**：{r['error']}（`{r['origin']}`）")
    else:
        lines.append("- 无")
    lines += [
        "",
        "## 说明",
        "",
        "- 本项目仅聚合公开分享的配置链接，不托管任何内容。",
        "- 测活由 GitHub Actions 在境外执行，部分国内源可能因网络环境显示失效，请以实际盒子访问为准。",
        "- 连续失败的源会降级垫底并标记，但不会从列表删除，便于后续自动恢复。",
        "",
    ]
    save_text(os.path.join(out_dir, "report.md"), "\n".join(lines))

    # 5) 机器可读状态
    summary = {
        "generated_at": now_iso(),
        "total": len(results),
        "alive": len(alive),
        "dead": len(results) - len(alive),
        "sites": len(sites),
        "filtered_sites": filtered_count,
        "netdisk_filtered": netdisk_filtered,
        "exclude_keywords": exclude_kw,
        "preferred_prefix": state.get("preferred_prefix") or accel_cfg.get("prefix", ""),
        "prefix_wins": dict(prefix_wins),
        "sources": [{
            "name": r["name"], "url": r["url"], "ok": r["ok"],
            "latency_ms": r["latency_ms"], "kind": r["kind"], "error": r["error"],
        } for r in ordered],
    }
    save_text(os.path.join(out_dir, "status.json"), json.dumps(summary, ensure_ascii=False, indent=2) + "\n")

    return summary


# ---------------------------------------------------------------- Pages 发布

def publish_pages(cfg, summary):
    """把订阅文件同步到 Pages 发布目录，并生成可直接复制地址的首页。"""
    out_cfg = cfg.get("output", {})
    pages_cfg = cfg.get("pages", {})
    src_dir = os.path.join(BASE_DIR, out_cfg.get("dir", "output"))
    docs_dir = os.path.join(BASE_DIR, out_cfg.get("pages_dir", "docs"))
    os.makedirs(docs_dir, exist_ok=True)

    # 同步订阅文件到 docs/（含成人采集产物，若已生成）
    for name in ["urls.json", "urls.txt", "tvbox.json", "report.md", "status.json",
                 "adult_cms.json", "adult_report.md", "adult_status.json"]:
        src = os.path.join(src_dir, name)
        if os.path.exists(src):
            with open(src, "r", encoding="utf-8") as f:
                save_text(os.path.join(docs_dir, name), f.read())
    # nojekyll：避免 GitHub Pages 用 Jekyll 处理导致文件被忽略
    save_text(os.path.join(docs_dir, ".nojekyll"), "")

    owner = pages_cfg.get("owner", "")
    repo = pages_cfg.get("repo", "")
    base = f"https://{owner}.github.io/{repo}" if owner and repo else "https://<用户名>.github.io/<仓库名>"

    def addr(name):
        return f"{base}/{name}"

    cdn_prefixes = [p.rstrip("/") for p in pages_cfg.get("cdn_prefixes", []) if p]
    def cdn_card(name, label):
        """github.io 不通时的备用地址（CDN 直读仓库文件）。"""
        if not cdn_prefixes:
            return ""
        rows = "".join(
            f'<div><span class="tag">{i+1}</span><span class="val" id="c{name}_{i}">{p}/{name}</span>'
            f'<button onclick="cp(\'c{name}_{i}\')">复制</button></div>'
            for i, p in enumerate(cdn_prefixes)
        )
        return (f'<details class="cdn"><summary>国内备用地址（github.io 打不开时用，{label}）</summary>'
                f'{rows}</details>')

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TVBox 订阅源</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;max-width:860px;margin:40px auto;padding:0 20px;line-height:1.7;color:#222}}
h1{{font-size:24px}} h2{{font-size:18px;margin-top:32px}}
code{{background:#f4f4f5;padding:2px 6px;border-radius:4px;word-break:break-all}}
.card{{border:1px solid #e4e4e7;border-radius:8px;padding:14px 18px;margin:12px 0}}
.label{{font-weight:600;color:#52525b;font-size:14px}}
.val{{font-family:monospace;font-size:13px;color:#0f172a;display:block;margin-top:6px;word-break:break-all}}
button{{cursor:pointer;border:1px solid #d4d4d8;background:#fff;border-radius:6px;padding:4px 10px;margin-left:8px;font-size:12px}}
.meta{{color:#71717a;font-size:13px}}
.cdn{{border:1px dashed #d4d4d8;border-radius:8px;padding:10px 14px;margin:8px 0 16px;font-size:13px}}
.cdn summary{{cursor:pointer;color:#b45309;font-weight:600}}
.cdn .tag{{display:inline-block;background:#fef3c7;color:#92400e;border-radius:4px;padding:0 6px;margin-right:6px;font-size:12px}}
.cdn .val{{display:inline;color:#0f172a}}
</style>
</head>
<body>
<h1>TVBox / 影视仓 订阅源</h1>
<p class="meta">自动生成时间：{summary['generated_at']} ｜ 可用线路 {summary['alive']}/{summary['total']} ｜ 合并站点 {summary['sites']} 个</p>
<p>复制下面地址，填进 TVBox / 影视仓的「配置地址」。多仓客户端优先用第 1 条。</p>

<div class="card">
<span class="label">多仓配置（urls.json，推荐）</span>
<span class="val" id="a1">{addr('urls.json')}</span>
<button onclick="cp('a1')">复制</button>
</div>
{cdn_card('urls.json', '多仓')}

<div class="card">
<span class="label">单仓配置（tvbox.json，不支持多仓的客户端用）</span>
<span class="val" id="a2">{addr('tvbox.json')}</span>
<button onclick="cp('a2')">复制</button>
</div>
{cdn_card('tvbox.json', '单仓')}

<div class="card">
<span class="label">纯地址列表（urls.txt）</span>
<span class="val" id="a3">{addr('urls.txt')}</span>
<button onclick="cp('a3')">复制</button>
</div>
{cdn_card('urls.txt', '地址列表')}

<h2>苹果CMS 接口集合（每月自动更新）</h2>
<div class="card">
<span class="label">单仓（adult_cms.json，仅苹果CMS接口）</span>
<span class="val" id="a4">{addr('adult_cms.json')}</span>
<button onclick="cp('a4')">复制</button>
</div>
{cdn_card('adult_cms.json', '苹果CMS')}

<h2>其他</h2>
<ul>
<li><a href="report.md">可用性报告</a></li>
<li><a href="status.json">状态数据</a></li>
<li><a href="adult_report.md">成人采集报告</a></li>
</ul>
<p class="meta">本页由 GitHub Actions 每日自动更新。仅聚合公开分享的链接，不托管任何内容。</p>

<script>
function cp(id){{var t=document.getElementById(id).textContent;navigator.clipboard.writeText(t).then(function(){{event.target.textContent='已复制';setTimeout(function(){{event.target.textContent='复制'}},1500)}})}}
</script>
</body>
</html>
"""
    save_text(os.path.join(docs_dir, "index.html"), html)
    log(f"Pages 文件已同步到 {out_cfg.get('pages_dir', 'docs')}/，首页地址：{base}/")


# ---------------------------------------------------------------- 主流程

def main():
    cfg = load_json(CONFIG_PATH)
    accel_cfg = cfg.get("accelerate", {})
    check_cfg = cfg.get("check", {})
    state_path = os.path.join(BASE_DIR, "health_state.json")
    state = load_json(state_path, {"schema": 1, "items": {}})

    # 1) 收集 + 规范化去重
    collected, seen = [], set()
    prefixes = [accel_cfg.get("prefix", "")] + accel_cfg.get("backup_prefixes", [])
    prefixes = [p for p in prefixes if p]
    for src in cfg.get("sources", []):
        if not src.get("enabled", True):
            continue
        url = (src.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            log(f"跳过非法地址：{url}")
            continue
        key = canonical_url(url, accel_cfg)
        if key in seen:
            log(f"去重跳过：{src.get('name')} ({key})")
            continue
        seen.add(key)
        collected.append({
            "name": src.get("name") or host_of(url),
            "origin": encode_url(strip_known_prefixes(url, prefixes)),
            "canonical": key,
            "note": src.get("note", ""),
        })

    log(f"收集到 {len(collected)} 个去重后的配置源，开始并发测活…")
    workers = max(1, min(32, int(check_cfg.get("workers", 10))))
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(probe_one, item, cfg, accel_cfg, state) for item in collected]
        for fut in concurrent.futures.as_completed(futures):
            try:
                r = fut.result()
            except Exception as exc:
                r = {"ok": False, "error": str(exc), "origin": "", "name": "未知",
                     "canonical": "", "url": "", "latency_ms": 0, "size": 0,
                     "kind": "unknown", "payload": [], "status": 0, "used_prefix": ""}
            results.append(r)
            mark = "OK  " if r["ok"] else "FAIL"
            log(f"[{mark}] {r['name']:<16} {r['latency_ms']:>5}ms  {r.get('error', '')}")

    summary = generate_outputs(results, cfg, accel_cfg, state)
    save_text(state_path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    publish_pages(cfg, summary)
    log(f"完成：可用 {summary['alive']}/{summary['total']}，站点 {summary['sites']} 个，"
        f"加速前缀 {summary['preferred_prefix']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

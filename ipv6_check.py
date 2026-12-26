#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IPv6 直播源实际播放测试器（零第三方依赖）

在支持 IPv6 的网络（家里宽带 / 手机热点）下运行：
  python ipv6_check.py

会对 docs/ipv6.m3u 中每一条源做「实际取流」验证：
  1. 请求 m3u8 播放列表，确认 HTTP 200 且内容为 #EXTM3U（不是广告网页）
  2. 若是多级列表，继续取子列表
  3. 取第一个视频分片（TS / fMP4），确认有真实媒体数据
  4. 只保留通过验证的源，生成 docs/ipv6_verified.m3u 与 docs/ipv6_test_report.md

用法：
  python ipv6_check.py              # 默认 8 秒超时、24 并发
  python ipv6_check.py --timeout 12 # 网络慢可调大
  python ipv6_check.py --workers 12 # 并发数调小
"""
import concurrent.futures
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "docs")
TIMEOUT = 8
WORKERS = 24


def direct_opener():
    """IPv6 字面量地址直连，不经过系统 HTTP 代理（IPv4 代理通常无法转发 IPv6）。"""
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def has_ipv6():
    opener = direct_opener()
    # 用纯 IPv6 字面量优先探测，避免 ipv6.google.com 在国内不可达导致误判
    for url in ("http://[2400:3200::1]/", "https://ipv6.google.com"):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with opener.open(req, timeout=6):
                return True
        except urllib.error.HTTPError:
            # 能收到 HTTP 响应即说明 IPv6 TCP 已连通
            return True
        except Exception:
            continue
    return False


def parse_m3u(path):
    entries = []
    cur = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("#EXTINF"):
                m = re.search(r'group-title="([^"]*)"', line)
                group = m.group(1) if m else ""
                name = line.rsplit(",", 1)[-1].strip()
                cur = {"name": name, "group": group, "url": ""}
            elif line.startswith("#"):
                continue
            elif line.startswith("http") and cur is not None:
                cur["url"] = line
                entries.append(cur)
                cur = None
    return entries


def fetch(url, timeout):
    # URL 中可能含中文等未转义字符，先做 percent-encode 避免 UnicodeEncodeError
    parts = urllib.parse.urlsplit(url)
    url = urllib.parse.urlunsplit((
        parts.scheme, parts.netloc,
        urllib.parse.quote(parts.path, safe="/:@!$&'()*+,;=-._~%"),
        urllib.parse.quote(parts.query, safe="=&:@!$'()*+,;/-._~%"),
        parts.fragment,
    ))
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36",
        "Accept": "*/*",
    })
    with direct_opener().open(req, timeout=timeout) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read(65536)


def test_one(entry):
    url = entry["url"]
    try:
        code, ctype, body = fetch(url, TIMEOUT)
        if code != 200 or not body:
            return entry, False, f"HTTP {code}"
        # 网页/广告/跳转页一律判失败
        low = body.lstrip()[:200].lower()
        if "html" in ctype.lower() or low.startswith((b"<!doctype", b"<html", b"<script", b"<body")):
            return entry, False, "返回网页(疑似广告)"
        text = body.decode("utf-8", "replace")
        if "#EXTM3U" not in text:
            return entry, False, "非播放列表"
        # 主列表 -> 取子列表
        lines = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")]
        if not lines:
            return entry, False, "空列表"
        if "m3u8" in lines[0].lower():
            sub = urllib.parse.urljoin(url, lines[0])
            code, ctype, body = fetch(sub, TIMEOUT)
            text = body.decode("utf-8", "replace")
            lines = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")]
            if not lines:
                return entry, False, "子列表为空"
        # 取第一个分片，验证真实媒体数据
        seg = urllib.parse.urljoin(url, lines[0])
        code, ctype, chunk = fetch(seg, TIMEOUT)
        if not chunk:
            return entry, False, "分片为空"
        if chunk[0] == 0x47 or b"ftyp" in chunk[:32]:
            return entry, True, "取流正常"
        return entry, True, "分片有数据"
    except Exception as e:
        return entry, False, type(e).__name__


def main():
    global TIMEOUT, WORKERS
    if "--timeout" in sys.argv:
        TIMEOUT = int(sys.argv[sys.argv.index("--timeout") + 1])
    if "--workers" in sys.argv:
        WORKERS = int(sys.argv[sys.argv.index("--workers") + 1])
    src = os.path.join(DOCS_DIR, "ipv6.m3u")
    if not os.path.exists(src):
        log("未找到 docs/ipv6.m3u，请先运行 python ipv6_collect.py")
        return
    if not has_ipv6():
        log("!! 当前网络没有 IPv6 出口，无法实测。")
        log("   请连家里支持 IPv6 的宽带或开手机 5G 热点后再试。")
        return
    entries = parse_m3u(src)
    log(f"当前网络支持 IPv6，开始实测 {len(entries)} 条源（超时 {TIMEOUT}s，并发 {WORKERS}）...")
    ok_entries, fails = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for entry, ok, reason in ex.map(test_one, entries):
            if ok:
                ok_entries.append(entry)
            else:
                fails.append((entry, reason))
    log(f"实测完成：可用 {len(ok_entries)} / {len(entries)} 条")
    out = ['#EXTM3U x-tvg-url="https://live.fanmingming.cn/e.xml"']
    for e in ok_entries:
        out.append(f'#EXTINF:-1 tvg-name="{e["name"]}" group-title="{e["group"]}",{e["name"]}')
        out.append(e["url"])
    with open(os.path.join(DOCS_DIR, "ipv6_verified.m3u"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    cats = {}
    for e in ok_entries:
        cats.setdefault(e["group"], set()).add(e["name"])
    rep = ["# IPv6 直播源实测报告", "",
           f"- 测试时间：{time.strftime('%Y-%m-%d %H:%M:%S')}",
           f"- 测试范围：{len(entries)} 条（实际取 m3u8 + 视频分片）",
           f"- 实测可用：{len(ok_entries)} 条",
           f"- 失效/广告：{len(fails)} 条", "",
           "| 分类 | 可用频道 | 可用线路 |", "| --- | ---: | ---: |"]
    for c in ("央视", "卫视", "地方台", "其他"):
        rep.append(f"| {c} | {len(cats.get(c, set()))} | {sum(1 for e in ok_entries if e['group'] == c)} |")
    rep += ["", "## 失效原因统计", ""]
    cnt = {}
    for _, r in fails:
        cnt[r] = cnt.get(r, 0) + 1
    for k, v in sorted(cnt.items(), key=lambda x: -x[1])[:15]:
        rep.append(f"- {k}：{v} 条")
    with open(os.path.join(DOCS_DIR, "ipv6_test_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(rep) + "\n")
    log("已生成 docs/ipv6_verified.m3u 和 docs/ipv6_test_report.md")
    log("把这两个文件发给我，我帮你更新到 GitHub Pages 上。")


if __name__ == "__main__":
    main()

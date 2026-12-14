#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
成人向苹果CMS接口 · 每月自动采集（零第三方依赖）

流程：
  1. 发现配置入口：config.json 的 adult.seeds + GitHub 代码搜索(需 GITHUB_TOKEN)
  2. 递归展开多仓入口（配置数组里的 url），直到 expand_depth 层
  3. 抽取所有 sites，只保留苹果CMS接口（type 0/1 + CMS API 特征），排除 Spider(jar/js)
  4. 套用与主订阅相同的过滤规则：exclude_keywords + 网盘搜索白名单
  5. 并发测活，去重，按耗时排序，保留最多 max_sites 个
  6. 输出 adult_cms.json（单仓配置）+ adult_report.md + adult_status.json，同步到 docs/

仅聚合公开分享的接口地址，不托管任何内容。成人内容由使用者自行判断与负责。
"""

import concurrent.futures
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
import urllib.request

import main as core

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def now_iso():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).replace(microsecond=0).isoformat()


def github_search_config_urls(queries, token, per_page=10):
    """用 GitHub 代码搜索发现成人配置 JSON（R18/adult/18+）。返回 raw 直链集合。"""
    found = set()
    if not token:
        core.log("未提供 GITHUB_TOKEN，跳过 GitHub 代码搜索，仅用种子列表")
        return found
    for q in queries:
        url = ("https://api.github.com/search/code?q="
               + urllib.parse.quote(q) + f"&per_page={per_page}")
        req = urllib.request.Request(url, headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": core.USER_AGENT,
            "X-GitHub-Api-Version": "2022-11-28",
        })
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            for item in data.get("items", []):
                path = item.get("path", "")
                repo = item.get("repository", {}).get("full_name", "")
                branch = item.get("repository", {}).get("default_branch", "main")
                name = os.path.basename(path).lower()
                # 只认成人配置常见文件名，避免抓到无关 json
                if not any(k in name for k in ("r18", "adult", "18+", "18", "19", "fuli", "hs")):
                    continue
                if repo and path:
                    raw = f"https://raw.githubusercontent.com/{repo}/{branch}/{path}"
                    found.add(raw)
            core.log(f"代码搜索「{q}」命中 {len(data.get('items', []))} 个文件，累计候选 {len(found)}")
        except Exception as exc:
            core.log(f"代码搜索「{q}」失败：{type(exc).__name__} {str(exc)[:80]}")
    return found


def fetch_config(url, accel_cfg, timeout):
    """抓一个配置入口，返回 (kind, payload)。kind: sites / multi / unknown。"""
    prefixes = [accel_cfg.get("prefix", "")] + accel_cfg.get("backup_prefixes", [])
    prefixes = [p for p in prefixes if p]
    need = core.should_accelerate(url, accel_cfg)
    tries = ([accel_cfg.get("prefix", "")] + accel_cfg.get("backup_prefixes", [])) if need else [""]
    for pre in tries:
        target = core.with_prefix(url, pre) if need else url
        try:
            status, text, elapsed, _ = core.http_get(target, timeout)
            if status != 200:
                continue
            kind, payload = core.parse_config_text(text)
            if kind in ("sites", "multi") and payload:
                return kind, payload
        except Exception:
            continue
    return "unknown", []


def collect_sites(cfg, accel_cfg, acfg, token):
    """发现入口→递归展开多仓→汇总 sites。返回 (sites, 统计)。"""
    seeds = list(acfg.get("seeds", []))
    discovered = github_search_config_urls(acfg.get("github_queries", []), token)
    seeds = list(dict.fromkeys(seeds + sorted(discovered)))
    max_seed = int(acfg.get("max_seed_configs", 80))
    seeds = seeds[:max_seed]
    core.log(f"配置入口共 {len(seeds)} 个（种子 {len(acfg.get('seeds', []))} + 发现 {len(discovered)}）")

    timeout = int(acfg.get("timeout_seconds", 9))
    workers = max(1, min(32, int(acfg.get("workers", 12))))
    max_expand = int(acfg.get("max_expand", 40))
    depth_limit = int(acfg.get("expand_depth", 2))

    all_sites = []
    visited = set()
    frontier = seeds
    expanded_total = 0
    for depth in range(depth_limit + 1):
        if not frontier:
            break
        batch = []
        for u in frontier:
            key = core.canonical_url(u, accel_cfg)
            if key in visited:
                continue
            visited.add(key)
            batch.append(u)
        core.log(f"第 {depth} 层：抓取 {len(batch)} 个入口")
        next_frontier = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(fetch_config, u, accel_cfg, timeout): u for u in batch}
            for fut in concurrent.futures.as_completed(futures):
                u = futures[fut]
                try:
                    kind, payload = fut.result()
                except Exception:
                    kind, payload = "unknown", []
                if kind == "sites":
                    all_sites.extend(payload)
                elif kind == "multi":
                    for child in payload:
                        if isinstance(child, dict):
                            cu = str(child.get("url") or "").strip()
                        else:
                            cu = str(child or "").strip()
                        if cu.startswith(("http://", "https://")) and expanded_total < max_expand:
                            next_frontier.append(cu)
                            expanded_total += 1
        frontier = next_frontier

    return all_sites, {"entries": len(seeds), "expanded": expanded_total, "raw_sites": len(all_sites)}


def probe_cms_site(site, accel_cfg, timeout, min_bytes):
    """测活一个苹果CMS接口：请求 ?ac=list 看是否有响应体。"""
    api = str(site.get("api", "") or "").strip()
    if "?" in api:
        test = api + ("&ac=list" if "ac=" not in api else "")
    else:
        test = api + "?ac=list"
    prefixes = [accel_cfg.get("prefix", "")] + accel_cfg.get("backup_prefixes", [])
    tries = ([accel_cfg.get("prefix", "")] + accel_cfg.get("backup_prefixes", [])) if core.should_accelerate(test, accel_cfg) else [""]
    for pre in tries:
        target = core.with_prefix(test, pre) if pre else test
        try:
            status, text, elapsed, _ = core.http_get(target, timeout)
            if status == 200 and len(text.encode("utf-8", "replace")) >= min_bytes:
                return True, elapsed
        except Exception:
            continue
    return False, 0


def generate_adult_outputs(alive, cfg, accel_cfg, stats, token):
    out_dir = os.path.join(BASE_DIR, cfg.get("output", {}).get("dir", "output"))
    os.makedirs(out_dir, exist_ok=True)
    acfg = cfg.get("adult", {})

    sites = [s for s, ms in alive]
    core.save_text(os.path.join(out_dir, "adult_cms.json"),
                   json.dumps({"sites": sites}, ensure_ascii=False, indent=2) + "\n")

    lines = [
        "# 成人向苹果CMS接口 · 采集报告",
        "",
        f"- 生成时间：{now_iso()}",
        f"- 配置入口：{stats['entries']} 个；递归展开多仓：{stats['expanded']} 个",
        f"- 抽取站点：{stats['raw_sites']} 个 → CMS过滤后 {stats['cms']} → 规则过滤后 {stats['after_filter']} → 去重后 {stats['dedup']}",
        f"- 测活可用：{stats['alive']} 个；最终保留：{len(sites)} 个（上限 {acfg.get('max_sites', 500)}）",
        f"- GitHub 代码搜索：{'已启用' if token else '未启用（无 GITHUB_TOKEN）'}",
        f"- 只保留苹果CMS接口（type 0/1 + CMS API 特征），不含 Spider 爬虫/JAR/JS",
        "",
        "## 站点列表",
        "",
        "| # | 名称 | 类型 | 耗时 | API |",
        "| ---: | --- | --- | ---: | --- |",
    ]
    for i, (s, ms) in enumerate(alive, 1):
        api = str(s.get("api", "") or "").replace("|", "\\|")
        lines.append(f"| {i} | {s.get('name','')} | {s.get('type','')} | {ms}ms | `{api}` |")
    lines += ["", "仅聚合公开接口地址，不托管任何内容。", ""]
    core.save_text(os.path.join(out_dir, "adult_report.md"), "\n".join(lines))

    status = {
        "generated_at": now_iso(),
        "enabled": acfg.get("enabled", True),
        "entries": stats["entries"], "expanded": stats["expanded"],
        "raw_sites": stats["raw_sites"], "cms": stats["cms"],
        "after_filter": stats["after_filter"], "dedup": stats["dedup"],
        "alive": stats["alive"], "kept": len(sites),
        "max_sites": acfg.get("max_sites", 500),
        "github_search": bool(token),
        "only_cms": acfg.get("only_cms", True),
    }
    core.save_text(os.path.join(out_dir, "adult_status.json"),
                   json.dumps(status, ensure_ascii=False, indent=2) + "\n")

    # 同步到 Pages 目录
    docs = os.path.join(BASE_DIR, cfg.get("output", {}).get("pages_dir", "docs"))
    os.makedirs(docs, exist_ok=True)
    for name in ("adult_cms.json", "adult_report.md", "adult_status.json"):
        with open(os.path.join(out_dir, name), "r", encoding="utf-8") as f:
            core.save_text(os.path.join(docs, name), f.read())
    core.save_text(os.path.join(docs, ".nojekyll"), "")
    core.log(f"成人集合已输出：{len(sites)} 个苹果CMS接口 → docs/")
    return status


def main():
    cfg = core.load_json(core.CONFIG_PATH)
    acfg = cfg.get("adult", {})
    if not acfg.get("enabled", True):
        core.log("成人采集任务已在配置中关闭，跳过")
        return 0
    accel_cfg = cfg.get("accelerate", {})
    check_cfg = cfg.get("check", {})
    filter_cfg = cfg.get("filter", {})
    exclude_kw = filter_cfg.get("exclude_keywords", [])
    nd_cfg = filter_cfg.get("netdisk_search", {})
    token = os.environ.get("GITHUB_TOKEN", "").strip()

    raw_sites, stats = collect_sites(cfg, accel_cfg, acfg, token)

    # 只保留苹果CMS接口
    cms_sites = [s for s in core.dedupe_sites(raw_sites)
                 if not acfg.get("only_cms", True) or core.is_cms_site(s)]
    stats["cms"] = len(cms_sites)

    # 套用与主订阅相同的过滤规则
    filtered = [s for s in cms_sites
                if not core.site_blocked(s, exclude_kw) and not core.netdisk_blocked(s, nd_cfg)]
    stats["after_filter"] = len(filtered)

    # 去重（按 api）
    seen, uniq = set(), []
    for s in filtered:
        api = str(s.get("api") or "").strip().lower()
        if not api or api in seen:
            continue
        seen.add(api)
        uniq.append(s)
    stats["dedup"] = len(uniq)

    # 并发测活
    timeout = int(acfg.get("timeout_seconds", 9))
    workers = max(1, min(32, int(acfg.get("workers", 12))))
    min_bytes = int(check_cfg.get("min_bytes", 128))
    core.log(f"开始测活 {len(uniq)} 个苹果CMS接口…")
    alive = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(probe_cms_site, s, accel_cfg, timeout, min_bytes): s for s in uniq}
        for fut in concurrent.futures.as_completed(futures):
            s = futures[fut]
            try:
                ok, ms = fut.result()
            except Exception:
                ok, ms = False, 0
            if ok:
                alive.append((s, ms))
    stats["alive"] = len(alive)

    alive.sort(key=lambda x: (x[1], str(x[0].get("name", ""))))
    alive = alive[:int(acfg.get("max_sites", 500))]
    generate_adult_outputs(alive, cfg, accel_cfg, stats, token)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IPv6 直播源实际播放测试器（零第三方依赖）

在支持 IPv6 的网络（家里宽带 / 手机热点）下运行：
  python ipv6_check.py

会对 docs/ipv6.m3u 中每一条源做「实际取流」严格验证：
  1. 请求 m3u8 播放列表，确认 HTTP 200 且内容为 #EXTM3U（不是广告网页）
  2. 若是多级列表，基于子列表地址继续取子列表
  3. 连续取前 2 个视频分片，逐个确认 HTTP 200 且为真实媒体流（TS 188 字节同步 / fMP4 ftyp）
  4. 仅全部通过才判可用；输出的 URL 统一做 percent-encode，避免脏字符导致播放器打不开
  5. 只保留通过验证的源，生成 docs/ipv6_verified.m3u 与 docs/ipv6_test_report.md

用法：
  python ipv6_check.py              # 默认 8 秒超时、24 并发
  python ipv6_check.py --timeout 12 # 网络慢可调大
  python ipv6_check.py --workers 12 # 并发数调小
  python ipv6_check.py --segments 3 # 每个源连测的分片数调大（更严格）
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
SEGMENTS = 2  # 每个源连续验证的分片数（默认 2，--segments 可调），避免「首个分片能取、后续鉴权失效」的假阳性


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


def encode_url(url):
    """把 URL 中未转义的非 ASCII / 特殊字符 percent-encode，保证播放器可直接打开。"""
    parts = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((
        parts.scheme, parts.netloc,
        urllib.parse.quote(parts.path, safe="/:@!$&'()*+,;=-._~%"),
        urllib.parse.quote(parts.query, safe="=&:@!$'()*+,;/-._~%"),
        parts.fragment,
    ))


def fetch(url, timeout):
    req = urllib.request.Request(encode_url(url), headers={
        "User-Agent": "Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36",
        "Accept": "*/*",
    })
    with direct_opener().open(req, timeout=timeout) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read(65536)


def playlist_lines(text):
    return [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")]


def valid_playlist(code, ctype, body):
    """确认是 HTTP 200 的 m3u8 播放列表，而非网页/广告/错误页。"""
    if code != 200 or not body:
        return False, f"HTTP {code}"
    low = body.lstrip()[:200].lower()
    if "html" in ctype.lower() or low.startswith((b"<!doctype", b"<html", b"<script", b"<body")):
        return False, "返回网页(疑似广告)"
    if "#EXTM3U" not in body.decode("utf-8", "replace"):
        return False, "非播放列表"
    return True, ""


def is_media(chunk):
    """严格的真实媒体流判定：TS 每 188 字节一个 0x47 同步字节，或 fMP4 含 ftyp box。"""
    if not chunk:
        return False
    if len(chunk) >= 188:
        return chunk[0] == 0x47 and chunk[188] == 0x47 and (len(chunk) < 376 or chunk[376] == 0x47)
    return chunk[0] == 0x47 or b"ftyp" in chunk[:32]


def test_one(entry):
    url = entry["url"]
    try:
        code, ctype, body = fetch(url, TIMEOUT)
        ok, err = valid_playlist(code, ctype, body)
        if not ok:
            return entry, False, err
        text = body.decode("utf-8", "replace")
        lines = playlist_lines(text)
        if not lines:
            return entry, False, "空列表"
        base = url
        # 多级主列表 -> 基于当前地址取子列表（此前误用原始 url，子列表异目录时会拼错）
        if "#EXT-X-STREAM-INF" in text or "m3u8" in lines[0].lower():
            sub = urllib.parse.urljoin(base, lines[0])
            code, ctype, body = fetch(sub, TIMEOUT)
            ok, err = valid_playlist(code, ctype, body)
            if not ok:
                return entry, False, "子列表:" + err
            base = sub
            lines = playlist_lines(body.decode("utf-8", "replace"))
            if not lines:
                return entry, False, "子列表为空"
        # 连续取前 N 个分片，逐个确认 HTTP 200 且为真实媒体数据
        segs = lines[:SEGMENTS]
        for i, seg in enumerate(segs):
            seg_url = urllib.parse.urljoin(base, seg)
            code, ctype, chunk = fetch(seg_url, TIMEOUT)
            if code != 200 or not chunk:
                return entry, False, f"分片{i+1}:HTTP {code}/空"
            if not is_media(chunk):
                return entry, False, f"分片{i+1}:非媒体数据({chunk[:24]!r})"
        # 通过验证：输出规范化（转义后）的 URL，避免脏字符导致播放器打不开
        entry = dict(entry)
        entry["url"] = encode_url(url)
        return entry, True, f"取流正常({len(segs)}个分片)"
    except urllib.error.HTTPError as e:
        return entry, False, f"HTTPError {e.code}"
    except Exception as e:
        return entry, False, type(e).__name__


def main():
    global TIMEOUT, WORKERS, SEGMENTS
    if "--timeout" in sys.argv:
        TIMEOUT = int(sys.argv[sys.argv.index("--timeout") + 1])
    if "--workers" in sys.argv:
        WORKERS = int(sys.argv[sys.argv.index("--workers") + 1])
    if "--segments" in sys.argv:
        SEGMENTS = int(sys.argv[sys.argv.index("--segments") + 1])
    src = os.path.join(DOCS_DIR, "ipv6.m3u")
    if not os.path.exists(src):
        log("未找到 docs/ipv6.m3u，请先运行 python ipv6_collect.py")
        return
    if not has_ipv6():
        log("!! 当前网络没有 IPv6 出口，无法实测。")
        log("   请连家里支持 IPv6 的宽带或开手机 5G 热点后再试。")
        return
    entries = parse_m3u(src)
    log(f"当前网络支持 IPv6，开始实测 {len(entries)} 条源（超时 {TIMEOUT}s，并发 {WORKERS}，每源连测 {SEGMENTS} 个分片）...")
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
           f"- 测试范围：{len(entries)} 条（实际取 m3u8 + 连续 {SEGMENTS} 个分片，校验 TS/fMP4 真实媒体流）",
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
    log("已生成 docs/ipv6_verified.m3u 和 docs/ipv6_test_report.md（URL 已转义规范化）")


if __name__ == "__main__":
    main()

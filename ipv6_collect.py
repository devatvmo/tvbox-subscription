#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公开 IPv6 直播源采集、分类、去重与实测工具（零第三方依赖）

用法：
  python ipv6_collect.py          # 采集 + 分类 + 去重（无需 IPv6 网络）
  python ipv6_collect.py --check  # 在采集基础上做真实取流测试（需 IPv6 出口）
  python ipv6_collect.py --check-only  # 只测已有 ipv6.m3u

输出（docs/）：
  ipv6.m3u          # 按央视 / 卫视 / 地方台 / 其他分组的 IPv6 直播列表
  ipv6.json         # 结构化数据（含每条源的实测状态与网段）
  ipv6_report.md    # 统计与说明
"""
import base64
import concurrent.futures
import ipaddress
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "docs")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")

# ---------------------------------------------------------------- 种子清单
# 只选公开、以 IPv6 直播源为主的清单（GitHub 代码搜索 filename:ipv6.m3u 结果）
SEED_FILES = [
    ("fanmingming/live", "tv/m3u/ipv6.m3u"),
    ("imDazui/Tvlist-awesome-m3u-m3u8", "m3u/移动ipv6.m3u"),
    ("suxuang/myIPTV", "ipv6.m3u"),
    ("ngo5/IPTV", "m3u/ipv6.m3u"),
    ("yuanxin69/m3u", "ipv6.m3u"),
    ("drangjchen/IPTV", "M3U/ipv6.m3u"),
    ("asdjkl6/asdjkl6.github.io", "m3u/福建福州移动IPv6.m3u"),
    ("zhuxinfu88/tvlist", "ipv6.m3u"),
    ("alantang1977/iptv_api", "output/live_ipv6.m3u"),
    ("liu673cn/box", "libs/tv/ipv6.m3u"),
    ("lubin776/tvbox", "live.ipv6.m3u.txt"),
    ("RaycornM/TVbox-IPTV", "Tivi-ipv6.m3u"),
    ("jisoypub/iptv", "ipv6.m3u"),
    ("kevin3188/TV", "IPV6.m3u"),
    ("waylau/waylau.github.io", "data/ipv6.m3u"),
    ("woshishiq1/drpys", "json/tv/ipv6.m3u"),
    ("zourjke/drpy-node", "json/lives/ipv6.m3u"),
    ("ewctt/tvbox", "lib/ipv6.m3u"),
    ("dengmeiqing/iptv", "ipv6.m3u"),
    ("zhuxinfu88/EDIPTV", "m3u/ipv6.m3u"),
    ("mymsnn/DailyIPTV", "outputs/ipv6.m3u"),
    ("yangsijian/ipv6zby", "ipv6.m3u"),
    ("zhangfamil/iptv", "lib/ipv6.m3u"),
    ("Desmond-Dong/IPTV", "ipv6.m3u"),
    ("sqrsus/tv", "ipv6.m3u"),
    ("wuxieyan/IPTV", "ipv6.m3u"),
    ("caonimagfw/tv-box", "IPTV/GSYD-IPV6.m3u"),
    ("chengxue2020/Cat-ports", "tv/ipv6.m3u"),
    ("xiaohanshz/IPTV-URL", "IPV6.m3u"),
    ("alantang1977/IPTV_SuperB", "output/live_ipv6.m3u"),
    ("leiyou-li/moyuntv3", "live_ipv6.m3u"),
    ("Kingk112/IPTV-URL", "IPV6.m3u"),
    ("vvsolo/miru-extension-MyIPTV-sources", "ipv6.m3u"),
    ("eklins/FDTV", "zz/IPTV20221023 河南移动IPV6.m3u"),
    ("SPX372928/MyIPTV", "河南PLTV移动CDN修改版IPv6.txt"),
    ("suxuang/myIPTV", "back/ipv6.txt"),
    ("xavier111222/tv", "ipv6.m3u.txt"),
    ("zhzebe/TV", "IPV6.m3u"),
    ("lixinwang/IPTV", "ipv6.m3u"),
    ("xwtian/iptv", "ipv6.m3u"),
]

# 公开直链种子（含 iptv.hacks.tools 的 IPv6 分类列表，每 4 小时更新）
HACKS_IPV6_CATEGORIES = ("央视频道", "地方频道", "电影频道", "儿童频道", "其他频道", "体育频道", "卫视频道")
SEED_URLS = [
    "https://live.fanmingming.com/tv/m3u/ipv6.m3u",
] + [
    "https://live.hacks.tools/tv/ipv6/categories/" + urllib.parse.quote(c) + ".m3u"
    for c in HACKS_IPV6_CATEGORIES
]

IPV6_URL_RE = re.compile(r"^(https?)://\[([0-9a-fA-F:.]+)\](?::(\d+))?(/.*)?$", re.I)

CATEGORIES = ("央视", "卫视", "地方台", "其他")

# 疑似广告 / 购物 / 诱导类频道名关键词（仅计入统计，归「其他」保留，待本地实测后自行筛除）
AD_CHANNEL_WORDS = [
    "广告", "购物", "电视购", "推销", "带货", "福利", "领奖", "抽奖", "中奖",
    "扫码", "加微", "微信", "二维码", "招商", "加盟", "彩票", "棋牌", "赌博",
    "博彩", "电玩", "游戏", "交友", "约炮", "成人", "色情", "AV", "导航",
    "测试", "测试台", "备用广告", "轮播广告", "宣传片", "公益广告",
    "卖货", "特卖", "折扣", "优惠", "免费领", "红包", "返现", "刷单",
]
# URL 中明显的广告/跳转域名特征
AD_URL_WORDS = [
    "ad.", "ads.", "advert", "doubleclick", "googlesyndication", "analytics",
    "baidu.com", "cnzz.com", "umeng", "googletagmanager", "popup", "redirect",
    "shorturl", "t.cn", "dwz.cn", "adpush", "adx.", "gdt.", "csj.",
]

# ---------------------------------------------------------------- 规则加载
RULES_FILE = os.path.join(BASE_DIR, "ipv6_rules.json")
RULES = {}
if os.path.exists(RULES_FILE):
    with open(RULES_FILE, encoding="utf-8") as f:
        RULES = json.load(f)
_FILTER = RULES.get("filter", {})
_NORMALIZE = RULES.get("normalize", {})
_DEDUPE = RULES.get("dedupe", {})
_CLASSIFY = RULES.get("classify", {})
_SORT = RULES.get("sort", {})
_SEEDS = RULES.get("seeds", {})
LOCAL_EXTRA_SUFFIX = _CLASSIFY.get("local_extra_suffix", [])
DEDUPE_CHANNEL_IP = _DEDUPE.get("channel_ip", True)
DEDUPE_INCLUDE_PORT = _DEDUPE.get("include_port", True)
DEDUPE_INCLUDE_PATH = _DEDUPE.get("include_path", True)
_WEISHI_PROVINCE_ORDER = _SORT.get("weishi_province_order", [])
_WEISHI_CHANNEL_PROVINCE = _SORT.get("weishi_channel_province", {})
_WEISHI_PROVINCE_IDX = {p: i for i, p in enumerate(_WEISHI_PROVINCE_ORDER)}
_WEISHI_MAIN_ALIASES = set(_SORT.get("weishi_main_aliases", []))
if _SEEDS.get("github_files"):
    SEED_FILES = [tuple(x) for x in _SEEDS["github_files"]]
if _SEEDS.get("direct_urls"):
    SEED_URLS = list(_SEEDS["direct_urls"])
if _SORT.get("categories"):
    CATEGORIES = tuple(_SORT["categories"])
AD_CHANNEL_WORDS = _FILTER.get("ad_channel_words", AD_CHANNEL_WORDS)
AD_URL_WORDS = _FILTER.get("ad_url_words", AD_URL_WORDS)


def is_filtered_channel(name, category):
    """按规则判定是否剔除；央视/卫视/地方台默认豁免，避免误杀 CCTV-5/11/14。"""
    if category in _FILTER.get("core_categories", ["央视", "卫视", "地方台"]) and not _FILTER.get("apply_to_core_categories", False):
        return False
    n = name.lower()
    return any(k.lower() in n for k in _FILTER.get("exclude_keywords", []))


# 央视 / 卫视 / 地方台分类关键词
CCTV_RE = re.compile(r"^(?:CCTV|央视|中央电视|中央广播电视总台)", re.I)

WEISHI_EXTRA = [
    "湖南卫视", "浙江卫视", "江苏卫视", "东方卫视", "北京卫视", "深圳卫视",
    "广东卫视", "广西卫视", "东南卫视", "海南卫视", "河北卫视", "河南卫视",
    "湖北卫视", "江西卫视", "四川卫视", "重庆卫视", "贵州卫视", "云南卫视",
    "天津卫视", "安徽卫视", "山东卫视", "辽宁卫视", "黑龙江卫视", "吉林卫视",
    "内蒙古卫视", "宁夏卫视", "山西卫视", "陕西卫视", "甘肃卫视", "青海卫视",
    "新疆卫视", "西藏卫视", "三沙卫视", "厦门卫视", "兵团卫视", "延边卫视",
    "安多卫视", "康巴卫视", "农林卫视", "凤凰卫视", "星空卫视", "Channel[V]",
    "中华卫视", "华夏卫视", "潮汕卫视", "客家卫视", "点播卫视",
]

PROVINCES = [
    "北京", "天津", "上海", "重庆", "河北", "山西", "辽宁", "吉林", "黑龙江",
    "江苏", "浙江", "安徽", "福建", "江西", "山东", "河南", "湖北", "湖南",
    "广东", "海南", "四川", "贵州", "云南", "陕西", "甘肃", "青海", "台湾",
    "内蒙古", "广西", "西藏", "宁夏", "新疆", "香港", "澳门", "深圳", "广州",
    "厦门", "青岛", "大连", "宁波", "苏州", "无锡", "南京", "杭州", "成都",
    "武汉", "长沙", "郑州", "济南", "合肥", "福州", "昆明", "贵阳", "西安",
    "兰州", "西宁", "银川", "乌鲁木齐", "拉萨", "呼和浩特", "南宁", "海口",
    "太原", "石家庄", "沈阳", "长春", "哈尔滨", "南昌", "长春", "珠海",
    "汕头", "佛山", "东莞", "中山", "惠州", "温州", "绍兴", "嘉兴", "金华",
    "台州", "丽水", "衢州", "湖州", "舟山", "常州", "南通", "徐州", "扬州",
    "盐城", "泰州", "镇江", "连云港", "淮安", "宿迁", "烟台", "威海", "潍坊",
    "淄博", "临沂", "济宁", "泰安", "德州", "聊城", "滨州", "菏泽", "枣庄",
    "东营", "日照", "莱芜", "洛阳", "开封", "新乡", "南阳", "安阳", "焦作",
    "许昌", "平顶山", "商丘", "信阳", "周口", "驻马店", "漯河", "三门峡",
    "鹤壁", "濮阳", "济源", "宜昌", "襄阳", "荆州", "黄冈", "孝感", "十堰",
    "黄石", "咸宁", "荆门", "鄂州", "随州", "仙桃", "潜江", "天门", "恩施",
    "株洲", "湘潭", "衡阳", "岳阳", "常德", "郴州", "益阳", "娄底", "邵阳",
    "永州", "怀化", "张家界", "湘西", "绵阳", "德阳", "宜宾", "泸州", "南充",
    "达州", "乐山", "自贡", "攀枝花", "遂宁", "广元", "广安", "内江", "资阳",
    "眉山", "甘孜", "阿坝", "凉山", "西昌", "唐山", "保定", "廊坊", "邯郸",
    "秦皇岛", "张家口", "承德", "沧州", "衡水", "邢台", "大同", "运城", "长治",
    "晋城", "阳泉", "晋中", "临汾", "吕梁", "忻州", "朔州",
]

LOCAL_GENERIC = [
    "综合频道", "新闻综合", "都市频道", "影视频道", "财经频道", "生活频道",
    "科教频道", "文艺频道", "体育频道", "公共频道", "经济频道", "法制频道",
    "旅游频道", "农业频道", "少儿频道", "音乐频道", "纪实频道", "互动频道",
    "移动频道", "有线频道", "数字频道", "高清频道", "国际频道",
]


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def fetch_text(url, timeout=20):
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ipv6-collector/1.0)"}
    if GITHUB_TOKEN and "api.github.com" in url:
        headers["Authorization"] = "Bearer " + GITHUB_TOKEN
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch_seed(repo, path):
    """优先 GitHub API（稳定），失败依次退回 jsDelivr CDN（main / master 分支）。"""
    qpath = urllib.parse.quote(path)
    candidates = [
        (f"https://api.github.com/repos/{repo}/contents/{qpath}", "github"),
        (f"https://gcore.jsdelivr.net/gh/{repo}@main/{qpath}", "cdn"),
        (f"https://gcore.jsdelivr.net/gh/{repo}@master/{qpath}", "cdn-master"),
        (f"https://fastly.jsdelivr.net/gh/{repo}@main/{qpath}", "cdn2"),
        (f"https://fastly.jsdelivr.net/gh/{repo}@master/{qpath}", "cdn2-master"),
        (f"https://raw.githubusercontent.com/{repo}/main/{qpath}", "raw"),
        (f"https://raw.githubusercontent.com/{repo}/master/{qpath}", "raw-master"),
    ]
    for url, tag in candidates:
        try:
            text = fetch_text(url, 25)
            if tag == "github":
                data = json.loads(text)
                if not (isinstance(data, dict) and data.get("content") and data.get("encoding") == "base64"):
                    continue
                text = base64.b64decode(data["content"]).decode("utf-8", "replace")
            if text.strip():
                return text, f"{tag}:{repo}/{path}"
        except Exception:
            continue
    log(f"  种子失败 {repo}/{path}")
    return "", ""


def is_valid_ipv6_stream(url):
    """严格判定：必须是 http(s)://[IPv6]:port/path，且 IPv6 地址合法、非组播/链路本地。"""
    m = IPV6_URL_RE.match(url.strip())
    if not m:
        return None
    scheme, host, port, path = m.groups()
    try:
        addr = ipaddress.IPv6Address(host)
    except ValueError:
        return None
    if addr.is_multicast or addr.is_link_local or addr.is_unspecified or addr.is_loopback:
        return None
    # 必须有路径（纯 IPv6 主机无节目路径不算直播源）
    if not path or path in ("/", "?"):
        return None
    low = url.lower()
    if any(w in low for w in AD_URL_WORDS):
        return None
    return (scheme, str(addr), port or "", path)


def natural_key(text):
    """自然排序键：数字按整数比较，避免 CCTV-1 后面直接跳到 CCTV-10。"""
    parts = re.split(r"(\d+)", text)
    return tuple((1, "", int(p)) if p.isdigit() else (0, p.lower(), 0) for p in parts if p)


def weishi_province_index(name):
    """返回卫视频道在省级行政区顺序表中的序号，未匹配返回 999。"""
    prov = _WEISHI_CHANNEL_PROVINCE.get(name)
    if prov is None:
        for p in _WEISHI_PROVINCE_ORDER:
            if p in ("中国香港", "中国澳门", "中国台湾"):
                continue
            if p in name:
                prov = p
                break
    if prov is None:
        return 999
    return _WEISHI_PROVINCE_IDX.get(prov, 999)


def channel_sort_key(name, category=""):
    """央视按数字自然序；卫视按省份顺序（同省主频道优先）；其余按自然顺序。"""
    if category == "卫视":
        pidx = weishi_province_index(name)
        prov = _WEISHI_PROVINCE_ORDER[pidx] if pidx < len(_WEISHI_PROVINCE_ORDER) else ""
        main = 0 if (prov and (name == prov + "卫视" or name in _WEISHI_MAIN_ALIASES)) else 1
        return (0, pidx, main, natural_key(name))
    m = re.match(r"^CCTV-(\d{1,2})(?!\d)", name, re.I)
    if m:
        return (1, int(m.group(1)), 0, natural_key(name))
    if CCTV_RE.search(name):
        return (2, 0, 0, natural_key(name))
    return (3, 0, 0, natural_key(name))


def prefix_of(url):
    """取 IPv6 地址前 3 组作为网段标识（约 /48），便于区分不同线路。"""
    m = IPV6_URL_RE.match(url.strip())
    if not m:
        return ""
    try:
        addr = ipaddress.IPv6Address(m.group(2))
    except ValueError:
        return ""
    return ":".join(str(addr).split(":")[:3])


def clean_channel_name(raw):
    s = raw.strip()
    # 去掉 emoji / 特殊符号开头
    s = re.sub(r"^[^A-Za-z0-9\u4e00-\u9fff]+", "", s)
    # 去掉分辨率 / IPV6 / 画质标记（括号、方括号、书名号、圆括号）
    s = re.sub(r"[\[\(【「〈][^\]\)】」〉]*[\]\)】」〉]", "", s)
    s = re.sub(r"(?:IPV6|IPv6|4K|8K|1080P|720P|HD|SD|超清|高清|标清|蓝光|超|直播|测试)(?=$|[\s\-_|])", "", s, flags=re.I)
    s = s.replace("⁺", "+").replace("·", " ").replace("「IPV6", "").replace("「", "").replace("」", "")
    s = re.sub(r"\s+", " ", s).strip(" -_|")
    if s.upper() in ("CCTV-", "CCTV", "CCTV-超", "CCTV超"):
        return ""
    # 统一 CCTV 写法：CCTV1 / CCTV-1 / CCTV 1 / CCTV世界地理 -> CCTV-1 / CCTV-世界地理
    m = re.match(r"^CCTV\s*[-]?\s*(\d{1,2})(\+)?\s*(.*)$", s, re.I)
    if m:
        num, plus, rest = m.groups()
        rest = re.sub(r"^(?:综合|财经|综艺|中文国际|体育|电影|国防军事|电视剧|纪录|科教|戏曲|社会与法|新闻|少儿|音乐|奥林匹克|农业农村|体育赛事|4K)\s*$", "", rest)
        if "欧洲" in rest:
            rest = "欧洲"
        elif "美洲" in rest:
            rest = "美洲"
        else:
            rest = ""
        s = f"CCTV-{num}{plus or ''}" + ((" " + rest) if rest else "")
    elif re.match(r"^CCTV", s, re.I):
        s = re.sub(r"^CCTV\s*[-]?\s*", "CCTV-", s, flags=re.I)
    # 卫视省名前缀归一：「福建东南卫视」->「东南卫视」、「吉林 延边卫视」->「延边卫视」
    if s.endswith("卫视"):
        m2 = re.match(r"^(?:" + "|".join(PROVINCES) + r")\s*(.+卫视)$", s)
        if m2:
            s = m2.group(1)
    # 去掉中文名内多余空格（如「上海 第一财经」->「上海第一财经」）
    s = s.replace(" ", "")
    # 央视数字付费频道别名归一
    s = s.replace("央视台球", "CCTV-央视台球").replace("央视高网", "CCTV-央视高网")
    # 修复重复 CCTV- 前缀（如 CCTV-CCTV-央视台球 -> CCTV-央视台球）
    if _NORMALIZE.get("dedupe_cctv_prefix", True):
        s = re.sub(r"^(?:CCTV\s*[-]?\s*)+", "CCTV-", s, flags=re.I)
    return s


def is_ad_channel(name):
    up = name.upper()
    return any(w.upper() in up for w in AD_CHANNEL_WORDS)


# 非三类（数字付费/少儿/教育/广播等）特征，仅作识别，不再剔除，统一归入「其他」
NON_TV_WORDS = [
    "SITV", "iHOT", "CHC", "淘电影", "淘精彩", "淘剧场", "求索", "睛彩",
    "金鹰卡通", "卡酷", "优漫卡通", "哈哈炫动", "嘉佳卡通", "动漫秀场",
    "萌宠", "金色学堂", "早期教育", "教育", "少儿", "儿童", "幼教", "儿歌",
    "CETV", "中国教育", "广播", "电台", "FM", "影视解说", "戏曲", "音乐",
    "KTV", "音悦", "舞曲", "听书", "预告", "课堂", "有声", "壁纸", "B站",
    "哔哩", "虎牙", "斗鱼", "酷狗", "YouTube",
]


def classify(name, group=""):
    """返回 央视 / 卫视 / 地方台 / 其他；归不进前三类的频道一律进「其他」。"""
    n = clean_channel_name(name)
    if not n:
        return None
    up = n.upper()
    if CCTV_RE.search(n):
        return "央视"
    # 卫视：规范名称以「卫视」结尾，或在已知卫视表内
    if n.endswith("卫视") or any(w in n for w in WEISHI_EXTRA):
        return "卫视"
    # 地方台：必须以省市地名开头，且含明确地方频道后缀（含规则可配置的额外后缀）
    local_suffixes = LOCAL_GENERIC + ["新闻", "综合", "都市", "生活", "影视", "文艺", "财经", "经济", "公共", "科教", "旅游", "农业", "国际", "4K", "外语", "纪实", "文旅", "法治", "政法", "交通", "健康", "家居", "房产", "汽车", "时尚", "剧场", "台"] + list(LOCAL_EXTRA_SUFFIX)
    if any(p in n for p in PROVINCES) and any(k in n for k in local_suffixes):
        return "地方台"
    if any(p in n for p in PROVINCES) and n.endswith("台"):
        return "地方台"
    return "其他"


def parse_m3u(text, source):
    """解析 m3u/txt，返回 [(频道名, URL, 分组)]。"""
    items = []
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    cur_name, cur_group = "", ""
    for line in lines:
        if line.startswith("#EXTINF"):
            cur_name, cur_group = "", ""
            m = re.search(r'group-title="([^"]*)"', line)
            if m:
                cur_group = m.group(1)
            if "," in line:
                cur_name = line.rsplit(",", 1)[-1].strip()
        elif line.startswith("#"):
            continue
        elif line.startswith("http"):
            if not cur_name:
                # 纯 txt 格式：从 URL 猜频道名
                cur_name = os.path.basename(urllib.parse.urlparse(line).path) or line[:40]
            items.append((cur_name, line, cur_group))
            cur_name, cur_group = "", ""
    return items


def collect_all():
    all_sites = []
    total_parsed = 0
    log(f"开始拉取 {len(SEED_FILES)} 个种子清单...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(fetch_seed, r, p): (r, p) for r, p in SEED_FILES}
        for f in concurrent.futures.as_completed(futs):
            text, src = f.result()
            if not text:
                continue
            parsed = parse_m3u(text, src)
            total_parsed += len(parsed)
            v6 = [(n, u, g, src) for n, u, g in parsed if is_valid_ipv6_stream(u)]
            all_sites.extend(v6)
            log(f"  {src}: {len(parsed)} 条 -> IPv6 {len(v6)} 条")
    for u in SEED_URLS:
        try:
            text = fetch_text(u, 25)
            parsed = parse_m3u(text, u)
            total_parsed += len(parsed)
            v6 = [(n, url, g, u) for n, url, g in parsed if is_valid_ipv6_stream(url)]
            all_sites.extend(v6)
            log(f"  {u}: {len(parsed)} 条 -> IPv6 {len(v6)} 条")
        except Exception as e:
            log(f"  直链失败 {u}: {type(e).__name__}")
    return all_sites, total_parsed


def process_sites(raw_items):
    """分类、去重；按 URL 去重，并可启用「同频道 + 同 IPv6 + 同端口（+ 可选同路径）」去重。"""
    stats = {"raw": len(raw_items), "invalid": 0, "uncat": 0, "dup": 0, "dup_channel_ip": 0, "other_ad": 0}
    seen_url = set()
    seen_channel_ip = set()
    final = []
    prefixes = set()
    for name, url, group, src in raw_items:
        parsed = is_valid_ipv6_stream(url)
        if not parsed:
            stats["invalid"] += 1
            continue
        scheme, host, port, path = parsed  # host 为规范化后的 IPv6 地址
        cat = classify(name, group)
        key = clean_channel_name(name)
        if cat is None or not key:
            stats["uncat"] += 1
            continue
        if cat == "其他" and is_ad_channel(name):
            stats["other_ad"] += 1
        norm_url = url.rstrip("?&")
        if norm_url in seen_url:
            stats["dup"] += 1
            continue
        seen_url.add(norm_url)
        # 「同频道 + 同 IPv6 + 同端口（+ 同路径）」才算重复；
        # 同 IP 不同端口、不同频道、不同路径的线路全部保留。
        if DEDUPE_CHANNEL_IP:
            ip_key = [key, host]
            if DEDUPE_INCLUDE_PORT:
                ip_key.append(port)
            if DEDUPE_INCLUDE_PATH:
                ip_key.append(path)
            ip_key = tuple(ip_key)
            if ip_key in seen_channel_ip:
                stats["dup_channel_ip"] += 1
                continue
            seen_channel_ip.add(ip_key)
        prefix = prefix_of(url)
        prefixes.add(prefix)
        final.append({
            "channel": key,
            "category": cat,
            "prefix": prefix,
            "url": url,
            "group": group,
            "source": src,
            "status": "untested",
        })
    cat_order = {c: i for i, c in enumerate(CATEGORIES)}
    final.sort(key=lambda e: (cat_order.get(e["category"], 9), channel_sort_key(e["channel"], e["category"]), e["url"]))
    stats["prefixes"] = len(prefixes)
    return final, stats


# ---------------------------------------------------------------- 实际取流测试
def check_stream(entry, timeout=8):
    """实际播放级测试：取 m3u8 内容 + 取一个分片，确认是真实视频流而非广告页。"""
    url = encode_url(entry["url"])
    headers = {"User-Agent": "Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36"}
    opener = direct_opener()
    try:
        req = urllib.request.Request(url, headers=headers)
        with opener.open(req, timeout=timeout) as r:
            ctype = r.headers.get("Content-Type", "").lower()
            body = r.read(65536)
            code = r.status
    except Exception as e:
        entry["status"] = "fail"
        entry["reason"] = type(e).__name__
        return entry
    if code != 200 or not body:
        entry["status"] = "fail"
        entry["reason"] = f"HTTP {code}"
        return entry
    if "html" in ctype or body.lstrip()[:15].lower().startswith((b"<!doctype", b"<html", b"<script")):
        entry["status"] = "ad_or_html"
        entry["reason"] = "返回网页而非视频流"
        return entry
    text = body.decode("utf-8", "replace")
    if "#EXTM3U" not in text:
        entry["status"] = "fail"
        entry["reason"] = "非 m3u8 播放列表"
        return entry
    # 若是主播放列表，再取第一个子 m3u8
    sub = next((l.strip() for l in text.splitlines()
                if l.strip() and not l.startswith("#") and ("m3u8" in l or ".php" in l)), "")
    if sub:
        sub_url = encode_url(urllib.parse.urljoin(url, sub))
        try:
            with opener.open(urllib.request.Request(sub_url, headers=headers), timeout=timeout) as r:
                body = r.read(65536)
            text = body.decode("utf-8", "replace")
        except Exception as e:
            entry["status"] = "fail"
            entry["reason"] = "子列表取流失败:" + type(e).__name__
            return entry
    seg = next((l.strip() for l in text.splitlines()
                if l.strip() and not l.startswith("#")), "")
    if not seg:
        entry["status"] = "fail"
        entry["reason"] = "无媒体分片"
        return entry
    seg_url = encode_url(urllib.parse.urljoin(url, seg))
    try:
        with opener.open(urllib.request.Request(seg_url, headers=headers), timeout=timeout) as r:
            chunk = r.read(4096)
        if not chunk:
            entry["status"] = "fail"
            entry["reason"] = "分片为空"
            return entry
        # TS 流以 0x47 同步字节开头，fMP4 含 ftyp
        if chunk[0] == 0x47 or b"ftyp" in chunk[:32]:
            entry["status"] = "ok"
            entry["reason"] = "取流成功"
        else:
            entry["status"] = "ok"
            entry["reason"] = "分片有数据"
    except Exception as e:
        entry["status"] = "fail"
        entry["reason"] = "分片取流失败:" + type(e).__name__
    return entry


def has_ipv6():
    """探测 IPv6 出口：优先纯 IPv6 字面量（国内可达），再退回 ipv6.google.com；直连不走系统代理。"""
    opener = direct_opener()
    for url in ("http://[2400:3200::1]/", "https://ipv6.google.com"):
        try:
            with opener.open(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=6):
                return True
        except urllib.error.HTTPError:
            # 能收到 HTTP 响应即说明 IPv6 TCP 已连通
            return True
        except Exception:
            continue
    return False


def direct_opener():
    """IPv6 字面量地址直连，不经过系统 HTTP 代理（IPv4 代理通常无法转发 IPv6）。"""
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def encode_url(url):
    """对 URL 中未转义的非 ASCII 字符做 percent-encode，避免 UnicodeEncodeError。"""
    parts = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((
        parts.scheme, parts.netloc,
        urllib.parse.quote(parts.path, safe="/:@!$&'()*+,;=-._~%"),
        urllib.parse.quote(parts.query, safe="=&:@!$'()*+,;/-._~%"),
        parts.fragment,
    ))


def run_check(entries):
    if not has_ipv6():
        log("!! 当前环境无 IPv6 出口，跳过取流实测（结果标记为 untested）")
        return entries, False
    log(f"开始实际取流测试 {len(entries)} 条...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as ex:
        entries = list(ex.map(check_stream, entries))
    ok = sum(1 for e in entries if e["status"] == "ok")
    log(f"实测完成：{ok}/{len(entries)} 条可正常取流")
    return entries, True


def write_outputs(entries, stats, tested):
    os.makedirs(DOCS_DIR, exist_ok=True)
    cat_order = {c: i for i, c in enumerate(CATEGORIES)}
    entries.sort(key=lambda e: (cat_order.get(e["category"], 9), channel_sort_key(e["channel"], e["category"]), e["url"]))
    apply_main = _FILTER.get("apply_to_main", False)
    main_entries = [e for e in entries if not (apply_main and is_filtered_channel(e["channel"], e["category"]))]
    clean_entries = [e for e in entries if not is_filtered_channel(e["channel"], e["category"])]

    def m3u_text(items):
        lines = ['#EXTM3U x-tvg-url="https://live.fanmingming.cn/e.xml"']
        for e in items:
            lines.append(f'#EXTINF:-1 tvg-name="{e["channel"]}" group-title="{e["category"]}",{e["channel"]}')
            lines.append(e["url"])
        return "\n".join(lines) + "\n"

    with open(os.path.join(DOCS_DIR, "ipv6.m3u"), "w", encoding="utf-8") as f:
        f.write(m3u_text(main_entries))
    with open(os.path.join(DOCS_DIR, "ipv6_clean.m3u"), "w", encoding="utf-8") as f:
        f.write(m3u_text(clean_entries))
    with open(os.path.join(DOCS_DIR, "ipv6.json"), "w", encoding="utf-8") as f:
        json.dump({"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
                   "stats": stats, "tested": tested, "entries": main_entries},
                  f, ensure_ascii=False, indent=2)
    cats = {}
    for e in main_entries:
        cats.setdefault(e["category"], set()).add(e["channel"])
    clean_cats = {}
    for e in clean_entries:
        clean_cats.setdefault(e["category"], set()).add(e["channel"])
    ok_cnt = sum(1 for e in main_entries if e["status"] == "ok")
    segments = len({e.get("prefix") or prefix_of(e["url"]) for e in main_entries})
    rep = [
        "# IPv6 直播源汇总报告", "",
        f"- 生成时间：{time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 采集原始条目：{stats['raw']}，无效/非IPv6：{stats['invalid']}，无效频道名：{stats['uncat']}，重复URL：{stats['dup']}，同频道同IP去重：{stats.get('dup_channel_ip', 0)}",
        f"- 最终条目：{len(main_entries)} 条，频道：{sum(len(v) for v in cats.values())} 个，不同 IPv6 网段：{segments} 个",
        f"- 干净版（ipv6_clean.m3u）：{len(clean_entries)} 条，频道：{sum(len(v) for v in clean_cats.values())} 个",
        f"- 实际取流测试：{'已完成，可用 ' + str(ok_cnt) + ' 条' if tested else '未执行（当前环境无 IPv6 出口）'}",
        "",
        "| 分类 | 频道数 | 线路数 | 干净版频道 | 干净版线路 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for c in CATEGORIES:
        cnt = sum(1 for e in main_entries if e["category"] == c)
        ccnt = sum(1 for e in clean_entries if e["category"] == c)
        rep.append(f"| {c} | {len(cats.get(c, set()))} | {cnt} | {len(clean_cats.get(c, set()))} | {ccnt} |")
    rep += [
        "",
        "## 规则（ipv6_rules.json）",
        "",
        f"- 主列表按规则过滤：{'开启' if apply_main else '关闭（保留全部「其他」频道）'}",
        f"- 过滤词数量：{len(_FILTER.get('exclude_keywords', []))} 个；核心分类（央视/卫视/地方台）豁免：{'是' if not _FILTER.get('apply_to_core_categories', False) else '否'}",
        "- 不同网段的线路全部保留，不做每频道条数上限；按 URL 去重，且同一频道同一 IPv6 地址只保留首条（同 IP 的其余线路不再添加）。广告/跳转域名链接不收录。",
        "- 央视数字频道按 1/2/3/4... 自然数升序，变体紧跟主频道；同频道线路连续排列。",
        "- 卫视频道按省级行政区顺序排列（北京→天津→河北→…→新疆），同省主卫视优先、子频道紧跟，未匹配省份的排在卫视末尾；省份与频道归属见 `ipv6_rules.json` 的 `sort.weishi_province_order` / `weishi_channel_province`。",
        "- 所有地址均为 `http(s)://[IPv6]/...` 格式，仅支持 IPv6 网络播放。",
        "- 国内运营商 IPv6 直播源通常仅在本运营商 IPv6 网络内可用；请在家里宽带/手机 IPv6 下实测。",
        "- 可用 `python ipv6_collect.py --check` 或 `一键测IPv6直播源.bat` 在 IPv6 网络环境下做真实取流验证。",
    ]
    with open(os.path.join(DOCS_DIR, "ipv6_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(rep) + "\n")
    return cats


def main():
    args = set(sys.argv[1:])
    check_only = "--check-only" in args
    do_check = "--check" in args or check_only
    if check_only:
        with open(os.path.join(DOCS_DIR, "ipv6.json"), encoding="utf-8") as f:
            data = json.load(f)
        entries = data["entries"]
        stats = data["stats"]
    else:
        raw, total_parsed = collect_all()
        entries, stats = process_sites(raw)
        stats["raw"] = total_parsed
        stats["invalid"] = total_parsed - len(raw)
        log(f"分类去重完成：{len(entries)} 条，{len(set(e['channel'] for e in entries))} 个频道")
    if do_check:
        entries, tested = run_check(entries)
    else:
        tested = False
    cats = write_outputs(entries, stats, tested)
    log("输出已写入 docs/ipv6.m3u、docs/ipv6_clean.m3u、docs/ipv6.json、docs/ipv6_report.md")
    main_entries = [e for e in entries if not (_FILTER.get("apply_to_main", False) and is_filtered_channel(e["channel"], e["category"]))]
    clean_entries = [e for e in entries if not is_filtered_channel(e["channel"], e["category"])]
    log(f"干净版：{len(clean_entries)} 条（按规则剔除 {len(entries) - len(clean_entries)} 条）")
    for c in CATEGORIES:
        log(f"  {c}: {len(cats.get(c, set()))} 个频道，{sum(1 for e in main_entries if e['category'] == c)} 条线路")


if __name__ == "__main__":
    main()

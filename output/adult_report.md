# 成人向苹果CMS接口 · 采集报告

- 生成时间：2026-12-14T15:06:23+08:00
- 配置入口：26 个；递归展开多仓：1000 个
- 抽取站点：18401 个 → CMS过滤后 626 → 规则过滤后 620 → 去重后 385
- 测活可用：55 个；最终保留：55 个（上限 500）
- GitHub 代码搜索：未启用（无 GITHUB_TOKEN）
- 只保留苹果CMS接口（type 0/1 + CMS API 特征），不含 Spider 爬虫/JAR/JS

## 站点列表

| # | 名称 | 类型 | 耗时 | API |
| ---: | --- | --- | ---: | --- |
| 1 | 段友影视(优) | 1 | 384ms | `http://shangjihuoke.com/api.php/provide/vod/` |
| 2 | *AVZY898资源 | 1 | 389ms | `http://avzy898.com/inc/apijson_vod.php` |
| 3 | 初恋云影视(聚) | 1 | 470ms | `https://video.xuanqi.pro/api.php/provide/vod/` |
| 4 | 卫视🌀采集 | 1 | 485ms | `https://360zy.com/api.php/provide/vod` |
| 5 | 🔞｜黑料资源 | 1 | 488ms | `https://www.heiliaozyapi.com/api.php/provide/vod/?ac=list` |
| 6 | 💮┃短剧┃视频 | 1 | 536ms | `http://zzdj.cc/api.php/provide/vod` |
| 7 | 卧龙资源(切) | 1 | 583ms | `https://collect.wolongzyw.com/api.php/provide/vod/` |
| 8 | 极速官采 | 1 | 599ms | `http://gc.zhuijuba.vip/api.php/provide/vod/` |
| 9 | 🥒土狗 360(官) | 1 | 623ms | `http://360.tgzy.cc/api.php/provide/vod/` |
| 10 | 秒播🌀采集 | 1 | 714ms | `https://api.zeqaht.com/api.php/provide/vod/` |
| 11 | 👽淘片资源 | 1 | 751ms | `https://taopianapi.com/cjapi/mc10/vod/json.html` |
| 12 | 🛫飞速采集 | 1 | 811ms | `https://www.feisuzyapi.com/api.php/provide/vod/` |
| 13 | 美剧星球(聚) | 1 | 812ms | `https://www.meijuxq.tv/inc/apijson_vod.php` |
| 14 | 👽黑木资源站 | 1 | 815ms | `https://heimuer.tv/api.php/provide/vod` |
| 15 | *老鸭TV | 1 | 816ms | `https://laoyatv.com/api.php/provide/vod/` |
| 16 | 无尽资源 | 1 | 849ms | `https://api.wujinapi.me/api.php/provide/vod/?ac=list` |
| 17 | 草榴 | 1 | 856ms | `https://www.caoliuzy.com/api.php/provide/vod/at/json/` |
| 18 | 光速资源(切) | 1 | 865ms | `https://api.guangsuapi.com/api.php/provide/vod/` |
| 19 | 非凡2 | 1 | 867ms | `https://ffzy.tv/api.php/provide/vod/` |
| 20 | 百度资源 | 1 | 869ms | `https://api.apibdzy.com/api.php/provide/vod/?ac=list` |
| 21 | 百度 | 1 | 880ms | `https://api.apibdzy.com/api.php/provide/vod/` |
| 22 | 快车资源(切) | 1 | 895ms | `https://caiji.kczyapi.com/api.php/provide/vod/` |
| 23 | 快看客栈(聚) | 1 | 905ms | `https://www.vp1127.com/api.php/provide/vod/` |
| 24 | FOX资源 | 1 | 907ms | `https://api.foxzyapi.com/api.php/provide/vod/` |
| 25 | 👽最大资源 | 1 | 919ms | `https://api.zuidapi.com/api.php/provide/vod/` |
| 26 | 飞速 | 1 | 925ms | `https://www.feisuzyapi.com/api.php/provide/vod/?ac=list` |
| 27 | 💖滴滴 | 1 | 951ms | `https://api.ddapi.cc/api.php/provide/vod` |
| 28 | 天涯资源 | 1 | 969ms | `https://tyyszyapi.com/api.php/provide/vod/at/?ac=list` |
| 29 | 极致资源 | 1 | 973ms | `https://jizhiapi.com/api.php/provide/vod/?ac=list  ` |
| 30 | 🐝无尽资源 | 1 | 991ms | `https://api.wujinapi.com/api.php/provide/vod/` |
| 31 | ️🦔无尽资源 | 1 | 1001ms | `https://api.wujinapi.me/api.php/provide/vod/` |
| 32 | 嘛哩嘛哩(聚) | 1 | 1005ms | `https://malimali3.com/api.php/provide/vod/` |
| 33 | 🔞｜港台三级 | 1 | 1022ms | `https://api.wsyzy.net/api.php/provide/vod` |
| 34 | ♥️森林采集 | 1 | 1025ms | `https://beiyong.slapibf.com/api.php/provide/vod/?ac=list` |
| 35 | 滴滴资源 | 1 | 1052ms | `https://api.ddapi.cc/api.php/provide/vod/?ac=list` |
| 36 | 天堂资源(官) | 1 | 1062ms | `http://vipmv.cc/api.php/provide/vod/` |
| 37 | 速更资源(切) | 1 | 1215ms | `https://sugengzy.cn/api.php/provide/vod/` |
| 38 | 📛挺好69【2024/3/20】 | 1 | 1229ms | `https://hhzyapi.com/api.php/provide/vod/` |
| 39 | ❤鸭鸭资源 | 1 | 1311ms | `https://cj.yayazy.net/api.php/provide/vod/` |
| 40 | 🔞甜蜜 | 1 | 1316ms | `https://timizy10.cc/api.php/provide/vod/` |
| 41 | 293影视(优) | 1 | 1371ms | `http://293x.yhzy.xyz/mv/api.php/provide/vod/` |
| 42 | 极速🌀采集 | 1 | 1469ms | `http://www.jisuziyuan.com/api.php/provide/vod/` |
| 43 | 🍨百淘影视(聚) | 1 | 1507ms | `http://ys.58g8.com/api.php/provide/vod/` |
| 44 | 淘片🌀采集 | 1 | 1512ms | `https://taopianapi.com/cjapi/mc/vod/json.html` |
| 45 | 番茄资源(切) | 1 | 1625ms | `http://api.fqzy.cc/api.php/provide/vod/` |
| 46 | 77韩剧 | 1 | 1660ms | `https://www.77hanju.com/api.php/provide/vod/` |
| 47 | 橘猫影视(聚) | 1 | 1761ms | `http://www.zitv.cc/api.php/provide/vod/` |
| 48 | ❤牛牛资源 | 1 | 1776ms | `https://api.niuniuzy.me/api.php/provide/vod/` |
| 49 | U酷资源 | 1 | 1805ms | `https://api.ukuapi88.com/api.php/provide/vod/?ac=list` |
| 50 | 酷扑(人人迷)(优) | 1 | 1865ms | `https://www.kupu.cc/api.php/provide/vod/` |
| 51 | 老鸭1 | 1 | 1945ms | `https://api.apilyzy.com/api.php/provide/vod/?ac=list` |
| 52 | 成人52 | 1 | 2108ms | `https://api.apilyzy.com/api.php/provide/vod/` |
| 53 | *花椒资源 | 1 | 2390ms | `https://apihjzy.com/api.php/provide/vod/` |
| 54 | 享看🌀采集 | 1 | 2429ms | `https://shandianzy.com/api.php/provide/vod/` |
| 55 | 土豪🌀采集 | 1 | 3324ms | `https://hhzyapi.com/api.php/provide/vod/?ac=list` |

仅聚合公开接口地址，不托管任何内容。

# TVBox 订阅源可用性报告

- 生成时间：2026-12-14T14:48:48+08:00
- 配置源总数：18，可用：16，失效：2
- 合并站点数（去重+过滤后）：218
- 关键词过滤掉：96 个（过滤词：少儿、儿童、虎牙、斗鱼、教育、音乐、体育、看球、哔哩哔哩、b站、bilibili、电台、舞曲、戏曲、听书、儿歌、跳舞、小学、中学、预告片、课堂、有声、壁纸、ktv、音悦）
- 网盘搜索过滤掉：65 个（百度、阿里、夸克、移动、uc）
- 当前加速前缀：`https://gh-proxy.com/`

## 可用性列表（按健康分排序）

| 源名称 | 状态 | 耗时 | 类型 | 地址 |
| --- | --- | ---: | --- | --- |
| OK影视 | OK影视 | 31ms | sites | `https://cdn.jsdelivr.net/gh/2hacc/TVBox@main/oktv.json` |
| 高天流云 | 高天流云 | 71ms | sites | `https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/gao/master/js.json` |
| XYQTVBox | XYQTVBox | 48ms | unknown | `https://gh-proxy.com/https://raw.githubusercontent.com/xyq254245/xyqonlinerule/main/XYQTVBox.json` |
| 小盒子单仓 | 小盒子单仓 | 129ms | unknown | `http://xhztv.top/xhz/` |
| 小盒子多仓 | 小盒子多仓 | 149ms | multi | `http://xhztv.top/dc` |
| 无邪多仓 | 无邪多仓 | 198ms | unknown | `https://gh-proxy.com/https://raw.githubusercontent.com/wxrjck/-YSC-/refs/heads/main/wx.json` |
| Tomorrow 单仓 | Tomorrow 单仓 | 121ms | sites | `https://gh-proxy.com/https://raw.githubusercontent.com/tushen6/Tomorrow/master/tvbox.json` |
| 拾光多仓 | 拾光多仓 | 373ms | multi | `http://xmbjm.fh4u.org/dc.txt` |
| 老刘备 | 老刘备 | 414ms | unknown | `https://raw.liucn.cc/box/m.json` |
| 饭太硬 | 饭太硬 | 445ms | unknown | `http://www.xn--sss604efuw.net/tv` |
| 真心 FongMi | 真心 FongMi | 560ms | unknown | `https://tvbox.catvod.com/FongMi.json` |
| 王二小 | 王二小 | 602ms | sites | `https://9280.kstore.vip/newwex.json` |
| 无名 fish | 无名 fish | 671ms | sites | `https://6800.kstore.vip/fish.json` |
| jinenge | jinenge | 902ms | sites | `https://jinenge.us.kg/app/tvbox/tvbox.json` |
| 小马 | 小马 | 1045ms | sites | `https://szyyds.cn/tv/x.json` |
| 肥猫 | 肥猫 | 2257ms | unknown | `http://xn--z7x900a.net/` |
| FM影视 | 失效 | - | unknown | `http://fmys.top/fmys.json` |
| 道长 | 失效 | - | unknown | `https://gh-proxy.com/https://gitlab.com/duomv/dzhipy/-/raw/main/index.json` |

## 失效原因

- **FM影视**：HTTPError: HTTP Error 404: Not Found（`http://fmys.top/fmys.json`）
- **道长**：TimeoutError: The read operation timed out（`https://gitlab.com/duomv/dzhipy/-/raw/main/index.json`）

## 说明

- 本项目仅聚合公开分享的配置链接，不托管任何内容。
- 测活由 GitHub Actions 在境外执行，部分国内源可能因网络环境显示失效，请以实际盒子访问为准。
- 连续失败的源会降级垫底并标记，但不会从列表删除，便于后续自动恢复。

# TVBox 订阅源可用性报告

- 生成时间：2026-12-15T20:18:24+08:00
- 配置源总数：18，可用：15，失效：3
- 合并站点数（去重+过滤后）：220
- 关键词过滤掉：96 个（过滤词：少儿、儿童、虎牙、斗鱼、教育、音乐、体育、看球、哔哩哔哩、b站、bilibili、电台、舞曲、戏曲、听书、儿歌、跳舞、小学、中学、预告片、课堂、有声、壁纸、ktv、音悦）
- 网盘搜索过滤掉：65 个（百度、阿里、夸克、移动、uc）
- 当前加速前缀：`https://gh-proxy.com/`
- 休眠池：2 个（连续失败 3 次后隐藏，不占每轮测活名额）
- 本轮复活：0 个（无）；新休眠：0 个（无）

## 可用性列表（按健康分排序）

| 源名称 | 状态 | 耗时 | 类型 | 地址 |
| --- | --- | ---: | --- | --- |
| OK影视 | OK影视 | 91ms | sites | `https://cdn.jsdelivr.net/gh/2hacc/TVBox@main/oktv.json` |
| XYQTVBox | XYQTVBox | 191ms | unknown | `https://gh-proxy.com/https://raw.githubusercontent.com/xyq254245/xyqonlinerule/main/XYQTVBox.json` |
| Tomorrow 单仓 | Tomorrow 单仓 | 146ms | sites | `https://gh-proxy.com/https://raw.githubusercontent.com/tushen6/Tomorrow/master/tvbox.json` |
| 老刘备 | 老刘备 | 200ms | unknown | `https://raw.liucn.cc/box/m.json` |
| 小盒子单仓 | 小盒子单仓 | 208ms | unknown | `http://xhztv.top/xhz/` |
| 无邪多仓 | 无邪多仓 | 294ms | unknown | `https://gh-proxy.com/https://raw.githubusercontent.com/wxrjck/-YSC-/refs/heads/main/wx.json` |
| 小盒子多仓 | 小盒子多仓 | 348ms | multi | `http://xhztv.top/dc` |
| 高天流云 | 高天流云 | 370ms | sites | `https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/gao/master/js.json` |
| 拾光多仓 | 拾光多仓 | 435ms | multi | `http://xmbjm.fh4u.org/dc.txt` |
| 王二小 | 王二小 | 495ms | sites | `https://9280.kstore.vip/newwex.json` |
| 无名 fish | 无名 fish | 682ms | sites | `https://6800.kstore.vip/fish.json` |
| 真心 FongMi | 真心 FongMi | 708ms | unknown | `https://tvbox.catvod.com/FongMi.json` |
| 饭太硬 | 饭太硬 | 980ms | unknown | `http://www.xn--sss604efuw.net/tv` |
| jinenge | jinenge | 1181ms | sites | `https://jinenge.us.kg/app/tvbox/tvbox.json` |
| 小马 | 小马 | 1413ms | sites | `https://szyyds.cn/tv/x.json` |
| FM影视 | 失效 | - | unknown | `http://fmys.top/fmys.json` |
| 肥猫 | 失效 | - | unknown | `http://xn--z7x900a.net/` |
| 道长 | 失效 | - | unknown | `https://gh-proxy.com/https://gitlab.com/duomv/dzhipy/-/raw/main/index.json` |

## 失效原因

- **FM影视**：HTTPError: HTTP Error 404: Not Found（`http://fmys.top/fmys.json`）
- **肥猫**：HTTPError: HTTP Error 522: Connection Timeout with Origin Server（`http://xn--z7x900a.net/`）
- **道长**：TimeoutError: The read operation timed out（`https://gitlab.com/duomv/dzhipy/-/raw/main/index.json`）

## 休眠池（隐藏待复活）

| 源名称 | 连续失败 | 休眠时间 | 上次复查 | 地址 |
| --- | ---: | --- | --- | --- |
| FM影视 | 12 | 2026-12-15T09:35:58+08:00 | 2026-12-15T09:35:58+08:00 | `http://fmys.top/fmys.json` |
| 道长 | 12 | 2026-12-15T09:35:58+08:00 | 2026-12-15T09:35:58+08:00 | `https://gitlab.com/duomv/dzhipy/-/raw/main/index.json` |

## 说明

- 本项目仅聚合公开分享的配置链接，不托管任何内容。
- 测活由 GitHub Actions 在境外执行，部分国内源可能因网络环境显示失效，请以实际盒子访问为准。
- 连续失败的源只隐藏不删除：移入休眠池、不占每轮测活名额；每轮挑休眠最久的几个复测，恢复后自动回到列表。

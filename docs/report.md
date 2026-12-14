# TVBox 订阅源可用性报告

- 生成时间：2026-12-14T12:52:48+08:00
- 配置源总数：18，可用：14，失效：4
- 合并站点数（去重+过滤后）：237
- 关键词过滤掉：88 个（过滤词：少儿、儿童、虎牙、斗鱼、教育、音乐、体育、看球、哔哩哔哩、b站、bilibili、电台、舞曲、戏曲、听书、儿歌、跳舞、小学、中学、预告片、课堂、有声、壁纸、ktv、音悦、18+、成人、色情、xxx、porn、里番、十八禁）
- 当前加速前缀：`https://gh-proxy.com/`

## 可用性列表（按健康分排序）

| 源名称 | 状态 | 耗时 | 类型 | 地址 |
| --- | --- | ---: | --- | --- |
| 小马 | 小马 | 197ms | sites | `https://szyyds.cn/tv/x.json` |
| 拾光多仓 | 拾光多仓 | 382ms | unknown | `http://xmbjm.fh4u.org/dc.txt` |
| 无名 fish | 无名 fish | 305ms | sites | `https://6800.kstore.vip/fish.json` |
| jinenge | jinenge | 476ms | sites | `https://jinenge.us.kg/app/tvbox/tvbox.json` |
| 老刘备 | 老刘备 | 583ms | unknown | `https://raw.liucn.cc/box/m.json` |
| 饭太硬 | 饭太硬 | 536ms | unknown | `http://www.xn--sss604efuw.net/tv` |
| 小盒子单仓 | 小盒子单仓 | 680ms | unknown | `http://xhztv.top/xhz/` |
| 王二小 | 王二小 | 626ms | sites | `https://9280.kstore.vip/newwex.json` |
| 小盒子多仓 | 小盒子多仓 | 894ms | unknown | `http://xhztv.top/dc` |
| 真心 FongMi | 真心 FongMi | 1098ms | unknown | `https://tvbox.catvod.com/FongMi.json` |
| XYQTVBox | XYQTVBox | 1064ms | unknown | `https://gh-proxy.com/https://raw.githubusercontent.com/xyq254245/xyqonlinerule/main/XYQTVBox.json` |
| 高天流云 | 高天流云 | 1782ms | sites | `https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/gao/master/js.json` |
| Tomorrow 单仓 | Tomorrow 单仓 | 3838ms | sites | `https://gh-proxy.com/https://raw.githubusercontent.com/tushen6/Tomorrow/master/tvbox.json` |
| 无邪多仓 | 无邪多仓 | 4478ms | unknown | `https://gh-proxy.com/https://raw.githubusercontent.com/wxrjck/-YSC-/refs/heads/main/wx.json` |
| OK影视 | 失效 | - | unknown | `https://cdn.jsdelivr.net/gh/2hacc/TVBox@main/oktv.json` |
| FM影视 | 失效 | - | unknown | `http://fmys.top/fmys.json` |
| 道长 | 失效 | - | unknown | `https://gh-proxy.com/https://gitlab.com/duomv/dzhipy/-/raw/main/index.json` |
| 肥猫 | 失效 | - | unknown | `http://xn--z7x900a.net/` |

## 失效原因

- **OK影视**：URLError: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (（`https://cdn.jsdelivr.net/gh/2hacc/TVBox@main/oktv.json`）
- **FM影视**：HTTPError: HTTP Error 404: Not Found（`http://fmys.top/fmys.json`）
- **道长**：URLError: <urlopen error Tunnel connection failed: 502 Bad Gateway>（`https://gitlab.com/duomv/dzhipy/-/raw/main/index.json`）
- **肥猫**：TimeoutError: timed out（`http://xn--z7x900a.net/`）

## 说明

- 本项目仅聚合公开分享的配置链接，不托管任何内容。
- 测活由 GitHub Actions 在境外执行，部分国内源可能因网络环境显示失效，请以实际盒子访问为准。
- 连续失败的源会降级垫底并标记，但不会从列表删除，便于后续自动恢复。

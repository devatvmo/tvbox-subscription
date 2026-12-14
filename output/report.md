# TVBox 订阅源可用性报告

- 生成时间：2026-12-14T12:25:03+08:00
- 配置源总数：18，可用：16，失效：2
- 合并站点数（去重后）：307
- 当前加速前缀：`https://gh-proxy.com/`

## 可用性列表（按健康分排序）

| 源名称 | 状态 | 耗时 | 类型 | 地址 |
| --- | --- | ---: | --- | --- |
| OK影视 | OK影视 | 197ms | sites | `https://cdn.jsdelivr.net/gh/2hacc/TVBox@main/oktv.json` |
| 无邪多仓 | 无邪多仓 | 143ms | unknown | `https://gh-proxy.com/https://raw.githubusercontent.com/wxrjck/-YSC-/refs/heads/main/wx.json` |
| 小盒子单仓 | 小盒子单仓 | 202ms | unknown | `http://xhztv.top/xhz/` |
| 老刘备 | 老刘备 | 217ms | unknown | `https://raw.liucn.cc/box/m.json` |
| 高天流云 | 高天流云 | 213ms | sites | `https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/gao/master/js.json` |
| XYQTVBox | XYQTVBox | 244ms | unknown | `https://gh-proxy.com/https://raw.githubusercontent.com/xyq254245/xyqonlinerule/main/XYQTVBox.json` |
| Tomorrow 单仓 | Tomorrow 单仓 | 228ms | sites | `https://gh-proxy.com/https://raw.githubusercontent.com/tushen6/Tomorrow/master/tvbox.json` |
| 小盒子多仓 | 小盒子多仓 | 325ms | unknown | `http://xhztv.top/dc` |
| 拾光多仓 | 拾光多仓 | 395ms | unknown | `http://xmbjm.fh4u.org/dc.txt` |
| 无名 fish | 无名 fish | 462ms | sites | `https://6800.kstore.vip/fish.json` |
| 王二小 | 王二小 | 658ms | sites | `https://9280.kstore.vip/newwex.json` |
| 真心 FongMi | 真心 FongMi | 737ms | unknown | `https://tvbox.catvod.com/FongMi.json` |
| jinenge | jinenge | 1008ms | sites | `https://jinenge.us.kg/app/tvbox/tvbox.json` |
| 小马 | 小马 | 1228ms | sites | `https://szyyds.cn/tv/x.json` |
| 饭太硬 | 饭太硬 | 1466ms | unknown | `http://www.xn--sss604efuw.net/tv` |
| 肥猫 | 肥猫 | 3145ms | unknown | `http://xn--z7x900a.net/` |
| FM影视 | 失效 | - | unknown | `http://fmys.top/fmys.json` |
| 道长 | 失效 | - | unknown | `https://gh-proxy.com/https://gitlab.com/duomv/dzhipy/-/raw/main/index.json` |

## 失效原因

- **FM影视**：HTTPError: HTTP Error 404: Not Found（`http://fmys.top/fmys.json`）
- **道长**：TimeoutError: The read operation timed out（`https://gitlab.com/duomv/dzhipy/-/raw/main/index.json`）

## 说明

- 本项目仅聚合公开分享的配置链接，不托管任何内容。
- 测活由 GitHub Actions 在境外执行，部分国内源可能因网络环境显示失效，请以实际盒子访问为准。
- 连续失败的源会降级垫底并标记，但不会从列表删除，便于后续自动恢复。

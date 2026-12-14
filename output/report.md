# TVBox 订阅源可用性报告

- 生成时间：2026-12-14T12:43:02+08:00
- 配置源总数：18，可用：15，失效：3
- 合并站点数（去重+过滤后）：255
- 关键词过滤掉：52 个（过滤词：少儿、儿童、虎牙、斗鱼、教育、音乐、体育、看球）
- 当前加速前缀：`https://gh-proxy.com/`

## 可用性列表（按健康分排序）

| 源名称 | 状态 | 耗时 | 类型 | 地址 |
| --- | --- | ---: | --- | --- |
| 小马 | 小马 | 109ms | sites | `https://szyyds.cn/tv/x.json` |
| 无名 fish | 无名 fish | 216ms | sites | `https://6800.kstore.vip/fish.json` |
| XYQTVBox | XYQTVBox | 241ms | unknown | `https://gh-proxy.com/https://raw.githubusercontent.com/xyq254245/xyqonlinerule/main/XYQTVBox.json` |
| 高天流云 | 高天流云 | 351ms | sites | `https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/gao/master/js.json` |
| 老刘备 | 老刘备 | 490ms | unknown | `https://raw.liucn.cc/box/m.json` |
| 拾光多仓 | 拾光多仓 | 516ms | unknown | `http://xmbjm.fh4u.org/dc.txt` |
| 饭太硬 | 饭太硬 | 516ms | unknown | `http://www.xn--sss604efuw.net/tv` |
| jinenge | jinenge | 538ms | sites | `https://jinenge.us.kg/app/tvbox/tvbox.json` |
| 小盒子单仓 | 小盒子单仓 | 739ms | unknown | `http://xhztv.top/xhz/` |
| 小盒子多仓 | 小盒子多仓 | 857ms | unknown | `http://xhztv.top/dc` |
| 无邪多仓 | 无邪多仓 | 1074ms | unknown | `https://gh-proxy.com/https://raw.githubusercontent.com/wxrjck/-YSC-/refs/heads/main/wx.json` |
| 真心 FongMi | 真心 FongMi | 1163ms | unknown | `https://tvbox.catvod.com/FongMi.json` |
| Tomorrow 单仓 | Tomorrow 单仓 | 1811ms | sites | `https://gh-proxy.com/https://raw.githubusercontent.com/tushen6/Tomorrow/master/tvbox.json` |
| 肥猫 | 肥猫 | 2068ms | unknown | `http://xn--z7x900a.net/` |
| 王二小 | 王二小 | 3275ms | sites | `https://9280.kstore.vip/newwex.json` |
| OK影视 | 失效 | - | unknown | `https://cdn.jsdelivr.net/gh/2hacc/TVBox@main/oktv.json` |
| FM影视 | 失效 | - | unknown | `http://fmys.top/fmys.json` |
| 道长 | 失效 | - | unknown | `https://gh-proxy.com/https://gitlab.com/duomv/dzhipy/-/raw/main/index.json` |

## 失效原因

- **OK影视**：URLError: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (（`https://cdn.jsdelivr.net/gh/2hacc/TVBox@main/oktv.json`）
- **FM影视**：HTTPError: HTTP Error 404: Not Found（`http://fmys.top/fmys.json`）
- **道长**：URLError: <urlopen error Tunnel connection failed: 502 Bad Gateway>（`https://gitlab.com/duomv/dzhipy/-/raw/main/index.json`）

## 说明

- 本项目仅聚合公开分享的配置链接，不托管任何内容。
- 测活由 GitHub Actions 在境外执行，部分国内源可能因网络环境显示失效，请以实际盒子访问为准。
- 连续失败的源会降级垫底并标记，但不会从列表删除，便于后续自动恢复。

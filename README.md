# TVBox 订阅源聚合（自用）

聚合公开分享的 TVBox / 影视仓配置接口，自动去重、测活、合并站点，为 GitHub 类地址添加国内加速前缀，通过 GitHub Pages 发布。

> 本项目只聚合公开链接，不托管任何内容，请自行遵守当地法律法规。

## 订阅地址

盒子「配置地址」填以下任一地址：

| 用途 | 地址 |
| --- | --- |
| 多仓配置（推荐） | `https://devatvmo.github.io/tvbox-subscription/urls.json` |
| 单仓配置 | `https://devatvmo.github.io/tvbox-subscription/tvbox.json` |
| 纯地址列表 | `https://devatvmo.github.io/tvbox-subscription/urls.txt` |
| 常规苹果CMS 接口（纯影视，跨客户端通用） | `https://devatvmo.github.io/tvbox-subscription/cms.json` |
| 苹果CMS 接口集合 | `https://devatvmo.github.io/tvbox-subscription/adult_cms.json` |
| MoonTV 静态配置（手机端导出的完整单仓） | `https://devatvmo.github.io/tvbox-subscription/moontv.json` |
| IPv6 直播源（仅 IPv6，按央视/卫视/地方台/其他分类） | `https://devatvmo.github.io/tvbox-subscription/ipv6.m3u` |
| IPv6 干净版（按规则过滤「其他」类） | `https://devatvmo.github.io/tvbox-subscription/ipv6_clean.m3u` |

访问首页可查看并复制全部地址：

```
https://devatvmo.github.io/tvbox-subscription/
```

若 `github.io` 在国内打不开，可用 CDN 备用地址（把上面文件名换成对应地址，例如多仓）：

```
https://cdn.jsdmirror.com/gh/devatvmo/tvbox-subscription@main/docs/urls.json
```

CDN 直接读仓库文件，盒子无需访问 GitHub；首页每个地址下也都列出了备用地址。

## IPv6 直播源

`ipv6.m3u` 只收录 `http(s)://[IPv6]/...` 格式的公开源，按「央视 / 卫视 / 地方台 / 其他」分组，央视数字频道按 1/2/3/4… 排序，卫视按省级行政区顺序排列（同省主卫视优先）。不同网段的线路全部保留，广告/跳转域名链接不收录。杂项频道先全部归入「其他」；`ipv6_clean.m3u` 为按 `ipv6_rules.json` 过滤后的干净版。每月自动更新一次。

IPv6 采集、过滤、归一、排序、去重与种子清单统一在 `ipv6_rules.json` 配置：`dedupe.channel_ip`（默认 `true`）表示**同一频道（频道名归一后）匹配同一 IPv6 地址（规范化后，忽略端口/路径差异）的线路只保留首次出现的那一条，同 IP 的其余线路不再添加到整理后的直播源**；不同 IPv6 地址的线路仍全部保留，不同频道可共用同一 IP，置为 `false` 可退回仅按 URL 去重。`filter.apply_to_main` 设为 `true` 可让主列表直接应用过滤；`filter.exclude_keywords` 只作用于「其他」类，央视/卫视/地方台默认豁免，避免误删 CCTV-5、CCTV-14 等。需在有 IPv6 的网络（家里宽带、手机 5G）播放；国内运营商 IPv6 源通常仅在本运营商网络内可用。

想筛出自己网络实际能播的线路：下载实测工具包 `https://devatvmo.github.io/tvbox-subscription/ipv6_test_kit.zip`，解压后在支持 IPv6 的电脑上双击 `一键测IPv6直播源.bat`（或 `python ipv6_check.py`），会实际取 m3u8 和视频分片验证，生成 `docs/ipv6_verified.m3u` 和实测报告。

## 筛选规则

在 `config.json` 中配置，脚本运行时自动生效：

- **内容排除**：`filter.exclude_keywords` 中的关键词命中站点名称、标识或地址即过滤（少儿、儿童、音乐、体育、B站等）。
- **网盘搜索白名单**：`filter.netdisk_search` 仅保留百度、阿里、夸克、移动、UC，其余网盘类站点自动过滤。通过 `keep_brands` / `detect_keywords` 调整。
- **失效恢复**：连续失败的源转入休眠池、不占每轮测活名额，定期复查，恢复后自动回到列表。参数见 `check.revive`。

## 自动更新

GitHub Actions 每月自动运行一次并部署到 Pages：

- 每月 1 号 11:00（北京时间）：一次性完成全部采集（常规订阅聚合 + IPv6 直播源汇总 + 辅助/常规苹果CMS接口采集）。

手动触发：仓库 → Actions → 「订阅源自动更新」→ Run workflow，模式选 `daily`（主订阅+IPv6）/ `adult` / `cms`；按月定时触发时默认跑全量（`all`）。

## 输出文件

| 文件 | 用途 |
| --- | --- |
| `output/urls.json` | 多仓配置数组，按健康分排序 |
| `output/urls.txt` | 纯地址列表 |
| `output/tvbox.json` | 单仓配置 |
| `output/report.md` | 可用性报告 |
| `output/status.json` | 状态数据 |
| `output/cms.json` | 常规苹果CMS接口集合 |
| `output/adult_cms.json` | 苹果CMS接口集合 |

`docs/` 为 Pages 发布目录，由脚本自动生成，无需手动修改。

## 本地运行

零第三方依赖，Python 3.8+：

```bash
python main.py
```

## 配置说明

编辑 `config.json`：

- `sources`：配置源清单，`enabled: false` 可临时停用。
- `pages.owner` / `pages.repo`：GitHub 账号与仓库名。
- `accelerate`：加速前缀、备用前缀及适用域名。
- `check`：超时、并发数、响应体最小字节、失效阈值、休眠复查（`revive`）。
- `pages.cdn_purge`：每轮推送后主动清除 CDN 缓存，避免盒子拉到旧数据。
- `cms`：常规苹果CMS采集的种子入口、搜索词、上限等参数。
- `adult`：辅助采集的种子入口、搜索词、上限等参数。
- `health_state.json` 由脚本自动维护，一般无需修改。

## 项目结构

```
.
├── config.json                    # 源清单、筛选规则、运行参数
├── main.py                        # 主聚合脚本
├── cms_collect.py                 # 常规苹果CMS采集脚本
├── adult_collect.py               # 辅助采集脚本
├── health_state.json              # 运行状态（自动生成）
├── output/                        # 生成结果（自动更新）
│   ├── urls.json / urls.txt / tvbox.json
│   ├── report.md / status.json
│   ├── cms.json / cms_report.md / cms_status.json
│   └── adult_cms.json / adult_report.md / adult_status.json
├── docs/                          # Pages 发布目录（自动生成）
│   ├── index.html
│   ├── .nojekyll
│   └── （订阅文件副本）
└── .github/workflows/update.yml   # 定时任务与 Pages 部署
```

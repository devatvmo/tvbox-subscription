# TVBox 订阅源聚合（自用）

聚合公开分享的 TVBox / 影视仓配置接口，自动去重、测活、合并站点，并给 GitHub 类地址加国内加速前缀。通过 GitHub Pages 发布，盒子直接拉取公开地址，无需登录。

> 本项目只聚合公开分享的链接，不托管任何内容，请自行遵守当地法律法规。

## 盒子填这个地址（GitHub Pages）

脚本运行后会自动生成首页，列出所有可复制的订阅地址：

```
https://devatvmo.github.io/tvbox-subscription/
```

**关键地址（直接填进 TVBox / 影视仓的「配置地址」）：**

| 用途 | 地址 |
| --- | --- |
| 多仓配置（推荐，影视仓等支持多仓的客户端） | `https://devatvmo.github.io/tvbox-subscription/urls.json` |
| 单仓配置（只支持单仓的客户端） | `https://devatvmo.github.io/tvbox-subscription/tvbox.json` |
| 纯地址列表 | `https://devatvmo.github.io/tvbox-subscription/urls.txt` |

Pages 站点是公开可访问的——盒子不需要 GitHub 账号、不需要登录，这正是能拉到链接的原因。私有仓库的 `raw.githubusercontent.com` 需要认证，所以不用它。

## 它做什么

1. 从 `config.json` 的 `sources` 读取配置接口地址
2. URL 规范化去重（剥掉已有加速前缀后再比对，避免同一源重复）
3. 并发测活：连通性、HTTP 状态、响应大小、耗时
4. GitHub / GitLab 域名自动套 `gh-proxy.com` 加速前缀；主前缀失败会自动尝试备用前缀，并优选成功率最高的
5. 中文域名自动转 punycode（如 `肥猫.net`）
6. 连续失败的源降级垫底并标记，但不删除，便于恢复后自动回到前列
7. 生成订阅文件，同步到 `docs/`，由 GitHub Actions 每日 00:00（北京时间）自动更新并部署到 Pages

## 一次性设置（建库后只做一次）

1. 在 GitHub 新建仓库，命名 **`tvbox-subscription`**，可见性选 **Public**（免费账号只有公开仓库能开 Pages；源列表本来就是公开聚合的，无保密必要）
2. 把本项目所有文件上传到 `main` 分支（含 `.github/`、`docs/`、根目录文件）
3. 仓库 → **Settings** → **Pages** → Build and deployment：
   - Source 选 **GitHub Actions**
4. 仓库 → **Actions** → 找到「每日更新订阅源」→ **Run workflow** 手动跑一次
5. 跑完后访问 `https://devatvmo.github.io/tvbox-subscription/`，能看到首页即成功，把上面的地址填进盒子

之后每天自动更新，无需再管。也可随时在 Actions 手动触发。

## 输出文件

| 文件 | 用途 |
| --- | --- |
| `output/urls.json` | 多仓配置数组，按健康分排序 |
| `output/urls.txt` | 纯地址列表，一行一个 |
| `output/tvbox.json` | 站点合并去重后的单仓配置 |
| `output/report.md` | 可读性报告：状态、耗时、失效原因 |
| `output/status.json` | 机器可读的统计与逐源状态 |

`docs/` 目录是上面文件的发布副本 + 首页 + `.nojekyll`，由脚本自动生成，不用手改。

## 本地运行

零第三方依赖，Python 3.8+：

```bash
python main.py
```

会同时更新 `output/` 和 `docs/`。

## 自定义

编辑 `config.json`：

- `sources`：增删配置源。`enabled` 设 `false` 可临时停用；`name` 是显示名；`note` 是备注。
- `pages.owner` / `pages.repo`：改成你的 GitHub 用户名和仓库名，决定生成的 `github.io` 地址。
- `accelerate.prefix`：主加速前缀；`backup_prefixes`：备用前缀列表；`apply_to_hosts`：哪些域名需要加速。
- `check.timeout_seconds`：单源超时；`workers`：并发数；`min_bytes`：响应体最小字节；`max_fails_before_dead`：连续失败几次标记为失效。
- `health_state.json` 记录每个源的历史失败次数和优选前缀，由脚本自动维护，一般不用手改。

## 手动触发更新

GitHub 仓库 → Actions → 「每日更新订阅源」→ Run workflow。

## 项目结构

```
.
├── config.json                    # 源清单、Pages 账号、运行参数
├── main.py                        # 聚合脚本，零依赖
├── health_state.json              # 运行状态（自动生成）
├── output/                        # 生成结果（自动更新）
│   ├── urls.json / urls.txt / tvbox.json
│   ├── report.md / status.json
├── docs/                          # Pages 发布目录（自动生成）
│   ├── index.html                 # 可复制地址的首页
│   ├── .nojekyll
│   └── （上述订阅文件的副本）
└── .github/workflows/update.yml   # 每日更新 + Pages 部署
```

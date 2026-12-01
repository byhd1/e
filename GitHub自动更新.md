# GitHub 全自动更新（已部署 ✅）

## 现在的状态

| 项目 | 值 |
|---|---|
| 公开网址 | **https://leimo724-glitch.github.io/belarus-events/** |
| 仓库 | https://github.com/leimo724-glitch/belarus-events |
| 自动更新 | 每天 UTC 04:00（明斯克时间 07:00） |
| 手动更新 | 仓库 → Actions → 「更新白俄罗斯活动日历」→ Run workflow |
| 费用 | ¥0 |
| 当前内容 | 79 个活动 · 7 个城市 · 三语界面 |

更新链路：

```
GitHub Actions（每天 04:00 UTC 自动）
   └─ python run.py all        抓取所有来源 → 生成 site/
        └─ 复制到 docs/         GitHub Pages 的发布目录
             └─ git commit+push → Pages 自动重新部署
                  └─ https://leimo724-glitch.github.io/belarus-events/
```

---

## ⚠️ 已知限制：gck.by 在 GitHub 上抓不到

- 本地电脑访问 `gck.by` 正常（32 个活动）
- GitHub 服务器（美国 IP）访问会被服务器直接拒绝：`403 Forbidden — Request forbidden by administrative rules`
- 这是对方网站按 IP 地域封锁，换 User-Agent、加请求头都无效

因此 GitHub 上的自动站点目前**不包含维捷布斯克国家文化中心的 32 个活动**，其余来源（Ticketpro 聚合的 12 个场馆、Telegram 频道、体育场）都正常。

如果想补回这 32 条，有两种办法：
1. 在你电脑上跑一次 `run.bat`，然后运行 `tools\push_update.bat` 手动补推一次；
2. 让我给你加一个「本机每天自动跑一次并推送」的 Windows 计划任务（需要电脑当天开过机）。

---

## 以后怎么更新内容

### 情况 A：只是网页数据过期
什么都不用做，GitHub 每天自动跑。

### 情况 B：改了来源配置（加场馆、改筛选规则）
1. 本地改 `config/config.json`（或 `src/` 里的代码）
2. 双击 **`tools\push_update.bat`**
3. 等 2–4 分钟，脚本会自动：上传最新文件 → 触发构建 → 等完成 → 验证网址

推送用的令牌已经用 **Windows DPAPI 加密**保存在 `config\.token.secure`，只有本机这个用户能解密，不会上传到 GitHub（已在 `.gitignore` 里排除）。

> 令牌有效期：创建时选的 7 天。过期后本地推送会失败，需要重新生成令牌，然后运行：
> `powershell -ExecutionPolicy Bypass -File tools\save_token.ps1`
> 粘贴新令牌即可（不用再重新创建仓库）。

### 情况 C：想立刻更新一次
仓库 → Actions → 「更新白俄罗斯活动日历」→ **Run workflow**。

---

## 仓库结构说明

```
GitHub 仓库
├─ .github/workflows/update.yml   每天自动抓取 + 发布
├─ config/config.json             来源清单（改这里加场馆）
├─ src/                           抓取与生成代码
├─ requirements.txt               依赖（lxml）
├─ docs/                          ← 自动生成并被提交的网站（Pages 发布目录）
│  ├─ index.html
│  ├─ events.csv
│  └─ .last-updated
└─ tools/                         部署、推送、令牌工具
```

- **不要手动改 `docs/`**，它由 Actions 机器人每天覆盖
- 想停掉自动更新：仓库 → Settings → Actions → 停用工作流
- 想删掉整个项目：仓库 → Settings → 最下面 Delete this repository

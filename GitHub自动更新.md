# GitHub 全自动更新（已部署 ✅）

## 现在的状态

| 项目 | 值 |
|---|---|
| 公开网址 | **https://leimo724-glitch.github.io/belarus-events/** |
| 仓库 | https://github.com/leimo724-glitch/belarus-events |
| 自动更新 | 每天 UTC 04:00（明斯克时间 07:00） |
| 手动更新 | 仓库 → Actions → 「更新白俄罗斯活动日历」→ Run workflow |
| 费用 | ¥0 |
| 当前内容 | **244 个活动 · 13 个城市 · 27 个数据来源** |
| 语言 | 中文 / Русский / English / සිංහල / हिन्दी（界面 + 活动标题都会翻译） |
| 分类 | 免费 / 收费 / 未标注 筛选 |

更新链路：

```
GitHub Actions（每天 04:00 UTC 自动）
   └─ python run.py all        抓取 14 个来源 → 生成 site/（含翻译）
        └─ 复制到 docs/         GitHub Pages 的发布目录
             └─ git commit+push → Pages 自动重新部署
                  └─ https://leimo724-glitch.github.io/belarus-events/
```

---

## 活动翻译是怎么做的（¥0）

- 用 **MyMemory 免费翻译接口**（Google 接口对服务器 IP 封禁，不可用）
- 翻译内容：活动**标题**翻译成 中文/英语/印地语/僧伽罗语；场馆名、地址保留俄语原文（方便拿去地图/购票网站搜索）
- 翻译结果缓存在 `data/translations.json`，**提交到仓库**，所以：
  - 同一条活动不会重复翻译
  - 免费接口有每日字符限额，翻译不完的部分会在后续每天运行中自动补齐
- 想提高每日翻译量：在 `config/config.json` 的 `translation.email` 填一个邮箱（MyMemory 会提高配额），或调大 `max_chars_per_run`

---

## 免费/收费是怎么判断的

1. 价格里有数字 → **收费**
2. 出现 "бесплатно / вход свободный" 或价格为 0 → **免费**
3. 判断不出来时看来源配置里的 `price_hint`：
   - 城市新闻 Telegram 频道 → `free`（市政活动通常免费）
   - 剧院官网 → `paid`（不标价通常是要买票的剧目）
4. 都不确定 → **未标注**（页面上可以单独筛选）

---

## 数据来源（27 个）

| 来源 | 类型 | 从 GitHub 抓取 |
|---|---|---|
| Ticketpro（12 个主要场馆聚合） | 网站 | ✅ |
| Брестский театр драмы（布列斯特剧院） | 网站 | ✅ 75 条 |
| Гродненский драмтеатр（格罗德诺剧院） | 网站 | ✅ 20 条 |
| Театр-студия киноактёра（电影演员剧院） | 网站 | ✅ 22 条 |
| Стадион «Динамо»（迪纳摩体育场） | 网站 | ✅ |
| ГЦК «Витебск»（维捷布斯克文化中心） | 网站 | ❌ 403（对方封锁境外 IP） |
| Telegram × 8（维捷布斯克/明斯克/戈梅利/布列斯特/格罗德诺/莫吉廖夫/BRSM/全国新闻） | Telegram | ✅（新闻频道活动少属正常） |

### 还未能自动解析的 4 个网址

| 网址 | 情况 |
|---|---|
| https://musicmuseum.by/ | 只有首页/参观时间，没有活动排期数据 |
| http://mdrama.by/ | 排期列表不显示日期，日期在详情页/图片里（该剧院的演出已通过 Ticketpro 覆盖） |
| https://gomeldrama.by/ | 阿菲莎是图片形式（该剧院已通过 Ticketpro 覆盖） |
| http://www.moltheatre.by/ | Wix 站点，阿菲莎页无结构化数据 |

需要的话可以再给它们写"详情页抓取"或改用 24afisha.by 等聚合站。

---

## 以后怎么更新内容

### 情况 A：只是网页数据过期
什么都不用做，GitHub 每天自动跑。

### 情况 B：改了来源配置（加场馆、改筛选规则）
1. 本地改 `config/config.json`（或 `src/` 里的代码）
2. 双击 **`tools\push_update.bat`**
3. 等 2–4 分钟，脚本会自动：上传最新文件 → 触发构建 → 等完成 → 验证网址

推送用的令牌已经用 **Windows DPAPI 加密**保存在 `config\.token.secure`，只有本机这个用户能解密，且不会被上传（已在排除名单里）。

> 令牌有效期：创建时选的 7 天。过期后本地推送会失败，需要重新生成令牌并运行
> `powershell -ExecutionPolicy Bypass -File tools\save_token.ps1` 粘贴保存。
> **注意：令牌过期不影响每天的自动更新**（Actions 用的是 GitHub 内置令牌）。

### 情况 C：想立刻更新一次
仓库 → Actions → 「更新白俄罗斯活动日历」→ **Run workflow**。

---

## 仓库结构说明

```
GitHub 仓库
├─ .github/workflows/update.yml   每天自动抓取 + 发布
├─ config/config.json             来源清单（改这里加场馆）
├─ data/translations.json         翻译缓存（跨天复用）
├─ src/                           抓取、解析、翻译、生成代码
├─ requirements.txt               依赖（lxml）
├─ docs/                          ← 自动生成并被提交的网站（Pages 发布目录）
└─ tools/                         部署、推送、令牌工具
```

- **不要手动改 `docs/`**，它由 Actions 每天覆盖
- 想停掉自动更新：仓库 → Settings → Actions → 停用工作流
- 想删掉整个项目：仓库 → Settings → 最下面 Delete this repository


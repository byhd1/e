# P32 报告：公共活动站自动深色模式

日期：2026-12-21（明斯克）  
用户需求：“活动网站页面跟随用户手机或电脑开启深色模式时转换网页页面颜色”  
范围：公共活动站（`src/template.html` → `site/index.html` / `docs/index.html`）；不含 owner 看板。

## 1. 结论

- 公共站点现在自动跟随系统的 `prefers-color-scheme: dark`：**首次以深色模式打开**、以及**页面已打开时切换系统外观**都会变成夜蓝色主题；切回浅色恢复原样。
- **浅色模式零改动**（1280 / 1440 / 390 与改动前截图像素一致；CDP 浅色抽查全过）。
- **不改功能、不新增 JS/图片/字体/网络请求**；76 种语言、RTL、活动/新活动/行程/法规、搜索/筛选、弹窗、CSV、语言面板、CSV 导出等全部保持。
- 仅新增 1 个 `<style id="p32-dark">`（7,083 字符，全部在 `@media (prefers-color-scheme: dark)` 中）+ 3 个 `<meta>`（2 个 `theme-color`、1 个 `color-scheme`）。`site/index.html` 从 4,238,323 B → **4,239,711 B**（+1,388 B）；gzip 1,428,576 → **1,430,320 B**。

## 2. 实现

- `src/template.html`（475,349 B）`<head>`：
  - `<meta name="theme-color" content="#FBFAF7">`
  - `<meta name="theme-color" content="#0F141C" media="(prefers-color-scheme: dark)">`
  - `<meta name="color-scheme" content="light dark">`
  - 末尾 `<style id="p32-dark">`（位于 `</head>` 前、P9 及末尾小样式之后，保证优先级）。
- 因为 P31 后本地重建会跨日过滤（623→597 活动）并让一批写死 623 的旧快照测试失败，本次**不重跑数据构建**：用 `p32_audit/tools/apply_to_site.py` 把同一块+meta 应用到已构建 `site/index.html`，再同步 `docs/index.html`（字节相同）。`src/template.html` 与 `site/index.html` 的 P32 块由 `test_p32.py` 校验一致，下次正常构建也会带上。
- 备份：`p32_audit/backup/template.html`、`p32_audit/backup/site-index.html`（P28 基线 4,238,323 B）。

### 2.1 调色板（`@media (prefers-color-scheme: dark) :root`）

| token | 深色值 | 明色原值 |
|---|---|---|
| `--bg` | `#0F141C` | `#FBFAF7` |
| `--surface` / `--card` | `#161C27` | `#FFFFFF` |
| `--surface-2` / `--surface-3` | `#1C2431` / `#232D3C` | `#F6F4EF` / `#F1EEE7` |
| `--ink` / `--ink-2` | `#F1F4F8` / `#CCD5E1` | `#202931` / `#3D4853` |
| `--muted` / `--faint` | `#9CA9BC` / `#8391A6` | `#5A6570` / `#64707C` |
| `--line` / `--line-2` / `--line-strong` | `#2A3444` / `#212A38` / `#3B475B` | `#E7E2D9` / `#F1EDE5` / `#D9D3C8` |
| `--blue` / `--blue-strong` / `--accent` / `--accent-2` | `#4F66DA` / `#B8C6FF` / `#AFC0FF` / `#B8C6FF` | `#4C63D2` / `#3D53C0` / … |
| `--blue-soft` / `--blue-line` / `--soft` | `#1E2A47` / `#3B4E86` / `#1E2A47` | `#EEF2FF` / `#C4D0F3` |
| `--orange` / `--orange-ink` / `--orange-soft` / `--orange-line` | `#F0A26B` / `#F2BE95` / `#33251D` / `#5A3D2A` | `#E08A4E` / … |
| `--green` / `--green-soft` | `#7FDDB8` / `#152E26` | `#1F6B4C` / `#F0F8F4` |
| `--red` / `--red-soft` | `#F49C90` / `#33201E` | `#A13C32` / `#FCF2F0` |

并设置 `color-scheme:dark`、`scrollbar-color`、`::selection`（`#2D3E6B`/`#F4F7FF`）、`color-scheme` 让表单控件/滚动条跟随。

### 2.2 组件

- 主要依赖 P1 的 CSS 变量：hero（`--bg` 浅纸底→夜底）、topbar、搜索框、tabs、快捷 chips、实用链接、新年专题条、活动卡片、统计数字、页脚、活动弹窗、语言面板、我的行程、法规信息卡、筛选面板、空态。
- 额外覆写原先硬编码的浅色：`.copy-btn`、`.trip-add`、`.ev-btn`、输入 focus、`.qchip`/`.filter-toggle`/`.trip-add` 的亮边 `#E5E1D8` → `var(--line-strong)`；`.lang-option .code` 对比度 4.44 → **5.97**（选中项蓝底上）；`addEventToTrip` 等状态按钮 `.added` 边框/悬停、`trip-day-route:hover`、`ny-banner-btn:hover`、`qchip[data-qk="ny"]:hover`、`trip-input:focus` 等。
- 地图插画保留但压暗：`.hero-art svg{filter:brightness(.68) saturate(.88) drop-shadow(...)}`；`.day-map-mini svg{filter:brightness(.72) saturate(.88) ...}`。主贴肤白块为 0；阿拉伯语 RTL 的既有 SVG 印章位置问题与浅色一致（非本次引入）。
- 无 JS 改动、无 localStorage/cookie、无开关；完全交给系统媒体查询。

## 3. 行为验证

- **浅色**：`html.colorScheme=normal`，body `rgb(251,250,247)` / `rgb(32,41,49)`；地图滤镜 none；76 语种、597 张可见卡（页面 HTML 仍为 623 数据，客户端按 12-21 当前时间隐藏已过期，非本次改动）。
- **原地切换**：`Emulation.setEmulatedMedia` light→dark 不刷新页面：`html color-scheme=dark`、body `rgb(15,20,28)` / `rgb(241,244,248)`、卡片渐变 `rgb(24,32,44)→rgb(21,27,37)`、卡片标题 `rgb(241,244,248)`、副标题 `rgb(199,208,221)`、统计数字 `rgb(184,198,255)`、chip/filter/tripAdd 边框 `rgb(59,71,91)`、地图滤镜 `brightness(.68)`；`window.__p32Doc` 标记保持同一文档；再切回 light 恢复 `#FBFAF7`。
- **各状态**（深色）：活动弹窗、语言面板、我的行程空态、法律法规、筛选展开、搜索空态；`dark_audit_states.mjs` 结果：**亮块 0、低对比文字 0**（全状态）。仅亮边来自聚焦环（`--blue` 2px ring，属可访问性 focus 指示，不计问题）。
- **390 手机**：无横向溢出（docW=390），背景深色、小地图压暗 `.72`、快捷 chips/筛选暗边、弹窗/语言面板深色且无横溢、阿拉伯语 RTL `dir=rtl` 无横溢。
- **深色首次加载**（prefers dark 直接打开）：整页审计 **亮块 0 / 低对比文字 0 / 亮边 0**；俄语 1280 正常显示「Календарь событий Беларуси」。

### 3.1 content-visibility 发现（测试注意）

页面 `.day-group{content-visibility:auto; contain-intrinsic-size:auto 640px}`。若页面已在浅色加载后再原地切到深色，**屏外日期组在滚入视口前不会重算**：Chrome 的 `getComputedStyle` 会暂返回旧浅色或过渡中间色（实测首次切暗后 582 个 `.copy-btn` 中 29~58 个仍白、`.trip-add` 同量；滚动到该组后变深色；`probe_cv`~`probe_cv4` 证实）。可见区域一直都是正确的深色，用户滚到那些卡片时也显示深色。故 CDP 用例把“原地切换”限制为首屏关键色/标记验证，整页审计放在**深色首次加载**（0 亮块/0 低对比/0 亮边）；这不是配色规则遗漏。此行为在报告记录，本次未改 `content-visibility` 以免影响性能。

## 4. 测试

| 测试 | 结果 |
|---|---|
| `tests/test_p32.py`（模板/站点同步与浅色 guard、块位置隔离、文本对比度配对、meta+runtime、palette/组件覆盖） | **5/5** |
| `tests/_cdp_p32_test.js`（24 项，详见下） | **24/24** |
| `tests/test_classify.py`（接入 P32） | rc 0 |
| `p1_audit/tools/_run_unit_all.py` | rc 0（全量 unit） |
| 旧浅色 CDP 抽查：P1 / P1b / P28 / P31 | 26/26、41/41、11/11、17/17 |
| `p32_audit/tools/dark_audit_states.mjs`（六状态审计） | 全状态 0 亮块/0 低对比 |
| `p32_audit/tools/live_check_p32.mjs`（线上） | **7/7** |

`_cdp_p32_test.js` 覆盖：浅色基线（背景/正文/76 语种/597 卡）；两 theme-color + color-scheme meta；浅色地图滤镜 none；原地切暗（同文档 markup=mark）；深色背景/正文/卡片/标题/副标题/统计数字；硬编码描边修复；地图 brightness .68/.72；活动弹窗；语言面板（代码对比度 5.97）；我的行程空态；法律法规；筛选展开；搜索空态；390 手机；390 弹窗/语言面板；ar RTL 390；ru 首次深色加载；首次加载整页审计 0/0/0；切回浅色；0 JS 异常。  
（开发期间排除测试自身两个不稳定因素：mark 赋值返回 true；`content-visibility` 原地切暗的屏外暂态。）

## 5. 截图

- 深色：`p12_audit/shots/p32_dark_zh_1280.png`、`p32_dark_zh_390.png`、`p32_dark_ru_1280.png`、`p32_dark_ar_390.png`、`p32_dark_modal_1280.png`、`p32_dark_lang_1280.png`、`p32_dark_trip_1280.png`、`p32_dark_info_1280.png`、`p32_dark_filter_1280.png`、`p32_dark_empty_1280.png`、`p32_dark_modal_390.png`、`p32_dark_lang_390.png`、`p32_dark_trip_390.png`。
- 浅色对照/基线：`p32_audit/shots/before_light_zh_{1280,1440,390}.png`、`before_dark_zh_*`（未改前 dark 仍是浅色）、`after_*` / `v2_*` / `v3_*`；`p32_audit/shots/p32_light_zh_1280.png`、`p32_light_ru_1280.png`。
- 线上：`p12_audit/shots_live/p32_live_dark_zh_1280.png`、`p32_live_light_zh_1280.png`、`p32_live_dark_zh_390.png`、`p32_live_dark_ar_390.png`；报告 `p12_audit/shots_live/p32_live_report.json`。

## 6. 文件与工作目录

- 生产/提交：`src/template.html`、`docs/index.html`、`tests/test_p32.py`、`tests/_cdp_p32_test.js`、`tests/test_classify.py`、`tools/github_setup.py`、`README.md`、`docs/.last-updated`；工作证据 `p32_audit/`（`P32-report.md`、`backup/`、`tools/`、`shots/`、`publish_p32.py`、`publish_receipt.json`）。
- 本地 `site/index.html` 与 `docs/index.html` 字节一致（4,239,711 B，sha256 前缀 `60980516f751`）。`data.json`/`events.csv`/`quality.json`/`audit-review.json`/owner 看板等均未改。

## 7. 上线记录

- 首次发布：**`1e7e8860b1b29aa6196a7996a6785e108513769a`**，parent `aee84d573aaec53e13623b22b0bd0d5e3a77d82c`，`2026-12-21T11:51:55Z`，8 个文件 4,870,899 B（代码+测试+README+`.last-updated`）。
- 树对比：仅 8 个 blob 变化（`src/template.html`、`docs/index.html`、`tests/test_p32.py`、`tests/_cdp_p32_test.js`、`tests/test_classify.py`、`tools/github_setup.py`、`README.md`、`docs/.last-updated`）；`docs/data.json`、`events.csv`、`quality.json`、`audit-review.json`、owner 看板等生产文件未动。
- 线上：`https://byhd1.github.io/e/` 在首次轮询即返回新字节（4,239,711 B，与本地/`docs/index.html` 完全一致，含 `id="p32-dark"`）；`live_check_p32.mjs` **7/7**（1280 深/浅、390 深、ar RTL、meta、卡片/地图滤镜、0 JS 错）；截图见上。
- 回退：`aee84d573aaec53e13623b22b0bd0d5e3a77d82c`（P31）；或仅还原 `p32_audit/backup/template.html` 并重建/覆盖 `site`/`docs` 的 `index.html`。
- 备注：`docs/.last-updated` 已更新为发布时间；本次未应用 P31 待手动应用的 `.github/workflows/update.yml`（token 无 workflow 写权限），仍按 P31 报告执行。

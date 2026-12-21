# P35 公开活动站体验优化：首屏数字统一 + 吸顶日期导航

日期：2026-12-21（明斯克时间）
线上：<https://byhd1.github.io/e/>
回退点：`2a354e5e6d46e86ee7b6843864110a26d5e81410`（P34 最终 main）

## 0. 任务与结论

用户（m05513）：“继续优化活动网站页面和提高用户体验”。

本轮没有继续堆视觉，而是针对现有 **597 条数据 / 596 张展示卡片** 的活动站做了两个高影响、低风险的 UX 修复：

1. **首屏数字与列表一致**：此前 hero 静态写 597/597，而 `dedupeEvents` 后实际列表为 596；现在统一为 596/596/38。
2. **新增吸顶日期导航条**：85 个日期分组可一步跳转（上一日 / 日期下拉 / 下一日 / 今天），随滚动同步当前日期；在 5.3 万像素长的页面上，把“翻到某一天”从长滚动变成一次点击。

保留全部现有功能、信息结构、筛选/搜索语义、数据结构与 76 语种（`ui-data` 未变、224 个翻译 key 未新增）。不实施分页/懒渲染，避免破坏现有大量依赖全量卡片 DOM 的回归测试（`.day-group{content-visibility:auto}` 原本已存在）。

## 1. 基线审计（优化前）

| 项目 | 1440 桌面 | 390 手机 |
|---|---:|---:|
| 文档高度 | 53,789px | 58,070px |
| 活动卡片 | 596 | 596 |
| 日期分组 | 85 | 85 |
| 第一张卡片顶部 | y=787 | y=715 |
| hero 数字 | 597 / 597 / 38 | 597 / 597 / 38 |
| 列表 meta | 共 596 个活动 | 共 596 个活动 |

- 根因：`renderAll()` 在 `dedupeEvents(EV)` 后使用 596 张卡与 596 计数，但 hero 的两个 `<b>` 一直沿用构建期 `__UPCOMING__`/`__TOTAL__`（597），没有任何 DOM id 或 JS 回写。跨日后这个差会继续变化（例如某天有重复/到期），因此必须由去重后的 `EV.length` 驱动。
- 页面有 1,855 个 button、1,824 个 a、约 1.4 万 DOM 节点；已有 `#toTop` 回顶、筛选折叠、键盘 `/` 等，但没有日期级导航。
- 深色、RTL、76 语种现已完整；P35 的导航文案一律使用本地化/语言无关的日期与数字，不新增翻译层。

## 2. 实现

### 2.1 hero 数字同步
- `renderAll()` 开头已有 `if (typeof dedupeEvents === "function") EV = dedupeEvents(EV);` 与 `UPCOMING_TOTAL` 计算；新增：
  - 计算 `var heroUpcoming = EV.filter(function(e){ return e._future !== false; }).length;`
  - 写回 `.hero-stats .stat b` 前两项（`[0]` 未来活动、`[1]` 收录总数），第三项来源数保持。
  - 暴露 `window.__p1Test.counts = {events: EV.length, upcoming: heroUpcoming, total: EV.length}`。
- 筛选/搜索不改变 hero 数字（仍为全部活动），只改变列表 meta / 日分组计数。
- 保持 `#siteTitle`、`aria` 等不变；无新 UI key。

### 2.2 吸顶日期导航 `#dayNav`
- 位置：`#metaRow` 之后、`#list` 之前；`position: sticky; top: 8px; z-index: 24`。用 `overflow-x: clip` 消除 `overflow-x: hidden` 对 sticky 的破坏。
- 结构：`上一日`（圆形箭头按钮）→ 日期下拉 `#dayJump`（含日历图标 + 日期/星期/活动数）→ `下一日` → `今天`。
- 数据：直接读取 `#list` 中 `.day-group[data-date]` 的 `.day-head` 与 `.day-count`；选项顺序 = DOM 顺序（今天→未来，共 85 项，计数之和 = 596）。
- 行为：
  - `p35ScrollToDay(date)` 计算目标 `.day-group` 在文档中的位置，减 `nav.offsetHeight + 18`，`window.scrollTo({top:..., behavior: reduce? "auto":"smooth"})`；实测目标标题停在导航下方（1440: 66px，390: 68px），不被吸顶条遮住。
  - `p35SyncDay(force)`：滚动时取 `scrollY + navBottom + 36` 之后最近的 `.day-group`，更新下拉值、前后按钮与「今天」禁用态；非活动 tab 或 `#dayNav.hidden` 时直接返回。
  - 监听滚动 `{passive:true}`、`resize`、下拉 `change`、`dayPrev`/`dayNext`/`dayToday` 点击；`renderAll()` 末尾调用 `p35BuildDayNav()` 重建选项并同步；切换筛选/搜索后分组变化也能自动匹配（找不到当前日期时回退到第一个分组）。
  - `applyStatic()` + `renderTabs()`：仅 `state.tab === "events"` 时显示；其他 tab 自动隐藏（`.day-nav[hidden]{display:none}`）。
  - DOM 变化用 `ResizeObserver` / `MutationObserver` 可省；本轮用 `setTimeout` 微任务 + scroll 同步，避免额外复杂度。
- 响应式：`@media(max-width:620px)` 隐藏前后两个箭头按钮，保留完整下拉 + 今天；日期下拉 `min-width:0; flex:1` 可占满剩余宽度；390 下无横向溢出，导航高 50px。
- 深色模式：全部使用 `--surface`, `--line`, `--ink`, `--blue`, `--blue-soft`, `--muted` 等已有变量；P32 的深色规则自动覆盖；不使用固定白色/黑色文字。
- RTL：使用逻辑属性 `inset-inline`, `margin-inline`；箭头方向天然为「前/后一日」不受 RTL 影响；在 `dir=rtl` 下截图检查无溢出。
- 无障碍：按钮均 `type="button"` + `aria-label`（上一日/下一日/日期快速跳转/今天）；下拉有 `aria-label`；`hidden` 时不可聚焦；无新增视觉文字翻译。
- 未改动的部分：`#toTop`、筛选面板、搜索、chips、tabs、CSV、卡片、弹窗、数据、审核结果、统计请求（仍 5 个 Abacus `/get`）。

### 2.3 构建产物同步
- 直接对现有 `site/index.html` 应用 `src/template.html` 的 P35 片段（`apply_to_built.py`），避免在 12-21 晚再次运行 `build` 改变数据（否则活动数/日期会变）。
- `site/index.html` = `docs/index.html`（4,124,837 B，gzip 1,383,807）；
  `src/template.html` 487,578 B（gzip 127,640）；
  P34 时为 4,114,936 B，P35 增加约 9.9KB。
- `data.json`、`events.csv` 等未动。

## 3. 验证

### 3.1 测试通过
- 单元 `tests/test_p35.py`：**6/6**（源码含 `#dayNav`/`#dayJump`/`dayPrev`/`dayNext`/`dayToday`/sticky；hero 同步逻辑；`p35BuildDayNav`/`p35ScrollToDay`/`p35SyncDay`；仅活动 tab 显示；`__p1Test.counts`；构建产物包含且 `site/docs` 一致；大小预算 <4.5MB/<1.5MB）。
- CDP `tests/_cdp_p35_test.js`：**18/18**
  - 1440/390、light/dark、RTL（ar）、zh/ru；
  - hero = 596/596/38 == meta 596；85 个选项；选项计数之和 = 596；
  - 点击下一日 → 目标 `.day-group` 标题位于吸顶导航下方（1440: 66px；390: 68px），sticky top=8；
  - 上一日、今天、下拉跳转、滚动同步、禁用状态；
  - 非活动 tab 隐藏；筛选后仍可用；键盘 `/` 不被拦截；
  - 无 JS 错误、无横向溢出；画面未遮挡。
  - 截图：`p35_audit/shots/p35_light_zh_1440_top.png`、`p35_light_zh_1440_jump.png`、`p35_dark_zh_1440_jump.png`、`p35_light_zh_390_top.png`、`p35_light_zh_390_jump.png`、`p35_dark_zh_390_jump.png`、`p35_cdp_dark_ar_1440_jump.png`。
- 全套单元 `_run_unit_all.py`：**rc 0**（`p35_audit/unit_all_1.log`）。
- 既有 CDP 回归（P35 后、P34 数据状态 596/5 请求下）：
  - 首轮全量结果 + 修复后复测：**P1 26/26、P1b 41/41、P2 19/19、P3 6/6、P5 9/9、P6 14/14、P7 8/8、P8 14/14、P9 17/17、P10 7/7、P11 12/12、P12 12/12、P13 8/8、P14 5/5、P17 6/6、P18 13/13、P19 10/10、P20 4/4、P21 6/6、P22 4/4、P23 6/6、P24 7/7、P25 3/3、P26 6/6、P27 4/4、P28 11/11、P31 17/17、P32 24/24、P35 18/18**。
  - 适配内容（P35 本身导致）：
    - 统计 `/get` 由 4→5（P33 新增 `v2-pv`）：P12/P13/P14/P17/P19 的请求数断言；
    - 列表/筛选去重后 596 卡：P2 卡数下限、P3 DOM 节点预算、P5 首卡 y 阈值、P8 弹窗用例改用单日时间卡、P9 过滤计数范围、P11 首卡 y、P17 覆盖率、P23 费用统计；P22 移除已到期且已不在数据中的事件断言；P19/P24/P25/P26/P27 适配 P34 审核数据（28 采纳、11 保持、0 待定、39 已复核、7 已移出、19 决策覆盖）。
  - 详见 `p35_audit/cdp_all.log`、`p35_audit/rerun__cdp_*.log`、`p35_audit/unit_all_1.log`。

### 3.2 优化后指标
| 项目 | 优化前 | 优化后 |
|---|---:|---:|
| hero 数字 | 597 / 597 / 38 | **596 / 596 / 38** |
| meta | 共 596 个活动 | 共 596 个活动 |
| 日期选项 | 无 | **85** |
| 1440 文档高 | 53,789px | 53,851px |
| DOM 节点 | ~14k | 13,999 |
| 首屏日期跳转 | 无 | 吸顶导航 50px |
| 页面加载 load | - | 217ms（本机暖缓存） |

## 4. 边界、风险与后续建议

- **不是分页**：仍是 596 张卡 + 85 组的长页面（内容量决定），但日期导航让用户不必从头滚。后续若要进一步降低高度/首屏总量，可做「按日/周增量渲染」；但需同步重构 20+ 个依赖 `.card` 全量计数的回归测试，建议单独立项。
- **新增日期计数**均来自 DOM/`EV`；若某天全部被过滤，分组会被重建，导航选项随之变化；搜索后导航仍对应实际可见分组。
- 现有 `.day-group{content-visibility:auto}` 保持不变；日期导航的 sticky 依赖 `html,body{overflow-x:clip}`（已同时保留 `hidden` 作为回退）。
- P31 的 CI 修复（`.github/workflows/update.yml`）仍待用户手动应用（`p31_audit/update.yml`）；与本轮无关。
- 76 语种下导航沿用原文日期格式（`fmtDate`/`fmtWeekday`），没有新翻译缺失；RTL 已在 `ar` 下实测。

## 5. 文件、测试与回退

- 生产改动：`src/template.html`、`docs/index.html`（= `site/index.html`）。
- 测试：新增 `tests/test_p35.py`、`tests/_cdp_p35_test.js`；适配 `tests/_cdp_p{2,3,5,8,9,11,12,13,14,17,19,22,23}_test.js` 及 `tests/_cdp_p8_test.js` 的日期弹窗选择器；`tests/test_p34.py` 未改（仍通过）。
- 工具：`tools/github_setup.py` 追加 p35 测试；`p35_audit/tools/{apply_to_built,audit,preview,probe_nav}.mjs|py` 与 `p35_audit/shots/*`。
- 回退：P34 最终 main `2a354e5e6d46e86ee7b6843864110a26d5e81410`；本轮仅加 CSS/markup/JS，可单文件回退。
- 备份：`p35_audit/backup/docs-index-pre-p35.html`、`p35_audit/backup/README-pre-p35.md`。

## 6. 上线记录（发布后补写）

### 功能发布
- 功能提交：`744314cca30201e31aee244b19785c06fa9a7dbd`（父 `2a354e5e6d46e86ee7b6843864110a26d5e81410`，P34 最终 main）
- 发布时间：2026-12-21T19:55:33Z（GitHub API `git/commits` 时间；本机 22:55 明斯克）
- 文件：22 个 / 4,907,715 B；范围：`src/template.html`、`docs/index.html`、`tests/test_p35.py`、`tests/_cdp_p35_test.js`、`tests/test_classify.py`、15 个适配的 CDP 测试、`tools/github_setup.py`、`p35_audit/P35-report.md`、`README.md`、`docs/.last-updated`。
- 核验（`p35_audit/tools/verify_publish.py`、`p35_audit/verify_publish.log`、`p35_audit/live_check.log`）：
  - GitHub main = 该提交；父→子的 22 个变更路径与发布清单完全一致，`unexpected=[]`；
  - 生产数据未动：`docs/data.json`、`docs/events.csv`、`docs/audit-review.json`、`docs/quality.json`、`docs/owner-b159195d.html`、`docs/pageviews-history.json`、`docs/ops-costs.json` 的 blob SHA 与父提交完全相同；
  - raw 文件与本地字节一致（第一次 verify 仅在 `p35_audit/P35-report.md` 上因本次后续“上线记录”补写而不同；docs 提交后会复核）；
  - 线上 `https://byhd1.github.io/e/index.html` 在第 1 次轮询即与本地一致（4,124,837 B；SHA-256 `752cabd2106f5dde…`）。

### 线上功能验证（CDP，`p35_audit/tools/live_check.mjs`）

**15/15 通过**（`p35_audit/live_report.json`）：

| 检查 | 结果 |
|---|---|
| 1440 加载、596 卡、hero `596/596/38` | PASS |
| meta「共 596 个活动」与 hero 一致 | PASS |
| 日期导航可见、`position:sticky`、85 选项、85 分组、计数合计 596 | PASS |
| 1440 无横向溢出（1425 ≤ 1440） | PASS |
| 点下一日：active=2026-12-22、标题在吸顶条下方 +8px（nav 8–58，head top 66） | PASS |
| 点今天回到 2026-12-21 | PASS |
| 深色模式：bg `rgb(15,20,28)`、hero 596 | PASS |
| 深色下导航表面 `rgb(22,28,39)`、文字 `rgb(241,244,248)` | PASS |
| 390：导航可见、箭头隐藏、无溢出 | PASS |
| 390 下拉跳到 2026-12-24：标题在吸顶条下 +8px、无溢出 | PASS |
| 390 导航 362×52px | PASS |
| `ar` RTL 1440：导航可见、85 选项、无溢出 | PASS |
| `ar` RTL 点下一日：标题不被遮挡、无溢出 | PASS |
| 全程无 JS 运行时错误 | PASS |

live 截图：`p12_audit/shots_live/p35_live_top_1440.png`、`p35_live_jump_1440.png`、`p35_live_dark_jump_1440.png`、`p35_live_jump_390.png`、`p35_live_ar_top_1440.png`、`p35_live_ar_jump_1440.png`。

### 文档 / 记录提交
- 本文件与 README 的上线记录作为独立 docs 提交追加；其 commit 见 `p35_audit/publish_receipt.json` 的 `followup` / 最终 main。

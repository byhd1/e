# P33 统计采集口径修正：页面打开（PV）新口径 + 旧会话存档

> 2026-12-21 · 用户需求：“将统计网页里的统计采集机制做得更准确一些，将数据做准确后，我们就能判断究竟多少用户使用和浏览情况如何”。

## 一、这次到底改了什么

一句话：**把「页面打开次数」和「浏览器会话数」分开。** 统计页主视图从此展示真实发生在前端的“页面打开（PV）”；旧口径的会话计数不再冒充浏览量，只留作历史存档和对照。

| 指标 | 旧口径（P31 及以前） | 新口径（P33，主视图） |
|---|---|---|
| 名称 | 浏览量 / PV（实际是会话数） | **页面打开 / PV**（`v2-pv-YYYY-MM-DD`） |
| 计数方式 | 同一标签页同一明斯克日只算 1 次（`sessionStorage` 去重） | **每次可见页面加载算 1 次**（刷新、重新打开、新标签都算；页面加载后从隐藏变可见且此前未发送也算） |
| 存储 | `sessionStorage["p12s_…"]` | 不写 `localStorage`/`sessionStorage`；用本次页面内 `__v2sent` 防重复 |
| 是否仍采集 | 是（只作历史存档 / CSV 的 `sessions` 列） | 是（主视图、图表、每日表、KPI） |
| 去哪里看 | CSV `sessions` 列、归档 JSON 的 `days[].pv` | 顶部「今日页面打开 / 累计页面打开」、趋势图、每日浏览历史、CSV `views` 列 |
| 起始时间 | 2026-12-19（页面统计上线） | **2026-12-21**；更早日期没有页面打开数据，不伪造、不回填 |

访客数（UV）口径**保持不变**：仍为同一浏览器同一明斯克日去重（`localStorage` 的 `p12v_…`，估算值）。它统计的是“浏览器”而非真人，多设备/清缓存会重复，同一设备多人会合并，因此只能看趋势与量级。

## 二、为什么旧数字不够准（发现但未隐瞒）

1. **旧 PV 是会话数，不是页面打开数。** 同一标签页一天内再次打开首页、刷新、从站内返回都不会再计；它会系统性低估浏览行为。用户看到“672 PV”以为是浏览人次，实际是“不同标签页/会话数”。
2. **累计数与逐日数对不上。** P33 核查时：旧 `pv-total` = 98，而逐日 `pv` 相加 = 99（差 **+1**）；`uv-total` = 29 而单日最高仅 19。原因：`pv-total` 是页面直接 `hit` 的独立累计计数器，逐日值是各日独立计数器；两次请求非原子、Abacus 无事务，网络丢弃/重试/跨日顺序都会造成 1 左右的漂移。
3. **前端发送没有回执、没有重试。** 旧代码 `fetch(...)` 即弃（`keepalive` 也是);请求失败就是少 1 次，且不检查响应。
4. **噪声未过滤。** 旧代码不区分自动化浏览器、DNT、离线、页面是否真正可见；自动化脚本与预加载可能被计入。
5. **没有独立的页面打开计数。** 归档里只有 `pv`（会话）与 `uv`（访客），没有每次加载的 `views`，无法回答“页面究竟被打开了多少次”。

## 三、P33 实现

### 1. 统一发送器 `window.__p33Send`（`src/template.html`）

- 仅允许**正式站同域**发送：`location.hostname === "byhd1.github.io"` 且 `location.pathname.indexOf("/e/") === 0`；本地预览、`?nostats=1`、自动化/爬虫/预渲染一律不发送。
- 守卫：`!window.__p12NoStats`、`!navigator.webdriver`、UA 机器人判定、`navigator.doNotTrack !== "1"`、`navigator.onLine !== false`；页面打开另要求 `document.visibilityState === "visible"`。
- 可靠性：`fetch(..., {keepalive:true, cache:"no-store"})`，GET `hit/byhd1-e-calendar/<key>?t=<timestamp>`；默认最多尝试 `maxTries`（页面打开为 2 次；第 2 次在约 600ms 后），每次请求均加时间戳防中间缓存；后台离线不排队重试，等用户下次打开时再计。
- **只上报固定计数器键名**：`v2-pv-YYYY-MM-DD`、`pv-total`、`pv-YYYY-MM-DD`、`uv-YYYY-MM-DD`、`uv-total`。不发送 URL、Referer、用户 ID、UA 字符串、cookie 或任何可识别个人的数据；UA 只在本地用于机器判断。
- 对外暴露 `window.__p33Send(key, opts)` 便于测试；“所有旧计数（会话 pv/uv、地区详情）与新的 v2 计数走同一个发送器”，保证过滤与重试规则一致。
- 防重复：每个页面加载只有一个 `__v2sent` 标志。`visibilitychange` 从隐藏变可见时，如果此前从未成功/尝试发送则补计；此后刷新/新标签为新的页面对象，自然再计 1 次。**不写任何存储**，因此不会被旧的“今天已看过”会话键压制。

### 2. 归档 `src/pageviews_archive.py`

- 新增常量：`VIEWS_START = "2026-12-21"`、`METRICS_VERSION = 2`、`views key = "v2-pv-" + date`。
- `days[]` 新增 `views`：`>= VIEWS_START` 的日期写入整数（读取失败时为 `null` 并保留已知日），更早日期固定 `null`（**不伪造历史**）。旧 `pv`/`uv` 逐日值保持原义保留。
- `totals`：`pv` 改为**逐日会话合计**（与每日表一致，2026-12-21 快照为 **99**）；新增 `raw_pv_total`（原始独立计数器 98，用于自检对照）、`views`、`views_today`、`views_since`、`raw_uv_total`。
- `metrics` 块：`version:2`、`views_since`、`views_key`、`definitions`（三种指标的文字定义）、`integrity`（`pv_days_sum`、`pv_total_raw`、`pv_gap`、`uv_max_day`、`uv_total_raw`、`uv_total_used`、`views_days_sum`、`views_known_days`）。
- 归档 schema 仍是 `schema:1`（只增字段，旧读取不炸）；当前 `updated_at = 2026-12-21T12:18:32Z`。
- 当前实测值（发布前最后一次本地归档）：`days` = 12-19 `6 PV/5 UV`、12-20 `80 PV/19 UV`、12-21 `13 PV/8 UV/0 views`；`views_since=2026-12-21`；`pv_days_sum=99`、`pv_total_raw=98`、`pv_gap=1`、`uv_max_day=19`、`views_known_days=1`。`views=0` 是因为代码尚未上线，真实页面打开计数从上线后才开始；旧日期的 `pv`（会话）仍完整保留。

### 3. 站长看板 `src/assets/owner-b159195d.html`（+ `site/`、`docs/` 同步）

- 顶部四张卡改为：**今日页面打开**、**今日访客**、**累计页面打开**、**累计访客**；上方的副标题/标题/脚注均写明“页面打开每次可见加载计 1 次，新口径自 2026-12-21 起；旧口径仅存档”。
- 实时读取 5 个**只读** Abacus key：`pv-total`、`uv-total`、`pv-今日`、`uv-今日`、`v2-pv-今日`（其中旧 key 仅用于自检对照；不再用旧会话数充当主浏览数）。
- 主视图只接收新口径 `views`：`daysMap` 仅来自 `d.date >= VIEWS_SINCE && typeof d.views === "number"` 的归档日，今日用实时 `v2-pv-今日` 覆盖；趋势图、每日浏览历史、顶部“今日/累计”全部同源。
- **旧口径自检条**显示：「旧口径自检：逐日会话合计 99 · 原始 pv-total 98 · 差 +1（累计改用逐日相加）· 页面打开自 2026-12-21 起统计」；让累计数漂移可见、可解释。
- **每日浏览历史**（P31 面板）改为展示新口径：标题为「每日浏览历史」，副标题注明“逐日记录页面打开（PV，新口径自 2026-12-21 起）与访客数（UV）”，KPI 改为「区间页面打开（PV）/ 日均页面打开（PV）/ 单日最高（PV）/ 区间访客合计（UV）」，列「日期 / 页面打开（PV）/ 访客（UV）/ 打开/访客 / 较前日」，底部口径说明明确“页面打开为每次可见加载计 1 次（含刷新、新标签；隐藏加载/预加载不计、爬虫与自动化不计）；更早日期只有旧会话口径，仍保留在归档 JSON 与 CSV 中”。
- CSV 表头改为 `date,views,sessions,uv,timezone,note`：**同时保留** `views`（新）与 `sessions`（旧 PV）；旧数据不丢。CSV 仍可导出全部日期；新日期 `sessions` 也继续采集（老口径对照）。
- 三语（中文 / English / Русский）全部新增/更新（`EX2`、动态正则、表头、脚注、自检条），不出现中文残留；复用现有 `#dailyPanel` 响应式布局，390px 保持 2×2 KPI 且隐藏比率列、无横向溢出。
- 其它面板（地区浏览、数据质量、运营成本、人工审核、月度归档）未改动。

### 4. 兼容与回归

- 旧 `pv` / `uv` 采集仍保留并继续发送（同一发送器），用于历史连续性与 CSV `sessions` 列；P31 的每日面板、P32 深色模式、P12–P28 功能均不变。
- 归档 `days[].pv` 保留旧值；`days[].uv` 不变；新字段 `views` 仅在 `>= 2026-12-21` 出现。`p31` 看板读取逻辑已更新，仍能展示“今日=实时、历史=归档”。
- `.github/workflows/update.yml` 的 P31 修复仍**待手动应用**（当前 token 无 workflows 写权限），所以自动归档仍可能失败；本次归档为手动运行 `python run.py archive` 更新。应用 `p31_audit/update.yml` 后，新口径 `views` 会随每小时归档进入历史。

## 四、验收与测试

- 静态：`tests/test_p33.py` **6/6**；`tests/test_p12.py` 已更新（旧会话归档仍完整）；`tests/test_p31.py` **5/5**；`tests/test_p32.py` **5/5**；`tests/test_classify.py` **81/81**；`p1_audit/tools/_run_unit_all.py` **rc 0**（含 `test_price.py` 20/20、`test_schedule.py` 7/7 等）。
- 看板 CDP：`tests/_cdp_p31_test.js` 已在 P33 新口径下更新并 **17/17** 通过（本地基线；新口径 KPI/表/图/CSV/三语/390 全部正常）。
- 采集器仿真：`tests/_cdp_p33_test.js` 在隔离 Chrome（9333，UA `Chrome/143.0.0.0`、关闭自动化标记、`byhd1.github.io → 127.0.0.1` host mapping）对 `http://byhd1.github.io:8768/index.html` 验证 **9/9**：
  1. 首次加载：`v2-pv-今日` 恰好 1 次；旧会话 `pv-total`/`pv-今日` 各 1、`uv-今日`/`uv-total` 各 1（总计 5 个固定键）；
  2. 只发送固定计数器键，无 URL/UA/个人信息等额外键；
  3. 同标签刷新：`v2-pv-今日` 再计 1 次（页面打开含刷新）；旧 pv/uv 不重复（会话存储去重）；
  4. `?nostats=1`：0 次请求，直接调用 `__p33Send` 也被 blocked；
  5. 发送失败自动重试（首次失败，约 600ms 后成功；`maxTries` 生效）；
  6. `navigator.onLine=false` 离线守卫：立即不发、不排队；
  7. 全程 0 JS 异常。
  （为让正式站同域跟踪器在本地运行，仿真复用真实页面通过 host mapping 访问本地 mock；`p33_audit/tools/tracker_sim.mjs`、日志 `p33_audit/tracker_sim.log`，复制为 `tests/_cdp_p33_test.js`。注意：模拟 Chrome 的 userDataDir 用于隔离，不携带真实用户信息。）
- 看板预览（fixture `p33_audit/preview/`，本地 8767，mock `/get`/`/hit`）：`preview_probe_2.log` — `sToday=17`、`sTodayUv=8`、`sTotal=17`、`sTotalUv=29`、自检“逐日会话合计 99 · 原始 pv-total 98 · 差 +1”、一行每日表、图副标题「30 天区间合计 17 次 · 日均 17.0 次 · 今日 17 次」、0 JS 错误；截图 `p33_audit/shots/preview_zh_top_1280.png`、`preview_zh_1280.png`。
- 体积：`site/index.html` **4,248,542 B** / gzip **1,431,551 B**（P32 4,239,711 / 1,430,320；+8,831 raw，全部为采集器与注释）；`src/template.html` 477,829 B；`src/pageviews_archive.py` 22,225 B；`owner` 175,742 B；`docs/pageviews-history.json` 10,122 B；`docs/ops-costs.json` 4,822 B。无新增依赖/图片/字体。

## 五、怎样解读“更准确”

- **页面打开（PV）**：接近“页面被成功加载并展示的次数”，但仍有边界：无 JS/被拦截/离线/失败重试耗尽/被 DNT 或机器人过滤会少计；同一页面刷新会多计，这是“页面打开”语义而非“人”。
- **访客（UV）**：按浏览器/日去重，仍是估算；多设备、清缓存会多计；同一设备多人会少计。**不能把它当作真人用户数。**
- **旧会话 PV**：自 2026-12-21 起只作历史对照（CSV `sessions`），不再代表浏览热度；与 `views` 不可直接混比。
- **历史**：2026-12-19 至 2026-12-20 只有旧会话口径，没有页面打开口径；任何页面打开曲线都应从 2026-12-21 起看。
- **推荐使用**：看趋势用每日 `views`（页面打开）与 `uv`（访客）；看历史连续性用 `sessions` 并留意口径断点；看站点热度/内容受欢迎程度时，以 `views` + `uv` 两个一起判断，避免声称“xx 个真实用户”。

## 六、文件与上线

- 变更文件：`src/template.html`、`src/pageviews_archive.py`、`src/assets/owner-b159195d.html`（同步 `site/owner-b159195d.html`、`docs/owner-b159195d.html`）、`docs/index.html`（= `site/index.html`）、`docs/pageviews-history.json`、`docs/ops-costs.json`、`tests/test_p33.py`、`tests/_cdp_p33_test.js`、`tests/test_p12.py`、`tests/test_p31.py`、`tests/_cdp_p31_test.js`、`tests/test_classify.py`、`tools/github_setup.py`、`README.md`。
- 工作/证据目录：`p33_audit/`（备份、归档日志、preview fixture、tracker_sim、截图）；本地预览 `p33_audit/preview/` 仅用于验证，不发布。
- 回退：上一版 main `0299ac9cce`（P32 最终）；再上一版 `1e7e8860b1`（P32 功能）。P33 改动可用 `p33_audit/backup/` 与发布前快照对照。
- **待手动应用**：`.github/workflows/update.yml`（P31 的 CI 修复；本 token 没有 workflows scope），副本 `p31_audit/update.yml`。应用后每日归档会正常自动产出 `views`；在此之前可手动 `python run.py archive`。
- 上线记录（2026-12-21）：代码提交 **`620059ed6e99f0bf35468eca5f3af0766704435a`**（parent `0299ac9cce792a5f00454023a1ee8eef65e3958d`，2026-12-21T12:34:23Z，16 文件 / 5,305,174 B）；remote tree 校验恰好 16 个路径变化、scope 外 0；`docs/events.csv`/`data.json`/`quality.json`/`audit-review.json` 未动。GitHub Pages 立即（polls=0）与本地字节一致：`index.html` 4,248,542 B、`owner-b159195d.html` 175,742 B、`pageviews-history.json` 10,122 B、`ops-costs.json` 4,822 B；首页含 `v2-pv-`、`__p33Send`、`prefers-color-scheme: dark`。
- 真实线上计数器实测（`p33_audit/tools/live_track_check.mjs`；Chrome 9444，`navigator.webdriver=false`、UA `Chrome/143.0.0.0`、无 host 映射；打开 `https://byhd1.github.io/e/index.html?lang=zh&p33live=…`）：ready、597 张卡、0 JS 错误、`docW 1265 ≤ 1280`；Abacus 前后值：`v2-pv-2026-12-21` **0→1**、`pv-total` 99→100、`pv-2026-12-21` 14→15、`uv-total` 29→30、`uv-2026-12-21` 8→9（全部 +1）。证据 `p33_audit/live_track_check.json`、`live_track_check.log`、截图 `p12_audit/shots_live/p33_live_zh_1280.png`。
- 实测后手动归档（`python run.py archive`，`updated_at 2026-12-21T12:39:42Z`）：3 天；`totals {pv:101, uv:30, views:1, views_today:1, pv_today:15, uv_today:9, raw_pv_total:100, raw_uv_total:30}`；days：12-19 `6/5/–`、12-20 `80/19/–`、12-21 `15/9/1`；`site/pageviews-history.json` 与 `docs/` 一致；`docs/ops-costs.json` 更新 12:41:17Z。第二次 docs 提交 **`563ee906cdc23c659f9e525383cfe372333d4bbe`**（parent `620059ed6e`，2026-12-21T12:42:01Z，5 文件 / 119,397 B：本报告、README、刷新 `pageviews-history.json`/`ops-costs.json`、`docs/.last-updated`）；verify 通过（5 changed、scope 外 0；live archive 11,137 B 与本地一致；README/report raw 一致）。
- 线上 owner 看板实测（`p33_audit/tools/live_owner_check.mjs`，CDP 9222，`https://byhd1.github.io/e/owner-b159195d.html?lang=zh#k=…`，**13/13 PASS**，记录 `p12_audit/shots_live/p33_owner_live_report.json`）：顶部「今日页面打开 1 / 今日访客 9 / 累计页面打开 1 / 累计访客 30」；每日表 1 行：`2026-12-21 周一 今天 · 页面打开 1 · 访客 9 · 0.1×`；KPI 1 / 1.0 / peak 1（2026-12-21）/ 9；旧口径自检“逐日会话合计 101 · 原始 pv-total 100 · 差 +1”；归档戳 `2026-12-21 12:39:42 UTC`；图表单位「每日浏览量（页面打开）」，副标题「30 天区间合计 1 次 · 日均 1.0 次 · 今日 1 次」；区域顺序 趋势→每日→地区；1280 无横溢；390 KPI 2×2、隐藏比率列；0 JS 错。截图 `p12_audit/shots_live/p33_owner_zh_1280.png`、`p33_owner_zh_390.png`。

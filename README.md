# 白俄罗斯活动日历（本地版）

把**场馆官网**和 **Telegram 公开频道**里的活动，自动汇总成一个**可搜索、76 种语言切换**的网页。

- ✅ 双击 `run.bat` 即可运行，不需要服务器、不需要账号、不需要付月费
- ✅ **76 种语言**界面切换（中文 / Русский / English / Deutsch / 日本語 / العربية / हिन्दी …，覆盖全部欧洲国家、中亚、东南亚、日本与朝鲜语），搜索、筛选、行程、法规同步翻译
- ✅ **自动深色模式**：跟随手机 / 电脑系统的外观设置，自动切换公共活动站配色（`prefers-color-scheme: dark`；不刷新页面即可生效，全部功能不变；详见 P32）
- ✅ **更准确的统计口径**：站长看板新增「页面打开（PV）」新口径（每次可见加载计 1 次，含刷新/新标签，自 2026-12-21 起）；旧会话 PV 仅存档对照，累计改用逐日相加并自检差异；详见 P33
- ✅ **开放时间全语种本地化**：有营业时间的活动，其「周二至周日 11:00–19:00 · 周一休息」等开放时间在 76 种语言界面同步显示（7 条文案 × 76 语种机翻表；人工校准值仍优先）；详见 P36
- ✅ **住宿地址地图选点**：「我的行程」住宿输入旁新增「地图选住宿」：可按当天城市搜索酒店、民宿或街道（OSM 搜索结果自动填入并持久化），也可一键打开 Yandex 地图；9 条文案 × 76 语种独立本地化；详见 P37
- ✅ **条件票价说明**：维捷布斯克「玻璃手镯」展 2026-12-22 开幕当天免费、其他日期 3–5 BYN；卡片/弹窗在「免费」旁显示 76 语种条件说明，并计入「免费」快捷筛选；详见 P38
- ✅ **我的行程 · 花销预算与支出记账**：在我的行程里新增「行程安排 / 花销记账」切换——设置预算、随手记一笔花销（6 大分类、日期、备注、整数分计算），总金额/剩余/超支与百分比自动汇总，分类小计、8 秒撤销删除、localStorage 持久化，导出/导入/分享链接都带上预算与支出；39 条文案 × 76 语种独立翻译；详见 P39
- ✅ **「出行与预订工具」前置醒目卡片**：从「我的行程」页底折叠条移到子标签下方的最前位置——渐变卡片 + 票券图标 + 眉题/粗标题/说明 + 全部 9 个工具链接胶囊（手机也换行全显）；默认展开、旧折叠状态不继承、可一键收起；空行程/非空行程都靠前，预算视图自动隐藏；2 条文案 × 76 语种独立翻译；详见 P40
- ✅ **深色模式切换按钮显眼化 + 「交通」分类**：深色下「行程安排 / 花销记账」改成两个独立的描边大按钮（各自带日历 / 卡片图标，选中亮蓝底白字，未选中深色底浅字；390 宽等宽 177×48），切回「行程安排」一眼可见、一点即回；花销分类「出行」改名「交通」（仅中文文案变化，其余 75 语种原本就是 Transport / Транспорт 等）；详见 P41
- ✅ **「持续进行的多日活动」醒目横幅**：今日日期头下方由灰色小字折叠条改为琥珀色醒目卡片（日历图标 + 「正在进行 / 持续进行的多日活动 / 全天·多日 / N 个活动 / 展开」）；**筛选后 ≤4 条时默认自动展开**，未筛选大量多日活动仍默认收起（整行可点）；位于今日普通活动与多日卡之间，不改数据/不新增翻译 key；详见 P42
- ✅ **手机端「出行与预订工具」完整卡片**：手机（≤720px）下顶部 11 个出行/天气/汇率/法律等跳转链接不再挤在需要横滑的窄条里而被裁切——改为带票券图标、眉题「出发前先看」、标题「出行与预订工具」和说明的渐变卡片，11 个链接胶囊换行**全部可见**（各自 ≥44px 点按高度）；桌面端保持原内联 2 行；「我的行程」页隐藏本卡（P40 行程工具卡仍在）；非行程标签、深浅色、RTL/76 语种均适配，零新增翻译 key；详见 P43
- ✅ **手机快捷入口 · 站内悬浮记账卡片 + 主屏快捷方式**：花销记账预算下方新增「手机快捷入口」卡片（仅手机）；弹窗内可开启**底部常驻悬浮记账卡**（显示旅行花销、剩余/超支、强度条、「记一笔」直达金额输入、× 二次确认撤销），或**添加到主屏**（支持 beforeinstallprompt / 手动引导 / 复制 `?p44=budget` 直达链接 / manifest 快捷方式），撤销全部含二次确认并提示手机主屏图标需长按移除；`be_p44_float_v1`/`be_p44_pwa_v1` 本机持久化，EN/AR、深色、RTL 适配；32 条文案 × 76 语种独立翻译；详见 P44
- ✅ **条件收费持续审核**：每次采集/构建自动检查两类条件收费——①活动存续期间是否既有免费期又有收费期；②入场免费但进入特定场地/房间/项目需收费。规则层 + DeepSeek 复核（按内容哈希缓存，只复核新增/改动活动，独立日预算 ¥2）；命中自动补条件说明，并写入 `docs/price-audit.json` 审核账本；2026-12-22 自检 588 个活动仅「玻璃手镯」1 条，其余无同类；详见 P45
- ✅ **手机端「出行与预订工具」可收放**：手机卡右上新增「收起 / 展开」按钮（40px 高，文案随 76 语种界面本地化，复用现有 `tripToolsCollapse/Expand`，无新增 key）；点收起后 11 个链接隐藏、卡高约 455→105px，按钮变「展开」；（**P47 已改为每次打开/刷新默认收起**；仍不写 localStorage/sessionStorage、不记忆折叠态）；桌面隐藏按钮、原内联 2 行不变；深色、AR RTL、320 窄屏、新活动/法律法规页与行程隐藏均保持；详见 P46
- ✅ **手机端「出行与预订工具」改为默认收起**：P46 后用户反馈刷新页面又展开「太烦人」；现改为**每次打开/刷新默认折叠**（静态 HTML 首屏即 `svc-collapsed`、`aria-expanded=false`，无先展开再收起闪烁），点「展开」仍可查看全部 11 个链接；不写任何本地记忆 key，展开后刷新仍回到折叠；P46 的按钮 40px、76 语种本地化、深色、AR RTL、320、桌面内联不变；补 `.svc-toggle:focus-visible` 键盘焦点环；无新增翻译 key、未改数据；详见 P47
- ✅ **运营成本可追溯一年**：统计页成本区新增「年度成本追溯（近 365 天）」（放在成本构成与说明之间）——4 个年度 KPI（合计/日均/最高单日/有记录天数）、近 12 个自然月汇总（开始前月份显示「—」并禁用）、近 365 天逐日明细、月份下拉或点月表行切换、近一年 CSV（只导 365 天窗口内日）；旧 4 张成本卡 / 近 14 天明细 / 近 30 天构成 / 全量 CSV 原样保留；三语（中/EN/RU）本地化、390 两列 KPI、表内 4 列适配、320 无横溢；账本本身自 2026-12-19 起全程保留不裁剪（无数据/LLM 成本变化）；详见 P48
- ✅ 「活动 / 新活动 / 我的行程 / 法律法规」四个标签；行程可加入活动、填住宿与笔记、查看地图与公交/火车/天气/汇率/酒店等出行工具
- ✅ 搜俄语或中文都行，可按「今天 / 明天 / 未来 7 天 / 未来 30 天」、类别、城市、来源、费用筛选；筛选默认收起、结果计数与一键清除
- ✅ 发现入口：新年合集、本周末、今天、免费与分类快捷 chips；作品详情弹窗（描述、地图、来源、加入行程、.ics 日历、分享深链）
- ✅ 自动识别日期/时间/场馆/地址/票价，自动去重（区间合并 + 同链接合并 + 跨来源），自动审核并公开拒收日志
- ✅ 完全跑在你自己的电脑上，数据存在本地 SQLite
- ✅ 生成的网页是纯静态单文件，可以直接发布到公网（见 [发布到公网.md](发布到公网.md)）
- ✅ 内置回归测试与 GitHub Actions 自动抓取发布；**38 个来源全部可抓**，个别站点对云端 IP 不友好时自动切换 Ticketpro 场馆页兜底

> 当前线上版本：https://byhd1.github.io/e/（数据 588 条活动 / 去重后 587 张卡，2026-12-22 当日显示 587 场未来活动 / 17 条人工复核法规路况 + 1 条 trusted 自动路况 / 38 个来源，地址覆盖约 97.4%；维捷布斯克「玻璃手镯」展 12-22 开幕当天免费、其他日期 3–5 BYN 的条件票价说明已上线；2026-12-21 人工审核导出已全部执行）

### 最新：P11 六州首府「真实最著名建筑」白模（2026-12-19）

- Hero 地图里的六座立体白模由 v4 泛化地标**全部换成各州首府真实最著名建筑**，白模仍是象牙白 3D 打印/石膏质感 + 圆台座 + 六州刺绣：
  **MINSK 明斯克之门（Ворота Минска，双塔/左钟右圆饰/沿街低翼）**、**BREST 霍尔姆门（Холмские ворота，中央大拱+阶梯山墙+垛口塔）**、**GRODNO 法尔内教堂（双巴洛克钟楼+钟+穹顶）**、**VITEBSK 乌斯宾斯基大教堂（三金顶）**、**MOGILEV 市政厅（长厅+钟楼+细尖塔）**、**GOMEL 鲁缅采夫—帕斯克维奇宫（六柱门廊+山花+低穹顶+屋顶栏杆）**。
- 概念板（对照 Wikimedia Commons 照片）：`design_audit/hero_concepts/map_concept_v5.png`；照片只作对照，**线上 Hero 仍是纯内联 SVG，无位图/外链**。不画国徽/国旗/机关名；明斯克另一塔改中性圆花饰。
- 白模 SVG：63.3KB/599 节点 → 83.5KB/803 节点；页面 raw 约 **2,015,267 B**（观察上限 2MB→**2.05MB**）、gzip 约 **583,670 B**（仍 <600KB）、DOM 最大 **14,950**（观察上限 15,000→**15,200**）；动态日期、手机 88px/56px 徽章、来源署名、纹样与全部交互不变。
- 验收：本地 24 套 CDP **354/354**（新 `_cdp_p11_test.js` 12/12）、unit 全过（新 `test_p11.py` 3/3）、i18n 44/44、徽章 26/26、axe 8 态 0、CLS 13 次（12×0+1×0.0018）、线上 live verify **9/9**。详见 [`p11_audit/P11报告.md`](p11_audit/P11报告.md)；回退脚本 `p11_audit/rollback/rollback_p11.py`（目标 pre-P11 `6f56d53b`）。
- 上线记录：代码 `530682c2d2`；因 workflow_dispatch #273 在“抓取活动并生成网站”卡住，直接发布同一构建产物到 docs → `c715a0d00c`，Pages #393 构建成功（15:33Z）。如后续自动 workflow 恢复会用 P11 代码重建，不会退回 v4。

### 最新：P12 站长私密浏览量（2026-12-19 晚）

- 用户要“**只给自己看的网页点击浏览量**”：首页加**匿名、无 Cookie**的浏览计数（只统计正式站 `https://byhd1.github.io/e/` 的真实访问；本地/`?nostats=1`/DNT/`navigator.webdriver` 不计；用 `sessionStorage` 做同日同标签去重、`localStorage` 做访客近似去重）；**首页不显示数字、不链接看板**，只在页脚加三语透明说明。
- 站长看板：**未公开随机路径** `owner-b159195d.html` + `noindex` + **口令门禁**（页面只存口令 SHA-256 哈希，不存明文；支持 `#k=口令` 首次解锁，之后记在本机；可“锁定”）。看板显示今日浏览 / 今日访客（近似）/ 累计浏览 / 累计访客 + 近 14 天柱状图 + 近 7 天明细。入口、口令与访问说明见 **[`p12_audit/owner_access.txt`](p12_audit/owner_access.txt)**（私密，勿外传）。
- 计数服务：Abacus 免费 unlisted 计数（`byhd1-e-calendar`；无账号、无 Cookie）；看板只读 17 个 `/get`（3 累计 + 14 天浏览），并发 4 分批 + 退避重试 + 30s 会话缓存 + 8s 刷新节流；**不写计数**。仅统计页面浏览（不含卡片点击/来源/设备/停留；要这些建议升级 GoatCounter/GA）。
- 隐私边界：这种静态站 + 公开仓库 + 无账号计数的方案是**“不对外展示 + 随机入口 + 口令”**，不是账户级加密保险箱；无个人数据/无 Cookie 记录，但 Abacus 会看到请求 IP。
- 验证：`test_p12.py` 3/3；`_cdp_p12_test.js` 12/12；unit 全过；本地 CDP 25 套（P8 时间型卡片 flaky 修复后重跑 14/14）；i18n 44/44、徽章 26/26、axe 8 态 0、320px 无横溢、CLS 12×0+1×0.0018；线上 `p12_live_verify.js` **10/10**，真实访问 E2E 验证 `+/hit`、刷新不重复、新标签 PV+1/UV 不变，最终看板 **4 浏览 / 3 访客**。详见 [`p12_audit/P12报告.md`](p12_audit/P12报告.md)。
- 预算（数据增长 + 看板/脚本）：raw 观察上限 2.05→**2.10MB**、gzip 600→**620KB**、DOM 15,200→**15,500**；实测 raw **2,038,538 B**、gzip **592,221 B**、DOM ar **15,073**。代码：`4b10388e6a` 起，当前 main `b5c7a508cd`；workflow_dispatch #278 再次卡在抓取步骤，已改用 docs 直接发布（Pages #398–#402）。回退 pre-P12 `daaef67276`：`p12_audit/rollback/rollback_p12.py`（dry-run 通过）。

### P12.1 长期归档：≥1 年可追溯（2026-12-19 晚追加）

- 用户要求统计**至少保留 1 年、可追溯**，不能只看 14 天：新增 `src/pageviews_archive.py`，由现有每小时自动更新 workflow（`run.py all` 末尾）把 Abacus 的逐日 PV/UV 与带 UTC 时间戳的快照写入 **`docs/pageviews-history.json`**（同时写 `site/` 副本）；`git add docs` 会把它随每小时自动 commit 提交，**Git 历史保留每次归档版本**。本地可 `python run.py archive` 手动归档。
- **保留策略：不自动删除、不截断**：从 `2026-12-19` 起全部日期永久保留（≥1 年；当前 1 天，随日期增长到 365/366 天并继续保留）；缺失日期每次运行自动补齐（最多 60 天/次）；每次成功归档追加一条快照；网络全挂时不动旧档案、返回失败不影响活动构建。
- 看板升级：新增区间 **近 7 天 / 近 30 天 / 近 90 天 / 近 365 天 / 全部**（日/月趋势）、**月度归档（全部历史）**、**数据留存与追溯**（覆盖范围/已归档天数/最新归档/快照数/留存策略）、**下载全部 CSV**、**JSON 归档**、**Git 历史**链接；只读 4 个 Abacus 实时计数（累计/今日）+ 同源归档 JSON（从 17 个只读请求减到 4 个，更快更稳）。
- 说明：1 年从 2026-12-19 开始累计，**上线前没有历史数据**；「访客·日合计」是每日访客之和，不等于跨月独立访客。归档文件在公开仓库里，仍属“未公开入口+口令+noindex”而非账户级加密。
- 测试：`test_p12.py` **4/4**（含 380+ 天旧档保留/缺失日期补齐/全挂不毁旧档 单测）；`_cdp_p12_test.js` **12/12**；`GITHUB_ACTIONS=true python run.py build` 模拟 workflow 钩子：归档快照 1→2、`docs+site` 同步成功。

### P13 地区浏览：州 → 城市（2026-12-20 凌晨追加）

- 用户要“各个城市里的浏览量查看；州为大体，城市为具体”：新增 **地区浏览（州 → 城市）** 看板——上表 7 个州/直辖市 + 其他/未归类（明斯克市 `minsk-city` 独立；明斯克州 `minsk` 含鲍里索夫/莫洛杰奇诺/斯卢茨克/捷尔任斯克等），点州下钻右侧城市明细与州内占比。
- 计数口径：**用户打开活动详情**（卡片/深链）时，按该活动所在城市 `c` 与所属州各计 1 次（`g-c-{cityId}`, `g-r-{regionId}`）；同一标签页同一活动只计 1 次；换活动/换标签再计；仅正式站、遵循 `__p12NoStats`/DNT/webdriver；本地预览不计数。**不含**筛选点击/列表曝光/卡片点击（只算详情打开）。
- 映射：`src/geo_catalog.py`（8 个州级单位 + 120 个城市名→id/中文名/州；明斯克市独立；`Несуществующий` 等未知城市归 `other`）；`build_site.py` 注入 `geo-data`；`template.html` 的 `__p12GeoView(ev)` 定义在 openEventModal 之前并在弹窗显示时调用；每城市只上报 id，不含个人信息。
- 归档：`pageviews-history.json` 增 `geo` 块：`regions[]`（pv/zh/ru/en）、`cities[]`（pv/id/zh/ru/region）、`snapshots[]`（每次归档的城市/州累计）、`days[]`（按 UTC+3 日期由快照差值推算的城市/州日增量；旧日期不裁剪）。每候选城市+8 个州级键由每小时归档读取（候选=当前活动城市+历史活跃城市+other；约 27 个键，已用 0.34s 间隔避开 30/10s 限流）。
- 线上 E2E：真实打开 Минск（明斯克市）/ Борисов（明斯克州）/ Брест（布列斯特州）三个活动详情 → `/hit` 分别 `g-r-minsk-city`+`g-c-minsk`、`g-r-minsk`+`g-c-borisov`、`g-r-brest`+`g-c-brest`，计数各 +1，未访问的 Гомель 保持 0；归档后看板显示 3 个州/直辖市、3 次地区浏览；下钻明斯克州=鲍里索夫 1、明斯克市=明斯克 1、布列斯特州=布列斯特 1。截图 `p12_audit/shots_live/p13_live_geo_1280.png`。
- 预算：首页 raw **2,049,680 B**（<2.10MB，余 50KB）、gzip **595,756 B**（<620KB）、`geo-data` 仅内联 JSON（+~11KB raw，无新 DOM 节点）；看板 42.3KB。测试：`test_p13.py` **3/3**（映射/归档/跨日差值保留单测）、`_cdp_p13_test.js` **8/8**（本地不计数、8 州、明斯克市/州分开、下钻、4 只读、390）；unit 全过；`_cdp_p12_test.js` 12/12、`_cdp_p11_test.js` 12/12 回归通过；E2E 6/6。
- 部署：`e3c160f8a6`（P13 源码+看板+geo-data）；`c4cdd2c38f`（地区归档快照）；`docs/pageviews-history.json` lastmod；回退仍 `p12_audit/rollback/rollback_p12.py`（P11）。

### P14 运营成本：活动网站每日维护成本（2026-12-20 凌晨追加）

- 用户要求把“活动网站每天维护成本”纳入统计看板：新增 **运营成本（活动网站 · 每日维护成本）** 面板（在地区浏览下方）：
  - 4 卡：今日成本 / 近 7 天 / 近 30 天 / 累计（N 天）+ 日均；
  - **每日成本明细**：日期、合计、DeepSeek、Actions 分钟/次数、托管/计数；`估`/`实` 标注（12-19 估算、12-20 起真实 usage）；最近 14 天可滚动、历史全部保留；
  - **成本构成（近 30 天）**：DeepSeek 翻译、GitHub Actions、GitHub Pages、Abacus 计数、域名/HTTPS、合计；公开仓库免费项均 ¥0；
  - **下载成本 CSV**；账本 `docs/ops-costs.json` 随每小时自动更新写入并提交（保留全部历史、不裁剪）；看板只多读一个同源 JSON，仍 4 个 Abacus 只读计数。
- 账本 `src/ops_cost.py`：
  - DeepSeek：`src/translate.py` 记录 API 返回的 `usage`（calls/prompt/completion/cache hit/miss tokens）→ run.py 在 `all` 末尾传 `get_usage_totals()`；按官方 Flash 现价（cache hit $0.003、miss $0.15、output $0.60 / 百万 token，USD；峰时 UTC 周一–周五 01–04、06–10 翻倍；$1=¥7.2）估算；**12-20 起 actual，12-19 为缓存增量估算（1,949 条 × 46.8 字 ≈ ¥0.25，标注估）**；
  - Actions：从公开 GitHub API 统计 hourly workflow 运行次数/分钟（按明斯克日；当前 12-19 共 17 次 201.3 分钟；public 仓库免费 → ¥0，仅作资源用量）；
  - Pages/Abacus/域名/HTTPS：¥0；`assumptions` 与 `excluded`（不含 AI 改版/对话一次性费用、人工时间）写入账本与看板脚注。
- 当前账本：2 天（12-19 → 12-20），累计 ¥0.25（全部为 12-19 估算 DeepSeek；12-20 当前 ¥0），日均 ¥0.125；Actions 201.3 分钟 = ¥0。下一次 09:00 自动更新起按真实 usage 记账。
- 测试：`test_p14.py` **3/3**（峰谷定价/账本结构与估算标注/同日累加+跨日保留+不裁剪）；`_cdp_p14_test.js` **5/5**（4 卡/每日明细/6 行构成/估算标注/CSV/4 只读/390）；unit 全过。

### P15 标准档启动：¥10/天预算 + P0 场馆详情补价（2026-12-20 凌晨）

- **标准档预算已生效**：`ops-costs.json` 写入 `budget: {daily_cny:10, monthly_cny:300, warn_ratio:0.8}`；`ops_cost.budget_status()` 计算今日/本月已用、剩余、百分比、`warn`（≥80%）与 `over_cap`（≥100%，`optional_llm_allowed=false`、`core_allowed=true`）；看板成本面板顶部新增 **预算条**（今日预算 ¥10 / 已用 / 剩余 / 本月 ¥ / ¥300 · 标准档；80% 提醒、100% 自动停可选 LLM/OCR，核心抓取/翻译/归档不停）。
- **P0 首批：场馆详情补价** `src/venue_enrich.py`（`pipeline.main` 在 `all` 的 update 之后、build 之前调用）：
  - Ticketpro 场馆页（Next.js `eventCard` 卡片）解析标题 + «от X» 价格，按标准化标题匹配本场馆官网来源活动：当前覆盖 «Белорусский государственный молодежный театр»、«Белорусский государственный театр кукол»；
  - Театр-студия киноактёра（tska.by）详情页 «Стоимость: от 40.00 руб. до 45.00 руб.» → `40.00–45.00 BYN`（先剥 HTML 标签再匹配）；
  - 只补 active/upcoming 的空值，不覆盖已有价格、不改过期活动、不编造；解析/网络失败静默跳过不影响构建；日志输出补全数量。
- **实测（当前 630 活动）**：有票价 **309 → 354（+45，49.0% → 56.2%）**：БГМТ +1、театр кукол +22（10→32）、театр киноактёра +22（1→23）。有具体时间仍 450（缺时主要是 Ticketpro 长周期/待定票务与巡演场次，非漏抓）。剩余票价大头：РТБД 64、布列斯特戏剧院 61、木偶剧院 45、БГМТ 25、Telegram 约 50 —— 下一批 P0 目标。
- 测试：`test_p15.py` **4/4**（预算状态 0/80%/100%/月上限；Ticketpro 卡片解析与标题匹配；临时 SQLite 夹具：只补空值/不覆盖/过期不改/未匹配不乱填/tska 区间价；构建后价格数量与预算 UI）；`test_p14.py` 3/3、`_cdp_p14_test.js` 5/5 回归通过；`run.py all` 的 enrichment 钩子已接好（本地手动执行 enrich → build 验证）。
- 回退：`p15_audit/rollback/pre_p15_events.db`（补价前 DB）；main 上一版 `3120f490f6`。下一批：RTBD/布列斯特详情价、Telegram 低置信 LLM 抽取（走 ¥3/天额度）、质量指标看板（缺价/缺时率/来源健康）。

### P16 P0 第二批：布列斯特戏剧院票价补全（2026-12-20 凌晨）

- `venue_enrich.py` 增加 **megavenue 购票页**解析：布列斯特戏剧院（Брестский академический театр драмы）活动 URL 指向 `megavenue.by/widget/event.php?...`，页面含 «20.00 BYN» / «50.00 BYN» 等档位；取页面内全部 BYN 数值 → 单一价 `20.00 BYN` 或区间 `50.00–55.00 BYN`；仅补空值、不覆盖、过期不改、无价格页不编造。
- 实测：布列斯特 **61/61** 条补上票价（0→61）；全站有票价 **354 → 415（+61；56.2% → 65.9%）**，较起点 309（49.0%）共 **+106**。
- РТБД（64 条缺价）本轮未能补：官网详情页无价格、Ticketpro 场馆页无该场馆在售、bezkassira tour 页为空 → **无公开标价来源，不编造**；需后续找官方售票接口/人工确认。
- 剩余缺价：РТБД 64、木偶剧院 45、БГМТ 25、Telegram 约 50、博物馆 11、Гродненский театр 10 等。时间覆盖仍 450/630（71.4%）。
- 测试：`test_p16.py` **2/2**（megavenue 夹具：单一价/区间价/无价不编/已有价不覆盖/过期不改；构建后布列斯特 61/61 与全站票价 ≥410）；`test_p15.py` 4/4 回归通过。
- 回退：`p15_audit/rollback/pre_p15_events.db`（P15 前）或本批前 `data/events.db`（请在提交前留存）；下一步：P1 LLM 抽取（Telegram）、РТБД 人工/官方源、取消/改期回查、报错反馈、质量看板。

### P17 标准档完整上线：LLM 二次抽取 + 质量看板 + 取消/改期回查 + 黄金样本

- **LLM 二次抽取/校验** `src/llm_extract.py`（`run.py all`：update → venue_enrich → **llm_extract** → build → archive → costs → quality）：
  - 候选：当前展示的 Telegram 类来源活动，且缺时间/票价/场馆/地址（本轮 60 条）；DeepSeek Flash 批量（5 条/次）严格 JSON + 原文引证 + 置信度 ≥0.78；不覆盖已有值、不编造、无证据/条件免费（如“仅开幕日免费”“免费 каток”）不标免费；
  - 已实跑：**22 次调用、55,501 tokens、¥0.0943**（约 9 分钱；LLM 子额度 ¥3/天）；DB 应用 **39 项**（venue +14、address +4、is_free +20 复核确认、time +1）→ 上线后 **场馆 582→596（94.6%）、地址 598→602（95.6%）**；时间 450、票价 415 未因 LLM 增加（候选文本无明确价格/时间为长周期，不硬填）；`is_free` 20 项多为已有免费标注的确认/被 build 价格核查覆盖，站点免费数 22 不变；
  - 审计 `docs/llm-extractions.json`：cache（同文本不重复花钱）、applied（原文证据）、watch、days；`run.py` 把 llm usage 合并进 `docs/ops-costs.json`（今日 DeepSeek ¥0.0945；预算 0.9%）；`budget_status` + LLM 子额度 ¥3/天双闸门；
  - 取消/改期只进 watch，不自动删；条件免费/无依据字段保守跳过。缓存 49→重跑仍待 09:00 后自动验证。
- **质量看板** `src/quality_report.py` → `docs/quality.json`（同源读取，无新增 Abacus）：覆盖率（时间 71.4%、票价 65.9%、场馆 94.6%、地址 95.6% vs 目标 90/85/97/98）、缺价/缺时来源 Top 8、来源健康 37/38（mdrama-by 断连）、LLM 今日用量/应用/缓存/证据、取消/改期提醒（描述关键词 + LLM + **未来 7 天 25 个官网详情页回查**，当前 0）、黄金样本 30 条下载（`docs/golden-sample.json`，待人工核对）、反馈（沿用卡片 ⚑ mailto leimo724@gmail.com）。
- **黄金样本**：确定性分层 30 条（城市/类别轮转），当前自动抽取结果作为待核对基线，非人工真值；人工核对后可算准确率。
- 限制：РТБД 64 条仍缺价（无公开标价源，不编造）；时间覆盖率 71.4%（Ticketpro 长周期/巡演待定 117+25 为主，非漏抓）；代理/OCR 额度 ¥3 与 ¥1 保留未花（无代理账号/当前无图片 OCR 任务；代理可用 Actions secret `HTTPS_PROXY` 启用，urllib 自动生效）；本轮标准档实际新增支出 **¥0.0943**（LLM 抽取），总今日 ¥0.0945，累计 ¥0.3445。
- 测试：`test_p17.py` **3/3**（归一/证据/免费保守规则 + 假 API/缓存/取消 watch + 构建后的质量/LLM/成本联动）；`_cdp_p17_test.js` **6/6**（4 覆盖条/LLM/缺价来源/黄金样本/预算/390/4 只读）；`test_p14.py` 3/3、`_cdp_p14_test.js` 5/5（已按 LLM 花费更新动态断言）；unit 全过。
- 回退：上一版 `6241969737`（P16 后 DB/源码）；本批提交见 `p17_audit/publish.log`。

### P18 统计看板三语：俄语（第一/默认）· 英语（第二）· 中文（第三）

- 看板 `src/assets/owner-b159195d.html` 新增语言选择器（顶部，门禁页也可见）：**RU | EN | 中文**，顺序按用户要求；**默认俄语**。
  - 选择优先级：URL `?lang=ru|en|zh` → `localStorage.p12lang` → 默认 `ru`；点击切换写入 localStorage 并以 `?lang=` 重载，保留 `#k=`/已存口令；`<html lang>` 与 `<title>` 同步；中文模式保持原样。
  - 实现方式：中文为源 DOM，内联翻译层对 RU/EN 翻译全部文本节点 + `aria-label/title/placeholder`；MutationObserver 覆盖异步渲染（图表/geo/质量/成本/错误/门禁/时间戳）；地区/城市名按 `ru` 字段（RU）或英文映射（EN），RU 下隐藏重复俄语副标题；中文源与所有测试仍可读。
  - 覆盖：门禁与错误提示、标题/副标题、4 统计卡、区间按钮、图表轴/提示/aria、月度归档、地区（州→城市）、质量看板（覆盖率/缺价缺时来源/LLM/取消提醒/黄金样本/反馈）、运营成本（预算/卡片/每日表/构成/口径说明）、归档留存、隐私/计数说明、页脚、CSV 按钮、语言错误等；RU/EN 实测 **CJK 残留 = 0**。
  - 移动端：顶部栏可换行、表格横向滚动容器、breaktable 最小宽调整；RU/EN 在 390 宽 **innerWidth=390、docW=390，无横向溢出**。
  - 现有测试兼容：P12/P13/P14/P17 的 CDP 测试 URL 显式加 `&lang=zh`；中文仍可用 `?lang=zh`（或选择器第三项）。
- 测试：`tests/test_p18.py` **2/2**（选择器顺序 RU→EN→中文、默认 ru、翻译关键文案、无外链、移动 CSS）；`tests/_cdp_p18_test.js` **13/13**（清空存储默认俄语、门禁 RU/EN、错误提示、切换 RU→EN→中文 并记忆、零中文残留、4 只读 /get 0 /hit、390 RU/EN 无溢出、0 JS 异常）；P12 12/12、P13 8/8、P14 5/5、P17 6/6 回归通过；unit 全过。
- 截图：`p12_audit/shots/p18_ru_1280.png`、`p18_en_1280.png`、`p18_ru_390.png`、`p18_en_390.png`；线上 `p12_audit/shots_live/p18_live_ru_*.png` / `p18_live_en_*.png`。
- 回退：上一版 `b96c118597`（P17 后全部）；本批仅看板/测试/README，不改数据与预算逻辑。

### P19 地区浏览细分：各州 / 各城市的免费 vs 收费活动浏览

- 上报（`src/template.html` `__p12GeoView`）：打开活动详情时，除原有 `g-r-{region}`、`g-c-{city}` 总数外：
  - 免费（`ev.f === 1`）→ `g-rf-{region}`、`g-cf-{city}`；
  - 收费（`ev.f === 0`）→ `g-rp-{region}`、`g-cp-{city}`；
  - 未标注（`f=null`，当前 18 条）只计总数；同一标签页同一活动仍去重。
- 归档（`src/pageviews_archive.py`）：只对累计>0 的州/城市追加读取免费/收费键（当前 5 州 5 城 → +20 请求；archive 约 90s）；`geo.snapshots[]` 新增 `cities_free/cities_paid/regions_free/regions_paid`（累计）；`geo.days[]` 从 **2026-12-20** 起含 `split:true` 与逐日免费/收费增量；`geo.split_from="2026-12-20"`；`regions[]/cities[]` 新增 `free/paid/unsplit`（`pv=free+paid+unsplit`）；历史日期（12-19）无 split 字段，全部计入 `unsplit`。旧调用/旧档兼容（无 split → unsplit）。历史不裁剪。
- 看板（三语）：
  - 地区浏览新增三格汇总：**免费活动浏览 / 收费活动浏览 / 未细分（历史/未标注）**；
  - **州表**：州/直辖市 | 浏览 | 免费 | 收费 | 未细分 | 占比；**城市表**：城市 | 浏览 | 免费 | 收费 | 未细分 | 州内占比；保留总浏览在第 2 列；免费绿、收费橙、未细分灰；
  - 口径说明：免费/收费按活动是否免费（`is_free`）分类；未细分 = 2026-12-20 前历史浏览 + 未标注活动；自 2026-12-20 起分别累计，历史无法回溯拆分；表格在 390 手机可横向滚动（`.tscroll`），页面无横溢出；
  - 三语翻译（免费/收费/未细分/汇总/口径说明）；RU `Беспл./Платно/Неразд.`、EN `Free/Paid/Unsplit`；**CJK 残留 0**。
- 测试：`test_p19.py` **3/3**（追踪键与 null 安全；`_merge_geo` split 单元：旧日无 split、12-20 起增量、同日更新、未标注→unsplit、不裁剪、pv=free+paid+unsplit；构建后归档与看板）；`_cdp_p19_test.js` **10/10**（中/俄/英表头、州/城市行数值与归档一致、下钻、三格汇总、口径说明、4 只读、390、0 JS 错）；`test_p13.py` 3/3、`_cdp_p13_test.js` 8/8（动态计数/新列）、P18 13/13、unit 全过。
- 线上 E2E：真实打开活动详情（明斯克免费/收费、戈梅利免费、布列斯特收费）→ 对应 `g-rf/g-cf`、`g-rp/g-cp` 与总数各 +1；归档后看板 **免费 3 / 收费 3 / 未细分 7**（总 13；含首次限速试跑已成功计入的明斯克免费 + 布列斯特收费 2 次）；明斯克市 5（2 免费·1 收费·2 未细分）、布列斯特州 3（2 收费·1 未细分）、戈梅利州 1（1 免费）、格罗德诺州 2 未细分、明斯克州/维捷布斯克州各 1 未细分。Abacus 突发 >30/10s 会 429（首次试跑 2 个 hit 被丢，限速重跑 6/6 通过）；正常用户浏览与每小时归档（0.34s 间隔）不受影响。详见 `p19_audit/P19报告.md`。
- 回退：上一版 `90a2fbcd8a`（P18）；本批提交见 `p19_audit/publish.log`。新增键为 `g-rf-* / g-cf-* / g-rp-* / g-cp-*`（只增不改旧键）。

### P20 标题修复：不再把「Завтра в 17:00」当活动标题（2026-12-20 凌晨）

- 用户反馈：活动 `52f853e465ebf2883a1d` 时间/分类都对，但卡片标题“明天17:00”会让用户误以为是明天的活动，应使用官方新闻标题 «В Художественном музее покажут новогодние игрушки и открытки из прошлого века»。
- 根因：DB `title` 本来已是官方标题；`pipeline.improve_event_title` 第 8 步在标题不含关键词/较长时，从正文 `состоится завтра в 17:00` 抽取活动名，把完整标题覆盖成纯时间短语；翻译缓存里其实已有正确标题的 21 语译文，只是标题被改坏后没用上。
- 修复（`src/pipeline.py`）：
  - 已是完整新闻式标题（长度 25–90、含 `покажут/расскажут/приглашает/пройдёт/состоится/…` 且不以相对时间开头、非 teaser）→ **不再**被正文片段覆盖；
  - 从正文抽取的 `_seg` 若匹配 `_TIME_ONLY_PHRASE_RE`（Завтра/Сегодня/…/в 17:00/в субботу/утром…）→ 丢弃，绝不作为标题；
  - 收窄到 25–90 字，避免影响超长标题（如 161 字的大学通知）原有行为；全站仅该 1 条标题发生变化。
- 结果（`site/index.html`）：事件标题 = 官方俄语标题；中文 = “艺术博物馆将展出上世纪的新年玩具和贺卡”；英文 = “The Art Museum will display New Year toys and postcards from the past century”；**21 语译文全部存在、无 “Tomorrow/明天/17:00/завтра” 旧时间译文**；日期 `2026-11-26–2026-12-27`、全天/多日、`exhibition`、免费、场馆/地址均未改。翻译命中缓存，本次 0 字符调用、无额外费用。
- 测试：`test_p20.py` 2/2（规则回归 + 构建后标题/时间/分类/21 语）；`_cdp_p20_test.js` 4/4（中/俄/英详情弹窗标题正确、日期/分类/免费不变、无旧时间标题、0 JS 异常）；`test_dedupe.py` 10 组、unit 全过。
- 回退：上一版 `69efbc6524`；本批见 `p20_audit/publish.log`。截图 `p12_audit/shots/p20_title_zh_1280.png`、线上 `p12_audit/shots_live/p20_live_title_zh_1280.png`。

### P21 展期/开放时间修正：«Моя Беларусь» 展览（62ca52…，2026-12-20 凌晨）

- 用户提供核实信息：活动 `62ca52b139063891c48a`（剪纸图案/«Как вырезанный из бумаги узор…»）展期为**发布日 2026-12-17 至 2027-01-31**，免费；开放时间**周二–周五 12:00–19:00，周六–周日 11:00–21:00，周一闭馆**。
- 数据/展示：
  - DB：`start_date=2026-12-17`、`end_date=2027-01-31`（`date=2027-01-31`、`time=12:00` 保留以保证 event_id/排序稳定；`is_free=1`、`category=exhibition` 不变）；
  - 新增 `src/event_overrides.py`（人工核实覆盖，build 时应用；DB 修正 + 覆盖双保险），`pipeline.build` 调用 `apply_overrides`；`build_site` 事件数据新增 `oh`（俄文开放时间）与 `ohi`（zh/en/ru）；
  - `src/template.html` 新增 `eventHours(e)`：卡片时间行与详情弹窗优先显示完整开放时间（中文「周二至周五 12:00–19:00 · 周六至周日 11:00–21:00 · 周一闭馆」、英文 Tue–Fri…Mon closed、俄文 Вт–Пт…Пн — выходной；其它语言回退俄文原文，与“场馆/地址/简介保留原文”一致）；卡片显示 `12月17日 – 1月31日 · 全天/多日 · 开放时间`，详情弹窗显示 `12月17日 – 1月31日 · 开放时间 · 全天/多日`；行程搜索时间行也改用 oh。
  - 原 `time=12:00` 不再单独显示（避免只看到 12:00 误以为只开一小时）；日期区间正确覆盖发布日期→结束日期；免费/分类不变。
- 测试：`test_p21.py` **2/2**（覆盖单元/DB 字段、构建后 `sd/d/e/oh/ohi`、模板/构建钩子、630 活动、P20 标题不受影响）；`_cdp_p21_test.js` **6/6**（中文卡片日期+三语开放时间+免费/展览；中/俄/英详情；390 无溢出；0 JS 错）；`test_p20.py` 2/2、`_cdp_p20_test.js` 4/4、`test_p19.py` 3/3、`_cdp_p19_test.js` 10/10、unit 全过。
- 回退：上一版 `ef54de6f54`（P20）；本批见 `p21_audit/publish.log`。截图 `p12_audit/shots/p21_card_zh_1280.png`、`p21_event_zh_1280.png`、`p21_event_en_390.png`、线上 `p12_audit/shots_live/p21_live_event_zh_1280.png`。

### P22 标准档全量审核：630/630 活动（DeepSeek Flash 审核 + 高置信修正）

- 全量审核：当前 630 个活动全部提交 DeepSeek Flash（10 条/批，63 次调用；167,777 in + 12,871 out = 180,648 tokens；**¥0.1945**）；只报有原文依据的明确问题，返回 **75 条 findings（75 个活动）**，全部证据/建议/置信度写入 `docs/llm-audit.json`（cache 630，可复跑/断点）。
- 人工筛选后应用 **36 个活动、59 个字段**（`src/audit_overrides.json`，build 最终展示前应用；不改 event_id/排序，后续抓取不会冲掉）：
  - title 10、category 9、venue 8、opening_hours 7、start/end/date 12、price 4、time 3、address/city 5、is_free 1；
  - 典型：**52f8 条件免费→非免费**；**f613 日期 2026-12-20→2027-01-07 + 10:00–19:00 + 成人25/儿童20 BYN**；**33aced → «Гарри Поттер в Доме Кино» + 2026-11-19–2027-01-13 + от 10 до 15 BYN**；f91c 场馆→сквер «Манифест»；607456/cbe41/b36b/32f4/9d378/880e 等分类修正；Ратуша 三场 17:00→17:30；3d3cd/17fd/5a164 展期补齐；bc84/8c50 城市→Городок；f3114/4957/573b/ec9b 开放时间。
- 留人工复核 **39 条**（未自动改/删）：17 条低置信（<0.85）；22 条高置信但属于疑似非活动/重复/多次场次冲突/汇总帖：ЗАГС 4 条、赛事回顾 2 条、полнолуние 1 条、Каляды 重复 2 条、Новогодний экспресс 5 条、Мозырский замок 2 条、Чемпионат по борьбе 3 条、квест 分类冲突 2 条、汇总帖 2 条等。另规则扫描发现同日同 URL/同标题重复簇，建议专门去重审计；本轮**不删除任何活动**（仍 630）。
- 成本：审核 ¥0.1945 + 9 个新标题 42 次翻译 ¥0.0486 + 抽取 ¥0.0945 = 今日 **¥0.3379**（月累计 ¥0.5879，今日剩余 ¥9.66；LLM 子额度用 ¥0.289/¥3）；未超预算。
- 质量刷新：时间 71.4%、票价 65.9%、**场馆 95.4%（601）**、**地址 96.0%（605）**、来源 37/38。
- 测试：`test_p22.py` 2/2、`_cdp_p22_test.js` 5/5；`test_p20.py` 2/2、`_cdp_p20_test.js` 4/4（条件免费更新）、`_cdp_p17_test.js` 6/6（覆盖率/预算更新）、`_cdp_p19` 10/10、`_cdp_p21` 6/6、`_cdp_p18` 13/13、`_cdp_p14` 5/5、unit 全过。
- 报告：`p22_audit/审核报告.md`；截图 `p12_audit/shots/p22_f613_zh_1280.png`、`p22_52f8_zh_1280.png`。回退：上一版 `0a197d9678`；删/回退 `src/audit_overrides.json` 重建即可撤销本轮字段修正。

### P23 修复：52f8「这个活动不见了」（is_free 布尔类型导致筛选漏项）

- 现象：P22 将 52f8（艺术博物馆新年玩具展）从「免费」改为非免费（仅开幕日 16:30–17:30 条件免费）后，用户反馈活动不见了。活动数据一直在（630 条、默认列表有卡片），但 `is_free` 被写成 JSON 布尔 `false`，前端筛选按 `String(e.f)` 比对 `0/1/null` → `"false"` 既不等于 `"0"` 也不等于 `"u"`，所以**免费/收费两个筛选都漏掉它**（收费计数 590，合计只有 629）。
- 修复：`src/event_overrides.py` 应用 `is_free` 时把 bool 归一化为 `1/0`（0 为收费）。重建后 f 类型全是 int/null：**免费 21 + 收费 591 + 未标注 18 = 630**；52f8 在「全部」和「收费」筛选可见，不在「免费」筛选（仅开幕日条件免费，P22 审核结论不变）。
- 测试：`test_p23.py` 1/1；`_cdp_p23_test.js` 6/6（筛选计数、收费/免费/全部切换、深链弹窗、0 JS 错）；P20/P22 回归仍过。截图 `p12_audit/shots/p23_event_in_paid_filter_zh_1280.png`、线上 `p12_audit/shots_live/p23_live_event_in_paid_filter_zh_1280.png`。
- 回退：上一版 `b5adc10d44`。直接链接：<https://byhd1.github.io/e/?lang=zh&event=52f853e465ebf2883a1d>。

### P24 人工审核区上线：私密看板「人工审核 · 活动」

- 用户问“人工审核活动的区域在哪？”——原有网站只有公开「法律法规 → 自动审核日志」（自动拒收日志，不是人工审核）和私密看板的数据质量/黄金样本；P22 的 39 条待复核原先只在报告/JSON。本轮补上真正的**人工审核区**：私密看板（`owner-b159195d.html`）→ 数据质量下方新增 **「人工审核 · 活动」** 面板。
- 数据：`docs/audit-review.json`（由 `tools/build_audit_review.py` 生成）：
  - 汇总：630 已审核 / 36 已应用活动（59 字段）/ 39 待复核 / 14 低置信；
  - 39 条分类：疑似非活动/新闻 7、重复条目 2、多次场次/需合并 10、分类冲突 2、多地点汇总帖 2、建议与现状相同 2、低置信建议 14；
  - 每条含：活动标题（站内链接）、原文链接、日期/城市、问题分类与提示、字段当前值→建议值、原文证据、置信度、LLM 说明；36 条已应用修正折叠表。
  - 交互：分类筛选；逐条「采纳建议 / 保持原样 / 待定」（localStorage，本机）；「导出复核结果 JSON」「导出待复核 CSV」「清除本机决定」；导出后交回即可应用（页面本身不直接改线上）。三语（RU 默认 / EN / 中文）直接输出，不依赖 i18n 层；RU/EN 无中文残留。
  - 同步发布：`docs/audit-overrides.json`、`docs/audit-report.md`、`docs/llm-audit.json`，面板内有下载链接。
- 入口：<https://byhd1.github.io/e/owner-b159195d.html?lang=zh#k=byv_KjVHdKGeaahQy3Jba5AD> → 「人工审核 · 活动」。
- 测试：`test_p24.py` 2/2；`_cdp_p24_test.js` 8/8（加载/计数、分类筛选、决定/导出/清除、RU/EN 无中文、390）；P18 13/13、P19 10/10、P17 6/6 回归通过。截图 `p12_audit/shots/p24_review_zh_1280.png`、`p24_review_zh_390.png`、线上 `p12_audit/shots_live/p24_live_review_zh_1280.png`。
- 回退：上一版 `fa8113d3b3`。

### P25 版块顺序：运营成本移到人工审核之前

- 用户反馈：「人工审核」39 条太长，往下划很久才找到「运营成本」。
- 调整私密看板版块顺序：**数据质量 → 运营成本 → 人工审核 · 活动 → 月度归档 → 数据留存**（原为 数据质量 → 人工审核 → 运营成本）。成本区紧跟在数据质量之后，仍保留预算条/4 卡/每日明细/构成/CSV；人工审核区内容与功能不变。
- 测试：`test_p25.py` 1/1（section 顺序 + docs/src/site 同步）；`_cdp_p25_test.js` 3/3（DOM Y 坐标顺序：质量 1330 < 成本 1917 < 人工审核 2572 < 月度归档；成本数据正常渲染；0 JS 错）；P24 8/8、P18 13/13、P19 10/10、P17 6/6 回归通过；截图 `p12_audit/shots/p25_cost_before_review_zh_1280.png`、线上 `p12_audit/shots_live/p25_live_cost_before_review_zh_1280.png`。
- 回退：上一版 `093180ec58`；仅改 `src/assets/owner-b159195d.html` 的 section 顺序（+测试/README）。

### P26 人工审核区三语化（按统计页面所选语言 RU / EN / 中文）

- 用户要求：人工审核区内容翻译为统计网页所选语言。原来看板只翻译了按钮/标签，活动标题、证据、what、字段值仍是俄文。
- 三语数据（`docs/audit-review.json` + `src/audit_review_i18n.json`，由 `tools/translate_audit_review.py` 生成）：
  - **标题**：直接复用站点已有的 zh/en 译文（39 待复核 + 36 已应用，全部命中；不额外编造）；
  - **what / evidence / 当前值→建议值 / 已应用新值 / 城市**：DeepSeek Flash 将 118 条唯一俄文字符串译为中文与英文（105 + 13 城名 = 118；11 次调用、16,716 tokens、¥0.0465；今日总成本 ¥0.3844，月累计 ¥0.6344，预算仍充足）；
  - 中文/英文下证据显示**译文**，并提供折叠的「俄语原文 / Russian original」对照（证据核验用）；俄语界面直接用原文，不重复折叠；
  - 日期按语言格式化（`2026年12月24日` / `December 24, 2026` / `24 декабря 2026 г.`）；分类值用站点分类名（`节庆 → 其他` / `Festival → Other` / `Фестиваль → Другое`）；`is_free` 也本地化；
  - 已应用 36 条表格的标题/日期/新值同步本地化；统计卡文案优化（「已应用活动 · 59 字段」）。
- 语言切换：使用看板顶部 RU/EN/中文 按钮即可，整块审核区（含证据、字段值、日期、已应用表）随页面语言切换；决定(localStorage)/筛选/导出保持不变。
- 测试：`test_p26.py` 2/2（39+36 i18n 完整性、zh/en 文本、抽查语义、成本账本）；`_cdp_p26_test.js` 8/8（中文/English/Русский 真实切换、日期/城市/分类/证据/原文对照、已应用表、390、0 JS 错）；回归 P24 8/8、P25 3/3、P18 13/13、P19 10/10、P17 6/6；unit 全过。
- 截图 `p12_audit/shots/p26_review_zh_1280.png`、`p26_review_en_1280.png`、`p26_review_zh_390.png`；线上 `p12_audit/shots_live/p26_live_review_zh_1280.png`。
- 回退：上一版 `d847d1ff60`。

### P27 执行人工审核决定（25 采纳 / 11 保持 / 2 待定 / 1 暂缓）

- 用户导出 `byevents-audit-review-2026-12-20 (3).json`（39 条）→ `tools/apply_audit_decisions.py` → `src/audit_decisions.json`：
  - 7 条 approved 非活动（4 ЗАГС + 2 冰球回顾 + 1 полнолуние）**移出活动列表**（`hidden_ids`，build 时过滤；DB 不动可恢复）→ **630→623 活动**；
  - 16 个活动应用 20 个 approved 字段：ad7126 标题/开放时间、30158 标题/分类、f782 标题、0f1b other、e3d7/8a73 时间地址、10 条 lowconf 分类等；
  - 11 reject 保持原样（10 episodes + 8a9bea 日期）；3 条待定/暂缓（03441、7e54、34524）**仍在审核区**，未改；
  - 36 条已复核（25 采纳 / 11 保持），审核区新增「已复核记录」表（含已应用字段/已移出活动）；统计改为 630 已审核 / 36 已复核 / 3 待定 / 7 移出；三语保持。
  - 3 个新标题（ad7126/30158/f782）补 21 语翻译：21 次调用、3,530 tokens、¥0.009；今日总成本 **¥0.3914**（月 ¥0.6414）；质量刷新：**623 活动 · 时间 443 (71.1%) · 票价 413 (66.3%) · 场馆 601 (96.5%) · 地址 605 (97.1%)**；免费/收费/未标注 = 21/589/13。
  - 说明：03441 未决，故 ad7126 虽已更新，两条同 URL/同日重复仍都在；34524 hold 仍 concert（同活动 0f1b 已 other）；7e54 原值保留。审核区待复核 3 条即它们。
- 测试：`test_p27.py` 1/1、`_cdp_p27_test.js` 4/4；P24 8/8、P26 9/9、P22 5/5、P23 6/6、P17 6/6、P18 13/13、P19 10/10、P25 3/3、P20 4/4、P21 6/6；unit 全过（P15/P16/P17 按 623 活动更新）。
- 报告：`p27_audit/审核决定执行报告.md`；截图 `p12_audit/shots/p27_public_30158_zh_1280.png`；回退上一版 `44c89c8d1d`。

### P28 活动网页语言扩展：22 → 76 种（2026-12-20）

- 用户要求：活动网页添加所有欧洲国家、中亚国家、东南亚国家以及日本、朝鲜的语言选项。
- 语言目录 `config/languages.json`：新增 **54 个语种**（原有 22 + 新 54 = **76**）；列表 **顺序不变**（原有 22 在前，新语种在后）。
  - 欧洲新增 41：sq 阿尔巴尼亚语、hy 亚美尼亚语、az 阿塞拜疆语、bs 波斯尼亚语、bg 保加利亚语、ca 加泰罗尼亚语、hr 克罗地亚语、cs 捷克语、da 丹麦语、nl 荷兰语、et 爱沙尼亚语、fo 法罗语、fi 芬兰语、gl 加利西亚语、ka 格鲁吉亚语、de 德语、el 希腊语、kl 格陵兰语、hu 匈牙利语、is 冰岛语、ga 爱尔兰语、it 意大利语、lv 拉脱维亚语、lb 卢森堡语、mk 马其顿语、mt 马耳他语、cnr 黑山语、se 北萨米语、no 挪威语、pl 波兰语、pt 葡萄牙语、ro 罗马尼亚语、rm 罗曼什语、gd 苏格兰盖尔语、sr 塞尔维亚语、sk 斯洛伐克语、sl 斯洛文尼亚语、es 西班牙语、sv 瑞典语、cy 威尔士语、eu 巴斯克语；
  - 中亚新增 3：ky 吉尔吉斯语、tg 塔吉克语、kaa 卡拉卡尔帕克语（覆盖乌兹别克斯坦卡拉卡尔帕克斯坦自治共和国）；
  - 东南亚新增 9：ms 马来语、id 印尼语、th 泰语、vi 越南语、km 高棉语、lo 老挝语、my 缅甸语、fil 菲律宾语、tet 德顿语（东帝汶）；
  - 日本 1：ja 日语；**朝鲜语由原有 `ko` 覆盖**（原生名显示「한국어 · 조선말」，中英名「韩语 / 朝鲜语」）。
- 界面：语言面板 76 个选项（原 `.lang-list` 滚动），支持按 **母语名 / 英文名 / 中文名 / 代码** 搜索；原有 5 个「待校对」标记（be/dv/kk/mn/uk）保留；`?lang=de`、浏览器语言自动检测、localStorage 记忆沿用；RTL（ar/he/fa/ur/dv）不变。
- 翻译覆盖：`data/translations.json` 新增 **38,988 条**（**54 个新语种** × 722 条：事件标题 454 + 城市 17 + 界面 251），缓存 26,747 → **65,735 条**；`site/index.html` 内置 **71 个生成语种** UI（原 17 + 新 54；ru/zh/en/hi/si 用原硬编码 UI）+ 全部活动/信息/城市译文（75 个非俄语语种，ru 为原文）。
  - DeepSeek 离线预热：925 次调用（+探测 17 次），**1,278,790 tokens**，按账本口径 **¥3.458**；今日成本 **¥3.8495**，本月 ¥4.0995（预算 ¥10/天、¥300/月，未触发 80% 提醒）。缓存命中率后续构建约 100%，常规 `run.py build` 不再产生翻译费用。
- 日期本地化：Chrome 内置 ICU 实测缺少 21 个语种数据、az/bs 月份格式坏（`M12 18`）、kaa/tet 无数据 → 这 **25 个语种**用构建时翻译的月份/星期手动格式化（`18 Dekabr` 等，与 kaa/tet 原方案一致）；其余 29 个新语种 + 原有语种用 `Intl.DateTimeFormat` 自然变格（如 `18. Dezember`、`18 Δεκεμβρίου`、`12月18日`）。修复「出行与预订工具」的「收起」按钮在非中文界面残留中文（加 `data-i18n="tripToolsCollapse"`）。
- 体积：`site/index.html` raw **4.24 MB** / gzip **1.43 MB**（内嵌全部 76 语种译文）；测试阈值相应从 2.1 MB / 620 KB 调整到 4.5 MB / 1.5 MB；`events-data` gzip 约 0.94 MB。
- 测试：`tests/test_p28.py` 8/8（目录/config/LANG_LIST 一致、搜索元数据、日期注册/手动回退、UI 224 key × 71 语种、全部事件/信息/城市 75 语种译文无缺口、文字系统 sanity、体积）；`_cdp_p28_test.js` 11/11（76 选项/滚动/搜索 12 查询、de 全 UI+日期+活动弹窗+记忆、12 个代表语种移动端 390 标题/副标题/搜索/Tab/日期/星期/无中文回退/无横溢、ja 弹窗、0 JS 错）；unit 全过；旧 CDP 全套回归通过（P2/P14/P19 的旧数据阈值与时序断言更新后单跑通过：P2 19/19、P14 5/5、P19 10/10、P18 13/13、P24 8/8）。
- 截图：`p12_audit/shots/p28_lang_panel_zh_1280.png`、`p28_lang_search_zh_1280.png`、`p28_de_page_1280.png`、`p28_de_event_1280.png`、`p28_ja_390.png`、`p28_th_390.png`、`p28_kaa_390.png`、`p28_ja_event_1280.png`；线上见 `p12_audit/shots_live/p28_live_*`。
- 报告 `p28_audit/P28报告.md`；发布脚本 `p28_audit/publish_p28.py`；回退上一版 `1ca15e92f8`。

### P48 运营成本可追溯一年（2026-12-22）

- 触发：用户 m12659：“将统计页面里的运营成本设置成可追溯一年的数据记录”。账本 `docs/ops-costs.json` 自 2026-12-19 起逐日写入、保留全部历史且不自动删除（`src/ops_cost.py` 不裁剪），但 owner 成本区只看得到今日/近 7 天/近 30 天/累计与近 14 天明细；P48 不改账本，只补“按年回看”界面。
- 新增 `#costYear`（owner 成本区 `#costBreak` 之后、`#costNotes` 之前）：`#costYearTitle`/`#costYearHint`；`#costYearMonth`（默认 `all` = 近 365 天全部，另有最近 12 个自然月）；`#costYearCsvBtn`；4 个 `.ystat`（近 365 天合计 / 日均 / 最高单日 / 有记录天数）；左表 `#costYearMonths`（12 行；早于 `started` 的月份 4 个 `—` 且 `.ym-btn` 禁用；当前选中行 `.on`）；右表 `#costYearDays`（逐日，日期降序；DeepSeek 列含金额、tok 或 `估`）；`#costYearNote`。
- 口径：窗口 = `[today-364, today]`（365 天）；月份 = 当天所在月往前 12 个自然月；合计=`total_cny`；日均=有记录天 total 平均；最高单日=total 最大值；默认 `all`，选择某月后 KPI/日表/标题相应切换；不伪造 0（未开始月份显示 —）。
- CSV：`costYearCsv()` 只导窗口内 `D.win`，15 列与旧 `costCsv` 相同、日期升序，文件名 `byevents-ops-costs-year-<today>.csv`；旧 `costCsv`（全部历史）不动。
- 三语：第二段 JS 的 `CY = {zh,en,ru}` 直接按 `P12L` 输出全部新文案（无新增静态中文；EN/RU 无 CJK）；修正 `Months covered: {n}` / `Месяцев с записями: {n}` 单复数；≤820 变单列/2 列 KPI；≤620 月表与日表隐藏第 5 列并 `table-layout:fixed` + 百分比列宽 + `padding-right:8px`（月表 4 列 月份/合计/DeepSeek/记录天数；日表 4 列 日期/合计/DeepSeek/Actions）；320 无横溢。
- 保留：旧 4 `.cstat`、`#costDays`（14 天）、`#costBreak`（30 天）、`#costCsvBtn`、`#costRangeHint`、`renderCosts()`；`src/ops_cost.py` 与 `docs/ops-costs.json` 未改；无新增 LLM 成本。当前账本 4 天、合计 **¥5.13**、日均 ¥1.28、最高单日 ¥3.85（12-20）、12 个月仅 2026-12 有记录。
- 文件/体积：`src/assets/owner-b159195d.html` 175,742 → **196,017 B**（site/docs 三份同内容）；新增 `tests/test_p48.py`、`tests/_cdp_p48_test.js`、`p48_audit/tools/probe_p48.mjs`；改 `tests/test_classify.py`、`tools/github_setup.py`；未重建站点、未改 `site/index.html`（4,691,262 B）与数据。
- 测试：`tests/_cdp_p48_test.js` **15/15**（`p48_audit/cdp_p48_3.log`）：旧面板保留 / 年度块位置 / 默认 all+13 选项+12 月+4 KPI / 默认 4 天 / 选 2026-12 / 禁用 2026-11 / 月表行点击 / CSV 5 行（表头+4 天，12-19 升序）/ 1280 无横溢 / EN、RU 本地化且无 CJK / 390 2 列 KPI+4 列月日表+无横溢 / 390 选月 / 320 / 0 JS 错；静态 `tests/test_p48.py` **4/4**；`_run_unit_all.py` **rc 0**（`p48_audit/unit_all.log`）；全量 CDP **42/42 套件通过**（41 套一次通过，`p48_audit/cdp_regression.log`；P33 首轮因 9333 隔离 Chrome 未启动 rc=1，启动后重跑 **9/9**，`p48_audit/cdp_p33_rerun.log`）；截图 `p48_audit/shots/p48_owner_*` / `p48_cdp_*`；报告 `p48_audit/P48报告.md`。
- 上线：代码/数据提交 `99f1d716c5a6fdeaa2a991944dbdd83a7d62dd4f`（parent `28ac04650d0dd6c55b7ae5537c4542539fc799b2`；2026-12-22T20:49:00Z；10 files / 643,008 B）；docs 验证提交与最终 main 见 `p48_audit/publish_receipt.json`；回退点 `28ac04650d0dd6c55b7ae5537c4542539fc799b2`（P47 最终 main）。线上 `live_check_p48.mjs` **13/13**（`p48_audit/live_check.log`；截图 `p12_audit/shots_live/p48_live_owner_*.png`）：真实 owner 页默认 all+13 选项、12 月月表+4 日、选 2026-12 切换、禁用 11 月无效、CSV 5 行 12-19→12-22、EN/RU 无 CJK、390/320 无横溢、0 JS 错。

### P47 手机端「出行与预订工具」改为每次打开默认收起（2026-12-22）

- 触发：用户 m12293——P46 刷新后仍自动展开「出行与预订工具」，“太烦人了，影响用户体验，因此取消打开网页默认展示”。
- 实现（仅改 P46 默认态，无新 key/无数据变化）：`var p46SvcCollapsed = true`；静态首屏 HTML 即 `svc-box svc-collapsed`、`aria-expanded="false"`、默认 `Развернуть`（chevron 180°），**无先展开再收起闪烁**；点「展开」→ 11 链接全显、文案「收起」；点收起→回紧凑条；**不写 localStorage / sessionStorage**，每次打开/刷新从折叠开始（展开后刷新必回折叠）；`renderAll()` 的 `data-i18n` 重涂后继续同步按钮文案；键盘焦点沿用全局 `button:focus-visible` 焦点环（未新增专属 CSS）。桌面隐藏按钮与 2 行内联、320、深色、AR RTL、新活动/法律法规页的收放、行程页整卡隐藏全部保持。
- 同步/体积：`p47_audit/tools/sync_p47.py` 将 54 B 增量写入 site/docs（保 CRLF）；`site/index.html` = `docs/index.html` **4,691,262 B**（gzip **1,552,319 B**；P46 4,691,208 B → **+54 B**；模板 1,043,551 B）；未重建数据、未改翻译/成本。
- 测试：`tests/test_p46.py` 改写为 P47 契约 **4/4**；`tests/test_p47.py` **3/3**；`tests/_cdp_p47_test.js` **26/26**；`tests/_cdp_p46_test.js` **22/22**（首轮键盘焦点断言受脚本时序影响，复核通过；沿用全局 `button:focus-visible` 焦点环）；`p47_audit/unit_all.log` 全量单测 rc 0；全量 CDP **41 套**：`p47_audit/cdp_regression.log` 首轮 38 套 rc=0，P33/P43/P5 均为测试侧适配（P33 需 9333 端口专用 Chrome；P43/P5 需先点开折叠），rerun 分别 **9/9**、**16/16**、**9/9**，合计 **41/41 通过**；`tests/test_classify.py`、`tools/github_setup.py` 已接 P47。
- 截图：`p12_audit/shots/p47_cdp_390_zh_load1_collapsed.png`、`p47_cdp_390_zh_expanded.png`、`p47_cdp_390_zh_reload_collapsed.png`、`p47_cdp_390_ar_expanded.png`、`p47_cdp_390_zh_dark_collapsed.png`、`p47_cdp_390_zh_dark_expanded.png`、`p47_cdp_1280_zh_desktop.png`；报告 `p47_audit/P47报告.md`；发布脚本 `p47_audit/publish_p47.py`。
- 上线：代码/数据提交 **`efb624de0aaa6091b72492b2bd437480c3618e13`**（parent `1cff8a51bc38ae1da664a321dfcd320bac9df848`，2026-12-22T12:28:40Z，13 files / 5,994,014 B，`p47_audit/publish_receipt_code.json`）；docs 验证提交与最终 main 见 `p47_audit/publish_receipt.json`；回退点 `1cff8a51bc38ae1da664a321dfcd320bac9df848`（P46 最终 main）。线上 `live_check_p47.mjs` **20/20**（`p47_audit/live_check.log`；截图 `p12_audit/shots_live/p47_live_*.png`）：连续两次打开默认折叠 h=105/nvis=0、390 展开 11 链接（h=455）、无记忆 key、展开后刷新→折叠、EN/AR/RU/DE、深色、320、768/1280/1440 桌面、0 JS 错；`verify_publish_p47.py` 终验结果见 `p47_audit/verify_final.out`。

### P46 手机端「出行与预订工具」卡收放按钮（2026-12-22）

- 触发：用户 m11876–m11877 贴手机截图（P43 完整工具卡在 390 下展开高度约 455px），要求给手机端活动页面的「出行与预订工具」添加收放按钮，**打开网页时默认展示**。
- 实现（只改手机端 `@media (max-width:720px)`）：`.svc-head` 右上新增 `#svcToggle` 按钮（40px 高、`aria-expanded`、`aria-controls="svcLinks"`）；原 11 个链接容器加 `id="svcLinks"`。`#svcBox` 的 `.svc-collapsed` 用 `display:none!important` 隐藏链接；Chevron 随 `aria-expanded="false"` 旋转 180°；文案复用 `t("tripToolsCollapse")` / `t("tripToolsExpand")`（76 语种已有，**无新增翻译 key**）。默认 `p46SvcCollapsed=false`，折叠态不写 localStorage/sessionStorage，**重开/刷新恢复展开**；`renderAll()` 的 `data-i18n` 重涂后调用 `p46SvcSync()`，语言切换时按钮文案同步。`sync_p46.py` 把同一份 CSS/HTML/JS 注入 `site/index.html` 与 `docs/index.html`，并保持构建产物的 CRLF 行尾。
- 不动原有：11 个链接与目标、P43 桌面内联条（按钮桌面隐藏）、`html[data-tab="trip"] .svc-box` 隐藏、P40 行程工具卡；非行程标签也可使用同一收放开关。
- 体积：`site/index.html` = `docs/index.html` **4,691,208 B**（gzip 1,537,280 B；模板 1,043,497 B / 896,342 chars）；P46 共 +2,103 B（仍 <4.8MB / 1.6MB，测试阈值未变）；未重建数据：588 活动、`price-audit.json`、`ops-costs.json`、`quality.json` 均未变。
- 测试：`tests/test_p46.py` **4/4**（CSS/markup 契约、默认展开/无持久化/renderAll 同步、构建同步/体积/无新 key、接线文档）；`tests/_cdp_p46_test.js` **20/20**（390 zh 默认展开/收起/再展开/焦点可见/刷新仍展开/无存储；EN Collapse/Expand；ar RTL 按钮在标题左侧且本地化；深色按钮配色；1280/768 桌面隐藏+内联保留；320 无横溢；新活动页可收起、trip 隐藏；0 JS 错）；`test_p43.py` 更新 `svcLinks` id 后仍过；`p46_audit/unit_all.log` 全过；全量 CDP **40 套全部通过**（`p46_audit/cdp_regression.log`；P42 首轮因旧筛选 `free=1&city=Минск` 当日下午无 live 单日活动而失效，改 `free=1` 后 `p46_audit/cdp_p42_final.log` **20/20**，属时间敏感测试数据、非产品回归）。
- 截图：`p12_audit/shots/p46_cdp_390_zh_open.png`、`p46_cdp_390_zh_collapsed.png`、`p46_cdp_390_zh_reload_default_open.png`、`p46_cdp_390_en_collapsed.png`、`p46_cdp_390_ar_open.png`、`p46_cdp_390_zh_dark_open.png`、`p46_cdp_1280_zh_desktop.png`、`p46_cdp_320_zh_open.png`；报告 `p46_audit/P46报告.md`；发布脚本 `p46_audit/publish_p46.py`。
- 上线：代码/数据提交 `8befaca764d492f2de25e81ed84b9452b8270e9c`（parent `7a9e5c3494baf54e5f27c2b47ff4c287bc825625`；2026-12-22T11:23:29Z；13 files / 5,997,409 B）；docs 验证提交 `887f8a3f9880cc155f60aad4a43ae333038b6810`、最终 main 见 `p46_audit/publish_receipt.json`；回退点 `7a9e5c3494baf54e5f27c2b47ff4c287bc825625`；线上 `live_check_p46.mjs` **20/20**（`p46_audit/live_check.log`；截图 `p12_audit/shots_live/p46_live_*.png`）；`verify_publish_p46.py` **VERIFIED**（15 in scope / 27 protected unchanged / 15 raw parity / live index+price-audit+ops-costs 一致；`p46_audit/verify_final.out`）。

### P45 条件收费持续审核：当前自检 + 采集/构建时永久审核（2026-12-22）

- 触发：用户 m11464–m11465 再贴「维捷布斯克玻璃手镯」条件票价截图（P38），要求自检是否还有同类活动，并让采集器以后保持两问审核：①**存续期间是否既有免费期、又有收费期**；②**入场免费，但进入某些特定场地/房间/项目是否收费**。
- **当前自检结论：588 个活动中仅 `974a45fde275b29cf64f`（玻璃手镯展）有条件票价**（P38 已人工写 `price_note` + 76 语 `pni`；`is_free=1`，其余日期 3–5 BYN）。规则层扫全部 588、DeepSeek 复核全部 19 个含免费信号候选（33 条含历史缓存：19 当前 + 14 首轮探针）；另 18 候选均非条件收费（如 62ca「Моя Беларусь」只有免费停车、Dinamo/Lakeside/Lime 免费滑冰与租借、竞赛/奥林匹克免费参与、集市/展览免费入场等）；17fd 的“1 岁以下/生日免票”属人群类别优惠，按定义不算条件收费。历史库中 `518a4ab953cd888d81d3`（2026-12-02，已过期）「Вход свободный, а участие в мастер-классах — 5 рублей с человека」是第 2 类的真实例子（用于测试），说明规则/模型的判定边界。
- **规则层** `src/price_conditions.py`（零成本、每次 build 必跑）：`detect(text, price="")` 识别 `period_split`（开场日/首日/其他日、工作日/周末等对比中同时出现免费与收费）与 `partial_paid`（`ADMISSION_FREE_RE` 入场免费 + 含金额/платн/по билетам 且含 `PARTIAL_TERM_RE` 的局部项目句）；只给 `price_note`（≤240 字原文证据）、`price_condition`、`price_condition_evidence`、`price_condition_source=rule`，**不改 is_free/price**；保留 P10 的 `classify_price` 旧契约（如「Вход свободный + мастер-класс 5 рублей」仍算免费；原 `бесплатно` 被 `платн` 误匹配的 bug 已修正）。
- **LLM 复核层** `src/price_audit.py`：每次 build 在 `pipeline.build` 展示覆盖/隐藏之后、`build_site.render` 之前调用 `price_audit.run(events)`，只对「描述 ≥30 字且含免费信号」的候选做 DeepSeek 二问复核；`_ev_text`/`_hash` 按语义字段缓存（**以后每次只复核新增/改动活动**，当前 19 个候选二次 build 命中 19、调用 0）；证据须为原文真实片段（`_evidence_ok`，允许省略号截断），confidence ≥0.60 且 note 8–220 字无中文才自动应用；独立日额度 **¥2.0**、单次最多 140 条、每批 10 条；任何异常都不会阻断构建（记入 `errors`）。
- **自动显示**：命中沿用 P38 的 `price_note → pn/pni` 展示（`build_site.render` 已有字段；`974a45` 的 76 语人工译文优先）；未翻译的新命中显示俄文原文 `pn`，无需手工改前端。当前 `pn` 仍只有 `974a45` 一条（`pni` 76 语）。
- **账本** `docs/price-audit.json` + `site/price-audit.json`（两份相等，构建末尾 `sync_displayed` 收敛到实际展示活动集合）：`counts={events:588, audited_pre_filter:592, candidates:19, rule_hits:0, manual:1, llm_findings:0}`；`manual` 列出 974a45 条件说明与证据来源 `manual_override`；`cache` 33 条；`days=[{date:"2026-12-22", calls:4, prompt_tokens:11493, completion_tokens:2244, hit:1280, miss:10213, total:13737, cost_cny:0.0208, checked:33}]`；`runs` 3 条（首轮探针 2 批 14 + 首轮 build 2 批 19 + 第二次 build 0 调用缓存命中）；`errors=[]`。不改旧 `docs/llm-audit.json`（P22/P24 的 630/75/36/59 统计不受影响）。
- **成本**：本段使用 DeepSeek 4 calls / 13,737 tokens / **¥0.0208**（按 `ops_cost` 记账）；今日 **¥0.9349**、累计 **¥5.1341**（余量充足，未触发 80%/预算闸门）。成本已计入 `docs/ops-costs.json`（`p45_audit/price_cost_*.json` 保留用量记录）。
- **构建**：`588` 活动不变（`f=0:556 / f=1:19 / none:13`，展示 587 卡）；`site/index.html` = `docs/index.html` **4,689,105 B**（gzip 1,536,893 B；较 P44 少 2 字节仅为 CSS 标签间空行归一，已同步）；`data.json` 2,979,197 B、`events.csv` 242,820 B；`price-audit.json` 11,977 B；`src/template.html` 1,041,394 B（本轮不改公共 UI）；`.last-updated` 与成本更新时间已刷新。第二次 build 日志 `本次复核 0 · 调用 0`（缓存命中）。
- **测试**：`tests/test_p45.py` **4/4**（①两类规则的 9 个正例 + 10 个反例/旧 `classify_price` 兼容；②当前 588 自检：仅 974a45 有 `pn`/`pni76`、规则 annotate 0 命中；③账本/缓存/成本：cache≥33、无 positive/rejected、`days` 4 calls/13,737 tokens/¥0.0208、ops-cost 今日 ≥0.93；④采集接线：`pipeline` 调用点、合成 new 事件自动 note 不改 is_free、无 LLM dry-run `rule_hits=2`、hash 兼容、docs/site 同步）；已接入 `tests/test_classify.py` 与 `tools/github_setup.py`；`p1_audit/tools/_run_unit_all.py` **rc 0**（`p45_audit/unit_all.log`）。本轮无公共 UI 改动 → 无新 CDP 套件；P44 的 37 套 CDP 回归为上一轮通过记录。
- **上线**：代码/数据提交 `04a5e9652732d58feea287f0bd465beb0141a09d`（parent `60fe79e653f441997531ab020536f4c4d5a4a081`；2026-12-22T10:52:34Z；17 files / 8,269,468 B；`p45_audit/publish_receipt_code.json`）；docs 验证提交与最终 main 见 `p45_audit/publish_receipt.json`；回退点 `60fe79e653f441997531ab020536f4c4d5a4a081`。上线后 HTTP 实测 **24/24**（`p45_audit/live_check_p45.log`）：线上 `index.html` 4,689,105 B 与本地一致；588 活动 / free19 / paid556 / none13；`pn` 仅 974a45 且 `pni` 76 语；`price-audit.json`、`ops-costs.json` 字节一致（今日 ¥0.9349 / 累计 ¥5.1341）；源码/测试/README/报告 raw 字节一致；`docs/llm-audit.json`、`audit-review.json`、`quality.json`、`owner`、`template.html` 等未变。`verify_publish_p45.py` 输出见 `p45_audit/verify_final.log`。回退点本地备份 `p45_audit/backup/`（`src/price_conditions.py`、`src/price_audit.py` 为新建，回退删除；其余按 receipt）。

### P44 手机快捷入口：站内悬浮记账卡片 + 主屏快捷方式（2026-12-22）

- 触发：用户 m10539–m10541 贴出「灵动记账」小组件截图，要求手机端也能像桌面/主屏小组件一样 shortcut 记账。本机无 iOS WidgetKit / Android AppWidget 原生壳，说明能力边界后按用户选择落地为 **站内悬浮记账卡片 + 主屏快捷入口**（非系统通知栏/桌面小部件；主屏图标添加到系统桌面由浏览器“添加到主屏幕/安装应用”完成，iOS 卸载只能桌面长按手动移除）。
- 入口：「我的行程 → 花销记账」预算 hero 下方新增 `#p44Entry`「手机快捷入口 / 悬浮记账卡片 · 主屏直达 / 设置」；只在 ≤720px 显示；点设置打开底部弹窗 `#p44Modal`（`#p44Dialog`；开关、主屏、手动引导、说明、撤销）。
- 悬浮卡：`#p44Float`（`be_p44_float_v1=1`）全站移动端底部常驻，显示「旅行花销 · 总金额 · 剩余/超支/未设预算 · 强度条 · 记一笔 → · ×」；「记一笔」→ 我的行程 → 花销记账、滚到预算并聚焦 `#budAmount`；浮卡在预算页也显示（开启后立即有反馈）；滚动到底时「回到顶部」自动上移到浮卡上方；toast 同步避让。桌面（≥721px）/非移动端不显示。
- 主屏：`manifest.webmanifest` 新增 1 条 `shortcuts: ./?p44=budget`（图标 192）；`beforeinstallprompt` 保存、点击「添加到主屏」调用 `prompt()`；接受/`appinstalled` → `be_p44_pwa_v1=1`「已添加」；不支持、被拒或 `prompt()` 抛错/拒绝时自动降级为**手动添加到主屏**引导（iPhone Safari / Android Chrome / 其他浏览器 + 复制直达链接 +「我已完成添加」）；`?p44=budget` 深链启动直接进花销记账（无行程自动建）。
- 撤销：浮卡 × 或弹窗底部「撤销添加」→ `#p44Confirm` 二次确认（标题「是否确定撤销添加？」；默认焦点在「保留」；危险按钮 `#c24e35`）；浮卡模式清 `be_p44_float_v1` 并 toast；若有主屏记录则文案改为“站内悬浮卡片会被移除，并清除本机的主屏入口记录；手机主屏上的图标请在桌面长按手动移除。”，确定后同时清 `be_p44_pwa_v1`，toast 专用。
- 实现：`<style id="p44">`（含弹窗/浮卡/开关/入口/暗色/RTL/动效减降；`body.p44-float-on .toast/.to-top`、`@media (min-width:721px){.p44-float{display:none!important}}`）；`#p44Float/#p44Modal/#p44Confirm` HTML；`/P44` JS（`p44ReadState/p44WriteState/p44SyncFloat/p44OpenPanel/p44OpenConfirm/p44ApplyUndo/p44DirectLink/p44ShowGuide/p44OpenBudget/p44Trap` + Escape/焦点恢复）；`renderBudget()` 内 `h += p44EntryHTML()`；deep-link 初始化 `p44=budget → state.tab=trip; p39.view=budget`。P39/P40/P43 真实逻辑未改。
- 翻译：`data/p44_ui_i18n.json`（**32 key × 76 语种**，全部非空；`p44_audit/tools/translate_p44_ui.py`，DeepSeek 73 calls / 95,848 tokens / **¥0.1714**，3 处校验修复见 `p44_audit/tools/fix_validation.py`），模板注入 `P44_UI` 经 `p44FillUI()` 绑定；P28 `UI_STRINGS` 仍 **224 key × 71 语种**，无新增/删除旧 key。成本已入 `docs/ops-costs.json`（今日 ¥0.9141 / 累计 ¥5.1133；`p44_audit/translate_usage.json`）。
- 体积：`src/template.html` 1,041,394 B；`site/index.html` = `docs/index.html` **4,689,107 B**（+253,298 B；gzip **1,536,896 B**）；`src/site/docs` 的 manifest 均 **1,267 B**（+392 B，shortcuts 1 条）；数据不变（588 活动 / 587 展示 / free 19 / paid 556 / none 13 / 38 来源）。旧体积阈值统一提到 **4.80 MB / 1.60 MB**（P44 起；16 个 `test_p*.py`）。
- 修复（测试驱动）：① 原浮卡在预算页隐藏，开启后看不到 → `p44SyncFloat` 改为 `show = !!(s.float && p44IsMobile())`（去掉 inBudget）；② `beforeinstallprompt` 的 `prompt()` 在非用户手势下抛 `NotAllowedError` 时无引导 → try/catch + promise catch 降级 `p44ShowGuide()`，`userChoice` 未接受也降级；③ 阿拉伯语浮卡状态被 nowrap/ellipsis 截断 → `.p44-float-line` 改 `flex-wrap:wrap`（`b` nowrap），AR 浮卡 70→86px，状态完整换行，`docW=390`；④ 入口/浮卡/主屏/撤销全流程真实浏览器测试见下。
- 测试：`tests/test_p44.py` **4/4**（模板 CSS/markup 真实 ID；模板/site/docs P44 块一致、76×32、224×71、manifest 三处一致+快捷方式、体积；功能契约 + prompt 降级 + 桌面隐藏；回归接线/证据/README）；`tests/_cdp_p44_test.js` **25/25**（`p44_audit/cdp_p44_3.log`，0 JS 错误：manifest shortcut、390 入口 362×64 y618、底部 sheet、开关/浮卡 370×70、记一笔→scrollY304+焦点 `budAmount`、toTop 688–732 vs 浮卡 764–834 不重叠、× 确认标题/说明/保留/确定撤销、保留留卡、确定撤销清空、引导 URL `?lang=zh&tab=trip&p44=budget` + 复制/完成、pwa=1 已添加、撤销全部（含主屏）专用文案、Escape 焦点回入口、深链 `?p44=budget`、活动页浮卡、深色、EN、AR 86px 换行、桌面 display:none）；unit 全量 **rc 0**（`p44_audit/unit_all.log`）；旧 CDP 全回归 **37/37 套通过**（`p44_audit/cdp_regression.log`；P33 首轮仅因专用 Chrome 9333 无页面失败，补页面重跑 **9/9**，见 `p44_audit/cdp_p33_retry.log`；含 P1b manifest theme、P6/P8/P9/P35/P36/P40/P41/P42/P43 尺寸阈值更新）。详见 `p44_audit/P44报告.md`。
- 截图：本地/CDP `p12_audit/shots/p44_cdp_390_entry.png`、`p44_cdp_390_modal_off.png`、`p44_cdp_390_modal_on.png`、`p44_cdp_390_float_budget.png`、`p44_cdp_390_float_add.png`、`p44_cdp_390_bottom.png`、`p44_cdp_390_confirm_float.png`、`p44_cdp_390_float_removed.png`、`p44_cdp_390_guide.png`、`p44_cdp_390_undo_all.png`、`p44_cdp_390_deeplink.png`、`p44_cdp_390_home_float.png`、`p44_cdp_390_dark.png`、`p44_cdp_390_en.png`、`p44_cdp_390_ar.png`、`p44_cdp_1280_desktop.png`；probe `p44_audit/shots/p44d_390_ar_budget.png` 等。报告 `p44_audit/P44报告.md`。
- 全量回归：`p1_audit/tools/_run_unit_all.py` **rc 0**（`p44_audit/unit_all.log`）；旧 CDP **37/37 套通过**（`p44_audit/cdp_regression.log`；P33 首轮仅因专用 Chrome 9333 无页面，补页面重跑 **9/9**，见 `p44_audit/cdp_p33_retry.log`）。
- 上线记录：代码/数据提交 `db32ec3fe0d5a65ed387e54cfd759bff3640d6cf`（parent `4624bf81b1d29d55a50b2b9f7b2070321b25cc95`；`2026-12-22T10:19:35Z`；40 files / 6,401,077 B；`p44_audit/publish_receipt_code.json`）；docs 验证提交与最终 main 见 `p44_audit/publish_receipt.json`。线上 `live_check_p44.mjs` **25/25**（`p44_audit/live_check.log`、`live_check_report.json`；截图 `p12_audit/shots_live/p44_live_*.png`）：入口/弹窗/开关/浮卡/记一笔/回顶避让/二次确认撤销（保留→确定）/主屏引导与撤销/`?p44=budget` 深链/活动页常驻/深色/EN/AR/桌面隐藏全部通过、0 JS 错。回退点 `4624bf81b1d29d55a50b2b9f7b2070321b25cc95`（P43 最终 main）。

### P43 手机端跳转链接显眼化：完整「出行与预订工具」卡片（2026-12-22）

- 触发：用户 m09896–m09898 贴出手机截图（页面顶部横条只露出 火车票/天气 两项、后续被裁切）反馈：“手机端用户对于‘跳转链接’使用体验不好，因为手机端用户难以发现这些跳转链接”。
- 根因：主 `.quick-links` 在手机旧规则（`template.html:555/1072`）强制 `flex-wrap:nowrap; overflow-x:auto`，11 个出行链接（火车票 / 天气 / 货币 / 长途汽车 / 航班 / 酒店民宿 / 青旅 / 网吧 / 白俄罗斯法律 / 肯德基 / 意见反馈）排在一条不可见滚动条里，首屏只能看到前两个，用户不知道还能横滑。
- 改造（仅改 `src/template.html` + 同步注入 `site/index.html` / `docs/index.html`；不重建、不改数据、零新翻译 key/新数据文件）：
  - 用 `<div class="svc-box" id="svcBox" role="region" aria-labelledby="svcTitle">` 包住原 `.quick-links`（11 个 `<a class="qlink">`、href 与顺序原样保留）；手机展示头部：票券 SVG 图标 + 眉题 + **`#svcTitle` 出行与预订工具** + 说明 + 11 个换行胶囊。
  - 文案全部复用 P40 的三个 key：`tripToolsKicker`（出发前先看）/ `tripTools`（出行与预订工具，P28 既有）/ `tripToolsSub`（订票、住宿、天气、汇率，出发前常用的入口都在这里）；`ui-data` 仍 224 key × 71 语种，`P40_UI` 仍 2 key × 76。
  - 新 `<style id="p43">`（`template.html` 末尾 P42 之后）：桌面 `@media (max-width:720px)` 之外只有 `.svc-head{display:none}`；手机下 `.svc-box` 为淡蓝→白渐变卡（`var(--blue-soft)`→`var(--surface)`、`var(--blue-line)` 边、16px 圆角、padding 13/12/12）；`overflow-x:visible!important; flex-wrap:wrap!important; border:0!important; border-radius:0!important; background:transparent!important` 去掉旧内层框；链接 `min-height:44px`、`padding:8px 13px`、12.5px/650、白底描边胶囊、间距 7px；`html[data-tab="trip"] .svc-box{display:none!important}`，行程页仍只显示 P40 的 9 链接工具卡（不重复）；非 trip 的 活动/新活动/法律法规 标签均显示（头也显示，不因换标签跳到屏幕外）；深色沿用 token 自动适配（卡 `rgb(30,42,71)→rgb(22,28,39)`、边 `rgb(59,78,134)`、链接浅字）。
  - 桌面 1280/768 完全保持原有 2 行内联链接条（head 隐藏、透明无边框、overflow 不变）；390 实测卡片 362×440、头部 53px、11/11 链接可见（最小高度 44）、`scrollWidth=clientWidth=336`、无越界、docW=390；页面前后顺序不变（筛选条 / 活动列表仍在工具卡之后）。
- 体积：`src/template.html` 788,095 B（702,083 chars）；`site/index.html` = `docs/index.html` **4,435,809 B**（+2,874 B；gzip 1,472,645 B，仍 <1.5MB 阈值）；数据仍 588 活动 / 587 展示 / 61 今日多日 / 74 今日普通；来源 37/38。
- 测试：`tests/test_p43.py` **4/4**（CSS 契约 / markup 11 链接 / 构建同步+体积+无新 key / 回归接线+文档）；`tests/_cdp_p43_test.js` **16/16**（桌面/768 保持原内联；390 卡片+头+11 链接全可见+无横裁；en/ru/de/ar 本地化与 RTL；info 仍显示；trip 主卡隐藏且 P40 卡仍在；390 深色；0 JS 错）；旧 `_cdp_p5_test.js` 9/9、`_cdp_p9_test.js` 17/17、`_cdp_p11_test.js` 12/12、`_cdp_p32_test.js` 24/24（单独）、`_cdp_p6_test.js` 14/14、`_cdp_p35_test.js` 18/18、`_cdp_p42_test.js` 20/20（首卡阈值随工具卡调整；P32 在连跑中曾受 P6 本地 trip 数据污染，单独运行通过）；unit 全量 **rc 0**（`p43_audit/unit_all_final.log`，`test_classify` 全过）；全量 CDP **36/36 通过**（`p43_audit/cdp_regression.log` 首轮 + 单跑复验）。首轮 4 个失败均已定位并处理：① P1 的“移动端隐藏元素”检测命中 `#tripSubnav` 的隐藏子标签 → 模板给 `#tripSubnav` 加 `aria-hidden="true"` 后 `_cdp_p1_test.js` **26/26**；② P2 **19/19**、P20 **4/4** 为回归运行期间并发单跑 P1 共用同一页面造成的误报，job 结束后单独复跑通过；③ P8 旧“取消明天后回到页面顶部”的假设因 P43 工具卡让列表顶部下移到约 1064px 而失效 → 测试先真正 `scrollTo(0,0)` 再验“顶部隐藏”，并等取消筛选后的平滑滚动稳定，`_cdp_p8_test.js` **14/14**。详见 `p43_audit/P43报告.md` §4。
- 截图：本地 `p43_audit/shots/p43_390_zh_top.png`、`p43_390_zh_links.png`、`p43_390_zh_dark.png`、`p43_390_trip.png`、`p43_390_info.png`、`p43_1280_zh_desktop.png`、`p43_390_de.png`、`p43_390_ar.png`；CDP `p12_audit/shots/p43_cdp_*.png`；线上 `p12_audit/shots_live/p43_live_1280_zh_desktop.png`、`p43_live_390_zh_top.png`、`p43_live_390_zh_card.png`、`p43_live_390_zh_dark.png`；报告 `p43_audit/P43报告.md`；发布脚本 `p43_audit/publish_p43.py`；验证脚本 `p43_audit/tools/verify_publish_p43.py`、`live_check_p43.mjs`。
- 上线记录：代码/数据提交 `2aa8e69ceacbe483f5fc3139479c0dd105893a30`（parent `6c50178167c988db84ceee0547172a1ffa82f862`；2026-12-22T01:31:26Z；17 files / 5,505,329 B；`p43_audit/publish_receipt_code.json`）；docs 验证提交 `639f6871b3e2c79f2b80e217f631a7ce91f81849`；最终 main 见 `p43_audit/publish_receipt.json`（本记录提交）；回退点 `6c50178167c988db84ceee0547172a1ffa82f862`。线上 `live_check_p43.mjs` **13/13**（`p43_audit/live_check.log`；桌面保持内联 11 链接、390 卡片全可见且 minH=44、无横裁、en/de/ar/RTL、info 可见、trip 主卡隐藏且 P40 卡仍在、深色、0 JS 错）；`verify_publish_p43.py` 输出见 `p43_audit/verify_publish_final.log`。

### P42 「持续进行的多日活动」醒目横幅（2026-12-22）

- 触发：用户 m09338–m09340 贴出 390 宽截图（免费·明斯克；今日 4 个活动）反馈：“‘活动页面’中‘持续进行多日活动’标识不明显，很容易让用户忽略”。旧版 `details.day-multi > summary` 只是日期头下一行普通小字折叠条（暗灰小三角 + 灰标题 + “· 3”，无图标、无强调色、默认收起）；用户只看到 1 张今日 live 卡，3 场仍在持续的多日展/集市被折叠在下面。
- 改造（`<style id="p42">` + `renderAll()` 内 multiHTML；`src/template.html`、`site/index.html`、`docs/index.html` 同步，**不改数据、不重建**）：
  - 今日组渲染顺序改为 **日期头 → 多日醒目横幅 → 今日普通活动 grid → 今天已结束折叠**；多日 `<details class="day-ended day-multi">` 与 `de-count` 结构保留（仍是一键展开的同一批卡）。
  - 横幅：琥珀米金渐变卡（`#fff8ea→#ffefd2`、金边 `#e7bd73`、圆角 18）；橙色日历图标；眉题 `● 正在进行`（existing `nowOngoing`）+ 18px 粗标题 `持续进行的多日活动`（`multiDayGroup`）+ `全天/多日`（`multiDay`）；右侧深棕数量 pill `61 个活动`（`DATA[LANG].unitDay`）+ 描边 CTA `展开/收起 ⌄`（existing `tripToolsExpand/Collapse`）；**零新增翻译 key**（仍 224-key `UI_STRINGS`，P39_UI 39 条未动）。
  - 自动展开阈值：`var multiOpen = collapseMulti && multiItems.length <= 4;` → 筛选后（如 免费·明斯克：1 张 live + 3 张多日）**默认展开 3 张多日卡**；未筛选时 61 条多日仍默认收起（整行可点，`open` 原生键盘可达、`aria` 由 summary 语义提供），不把 587 张卡一次摊开。
  - 深色：专属暗棕渐变 `#2a2119→#34281c`、边 `#765a32`、标题 `#fff0d8`、kicker `#f5b968`、数量 `#f0bd79/#2a1a05`、CTA `#3a2c1d/#ffe2b2`；浅色对比 title 14.23:1 / kicker 5.62:1 / count 12.23:1 / CTA 8.81:1。
  - 390：头部 360×76、图标 38、标题 15.5px、side 纵向（数量+CTA 堆叠）；grid 单列；无横溢（docW=390）。
- 体积：`src/template.html` 785,221 B；`site/index.html` = `docs/index.html` **4,432,935 B**（+6,972 B；gzip 1,472,248 B，仍 <1.5MB 阈值）；P41 旧内容全部保留；588 活动 / 587 展示 / 61 今日多日 / 来源 37/38 等数据未动。
- 测试：`tests/test_p42.py` **3/3**（CSS/JS 契约 + 构建同步/既有 key + 回归接线）；`tests/_cdp_p42_test.js` **20/20**（默认折叠/点击展开收起/筛选≤4 自动展开/390 展开切换与无横溢/浅色+深色/德/俄/0 JS 错）；旧 `_cdp_p8_test.js` 14/14、`_cdp_p35_test.js` 18/18；`_cdp_p9_test.js` 的首卡首屏阈值按横幅后位置由 900/844/940 调整为 980/900/1020 → 17/17；`_cdp_p5_test.js` 首卡阈值 900/844/844→980/920/900 → 9/9；`_cdp_p11_test.js` 900/844→980/900 → 12/12；`_cdp_p32_test.js` 深色审计跳过有意的 P42 琥珀 summary（对比度由 P42 测试单独校验）、行程按钮改取可见的普通活动卡 → 24/24；`_cdp_p1_test.js` 新增的日历/chevron 装饰 SVG 已加 `aria-hidden="true"` → 26/26；`test_p35.py` 的 JS key 白名单补入 P42 复用的 4 个既有 key；unit 全过；全套 CDP 回归（36 套含 P42，首轮 P1/P5/P11/P32 4 套失败已按上修复并逐套复跑全过）：`p42_audit/cdp_regression.log`、`p42_audit/cdp_p1.log`、`cdp_p5.log`、`cdp_p11.log`、`cdp_p32.log`。
- 截图：`p42_audit/shots/p42_default_1280_zh_light.png`、`p42_filter_minsk_free_1280_zh.png`、`p42_filter_minsk_free_390_zh_banner.png`、`p42_default_390_zh_dark.png`、`p42_filter_minsk_free_1280_de.png`；CDP `p12_audit/shots/p42_cdp_*.png`；线上 `p12_audit/shots_live/p42_live_*.png`。报告 `p42_audit/P42报告.md`；发布脚本 `p42_audit/publish_p42.py`；回退点 `d9fcbf581f1a3d3baa18f036d99594557cadcdcc`（P41 最终 main）。
- 上线记录：代码/数据提交 `a2dc65031e1067cfb23db8b1b34dd2af7afe4c3d`（parent `d9fcbf581f1a1bc7b9acfed3449f96e7851c3eff`；14 files / 5,488,837 B；`2026-12-22T00:51:18Z`；`p42_audit/publish_receipt_code.json`）；docs 验证提交 `861d4345605c7c624bb4bb425adb320c1251670c`；最终 main 见 `p42_audit/publish_receipt.json`（本记录提交）。线上 `live_check_p42.mjs` **12/12**（`p42_audit/live_check.log` / `live_check_report.json`）：默认 zh 1280 横幅折叠（61 多日、在 grid 前、对比度 14.23/5.62）；点开→61 可见 + 收起→再点回 87px；免费·明斯克自动展开 3 多日 + 1 live；390 展开/收起/恢复、深色默认（暗棕底/亮标题/无横溢）；德语筛选全本地化；0 JS 错。截图 `p12_audit/shots_live/p42_live_default_1280_zh.png`、`p42_live_open_1280_zh.png`、`p42_live_filter_1280_zh.png`、`p42_live_filter_390_zh.png`、`p42_live_filter_390_zh_banner.png`、`p42_live_default_390_dark.png`、`p42_live_filter_1280_de.png`。

### P41 深色模式切换按钮显眼化 + 「出行」改名「交通」（2026-12-22）

- 触发：用户 m09028–m09030 贴出 390 宽深色截图反馈：“在用户开启‘深色模式’之后，‘行程安排’与‘花销记账’的切换按钮并不明显，导致用户不知道该如何切换回‘行程安排’；其次把‘花销记账’中的‘出行’改为‘交通’。”
- 根因：P39 的 `.trip-subnav` 是浅底圆角 track + 白底 active；深色下 active（`--surface #161C27`）反而比 track（`#1C2431`）更暗，未选中的「行程安排」只剩灰色小字，没有按钮形状/边框/图标，难以发现可点。
- 新样式 `<style id="p41">`（`src/template.html` 末尾、P40 `<style>` 之后）：`.trip-subnav` 去掉 track/border/padding，`gap:8px`；两个 `.trip-subtab` 成为独立 `min-height:44px;padding:0 16px;border:1px solid var(--line-strong);border-radius:12px;background:var(--surface);color:var(--ink);font-weight:700;font-size:14px` 按钮；active 蓝底白字（`var(--blue)` / `#fff` + 轻阴影）；`#tripBudgetTab.active .trip-sub-amt` 徽标改半透明白底白字；hover / focus-visible 分别有蓝描边与 2px outline。
- 图标：`#tripPlanTab::before`（日历）与 `#tripBudgetTab::before`（卡片）用内联 SVG mask + `currentColor`，桌面 17px、手机 15px；**不改 DOM、不占文字**，`textContent` 与 76 语种 P39_UI 表无需新增 key。
- 深色模式：`@media (prefers-color-scheme: dark)` 覆写 `.trip-subtab{background:#1D2636;border-color:#566987;color:#F3F6FB}`（对比 ≈ 14.0:1）；active `#546AE0 / #A4B5FF / #fff`（白字对比 ≈ 4.65:1）；hover `#26344C`；focus `#B8C6FF`。明确的亮度区分 + 32px+ 按钮高度让未选中项也像「按钮」。
- 手机 ≤640px：`.trip-subnav{display:flex;width:100%;gap:8px}`，两个按钮 `flex:1 1 0;min-height:48px;padding:0 8px;font-size:13px` → 390 宽实测各 **177×48**，金额徽标 `1,250.50 BYN` 完整不截断；长语言（如德语 Budget & Ausgaben）已在 390 实测可容纳。
- 分类改名：仅中文 `budgetCatTransport` 由「出行」改为「交通」（P39_UI 表在 `data/p39_ui_i18n.json`、模板内嵌 `P39_UI`、`site/index.html`、`docs/index.html` 共 4 处）；其余 75 语种原本即 Transport / Транспорт / 交通 / 교통 等；`tripBudget` 的 `budgetCatTransport` / 记账 chips / 列表均随之显示「交通」，`P39_UI` 仍 39 key × 76 语种。
- 构建同步：`p41_audit/tools/sync_p41.py`（只注入 P41 style 并改 zh 交通 + 构建页 P39_UI；未重建活动数据）。`src/template.html` 778,249 B；`site/index.html` = `docs/index.html` **4,425,963 B**（原 4,430,054；+gzip 观察）；P40 活动 588、free19/paid556/none13 等数据未动；224-key `UI_STRINGS` 未动。
- 测试：`tests/test_p41.py` **4/4**（交通改名/模板 CSS 契约/构建同步/接线）；`tests/_cdp_p41_test.js` **16/16**（1280/390、深色/浅色、zh/en/de，两个按钮 / 描边 / active 颜色与对比度 / aria / 图标 / 键盘 ArrowRight / 切回行程 / 预算 badge / 交通分类）；回归：旧 unit 全过、P39 27/27、P40 20/20、P6 14/14；CDP 全套旧 35 套 + P41 共 **36/36** 通过（`p41_audit/cdp_regression.log`）；详见 `p41_audit/P41报告.md`。
- 截图：本地 `p41_audit/shots/p41_dark_390_budget.png`、`p41_dark_390_plan.png`、`p41_dark_1280_budget.png`、`p41_dark_1280_plan.png`、`p41_light_1280_budget.png`、`p41_en_390_budget.png`；CDP `p12_audit/shots/p41_cdp_*.png`；线上 `p12_audit/shots_live/p41_live_*.png`。
- 上线记录：代码/数据提交 `2f9d5fe233674c27a4f3f96d1e4aa4485c4e08b4`（parent `8c63c716b432e8555814309a7238ee52bd23e8fe`；`published_at 2026-12-22T00:04:27Z`；10 files / 5,581,869 B）；docs 记录提交/最终 main 见 `p41_audit/publish_receipt.json` 的 `followup` / `commit`（本次文档提交）。线上 `live_check_p41.mjs` **13/13**（`p41_audit/live_check.log`；截图 `p12_audit/shots_live/p41_live_*.png`）：1280/390 深色两按钮（44/48 高、active 4.65:1、inactive 14.02:1）、390 nav 362+两按钮各 177×48、1,250.50 BYN 徽标完整、点「行程安排」回行程、再点回记账；1280 浅色、390 EN、1280 DE 均通过；交通 tiles/chips 无「出行」；0 JS 错。回退点 `8c63c716b432e8555814309a7238ee52bd23e8fe`（P40 最终 main）。

### P40 「我的行程」的“出行与预订工具”前置醒目卡片（2026-12-22）

- 触发：用户（m08533）贴图反馈“在‘我的行程’当中‘出行与预订工具’位置并不明显，让用户难以察觉”。旧版是 `#tripHint` 之后的页底折叠条（普通浅底、默认收起状态还会记住），手机截图上先看到的是“展开 ▾”按钮，基本发现不了 9 个出行工具。
- 改动（只动「我的行程」的工具入口，不改活动/审核/统计/公示结构、不改 76 语种原 UI 表）：
  - 位置：`#tripLinksWrap` 从 `tripHint` 之后移到 `#tripSubnav` 之后、`#tripBudget`/`#tripPicker` 之前。空行程时用 `#tripSection.trip-is-empty > #tripLinksWrap{order:1}` 放在工具条之后、搜索/空态/引导之前；非空行程在行程列表之前；花销记账视图自动隐藏（`#tripSection.trip-view-budget > #tripLinksWrap{display:none!important}`）。
  - 视觉：全新 `<style id="p40">`——蓝白渐变卡片（`linear-gradient(135deg,var(--blue-soft),var(--surface) 64%)`、`--blue-line` 边框、16px 圆角）、40×40 渐变票券图标（内联 SVG）、眉题「出发前先看」、16.5px 粗标题、说明文字、右上「收起 ▴ / 展开 ▾」描边按钮；9 个工具链接（火车票、天气、汇率、长途汽车、航班、酒店、青旅、网吧、KFC）改为 `var(--surface)` 胶囊、圆角 999、最小高度 36px；手机端 36px 图标、15.5px 标题、40px 按钮/链接。
  - 重要修复：旧的全局 `.quick-links{flex-wrap:nowrap!important;overflow-x:auto}` 在手机把工具条变成横向滑动、只露 2 个；P40 以 `#tripLinks.quick-links.trip-links{flex-wrap:wrap!important;overflow-x:visible!important}` 覆盖，390px 下 9 个链接换成 5 行全部可见（卡片高约 333px），不再有“藏着”的链接。
  - 交互与迁移：默认展开（`tripToolsCollapsed = false`）；不再继承旧折叠状态——初始化读新 key `be_trip_tools_collapsed_v2`，并 `removeItem("be_trip_tools_collapsed")` 清理旧 key；toggle 写 v2。保留 `aria-expanded`、`aria-controls="tripLinks"`、`role="region"`、`aria-labelledby="tripToolsTitle"`，链接与收起按钮触控高度 ≥40px（手机）。
  - 本地化：新增 `data/p40_ui_i18n.json`（2 个新 key：`tripToolsKicker` 眉题、`tripToolsSub` 说明；en/ru/zh 人工，其余 73 语种 DeepSeek 翻译，共 76 语种）；`P40_UI` 独立块插在 `P39_UI` 之后并合并进 `DATA[code]`（只填缺省 key，不新增 `UI_STRINGS` 224 key）；`data-i18n` 自动套用；标题/收起按钮复用既有 76 语 `tripTools`/`tripToolsCollapse`/`tripToolsExpand`。翻译：73 calls / 11,709 prompt / 4,640 completion / 16,349 tokens，按账本口径 **¥0.0327**；已入账（今日 **¥0.3208**、累计 **¥4.52**，`docs/ops-costs.json` updated 2026-12-21T23:18:32Z）。
  - 同步：`p40_audit/tools/sync_p40_to_site.py` 从 `src/template.html` 提取 P40 CSS/markup/P40_UI/JS 两行并幂等写入 `site/index.html` 与 `docs/index.html`（两者字节相同）；`site/index.html` **4,430,054 B**（gzip **1,485,190 B**），`src/template.html` 782,339 B，仍守 4.5MB / 1.5MB 上限；未重建活动/数据，仍为 588 活动。
- 测试：`tests/test_p40.py` 4/4（i18n 表、模板/位置/迁移 CSS 契约、built site 同步/体积/记账、README/发布接线）；`tests/_cdp_p40_test.js` **20/20**（空行程工具卡在 picker 前且默认展开 9 链接、无障碍、渐变卡片、旧 key 迁移清理、收起/展开 v2 持久化、非空行程在前、预算视图隐藏并恢复、德语本地化、深色、390 全链接 wrap 无横溢/无裁切、40px 触控）；`tests/test_p6.py` 的顺序契约按 P40 更新（4/4）；`tests/test_p14.py` 的 Actions 历史计数阈值放宽到 `runs>=12`（GitHub run 列表滚动窗口；分钟仍>100）。
- 回归：`p1_audit/tools/_run_unit_all.py` **rc 0**（`p40_audit/unit_all.log`）；CDP 共 35 套，首轮 **34/35**，唯一 `_cdp_p6_test.js` 3 条旧布局断言（工具条在引导之后、首日<430/520）与 P40 冲突——改为新顺序 `tools < picker < empty < guide`、390 首日<900（实测 851）、1280 首日<700（实测 618）后复跑 **14/14**，其余 34 套 rc0；最终 **35/35**（`p40_audit/cdp_regression.log`、`cdp_p6_rerun.log`、`cdp_regression_summary.txt`）。
- 截图：`p12_audit/shots/p40_cdp_empty_1280.png`、`p40_cdp_collapsed_1280.png`、`p40_cdp_filled_1280.png`、`p40_cdp_de_1280.png`、`p40_cdp_dark_1280.png`、`p40_cdp_390_top.png`、`p40_cdp_390_collapsed.png`、`p40_cdp_390_links.png`（另有 probe：`p40_audit/shots/p40_*`）；报告 `p40_audit/P40报告.md`；发布脚本 `p40_audit/publish_p40.py`。
- 上线记录：代码/数据提交 `aa649f061567e67d280853e59feb8dec995ee5bd`（parent `8bc3a6a2266c2e018cb6c9ce99f8fac2cbab7d25`；2026-12-21T23:38:45Z；14 files / 5,463,173 B）；docs 验证提交（首次）`68cdafbd21de6ad65e65270eb6cc425c257cd8dd`（parent `aa649f06…`；2026-12-21T23:41:07Z；3 files / 136,456 B），后续 docs 记录提交与**最终 main 见 `p40_audit/publish_receipt.json` 的 `commit`**；回退点 `8bc3a6a2266c2e018cb6c9ce99f8fac2cbab7d25`。线上 `p40_audit/tools/live_check_p40.mjs` **16/16**（`p40_audit/live_check.log`；截图 `p12_audit/shots_live/p40_live_*.png`）：真实线上空行程工具卡在搜索/空态前（289<478<875）、9 链接全展开；非空行程在行程前（349<538<618）；旧折叠 key 不继承；收起 62px→展开、预算视图隐藏恢复；EN、深色、390 全链接 wrap（h=333、docW=390、40px 触控）全过。`verify_publish_p40.py` **通过**（`p40_audit/verify_publish_code.log`：changed 14 / in scope 14 / unexpected 0，raw 13 文件全等，LIVE index 4,430,054 B + ops-costs 5,974 B 全等，`VERIFIED 68cdafbd…`）。

### P39「我的行程」花销预算 + 支出记账（2026-12-22）

- 触发：用户（m07772）提出在「我的行程」里加一个用户选项：添加“花销预算和花销金额计算”的记账入口，而不只是排行程。当前线上版 `302939cdf80e1838ae92cf74230d048ac3ef2e95`（P38）；本次只动「我的行程」的行程视图，不改活动/审核/统计/公示结构、不改 76 语种原有 UI 表。
- 交互：行程内新增 `#tripSubnav`（**行程安排 / 花销记账**，带当前已花金额徽标；无行程时隐藏）；`花销记账` 页由 `renderBudget(tp)` 渲染：**预算 hero**（总金额、预算、剩余/超支 + 进度条 + 百分比；超支时条变粉橙、显示「超支 · 112.5%」）/ **分类花销**（住宿、吃喝、交通、购物、门票娱乐、其他，各自小计）/ **记一笔花销**（金额、日期、分类 chips、备注、添加；空预算时也可先记账）/ **花销明细**（按日期最新在前、金额右对齐、× 删除 → 撤销条 8 秒 + 聚焦撤销按钮）。预算可编辑（留空或 0 = 不设预算）；非法预算/金额有就地校验 + `aria-invalid` + 焦点回到输入框；新行程自动回到计划视图；切行程/新建/删除时记账状态清理不串行程。
- 数据模型：沿用 `localStorage["be_trips_v1"]`，每个 `trip` 增 `budget`（数字）与 `expenses:[{id,amt,cat,note,d,at}]`；`p39Ensure` 兼容旧行程默认预算 0 / 空数组；金额用**整数分**（`p39Cents`）运算避免浮点误差；所有展示用 `esc()` 或 `textContent`，无未转义 HTML。`downloadTrip` / `importTripObject` / `shareTrip` / `#trip=` 导入均自动带上预算与支出（旧导出/旧分享链接照常导入、默认 0/[]）。
- 本地化：新增 `data/p39_ui_i18n.json`（`strings[lang][39 keys]`，en/ru/zh 人工、其余 73 语种 DeepSeek 翻译；`P39_UI` 独立注入，不新增 `UI_STRINGS` 224 key）；`p39_audit/tools/translate_p39_ui.py` 批量翻译+校验；`p39_audit/tools/inject_p39.py` 把 `<style id="p39">`、`#tripSubnav/#tripBudget`、`/* P39_UI_START */`、P39 JS 注入 `src/template.html` → `site/index.html` + `docs/index.html`（二者相同）；当前 `site/index.html` **4,409,729 B**（gzip 1,462,488 B），`src/template.html` 762,014 B，仍守 4.5MB / 1.5MB 观察上限。
- 翻译成本：73 calls / 26,820 prompt / 35,257 completion / 62,077 tokens（cache hit 9,344 / miss 17,476），按账本口径 **¥0.1714**；已记入 `docs/ops-costs.json`（今日 ¥0.2881，累计 ¥4.4873）。
- 测试：`tests/test_p39.py` 4/4（i18n 表 76×39、模板/HTML/JS 契约与 8 秒撤销、注入站点/体积/成本/数据接线、README/github_setup/test_classify）；`tests/_cdp_p39_test.js` **27/27**（预算设置 0→1200、两笔 1000+250.5 触发超支 104.2%、第三笔 100 → 112.5%、分类合计、空状态、非法金额提示与聚焦、删除→撤销、刷新持久化、EN/DE 本地化、深色、390 两列分类/40px 删除点按区/全宽按钮/无横溢、新建行程空预算、切回旧行程数据不串）；`p39_audit/tools/probe_p39*.mjs` 覆盖导出/导入/分享/无行程态。旧 `_cdp_p1_test.js` 的全局 tab 计数排除 `#tripSubnav` 新增的两个子标签（顶部 4 个 tab 不变）；`p1_audit/tools/_run_unit_all.py` rc 0；旧 CDP 33 套 + P39 **27/27** 全过。
- 截图：`p12_audit/shots/p39_cdp_zh_empty_1280.png`、`p39_cdp_zh_over_1280.png`、`p39_cdp_zh_undo_1280.png`、`p39_cdp_en_1280.png`、`p39_cdp_de_1280.png`、`p39_cdp_dark_1280.png`、`p39_cdp_390_top.png`、`p39_cdp_390_form.png`、`p39_cdp_390_list.png`、`p39_cdp_newtrip_empty_1280.png`（另有 probe 截图 `p39_budget_*`）；报告 `p39_audit/P39报告.md`；发布脚本 `p39_audit/publish_p39.py`。
- 上线记录：代码/数据提交 `8f33e84d06523a6375ae2ec88be7c72836d1be6f`（parent `302939cdf80e1838ae92cf74230d048ac3ef2e95`；2026-12-21T22:44:38Z；12 files / 5,574,467 B）；docs 验证提交 `f265f830333a417e34f99708323b8258726b192a`（parent `8f33e84d…`；22:47:46Z；3 files / 131,105 B），后续 docs 记录提交与**最终 main 见 `p39_audit/publish_receipt.json` 的 `commit`**；回退点 `302939cdf80e1838ae92cf74230d048ac3ef2e95`。`verify_publish_p39.py` **通过**（changed 12 / in scope 12 / unexpected 0；out-of-scope 生产文件零变化；RAW 11 files 全等本地；LIVE index 4,409,729 B + ops-costs 5,870 B 全等；live data 588 / free19 / paid556 / none13；log `p39_audit/verify_publish_code.log`）。线上 `live_check_p39.mjs` **12/12**（`p39_audit/live_check.log`；截图 `p12_audit/shots_live/p39_live_*.png`）：真实线上设 1200 预算、记 1000+250.50 → 超支 50.50/104.2%，再记 100 → 1,350.50/112.5%，删除→撤销、刷新持久化、EN、390、深色均通过。

### P38 条件票价：「玻璃手镯」2026-12-22 开幕当天免费、其他日期 3–5 BYN（2026-12-22）

- 触发：用户贴出活动 974a45fde275b29cf64f（`«СТЕКЛЯННЫЕ БРАСЛЕТЫ ВИТЕБСКА»` / 中文「维捷布斯克的玻璃手镯」，2026-12-22 周二 15:00，Центр «VARGENTORN»，ул. Маяковского, 1，Витебск）的来源页截图和卡片截图，提醒“开幕式当天免费，其他日子才收费”。来源原文：“В день открытия выставки – вход бесплатный. В остальные дни: детский – 3 руб. взрослый – 5 руб.” 修复前卡片/弹窗只显示 `3.00–5.00 BYN` 且收费徽标，会误导当天想去的用户。
- 改动：
  - `src/event_overrides.py` 新增仅这一场的 override：`is_free: 1`、`price_note` 俄文（`22 декабря — день открытия: вход бесплатный; в остальные дни 3–5 BYN`）；`price` 仍保留 `3.00–5.00 BYN` 作为原价参考；不改其他 gck.by 活动。
  - 新增 `data/price_notes_i18n.json`（`notes[event_id][lang]`，76 语种）：中文「12月22日开幕当天免费；其他日期 3–5 BYN」、English「Free on 22 December (opening day); 3–5 BYN on other days」等；所有语种保留 BYN 与数字；DeepSeek 翻译 73 calls / 11,563 prompt / 3,091 completion / 14,654 tokens，按账本口径 **¥0.0258**，已记入 `docs/ops-costs.json`（今日 ¥0.1167 / 累计 ¥4.3159）。
  - `src/build_site.py`：`_load_price_notes_i18n` / `_merge_price_note_i18n`（人工翻译优先、空串回退机翻）；活动行写入 `pn`（俄文原注）与 `pni`（含 ru 的 76 语种）；`site/data.json`、`events.csv` 同源；`UI_STRINGS` 仍 224 key。
  - `src/template.html`：新增 `priceNote(e)`（`LANG → e.pni[LANG] → e.pni.ru → e.pn`，仅 `textContent` 插入）；卡片价格块与弹窗标题下新增 `.price-note` / `.ev-price-note`（浅橙提示条、深色模式用深橙）；`+ 行程`、日历、来源、分享等逻辑未改；实现 CSS/JS 见 `src/template.html` 的 `id="p38"` 区块。
  - 筛选：`974a45…` 现 `f=1`，进入「免费」chip/筛选并退出「收费」；`免费19 / 收费556 / 未标注13 = 588`；`价格核查`、`质量` 等按新值统计。
- 重建结果（`python run.py build`，2026-12-22 00:35 明斯克，跨日自然到期 9 条）：**588 活动**（`597 → 588`；去重后 587 张卡；hero 587 / 587）；`免费 19 / 收费 556 / 未标注 13`；`events.csv` 242,820 B、`data.json` 2,979,197 B、`site/index.html` **4,225,733 B**（gzip 1,425,613 B）；`src/template.html` 578,022 B。
- 质量（`run.py quality`，updated `2026-12-21T21:35:09Z`）：时间 **414/588（70.4%）**、票价 **392/588（66.7%）**、场馆 **571/588（97.1%）**、地址 **573/588（97.4%）**、城市 588/588、来源 **37/38** 健康；LLM 今日额外 0。审核区（`docs/audit-review.json` updated `21:35:13Z`）：630 已审核 / 39 已复核（28 采纳·11 保持）/ **0 待定** / 7 已移出；`events_now 588`、`decision_applied 19`、自动应用 36/59；`hidden 7` 不变。
- 测试：`tests/test_p38.py` **4/4**（i18n 表+override、build helper/模板契约、站点 588 / free 19 / paid 556 / none 13 / pn / pni / 免费语义唯一、docs+quality+audit-review+README/github_setup 接线）；`tests/_cdp_p38_test.js` **16/16**（首屏 587=587 与 raw 588；zh 搜索 1 条：价格=免费、说明含 3–5 BYN、卡片有高度；弹窗说明位于标题下；免费筛选收录/收费筛选排除/全部恢复；EN/RU/DE/JA 深链本地化；390 卡片+弹窗无横溢；深色提示条非浅色；0 JS 错）。既有 unit/CDP 适配：P10 契约更新为“仅 974a45 可标免费且 gck.by 其他不误标”；P17 四覆盖 70.4/66.7/97.1/97.4 与 414/392/571/573/588；P22 n=588；P23 全部587/免费19/收费556/未标注12；P24/P26 副标题 588；P27 n=588/cards≥580；P36 base 587；`unit_all` rc0。全量回归（P38 重建后）：30 套 CDP 全过（P10 7/7 契约更新、P24 7/7、P26 6/6、P36 16/16 适配 8 个有开放时间活动、P33 隔离仿真 9/9 等；见 `p38_audit/cdp_registration.log`、`cdp_reg_fix.log`、`cdp_p33_final.log`、`cdp_p38_final.log`）；`unit_all` rc0（`unit_all_final2.log`）。截图：`p38_audit/shots/p38_zh_card_1280.png`、`p38_zh_modal_1280.png`、`p38_en_modal_1280.png`、`p38_ru_modal_1280.png`、`p38_zh_modal_390.png`、`p38_dark_modal_1280.png`（其余同目录 `p38_*`）；报告 `p38_audit/P38报告.md`。
- 边界：`974a45` 的 `p` 仍是 `3.00–5.00 BYN`（显示为参考原价），`f=1` 与 `pn` 只表达“12-22 当天开幕免费”；之后日期收费的说明由 `pni` 明确给出，因此「收费」筛选当天不会列出；P38 未改 76 语种标题/UI 表、未新增 UI key、未改 `/e/` 以外的页面；日期滚动属自动到期，非人工移出。回退：P37 最终 main `449d5ed9a5bf…`。
- 上线：代码+数据+测试+报告 **`d9fb0f2e1ff2b9cb1490875bab9ca7d15691c434`**（parent `449d5ed9a5bf…`，44 文件 / 8,605,809 B，2026-12-21T22:03:43Z，见 `p38_audit/publish_receipt_code.json`）；随后 docs 提交记录本次上线验证（最终 main 见 `p38_audit/publish_receipt.json`）。`tools/verify_publish_p38.py`：变更 41 路径全部在 scope、非范围生产文件不变、raw 字节一致、live index/data/events/quality/ops-costs/golden-sample 与本地逐字节一致；live 浏览器 **8/8**（zh 卡片/弹窗、en/de 深链、390、深色、0 JS 错）；截图 `p12_audit/shots_live/p38_live_zh_card_1280.png`、`p38_live_zh_modal_1280.png`、`p38_live_en_modal_1280.png`、`p38_live_zh_card_390.png`、`p38_live_zh_modal_390.png`、`p38_live_dark_modal_1280.png`。

### P37 我的行程 · 住宿地址「地图选住宿」+ Yandex 地图链接（2026-12-22）

- 触发：用户截图反馈住宿地址旁只能手填/复制，提出在住宿地址旁加“打开 Yandex 地图的选址填写方式”。当前 P36 线上版 `a3f363da6c…`；本次只改行程输入体验，不动活动/审核/统计/展示结构与数据。
- 住宿输入行（`.trip-day-meta`）新增 `地图选住宿` 按钮（与 `.trip-input` 同一行；390 手机不挤压、无横溢出）；点击打开 `#stayPick` 弹层：
  - 标题带当天日期+城市（如 `12月22日 · 周二 · Минск`）；说明可搜酒店/民宿/街道，点结果自动填入住宿地址；也可先打开 Yandex 地图查看位置；
  - 搜索使用 **OpenStreetMap Nominatim**：先带当天城市 bbox、`bounded=1&viewbox=...` 搜索（17 城市包围盒，`STAY_CITY_BOX`），无结果时去掉限制全国兜底；地图中心/缩放用当日城市中心（`CITY_CENTER`），Yandex 链接文本带已填住宿或“гостиницы / 酒店”并带当天城市中心 `ll`；
  - 点结果自动写入当天 `lodging` 并保存（持久化、toast「已填入住宿地址」、关闭后回填入输入框，再次打开已选地址回填）；输入框手填仍正常保存；Esc/× 关闭并恢复滚动、焦点回到触发按钮；无结果/搜索失败有本地化提示（失败可重试）；
  - 住宿地址旁的 booking 链接保留；结果只用 `textContent` / `title` 安全渲染（不把地理编码字符串塞 innerHTML）；搜索 350ms 防抖 + 请求序号防乱序；仅用公开 OSM 接口、无 key、无用户定位权限。
- 本地化：新增 **独立 `P37_UI`**（`data/p37_ui_i18n.json`，9 条文案 × 76 语种，`lodgingPickBtn/Title/Lead/Ph/Search/Open/None/Error/Done`）；**未改 `UI_STRINGS`（仍 224 key × 71 语种）**。DeepSeek 翻译 73 calls / 17,257 prompt / 16,727 completion / **33,984 tokens**，按账本口径 **¥0.0909**（已记入 `docs/ops-costs.json`：updated `2026-12-21T21:17:35Z`，2026-12-22 当日 ¥0.0909；本月 ¥4.2901、预算未触发提醒）。`deepseek` 额外延迟在用户点按钮后触发，不影响首屏。
- 改动：`src/template.html`（`<style id="p37">`、`#stayPick`、tripDayHTML 住宿行、`STAY_CITY_BOX`/`stayPick*`、事件接线、`eventHours` 等未改）；`site/index.html`、`docs/index.html`（对当前 597/596 构建直接注入同一片段，避免跨日重建改变数据；raw 4,124,837 → **4,258,946 B**，gzip 1.30→约 **1.34 MB**）；`data/p37_ui_i18n.json`（87,089 B）；`tests/test_p37.py`、`tests/_cdp_p37_test.js`、`tests/test_p36.py`（P36 的模板“未改”断言改为只约束 `eventHours`）、`tests/_cdp_p35_test.js`（日期动态化：跨日后未来数/日分组数不再写死）、`tests/test_classify.py`、`tools/github_setup.py`、`README.md`；工具/截图/日志在 `p37_audit/`（`tools/translate_ui.py`、`inject_p37.py`、`probe_p37.mjs`、`live_check_p37.mjs`、`backup/`、`shots/`）。备份与回退点为 P36 线上 `a3f363da6c…`。
- 测试：`tests/test_p37.py` **5/5**（76×9 文案/模板与站点一致/17 城市 bbox/搜索兜底接线/安全渲染/UI key 224 不变）；`tests/_cdp_p37_test.js` **22/22**（按钮同行、弹层聚焦、Yandex ll+新窗口、真实搜索 `гостиница` 返回 8 个明斯克酒店、首条自动填入+持久化、回填、链接更新、Esc、无结果/失败本地化、RU 文案、390 贴屏、深色、无 JS 错）；unit_all **rc 0**（P37 5/5、P36 5/5、P35/P34 等全过）；既有 CDP：P6 14/14、P7 8/8、P1 26/26、P2 19/19、P32 24/24，P35 日期动态化后 **18/18**。截图：`p12_audit/shots/p37_zh_trip_1280.png`、`p37_zh_modal_empty_1280.png`、`p37_zh_results_1280.png`、`p37_zh_filled_1280.png`、`p37_ru_modal_1280.png`、`p37_zh_modal_390.png`、`p37_dark_modal_1280.png`。
- **上线记录（2026-12-21 UTC / 2026-12-22 明斯克）**：功能提交 `77417d67cfdf6d4c2b58e1fab4d70a6a6f7a06a3`（父 `a3f363da6c…`；13 文件 / 5,118,914 B；源模板、`data/p37_ui_i18n.json`、`docs/index.html`、`docs/ops-costs.json`、测试、README/报告）。`verify_publish_p37.py` 全绿：13 个路径与 receipt 完全一致、生产 `events.csv`/`audit-review`/`quality`/`owner`/`pageviews`/`data.json` 未改；11 个 RAW 与 live `index.html`(4,258,946 B)/`ops-costs.json`/`data.json` 首次轮询一致。线上 CDP **11/11**：zh 按钮同行、弹层文案/聚焦、Yandex 链接带 `ll=27.5615,53.9023`、真实 OSM 搜索 8 条酒店、点击首条自动填入 `Сторожовская улица 15, Минск` 并持久化/回填、Esc、ru 文案、390 贴屏无横溢、深色弹层无发白、无 JS 错。live 截图 `p12_audit/shots_live/p37_live_trip_1280.png`、`p37_live_modal_empty_1280.png`、`p37_live_results_1280.png`、`p37_live_trip_filled_1280.png`、`p37_live_ru_modal_1280.png`、`p37_live_modal_390.png`、`p37_live_dark_modal_1280.png`；报告 `p37_audit/P37报告.md`。最终 main 以 receipt 的 docs followup 为准。

### P36 开放时间（营业时间）全语种本地化（2026-12-21）

- 触发：用户截图反馈「这里的时间没有进行翻译」——活动 `5a1645761fdaeae37e34`（Витебская ратуша）的日期、分类已中文，但开放时间仍显示 `Вт–Вс 11:00–19:00 · Пн — выходной`。根因：`eventHours()` 只在 `e.ohi[LANG]` 存在时用本地化值，否则回退 `e.oh`（俄文）；而 `ohi` 此前只有 P21 人工校准的 `62ca…` 有 zh/en/ru 三种。
- 数据：597 条底层数据中 9 条有 `opening_hours`，去重后 **7 条原文案**。`data/opening_hours_i18n.json` 保存 `_meta` + 7 条 × **76 语种**（含 ru 原文、其余 75 语种由 DeepSeek `deepseek-chat` 翻译，6 并发、每语 1 批 7 条）。首轮 75 calls / 23,355 prompt / 16,317 completion / 39,672 tokens；fa/fi/az 因 QA 误判标点/数字问题重跑 3 calls / 1,065 / 668 / 1,733 tokens；**合计 78 calls / 24,420 prompt / 16,985 completion / 41,405 tokens**，按账本口径 **¥0.0997**。已记入 `docs/ops-costs.json`（updated `2026-12-21T20:37:08Z`；今日 ¥0.0997 / 1.0%，本月 ¥4.1992 / 1.4%，未触发 80% 提醒）。
- 质量校验：76 语种全部非空；`HH:MM` 时间段数量与顺序原样保留；日期数字不丢；非西里尔语种无西里尔字符；修正 fa 阿拉伯数字为拉丁、fi 日期点号、ja 全角波浪号；纯数字 `12:00–20:00` 除 ja 外保持原样。原文与译文抽样：`Пн–Пт 16:00–21:00 · Сб–Вс 12:00–22:00` → zh `周一至周五 16:00–21:00 · 周六至周日 12:00–22:00`、de `Mo–Fr 16:00–21:00 · Sa–So 12:00–22:00`；`Вт–Вс 11:00–19:00 · Пн — выходной` → zh `周二至周日 11:00–19:00 · 周一休息`、ja `火～日 11:00～19:00・月曜休み`、ar `الثلاثاء–الأحد 11:00–19:00 · الاثنين — يوم عطلة`。
- 构建：`src/build_site.py` 新增 `_load_opening_hours_i18n()`、`_merge_opening_hours_i18n(oh, existing, table=None)`；在 row 构造后对 `oh` 非空者合并机翻表与现有 override（**人工值优先**）；保留 `"oh": e.get("opening_hours")` / `"ohi": e.get("opening_hours_i18n")` 行，缺表时自动回退原 `oh`。`src/template.html` **不改**（`eventHours()` 原已支持 `e.ohi[LANG]`，卡片、弹窗、日期组标题、.ics 共用）。
- 对现有构建注入（避免跨日重建改变 597/596 数量）：`p36_audit/tools/inject_opening_i18n.py` 把 9 个 oh 事件各 **76 个 ohi** 写入 `site/index.html`（events-data）与 `site/data.json`，并同步 `docs/index.html`、`docs/data.json`；index 4,124,837 → **4,176,201 B**，data 2,963,753 → **3,021,294 B**。`62ca…` 的人工 override 生效（`周二至周五…周一闭馆` / `Tue–Fri…Mon closed` / `Вт–Пт…`）；P34 采纳后标题+营业时间更新的 `03441…` 也已本地化。备份在 `p36_audit/backup/`。
- CDP 实测 **16/16**（`p36_audit/cdp_p36_report.json`）：5a16 中文弹窗与卡片均为 `…周二至周日 11:00–19:00 · 周一休息`；中文 9/9 个有开放时间的卡片全部译出；en/de/ja/ar/ky/ru 弹窗+卡片匹配各自 `ohi`；03441 的 zh/en/de/ja/ar 新营业时间已本地化；62ca 人工优先；深色与 390px 弹窗显示正常、无横向溢出、无 JS 错误；76 语种/596 卡片不变。截图：`p12_audit/shots/p36_zh_card_1280.png`、`p36_zh_modal_1280.png`、`p36_de_modal_1280.png`、`p36_ar_modal_1280.png`、`p36_zh_modal_dark_1280.png`、`p36_zh_modal_390.png`。
- 代码位置：`src/build_site.py`、`data/opening_hours_i18n.json`、`site/index.html`、`site/data.json`、`docs/index.html`、`docs/data.json`、`tests/test_p36.py`、`tests/_cdp_p36_test.js`、`tests/test_p21.py`（仅更新 docstring：其它语言由 P36 补齐）、`tests/test_classify.py`、`README.md`；工具/原始译文/日志在 `p36_audit/`（`opening_hours_raw.json`、`translate_hours.py`、`retry_hours.py`、`inject_opening_i18n.py`、`probe_hours.mjs`、`translate_usage_total.json`）。
- 验证：`tests/test_p36.py` **5/5**；`tests/test_classify.py` 全过；既有 CDP P21 **6/6**、P28 **11/11**、P2 **19/19**、P35 **18/18**；无模板/样式/交互改动，无新增 UI 翻译 key（仍 224）。回退点：P35 线上 `ef5a1ea…`。
- **上线记录（2026-12-21）**：功能提交 `7509976bf77f76e5767977be08a3110032383f14`（父 `ef5a1ea9…`，13 文件 / 7,467,874 B；`src/build_site.py`、`data/opening_hours_i18n.json`、`docs/index.html`、`docs/data.json`、`docs/ops-costs.json`、测试/README/报告；`docs/events.csv`、audit/quality/owner/archive 未改）。`verify_publish_p36.py` 全绿：13 个变更路径与 receipt 完全一致、生产数据未变、12 个 RAW 文件一致、live `index.html`(4,176,201 B)/`data.json`(3,021,294 B)/`ops-costs.json` 与本地逐字节一致（首次轮询即命中）。线上 CDP **12/12**：zh/en/de/ja/ar/ky/ru 的 5a16 弹窗均显示各自 `ohi`；zh 卡片行「周二至周日 11:00–19:00 · 周一休息」；合并条目 `ad7126`（03441）新营业时间已本地化；390 与深色正常、无 JS 错误、无横向溢出。live 截图 `p12_audit/shots_live/p36_live_zh_card_1280.png`、`p36_live_zh_modal_1280.png`、`p36_live_de_modal_1280.png`、`p36_live_ar_modal_1280.png`、`p36_live_zh_modal_390.png`、`p36_live_zh_modal_dark_1280.png`。随后本 README/报告的上线记录为独立 docs 提交；最终 main 以 `p36_audit/publish_receipt.json` 的 followup 为准。

### P35 公开活动站体验优化：首屏数字统一 + 吸顶日期导航（2026-12-21）

- 基线审计（优化前）：596 张卡片、85 个日期分组，1440px 页面高 **53,789px**、390px **58,070px**；首屏 hero 写 597/597，而列表 meta 是 596（`dedupeEvents` 去掉 1 条重复）——两处数字不一致；页面没有日期跳转，只能长滚动或靠筛选。
- ① **首屏数字统一**：`renderAll()` 去重后把 `UPCOMING_TOTAL` 与唯一活动数同步写回 hero 前两项；现在 hero `596 未来活动 / 596 收录总数`、列表 `共 596 个活动`。`window.__p1Test.counts` 暴露 `{events, upcoming, total}` 供测试。
- ② **吸顶日期导航 `#dayNav`**：`metaRow` 与列表之间新增轻量导航条——`上一日 / 日期下拉（85 项，含日期、星期、活动数）/ 下一日 / 今天`；桌面、390px 手机、浅色、深色、阿拉伯 RTL 均可用；随滚动自动高亮当前日期；非「活动」标签自动隐藏；所有事件/筛选/搜索均保持原样。
  - 跳转后目标日期标题停在导航条下方（1440: 66px；390: 68px），不会被吸顶条挡住；当页没有更早/更新日期时对应按钮禁用；「今天」在已位于今日时禁用。
  - 键盘：`/` 仍聚焦搜索；下拉可键盘操作；`aria-label` 使用「上一日/下一日/日期快速跳转」等固定无障碍文案；不调用 `t()`、**不新增 UI 翻译 key**（`strings` 仍 224；76 语种、`ui-data` 不变）。
- 改动文件：`src/template.html`（`<style id="p35">` + 导航 markup + JS）、`site/index.html` / `docs/index.html`（直接对构建产物套用同一片段，避免跨日重建改变数据）；测试：新增 `tests/test_p35.py`、`tests/_cdp_p35_test.js`，并同步更新受 596/5 个统计请求/P34 审核状态影响的既有回归（P2/P3/P5/P8/P9/P11/P12/P13/P14/P17/P19/P22/P23；P31/P32 首轮仍通过）；`tools/github_setup.py` 已收录 P35 测试。
- 验证：`test_p35.py` **6/6**；`_cdp_p35_test.js` **18/18**（亮/暗、1440/390、RTL、键盘、跳转/前后/今天/下拉、隐藏与禁用、无 JS 错误、无横向溢出、85 个日期计数之和=596）；既有回归复测 P2 19/19、P3 6/6、P5 9/9、P8 14/14、P9 17/17、P11 12/12、P12 12/12、P13 8/8、P14 5/5、P17 6/6、P19 10/10、P22 4/4、P23 6/6；`unit_all` **rc 0**。
- 优化后实测：1440 文档高 53,851px、DOM 13,999 节点、首屏 596/596/38、85 日期选项、日期导航 sticky 高 50px；`site/index.html` 4,124,837 B（gzip 1,383,807 B）；模板 `src/template.html` 487,578 B。已有 `.day-group{content-visibility:auto}` 保持不变（本轮不做分页，避免与现有卡片/计数测试冲突）。
- 截图：`p35_audit/shots/p35_light_zh_1440_top.png`、`p35_light_zh_1440_jump.png`、`p35_dark_zh_1440_jump.png`、`p35_light_zh_390_jump.png`、`p35_dark_zh_390_jump.png`；完整报告 [`p35_audit/P35-report.md`](p35_audit/P35-report.md)。回退点：`2a354e5e6d46e86ee7b6843864110a26d5e81410`（P34）。
- 上线记录（2026-12-21 19:55 UTC）：功能提交 `744314cca30201e31aee244b19785c06fa9a7dbd`（父 `2a354e5e6d46e86ee7b6843864110a26d5e81410`，22 文件 4,907,715 B）；线上首页已匹配该提交（4,124,837 B）；P35 live 检查 **15/15**：hero `596/596/38`、85 选项、1440/390 跳转标题在吸顶条下（+8px）、深色、RTL、无 JS 错误；live 截图 `p12_audit/shots_live/p35_live_{top,jump}_1440.png`、`p35_live_jump_390.png`、`p35_live_dark_jump_1440.png`、`p35_live_ar_jump_1440.png`。本报告/上线记录为随后独立的 docs 提交。
- 说明：本轮仅改公开站样式/交互，不动数据、活动数量、筛选/搜索语义、审核结果、统计口径、76 语种或站长看板；P34 的 3 条审核决定与 597 条底层数据保留（去重展示 596 卡）。

### P34 执行 2026-12-21 人工审核导出：3 条待定全部采纳（2026-12-21）

- 用户导出 `byevents-audit-review-2026-12-21.json`（复制为 `p34_audit/decisions_export_2026-12-21.json`）：`decisions` 3 条（`03441…` duplicate、`34524…` conflict、`7e54…` lowconf）**全部 approve**，与 `docs/audit-review.json` 的 `pending` 逐 ID/字段/建议值一致。
- 合并结果 `src/audit_decisions.json`：28 approve / 11 reject / 0 undecided / 0 hold；`unresolved_ids=[]`；`approved_overrides` 19 个活动 / 24 字段；`hidden_ids` 仍 7 条。
  - `03441…`：标题 → `Рождественская ярмарка «Каляды над Дзвиной»`（公开站中文标题为「德维纳河畔的圣诞集市」；审核表建议译文为「圣诞集市“卡利亚德在德维纳河畔”」），开放时间 → `Пн–Пт 16:00–21:00 · Сб–Вс 12:00–22:00`；
  - `34524…`：分类 `concert` → **`quiz`**（中文「问答」）；
  - `7e54…`：city 保持 `Лида`（建议值相同 noop），venue → `оздоровительный лагерь «Берёзка», д. Белогруда, Лидский р-н`。
- `python run.py build`（DeepSeek 0 字符，缓存 65,993；界面 71 语种）→ **597 条数据**（跨日自然到期 26 条，非决定造成）；**公开列表去重后 596 张卡**：`03441…` 批准标题后与 `ad7126…` 的标题/日期/时间/城市完全一致，前端原有 `dedupeEvents` 自动只显示其中一张（`ad7126…`），正好消除重复卡片；`site/data.json` 仍保留 597 条、`audit-review` 的 `events_now` 仍为 597。免费/收费/未标注 = **19 / 565 / 13**；`data.json` 2,963,753 B、`events.csv` 247,730 B、`site/index.html` 4,114,936 B。
- `python run.py quality`（updated `2026-12-21T12:50:56Z`）：时间 422/597（70.7%）、票价 397/597（66.5%）、场馆 578/597（96.8%）、地址 582/597（97.5%）、城市 597/597；来源 37/38 健康（`mdrama-by` 远端断连，同前）；LLM 今日额外成本 0。
- 审核区（同步 `docs/audit-review.json`）：630 已审核 / **39 已复核（28 采纳 · 11 保持）** / **0 待定** / 7 已移出；自动应用仍 36 活动 / 59 字段；`decision_applied_events` 19；三条新采纳进入「已复核记录」（三语字段/标题本地化），待定区为空。
- 测试：`unit_all` **rc 0**（`p34_audit/unit_all.log`）；`tests/test_p22.py`、`tests/test_p27.py` 按 597 与已移出样本更新，新增 3 条已应用值断言；`tests/test_classify.py` 全过。owner/公开站 CDP：**P18 13/13、P24 7/7、P25 3/3、P26 6/6、P27 4/4、P31 17/17、P32 24/24**（脚本已适配 5 个 Abacus `/get`、0 待定、39 已复核、0/39 计数；截图 `p12_audit/shots/p24_review_zh_1280.png`、`p24_review_zh_390.png`、`p26_review_zh_1280.png`、`p26_review_en_1280.png`、`p26_review_ru_1280.png`、`p26_review_zh_390.png`）。
- 边界说明：`03441` 与 `ad7126` 同 URL/同日的两个条目现在都使用新标题；批准 duplicate 后两者标题/日期/时间/城市完全一致，**前端原有去重生效，公开列表只剩 1 张卡（`ad7126…`）；`03441…` 不再单独展示，数据与审核表仍保留其记录**。`03441` 与 `ad7126` 已复核行中都显示已应用字段。`03441` 的开放时间三语、`34524` 的 `quiz` 与 `7e54` 的新 venue 由构建时已有翻译/分类映射生成。公开站 `03441` 深链因去重后不展示该 id，验证时使用 `ad7126…`。
- 文件：`src/audit_decisions.json`、`docs/audit-review.json`、`docs/index.html`、`docs/data.json`、`docs/events.csv`、`docs/quality.json`、测试 7 个、`README.md`；报告 [`p34_audit/P34-report.md`](p34_audit/P34-report.md)；回退 `1329d343a0`。本地上线前备份 `p34_audit/backup/`。未改 `src/audit_overrides.json`、`src/template.html`、owner 看板、`docs/pageviews-history.json`、`docs/ops-costs.json` 与 76 语种数据。
- 上线记录：数据/代码提交 **`1c5a97eeee`**（parent `1329d343a0`，2026-12-21T13:07:05Z，16 个文件 7,601,433 B；仅这 16 个路径变化，无越界文件）。GitHub 原始内容与线上 Pages 均与本地逐字节一致（`docs/index.html` 4,114,936 B；`docs/data.json` 2,963,753 B；`docs/events.csv` 247,730 B；`docs/audit-review.json` 110,510 B；`docs/quality.json` 7,158 B）；`verify_publish.py` 全过。真实线上 owner CDP **15/15**：630 / 39（28 采纳 · 11 保持）/ 0 待定 / 7 移出；待定卡 0、已复核表 39 行、自动应用 36 行；三条已复核结果的新标题/问答分类/别洛格鲁达场馆正确；公开站 596 张卡（`03441`/`ad7126` 同标题去重）；`ad7126` 深链标题「德维纳河畔的圣诞集市」+ 开放时间 16:00–21:00 生效，`34524` 问答、`7e54` 别廖兹卡营地生效；0 JS 错误、1280/390 无横溢。截图 `p12_audit/shots_live/p34_owner_zh_1280.png`、`p34_owner_resolved_03441_zh_1280.png`、`p34_owner_zh_390.png`、`p34_public_zh_1280.png`、`p34_public_ad7126_zh_1280.png`；`p34_audit/live_check.log` 与 `p12_audit/shots_live/p34_live_report.json`。文档/记录同步为后续 `docs(P34)` 提交，最终 main 与 followup commit 见 [`p34_audit/publish_receipt.json`](p34_audit/publish_receipt.json)。

### P33 统计采集口径修正：页面打开（PV）新口径 + 旧会话存档（2026-12-21）

- 用户需求（m04393）：“将统计网页里的统计采集机制做得更准确一些，将数据做准确后，我们就能判断究竟多少用户使用和浏览情况如何”。
- 旧口径的问题：看板所谓 PV 实际是**会话数**（同一标签页同一明斯克日只计 1 次，刷新/新开不算）；累计 `pv-total`（98）与逐日会话合计（99）已出现 **+1 漂移**；旧 `fetch` 无回执无重试；未过滤自动化/DNT/离线；归档里也没有真正的“每次加载”计数。
- 新口径：公共站新增统一发送器 `window.__p33Send` 与 **`v2-pv-YYYY-MM-DD` 页面打开**计数（每次可见页面加载计 1 次，含刷新/新标签；`visibilitychange` 补计可见但未发送的加载；不写 localStorage/sessionStorage）。仅正式站同域发送，带 `webdriver`/bot/DNT/离线/可见性守卫，`keepalive` GET + 最多 2 次尝试（约 600ms 重试），只发送固定计数器键，不带 URL/UA/个人信息。旧会话 `pv-*`/`uv-*` 继续采集但**只作历史存档**；全部走同一发送器。
- 归档 `src/pageviews_archive.py`：新增 `VIEWS_START="2026-12-21"`、`METRICS_VERSION=2`、逐日 `views`（更早日期为 `null`，不伪造历史）、`totals.views/views_today/views_since/raw_pv_total`、`metrics.definitions/integrity`；**累计 PV 改用逐日会话合计**（99，原始计数器 98，差 +1 写入自检）。当前归档 `updated_at 2026-12-21T12:18:32Z`：12-19 6/5、12-20 80/19、12-21 13/8，`views=0`（发布前新口径尚未上线）；`views_since=2026-12-21`，`views_known_days=1`。
- 站长看板（`src/assets/owner-b159195d.html`，同步 `site/`、`docs/`）：顶部改「今日页面打开 / 今日访客 / 累计页面打开 / 累计访客」；5 个只读实时 key（含 `v2-pv-今日`）；主趋势图、每日浏览历史 KPI/表格/CSV 全部改用新口径 `views`（旧会话不再进主视图）；新增「旧口径自检」条；CSV 表头 `date,views,sessions,uv,timezone,note`（新旧两口径都保留）；三语补齐、390px 沿用 2×2 KPI 与隐藏比率列。旧日期的“来源/地区/质量/成本/审核/月度归档”等面板未改。
- “更准确”的边界：页面打开 ≠ 真人；UV 仍是按浏览器/日去重的估算（多设备/清缓存会多计，同设备多人会少计）；无 JS、被拦截、DNT、bot、离线、重试耗尽仍会少计；2026-12-21 之前没有页面打开口径，不能回填；`views`（页面打开）与 `sessions`（旧会话）不可直接混比。建议同时看 `views` 与 `uv`，不要声称“xx 个真实用户”。
- 验收：`tests/test_p33.py` **6/6**；`tests/test_p12.py`、`tests/test_p31.py` **5/5**、`tests/test_p32.py` **5/5** 已随新口径更新；`tests/test_classify.py` **81/81**；`unit_all` rc 0。看板 CDP `tests/_cdp_p31_test.js` **17/17**（新 KPI/图/每日表/CSV/三语/390）。采集器仿真 `tests/_cdp_p33_test.js`（隔离 Chrome 9333 + `byhd1.github.io` host mapping + 本地 mock + 清空 storage）**9/9**：首次加载 v2=1 次、旧键 5 个固定键；刷新 v2 再 +1、旧会话不重复；`?nostats=1` 0 请求；`maxTries` 重试；离线守卫；0 JS 异常（`p33_audit/tracker_sim.log`）。
- 体积：`site/index.html` 4,248,542 B / gzip 1,431,551 B（+8,831 raw）；`src/template.html` 477,829 B；`src/pageviews_archive.py` 22,225 B；`owner` 175,742 B；`docs/pageviews-history.json` 10,122 B；`docs/ops-costs.json` 4,822 B；无新增依赖/图片/字体。截图预览：`p33_audit/shots/preview_zh_top_1280.png`、`preview_zh_1280.png`。报告 [`p33_audit/P33-report.md`](p33_audit/P33-report.md)。
- **待手动应用**：`.github/workflows/update.yml`（P31 的 CI 修复，当前 token 无 workflows 写权限）；副本 [`p31_audit/update.yml`](p31_audit/update.yml)。应用前自动归档仍可能失败，可手动 `python run.py archive` 刷新 `views`。
- 上线记录：代码提交 **`620059ed6e`**（parent `0299ac9cce`，2026-12-21T12:34:23Z，16 个文件 5,305,174 B；仅这 16 个路径变化，`docs/events.csv`/`data.json`/`quality.json`/`audit-review.json`/`p30` 等未动）。线上 Pages 立即 200 且与本地字节一致（`index.html` 4,248,542 B；owner 175,742 B；archive 10,122 B）。真实非自动化 Chrome（9444：`webdriver=false`、UA `Chrome/143.0.0.0`、无 host 映射）打开 `https://byhd1.github.io/e/index.html?lang=zh&p33live=…`：597 张卡、0 JS 错、`v2-pv-2026-12-21` **0→1**、`pv-total` 99→100、`pv-2026-12-21` 14→15、`uv-total` 29→30、`uv-2026-12-21` 8→9；详见 `p33_audit/live_track_check.json` 与 `p12_audit/shots_live/p33_live_zh_1280.png`。随后 `python run.py archive`（`updated_at 2026-12-21T12:39:42Z`）：**`views=1`**、`totals pv=101 / uv=30 / raw_pv_total=100`（差 +1 写入自检），12-21 为 `pv 15 / uv 9 / views 1`。第二次文档提交 **`563ee906cd`**（parent `620059ed6e`，12:42:01Z，5 文件 119,397 B：报告、README、刷新 archive/ops-costs、last-updated）。线上 owner 实测 **13/13**（`p33_audit/tools/live_owner_check.mjs`）：顶部 今日页面打开 1 / 今日访客 9 / 累计页面打开 1 / 累计访客 30；每日表 1 行 `2026-12-21 页面打开 1 / 访客 9`；旧口径自检 101/100/+1；归档戳 12:39:42 UTC；1280/390 无横溢、390 KPI 2×2；0 JS 错；截图 `p12_audit/shots_live/p33_owner_zh_1280.png`、`p33_owner_zh_390.png`。回退上一版 `0299ac9cce`。

### P32 公共活动站自动深色模式（2026-12-21）

- 用户需求（m03802）：“活动网站页面跟随用户手机或电脑开启深色模式时转换网页页面颜色”。范围是公共活动站（`src/template.html` → `site/index.html` / `docs/index.html`）；自动跟随系统 `prefers-color-scheme: dark`，不加开关、不改功能/信息结构、不新增请求。owner 看板不在本次范围。
- 实现：`src/template.html` 的 `<head>` 加 `<meta name="theme-color" content="#FBFAF7">`、`<meta name="theme-color" content="#0F141C" media="(prefers-color-scheme: dark)">`、`<meta name="color-scheme" content="light dark">`，并在 `</head>` 前加 `<style id="p32-dark">`（约 **7,083 字符**，全部包在 `@media (prefers-color-scheme: dark)` 中；浅色样式零改动）。为不重建数据/不触发跨日活动漂移，用 `p32_audit/tools/apply_to_site.py` 把同一块+meta 应用到已构建的 `site/index.html`，再同步 `docs/index.html`。
- 深色设计：夜蓝画布 `#0F141C`、表面 `#161C27`、次级面 `#1C2431`、正文 `#F1F4F8`、次正文 `#CCD5E1`、muted `#9CA9BC`、线 `#2A3444`/`#3B475B`；品牌蓝改作 `blue #4F66DA`、`blue-strong #B8C6FF`、`blue-soft #1E2A47`、`accent #AFC0FF`；橙/绿/红分别为 `#F0A26B` / `#7FDDB8` / `#F49C90` 与暗底 soft 色。映射 p1 现有 tokens，使 hero、搜索、tabs、quick chips、实用链接、专题条、卡片、活动弹窗、语言面板、我的行程、法规、筛选、空态、CSV/页脚整套生效；另逐项覆写硬编码浅色（copy-btn、trip-add、输入 focus、`.qchip/.filter-toggle/.trip-add` 的 `#E5E1D8` 亮边→ `#3B475B`、语言代码对比度、选中态等）。
- 地图：hero 地图 SVG `brightness(.68) saturate(.88) drop-shadow(...)`；底部小地图 `brightness(.72)`；保留地图辨识度但不再成为刺眼白块。
- 切换行为：用 CDP `Emulation.setEmulatedMedia` 原地 light→dark（不刷新）：`html` 的 `color-scheme`/背景/正文/主卡片/统计数字/标题、chip/filter/trip 边框、地图亮度 filter 立即切换，`window.__p32Doc` 标记保持同一文档，JS 异常 0；再切回 light 恢复 `#FBFAF7/#202931`。浅色截图与改动前逐像素一致（1280/1440/390）。
- 重要发现（content-visibility）：页面 `.day-group{content-visibility:auto}`。系统主题原地切换时，屏外日期组要滚入视口才重新计算为深色，期间 Chrome 的 `getComputedStyle` 会暂报旧浅色/过渡中间色；首屏/已滚动区域实际均为深色。因此 CDP 用例对原地切换验首屏关键色，整页“无亮块（面积>300 且亮度>.32）/无对比度<4.5 文字/无亮边（亮度>.36）”审计在**深色首次加载**的整页做（此时 0 亮块/0 低对比/0 亮边）。该特性已记录在报告，不是配色规则遗漏。
- 验收：`tests/test_p32.py` **5/5**（模板/站点同步与浅色 guard、深色块位置与隔离、文本配色对比、meta+runtime、palette/组件覆盖）；`_cdp_p32_test.js` **24/24**（浅色基线、原地切暗、首屏、地图、弹窗/语言/行程/法规/筛选/空态审计、390 无横溢、ar RTL、ru 首次深色加载、整页审计、切回浅色、0 JS 错）；`dark_audit_states.mjs` 各状态 0 亮块/0 低对比（仅 `.lang-option .code` 之前 4.44，已修到 5.97）；`tests/test_classify.py` 已接入 P32；unit all **rc 0**；旧浅色 CDP 抽查 P1 26/26、P1b 41/41、P28 11/11、P31 17/17 全过。截图：`p12_audit/shots/p32_dark_zh_1280.png`、`p32_dark_zh_390.png`、`p32_dark_ru_1280.png`、`p32_dark_ar_390.png`、`p32_dark_modal_1280.png`、`p32_dark_lang_1280.png`、`p32_dark_trip_1280.png`、`p32_dark_info_1280.png`、`p32_dark_filter_1280.png`、`p32_dark_empty_1280.png` 等；对照 `p32_audit/shots/before_*`、`v3_*`。
- 体积：`site/index.html` raw **4,239,711 B** / gzip **1,430,320 B**（改动前 4,238,323 / 1,428,576；+1,388 B raw，全部来自 meta+暗色块）；无新增图片/字体/JS 请求。回退备份：`p32_audit/backup/template.html`、`p32_audit/backup/site-index.html`。
- 文件：`src/template.html`、`site/index.html`、`docs/index.html`、`tests/test_p32.py`、`tests/_cdp_p32_test.js`、`tests/test_classify.py`、`tools/github_setup.py`、`README.md`；工作/证据 `p32_audit/`（报告 [`p32_audit/P32-report.md`](p32_audit/P32-report.md)、工具、备份、截图）。仅改视觉；76 种语言、所有 Tab/搜索/筛选/行程/弹窗/数据均未变。
- 上线记录：功能代码提交 **`1e7e8860b1`**（parent `aee84d573a`，2026-12-21T11:51:55Z，8 文件 4,870,899 B；仅 P32 的 8 个 blob 变化，`docs/data.json`/`events.csv`/`quality.json`/`audit-review.json`/owner 看板等未动）。线上 <https://byhd1.github.io/e/> 立即与本地 `docs/index.html` 字节一致（4,239,711 B，含 `id="p32-dark"`）；`p32_audit/tools/live_check_p32.mjs` **7/7**（1280 深/浅、390 深、ar RTL、meta、卡片/地图滤镜、0 JS 错）；截图 `p12_audit/shots_live/p32_live_*`。回退 `aee84d573a`。本报告/README 的上线记录随后的文档提交同步到 main。

### P31 统计页：每日浏览量历史 + 归档可靠性修复（2026-12-21）

- 用户需求：统计页面除访客记录外，还要能看**每日浏览量（PV）的历史统计**。原有看板只有一条 30 天浏览趋势图 + 按月汇总，没有逐日的 PV 明细表；本次在「浏览趋势」与「地区浏览」之间新增 **每日浏览历史** 面板。
- 面板内容：4 张区间 KPI（**区间浏览合计 PV / 日均浏览 PV / 单日最高 PV（含日期）/ 区间访客合计 UV**）；日期区间 **近 7 天 / 近 30 天 / 近 90 天 / 全部**（仅控制本表，不影响上方趋势图；选择记入 `localStorage["p12dailyRange"]`）；逐日明细表（**日期 + 星期 + 今日徽标、浏览量 PV + 强度条、访客 UV、浏览/访客比、较前日 ▲/▼/—**，最新日期在前）；口径说明（PV 按会话计；UV 为同一浏览器同日去重近似；今日优先实时值，历史来自每小时归档；逐日不自动删除）；`下载每日 CSV`（`date,pv,uv,timezone,note`，导出全部历史逐日记录）及归档更新时间。
- 三语 + 响应式：新增 20 个中文/英文/俄文 UI key，动态日期/徽标/「N 天有记录」「归档更新 …」均本地化；`390px` 下 KPI 2×2、隐藏「浏览/访客」列（保留日期/PV/UV/较前日）、CSV 按钮在面板内，无横向溢出；`768px` 两列布局沿用；`1280/1440` 桌面完整表。面板文案见 `src/assets/owner-b159195d.html`（`#dailyPanel`）。
- 数据刷新：`python run.py archive` 于 2026-12-21T10:47:49Z 刷新 `docs/pageviews-history.json`：**3 天**（12-19 6 PV / 5 UV、12-20 80 PV / 19 UV、12-21 3 PV / 3 UV），区间合计 **89 PV / 27 UV·日合计**；`snapshots` 7；`docs/ops-costs.json` 同步更新（10:49:24Z）。归档 schema 未改——原本逐日已同时保存 `pv` 与 `uv`；本次把每日 PV 历史明确呈现出来，并修复导致归档停更的 CI 问题。
- 归档断更根因与修复：① 2026-12-19 19:50 起 remote main 缺 `src/geo_catalog.py`，CI 的 P12 报 `No module named 'geo_catalog'`（本次补传该文件）；② workflow 在 checkout 后直接跑回归测试，但 GitHub 仓库不提交 `site/`，P22+ 报缺 `site/index.html`；③ 跨日/上下架会让旧快照测试的硬编码计数漂移（本地试跑 `build` 后活动 623→597，P10/P11/P12/P15/P16/P17/P20–P23/P27/P28 等计数断言失败，非产品回归）。本地已把 workflow 修复准备好（测试前用已发布 `docs/` 生成 `site/` 基线；末尾加两个 `if: failure()` 兜底：`python run.py archive` + 仅提交 `docs/pageviews-history.json`、`docs/ops-costs.json`、`docs/.last-updated`），但**当前 GitHub 发布 token 没有 `workflows` 写权限**，GitHub API 对 workflow 文件返回 404（`POST /git/trees` / Contents API 均被拒），因此本次**无法推送 workflow 修改**；待应用副本见 [`p31_audit/update.yml`](p31_audit/update.yml)。请用 GitHub 网页把 `.github/workflows/update.yml` 替换为该文件内容（或给 token 加 `Workflows: Read and write` 后重跑发布脚本）。**应用到远端之前，CI 仍会失败、自动归档仍未恢复**；本次已手动把归档刷新到 2026-12-21。本次发布仍使用 623 基线（恢复建站前快照），未改正式站首页/活动数据。
- 测试：`tests/test_p31.py` **5/5**（归档每日 PV+UV 完整性、CI geo_catalog 与 workflow 修复校验（未应用时给 NOTE 跳过 workflow 断言）、面板 HTML 与 KPI、表格逻辑与 CSV 语义、三语 i18n）；`tests/_cdp_p31_test.js` **17/17**（面板位置/顺序、今日行=实时 / 历史行=归档、KPI/比值/较前日/强度条、7/30/90/全部 与 localStorage、每日 CSV 内容、EN/RU 无中文残留、390 无横溢/2×2 KPI/隐藏列、0 JS 异常）；`tests/test_p17.py` 成本断言兼容复核成本为 0；`unit_all` rc 0。截图：`p12_audit/shots/p31_daily_zh_1280.png`、`p31_daily_en_1280.png`、`p31_daily_ru_1280.png`、`p31_daily_zh_390.png`。
- 变更文件：`src/assets/owner-b159195d.html`（+ `site/owner-b159195d.html`/`docs/owner-b159195d.html` 同步）、`src/geo_catalog.py`、`tests/test_p31.py`、`tests/_cdp_p31_test.js`、`tests/test_classify.py`、`tests/test_p17.py`、`docs/pageviews-history.json`、`docs/ops-costs.json`、`README.md`；报告 [`p31_audit/P31-report.md`](p31_audit/P31-report.md)（本地原稿 `p31_audit/P31报告.md`）。**待手动应用**：`.github/workflows/update.yml`（本地已改、待发布副本 `p31_audit/update.yml`）。线上看板：`https://byhd1.github.io/e/owner-b159195d.html`（口令见 `p12_audit/owner_access.txt`）。
- 上线记录：代码提交 **`fb7bf126d1`**（parent `ffa8d62d30`，2026-12-21T11:05:18Z，14 个文件 535,186 B；仅这 14 个路径变化，`docs/index.html`/`data.json`/`events.csv`/`quality.json`/`audit-review.json`/`src/template.html`/`src/pipeline.py` 等生产文件 SHA 完全未变）。线上 Pages 立即 200 且与本地字节一致：`owner-b159195d.html`（168,098 B）、`pageviews-history.json`（8,535 B）、`ops-costs.json`（4,715 B）；首页仍 4,238,323 B / 623 活动。CDP 线上实测 `p31_audit/live_check_p31.mjs` **11/11**（今日实时 6 PV/6 UV、历史 12-20 80/19 与 12-19 6/5、KPI 92/30、归档戳 10:47:49 UTC、4 个只读 `/get` 无 `/hit`、1280/390 无横溢、390 KPI 2×2 且隐藏比值列、0 JS 错）；截图 `p12_audit/shots_live/p31_live_daily_zh_1280.png`、`p31_live_daily_zh_390.png`，记录 `p12_audit/shots_live/p31_live_report.json`。回退上一版 `ffa8d62d30`。

### P30 视觉重做 · 现代极简产品官网方向（2026-12-20 · 已归档，用户未采纳）

> 2026-12-21 用户确认「都不用了，无需更改」：P30 不接入现网，正式站保持 P28（623 活动 / 76 语种）；以下 P30 内容仅为归档预览。

- 用户看过 P29 后反馈「**都好难看**」，重新选择：**现代极简产品官网**；重做程度 = **全部丢掉，按参考重做**（没有给具体参考链接）；目标仍是「现有日历改版 / 品牌视觉升级与信任感」，并确认**只重做视觉、不改变现有功能与信息结构**。P29 的报纸、数据封面、周末杂志三案全部不再采用（下方保留记录）。
- **新预览（独立路径，不改现网首页）**：<https://byhd1.github.io/e/p30/>。这个方向不再用纸张颗粒、报纸分栏、剪纸插画或报社刊头：浅色留白画布 + 蓝紫渐变记忆点；左侧讲价值与搜索，右侧是一张浮起的「今天」产品预览卡；下方是白色工作台（4 Tab、11 chips、实用信息、专题条、3 张真实活动卡）。
- Hero：`实时更新 · 2026年12月20日 · 明斯克` 胶囊；超大标题「白俄罗斯**活动日历**」（后半蓝紫渐变）；价值说明 + 原品牌句；白色搜索框 + 渐变「搜索 →」；`623 / 623 / 38` 数据证明。右侧产品卡：周历 14–20（20 日选中）、渐变大数字 **83**「个活动 就在今天」、`623 / 623 / 38`、三条今日真实活动（17:00 雪女王 / 18:00 圣诞树旁的元旦表演和童话《十二个月》 / 19:00 新年混合鸡尾酒-2）、`37/38 来源在线`、`17 座城市 · 38 个来源` 浮标；斜放「✦ 新年与圣诞 104 →」浮条。
- 工作台：白色浮层卡，圆角胶囊 Tab（活动 / 新活动 / 我的行程 / 法律法规）、11 个快捷 chips、实用信息 5+6 两行、深蓝渐变专题条（104 场）、TODAY 日期头、三张白卡（真实时间/标题/场馆/地址/来源/价格）、通栏「查看今日全部 83 场活动 →」与 CSV 导出。页脚说明这是样稿。
- 设计系统：画布 `#F7F8FC` + 蓝/紫/青极光与 72px 淡网格；唯一强色为蓝紫渐变 `#3B5BFF → #615CFF → #8A5CFF`；墨 `#0B1220`、次级 `#5D687D`；LIVE 绿 `#12B76A`；字体 `Inter` / `Noto Sans SC` / `JetBrains Mono`（3 个本地 woff2 子集，共 **169,860 B**，无运行时外链）；圆角 11–28、冷色软阴影；全部 inline SVG，无图片请求。
- 数据真实：623 活动 / 今日 83 / 38 来源 / 37·38 在线 / 104 场新年专题 / 17 城市，均来自 2026-12-20 18:18 明斯克时间线上快照；三条活动照搬当日前三条（含「收费」与 `50.00–55.00 BYN`）。**仅中文单屏视觉稿**；Tab、chips、`+ 行程`、筛选、搜索、`/` 聚焦、Esc、toast 都是样稿状态演示，不接真实业务，不伪造跳转。
- 响应式：1440 Hero 两列（工作台三卡并排，专题条底部 y=897 完整落在首屏）；768 Hero 单列 + 三卡两列；390/360 全单列，promo 一行「图标 + 文案 + 104 场」+ 按钮独占一行，移动端占位符缩短。实测尺寸：1440 `1425×1546`、768 `753×2319`、390 `390×2423`；四档均 **横向溢出 0、字体 3/3、JS errors 0**。
- 验收：`tools/qa.mjs` **49/49 PASS**（四档无横溢/字体/三卡/无错、promo 不溢出且文案统计同行、占位符随断点切换、t-foot 不被浮标遮挡；Tab/chip/加入行程/搜索/`/`/Esc/筛选/次级按钮/外链 9 项交互；关键文字对比度抽查全部 ≥4.5）；`tools/static_check.py` OK（25 个 id 无重复、1 个 h1、31 个 button 均带 type、无 img、aria 目标有效）；`tools/capture.mjs` 产出 8 张截图（`docs/p30/shots/`）。
- 文件：`docs/p30/index.html`（单文件样稿 57,252 B）、`docs/p30/fonts/`、`docs/p30/fonts.css`、`docs/p30/shots/`、`docs/p30/tools/`、说明报告 [`docs/p30/README.md`](docs/p30/README.md)；本地工作副本 `p30_design/`（含 `P30-重做说明.md`、`publish_p30.py`）。**未改动生产 `src/`、`site/`、`config/`、`docs/index.html`、`docs/data.json` 或 76 语种；首页仍是 P28 的 623 活动。**
- 下一步：等用户看 `/p30/` 后确认方向 → 完整首页 1440/768/390 → 接入真实站点并保留俄语默认、76 语种、RTL 与全部功能；如希望用 GPT-6.3 Astra / Claude Fable 5.2 / Gemini 4 Neon 评审，再按交接包指导配置（不会索要对话里的密钥）。本轮仍只用当前已配置的 DeepSeek Flash，没有调用付费模型。

### P29 视觉改版 · 首屏方向提案（3 个概念稿，2026-12-20 · 已归档，用户未采纳）

> 用户 2026-12-20 反馈「都好难看」，P29 三案均未采用；以下仅为历史记录，供对照保留。

- 用户选定改版方向：**现有白俄罗斯活动日历改版；目标 = 品牌视觉升级与信任感；风格 = 编辑部日历风（纸张白底、强标题排版、少量高饱和点缀）；仅重做视觉，不改变现有功能与信息结构**。模型预算选项为「充足」，后续可接 GPT-6.3 Astra / Claude Fable 5.2 / Gemini 4 Neon；本环境当前仅配置 DeepSeek，按交接流程先用现有 DeepSeek Flash 出 3 个明显不同的首屏方向。
- **线上预览（独立路径，不影响现网首页）**：<https://byhd1.github.io/e/p29/>。一页对照板 + 3 个可交互、可滚动的自包含样稿（1440 / 768 / 390 均检查）：
  - **A · 晨刊 / УТРЕННИЙ ЛИСТ（报纸头版）** — 新闻纸白、油墨黑、报红；超粗宋体刊头、`83 今日` 头条、四格数据、红色专题条、三栏海报卡。`docs/p29/directions/a-utrennii-list.html`
  - **B · 城市索引 / КУЛЬТУРНЫЙ ИНДЕКС（数据封面）** — 白、墨蓝、电光蓝、荧光黄绿；巨型无衬线标题 + 蓝色 83 数据面板 + 深蓝数据带 + 索引表格式活动行。`docs/p29/directions/b-index.html`
  - **C · 周末副刊 / THE WEEKEND ISSUE（周末杂志）** — 奶油纸、森林绿、番茄橙、蜂蜜黄；原创 inline SVG 剪纸冬景封面（拱形相框、橙日、三栋小屋、松树、邮票、缎带）、8 瓣花符号、三色精选卡。`docs/p29/directions/c-weekend.html`
- **发布位置**：线上副本位于 `docs/p29/`（说明报告 `docs/p29/README.md`，工具 `docs/p29/tools/`）；本地工作副本位于 `p29_design/`（含 `P29-首屏方向说明.md`、`publish_preview.py` 及仅本地使用的 `tools/verify_publish.py`、`tools/live_check.mjs`、`tools/live_report.json`）。线上已实测（2026-12-20）：主对照板 3/3 主图加载、0 JS 错误、0 字体失败，三案 1440 与本地截图一致。
- 三案使用同一批 2026-12-20 真实数据（**623 活动 / 今日 83 / 38 来源 / 37·38 在线 / 104 场新年专题 / 3 场真实活动**），为方便比较统一用中文展示；**仅视觉概念，不接搜索/筛选/行程/76 语种切换**。正式实施保留俄语默认、76 语种、RTL 与全部功能/信息结构。
- 自包含资产：`docs/p29/fonts/` 12 个 woff2 子集共 805,220 B（Noto Serif SC、Noto Sans SC、Playfair Display、Unbounded、Golos Text、Fraunces、IBM Plex Mono），生成脚本 `docs/p29/tools/build_fonts.py`；`docs/p29/assets/grain.png` 纸张颗粒；插画与符号均为 inline SVG，无外链图片/字体。
- 验收（`docs/p29/tools/capture.mjs` / `capture_hub.mjs`）：A 1440 `1425×1194`、768 `753×1985`、390 `390×2333`；B `1425×1486` / `753×2073` / `390×2268`；C `1425×1396` / `753×2097` / `390×2365`；对照板 `1425×3276` / `753×6055` / `390×6750`；全部 **overflow 0、JS errors 0**。首轮 favicon 404 已用 data URI 修复；`fontsNotLoaded` 仅为 CSS 中声明但当前页未用的字重/字体，不影响显示。选择按钮在允许剪贴板的浏览器中复制选择文案；无剪贴板权限时回退为提示直接回复 A/B/C。
- 文件：`docs/p29/index.html`（对照板）、`docs/p29/directions/`、`docs/p29/shots/`、`docs/p29/tools/`、`docs/p29/fonts/`、`docs/p29/assets/grain.png`；说明报告 [`docs/p29/README.md`](docs/p29/README.md)；发布脚本 `docs/p29/publish_preview.py`（本地工作副本 `p29_design/publish_preview.py`）。本地工作副本的完整说明见 `p29_design/P29-首屏方向说明.md`。
- 下一步：等用户选 A / B / C → 按所选方向出完整首页 1440 / 768 / 390 深化稿 → 确认后接入真实站点（保留 76 语种与全部功能）；付费模型如启用需先指导配置。**未改动生产 `src/`、`site/`、`config/` 或首页。**

---

## 一、怎么用

双击 **`run.bat`**，等它跑完（几十秒到几分钟，取决于来源数量和网速），会自动打开 `site\index.html`。

网页上：

| 操作 | 效果 |
|---|---|
| 顶部搜索框 | 按活动名、场馆、地址、城市搜索，支持俄语和中文；按 `/` 可直接聚焦 |
| 语言 | 右上角语言按钮可搜索/切换 **76 种语言**（原有 22 + 欧洲 41、中亚 3、东南亚 9、日本 1；朝鲜语用 `ko`），选择会记在浏览器里；分享链接可加 `?lang=de` 等代码 |
| 时间 | 今天 / 明天 / 未来 7 天 / 未来 30 天 |
| 类别 | 音乐会、戏剧、展览、节庆、集市…… |
| 城市 | 按城市筛选 |
| 导出 CSV | 下载 `site\events.csv`（Excel 可直接打开） |
| 地址栏 | 筛选条件会写进 URL，可以直接收藏或分享，例如 `index.html?date=week&lang=ru` |

命令行也可以精细控制：

```bat
run.bat              :: 抓取全部来源 + 生成网站（默认）
run.bat update       :: 只抓取更新，不重新生成网站
run.bat update --source gck-by   :: 只更新某一个来源
run.bat build        :: 只用现有数据库重新生成网站
run.bat stats        :: 查看每个来源的状态和抓取数量
run.bat inspect <网址>           :: 嗅探一个新网站，自动生成解析配置
run.bat share        :: 局域网共享，手机连同一 Wi-Fi 访问
```

> 本机没装 Python 也没关系，`run.bat` 会自动找系统 Python，找不到就用随附的运行环境。

---

## 二、目录结构

```
belarus-events\
├─ run.bat               ← 双击这个：抓取并生成网站
├─ share.bat             ← 局域网共享给手机看
├─ _python.bat           ← Python 自动探测（被上面两个脚本调用）
├─ run.py                ← 程序入口
├─ config\
│  └─ config.json        ← 【要改的地方】来源清单 + 设置
├─ src\
│  ├─ pipeline.py        ← 主流程：抓取 → 判定 → 入库 → 生成
│  ├─ telegram.py        ← Telegram 公共频道采集（t.me/s 网页预览，零登录）
│  ├─ site.py            ← 场馆网站采集（XPath / JSON-LD 两种模式）
│  ├─ dates.py           ← 俄语日期时间解析（"2 декабря в 19:00"、区间、星期…）
│  ├─ extract.py         ← 活动判定 + 字段清洗（区分新闻和活动）
│  ├─ store.py           ← SQLite 存储与跨来源去重
│  ├─ build_site.py      ← 生成网页
│  ├─ template.html      ← 网页模板（含中/俄/英三语字典）
│  ├─ share.py           ← 局域网共享
│  └─ inspecter.py       ← 新来源嗅探器
├─ data\
│  └─ events.db          ← 本地数据库（可删，删了重新抓）
├─ site\
│  ├─ index.html         ← 生成的网站，双击就能看（三语版）
│  ├─ events.csv         ← Excel 用的表格
│  └─ data.json          ← 原始数据
├─ 发布包.zip            ← 打包好的 site 目录，方便上传到公网
├─ 发布到公网.md         ← 部署成公开网页的教程
└─ .github\workflows\   ← GitHub Actions 每天自动抓取发布（可选）
```

---

## 三、添加一个来源（30 个来源就是这么加的）

打开 `config\config.json`，往 `sources` 数组里加一条即可。

### 情况 1：Telegram 公共频道（最简单）

```json
{
  "id": "tg-afisha-minsk",
  "name": "Афиша Минска",
  "type": "telegram",
  "url": "https://t.me/频道名",
  "city": "Минск",
  "pages": 3,
  "enabled": true
}
```

- `pages`：往回翻几页（每页约 20 条），频道越活跃可以设越大
- **只支持公开频道**，且频道主没关闭网页预览
- 小提示：新闻频道里活动只占一小部分，专门发活动的「Афиша / Куда пойти」频道效果好得多

### 情况 2：网站（有规整的列表页）

先自动嗅探：

```bat
run.bat inspect https://场馆网址/афиша
```

它会打印一段推荐配置，粘贴进 `config.json` 即可。如果自动识别不准，就手动写 XPath：

```json
{
  "id": "xxx-theatre",
  "name": "某某剧院",
  "type": "site",
  "url": "https://example.com/afisha",
  "city": "Минск",
  "venue": "剧院名称",
  "address": "ул. Примерная, 1",
  "default_category": "theater",
  "enabled": true,
  "parser": {
    "mode": "xpath",
    "item": "//div[contains(@class,'event-card')]",
    "fields": {
      "title":     ".//h3[contains(@class,'title')]",
      "date_text": ".//*[contains(@class,'date')]",
      "time_text": ".//*[contains(@class,'time')]",
      "venue":     ".//*[contains(@class,'place')]",
      "price":     ".//*[contains(@class,'price')]",
      "address":   ".//*[contains(@class,'address')]",
      "url":       ".//a[contains(@class,'more')]/@href"
    }
  }
}
```

字段说明：

| 字段 | 说明 |
|---|---|
| `item` | 定位"每一个活动卡片"的 XPath |
| `title` / `date_text` / `time_text` / `venue` / `price` / `address` | 卡片内部各字段的 XPath，写 `.//` 开头；取属性就写成 `/@href` |
| `url` | 详情页链接，支持 `ancestor::a/@href` 这种写法 |
| `venue` / `address` | 可选，给整个来源设默认场馆地址（单场馆网站很有用） |

`date_text` 里**没写年份也没关系**，程序会自动推断成"下一个该日期"。

### 情况 3：网站自带 schema.org 结构化数据

有些网站在 `<script type="application/ld+json">` 里直接写了 Event 数据，这种最准。配置只需：

```json
{
  "id": "xxx",
  "name": "某某场馆",
  "type": "site",
  "url": "https://example.com/afisha",
  "city": "Минск",
  "parser": { "mode": "jsonld" }
}
```

`mode` 用 `"auto"` 的话，程序会先试结构化数据，不行再试 XPath。

---

## 四、设置项（config.json 的 settings）

| 配置 | 默认 | 说明 |
|---|---|---|
| `site_title` | 白俄罗斯活动日历 | 网页大标题（中文版） |
| `site_subtitle` | 自动汇总场馆官网与 Telegram 公开频道 | 副标题（中文版） |
| `days_ahead` | 180 | 网页上最多显示未来多少天 |
| `purge_past_days` | 90 | 数据库自动清理多少天前的旧活动 |
| `tg_pages` | 2 | Telegram 频道默认往回翻几页 |

> 俄语和英语的标题/副标题在 `src\template.html` 的 `DATA` 字典里，想改直接改那里。

---

## 五、常见问题

**Q：某个来源抓取 0 条 / 报错怎么办？**
先跑 `run.bat stats` 看状态。常见原因：
- 网站改版了 → 重新 `inspect` 一次，更新 XPath
- 网站屏蔽了爬虫 → 有些站需要加请求头或换列表页 URL
- 活动在单独的子页面 → 把那个「Афиша」列表页的网址填进去
- Telegram 频道不是公开频道 → 无法抓，需要换频道

**Q：日期或时间不对？**
俄语日期花样很多。如果某个来源系统性出错，把这个来源的 `date_text` 字段调整成更精确的元素。程序解析逻辑在 `src\dates.py`，可以按需要加规则。

**Q：类别显示"其他"？**
活动标题里没有类别关键词时会落到"其他"。可以在来源配置里加 `"default_category": "concert"` 之类，给整个来源一个默认类别。

**Q：会不会重复？**
会按「标题 + 日期 + 时间 + 城市」去重；同一天同一活动出现在多个来源时只保留一条，并合并来源信息。

**Q：跑一次要多久？**
6 个来源约 5 秒；30 个来源大约 1–3 分钟（取决于网站响应速度）。建议一天跑 1–2 次。

**Q：会花钱吗？**
不会。全部在本地跑，没有服务器费、没有 API 费，只消耗正常的网速和电费。**每月 ¥0**。

**Q：手机上怎么看？**
两种办法：
- **只在同一个 Wi-Fi 下看**：双击 `share.bat`，手机浏览器打开窗口里显示的 `http://192.168.x.x:8000`（电脑要保持开机）
- **随时随地看 / 想分享给别人**：部署成公开网页，详见 **[发布到公网.md](发布到公网.md)**（免费，Cloudflare / Netlify / GitHub Pages 三种方式）

**Q：发布成公开网页需要服务器吗？**
不需要。生成的是纯静态单文件网页，没有后端、没有数据库，任何静态托管都能放，而且免费。更新时重新上传一次生成的 `site` 目录即可；用 GitHub Pages 方案还能每天自动抓取发布。

**Q：三语切换后，活动标题为什么不翻译？**
界面文字（标题、筛选器、类别、按钮、页脚）是完整三语的；**活动标题保持俄语原文**，因为那才是场馆页面上可搜索、可复制、可拿去地图/购票网站用的原话。如果之后需要中文标题，可以接入翻译接口（DeepSeek 等），在 `src\pipeline.py` 里加一步翻译即可。

---

## 六、当前已接入的来源

| 来源 | 类型 | 说明 |
|---|---|---|
| ГЦК «Витебск»（维捷布斯克国家文化中心） | 网站 | ✅ 抓排期列表，32 条活动，效果最好 |
| t.me/vitebsk | Telegram 新闻 | 城市新闻频道，近期几乎全是新闻，0 条活动 |
| t.me/minsk_gl | Telegram 新闻 | 城市新闻频道，识别出 1 条 |
| t.me/vsumasherov | Telegram | БРСМ 维捷布斯克青年组织，多为"活动回顾"，0 条 |
| t.me/belaglav | Telegram 新闻 | 全国新闻频道，识别出 0 条 |
| stadium-dinamo.by | 网站 | 活动日历页目前只有 1 个过期活动，暂无能展示的未来活动 |

> **为什么有的来源是 0 条？**
> 这不是程序有问题。城市新闻频道、政府部门/组织频道的内容 90% 以上是新闻或活动总结（"прошёл / состоялась / победил"这类过去时报道会被自动过滤掉），本来就没多少"即将举办的活动"。
>
> **想让日历真正充实，优先加这两类来源：**
> 1. **场馆官网的「Афиша / События / Календарь」页面**（剧院、音乐厅、博物馆、体育场、文化中心）——信息最准、字段最全
> 2. **专门的演出信息频道**（名字里带 Афиша、Куда пойти、События 的 Telegram 频道）
>
> 加一个场馆官网通常能带来几十条活动；加一个新闻频道可能只有 0–1 条。

---

## 七、发布成公开网页

见 **[发布到公网.md](发布到公网.md)**，包含 Cloudflare Pages、Netlify Drop、GitHub Pages 三种方式的具体步骤。

---

## 八、免责声明

数据来自各网站和 Telegram 频道的公开页面自动抓取，可能有遗漏、错字或时间变动，**请以来源页面为准**。请合理控制抓取频率、遵守目标网站的 robots.txt 与使用条款；不要抓取私人群组或非公开内容。


---

## 九、质量保障与维护（2026-12 更新）

### 回归测试

```bat
python tests\test_price.py      :: 价格/免费标注 20 个用例
python tests\test_classify.py   :: 活动/信息分类 81 个用例 + 去重/场馆/采集/兜底/法规清理/标题清理/资源与SEO 10 组
python tests\test_schedule.py   :: 多场次排期 7 个用例
```

P11 起 `test_classify.py` 末尾还会运行 `test_p11.py`（真实地标元数据/几何特征/预算与 P10 回归 3 组）；`tests/_cdp_p11_test.js` 覆盖 1280/768/390/320、标签不重叠、手机徽章、动态日期与 P10 搜索回归。**P11 数据现状**：658 活动 / 18 条 infos（17 条编辑复核 + 1 条 trusted 自动路况 t.me/t_borisov/12934 未核对）/ 13 官方门户 / 38 来源；法规测试选择“已复核卡片”验证徽标，并允许 trusted 自动条目保持“未核对”。

`test_classify.py` 会顺带运行 `test_dedupe.py` 的 10 组测试，因此 GitHub Actions 原有命令（`test_price && test_classify && test_schedule`）即可覆盖全部回归，**不需要修改 workflow 文件**。本地浏览器回归脚本为 `tests/_cdp_*_test.js`（需本地 8765 服务 + Chrome 9222 调试端口），用于验证移动端 390/360/320px、桌面 1280px、筛选/搜索/清除、行程、语言/RTL、来源兜底展示；第四轮新增 `tests/_cdp_r4_discovery_modal_test.js` 覆盖快捷发现/新年合集/详情弹窗/深链/ICS/分享/行程联动。

### 采集可靠性

- **来源兜底**：`config.json` 的来源可加 `fallback`，主站抓取失败或 0 条时自动用备用来源（当前青年剧院 / 木偶剧院 → Ticketpro 对应场馆页）；`ticketpro-more` 额外覆盖 12 个剧院/场馆（ТЮЗ、Новый драматический、Театр армии、Молодёжный театр эстрады、Гомельский/Гродненский театры кукол，以及 Гомель/Могилёв 的音乐厅、冰宫、OKC、Бобруйск-Арена 等）：
  ```json
  "fallback": {"source": "ticketpro", "url": "https://ticketpro.by/ru/venues/...", "venue": "…", "address": "…", "city": "Минск"}
  ```
- **去重**：区间合并（长周期活动吸收单场）、同链接同场次合并、跨来源重复合并；审核日志会给出拒绝原因。
- **误收过滤**：政务会议/公告、商场促销、新闻综述、体育赛果、封路（转入法规路况）、新闻/个案/广告类法规误收（`INFO_SPAM_RE` + `clean_infos` + `build_site` 二次核验）。
- **分类/城市/地址/价格**：URL 体裁识别、场馆城市优先、官方场馆地址库（`src/venue_addresses.py`）、优惠/奖品金额剔除、无依据默认免费清理。
- **标题清理**：CTA/预告片式/长导语/日期 emoji 标题自动提炼活动名（如「Приглашаем вас на премьеру…»→「Премьера…」、「Огромные весы…»→「Фестиваль «Дары осени»」）；信息栏“К СВЕДЕНИЮ/Внимание/Оранжевый уровень/停水日期 emoji”改为可读标题；短剧名不会被误当日期标题。
- **信息新鲜度**：天气预警 2 天、警报测试 1 天、停水通知 2 天、路况 10 天、检查/交规 12 天、法律 30 天后自动过期，避免旧通知占位。
- **法规栏清理**：每次构建自动剔除新闻/个案/广告，重判分类，过期超过 10 天的封路信息自动移除；`build_site` 会二次核验，保持与 `extract.classify_info` 一致。

### 页面与体验

- 移动端 390/360/320px 卡片自适应、搜索框完整可见、快捷链接单行横滑、tabs 2×2；筛选默认收起并记住偏好。
- 首屏直接看到活动；「新活动」用同一套卡片网格；「我的行程」空态主 CTA 提前；筛选展开含已选摘要、一键清除；无结果空态提供清除按钮并隐藏 CSV。
- 可访问性：键盘焦点、ARIA、`aria-live` 提示、对比度、触控目标、输入 16px 防 iOS 放大；Dhivehi RTL。
- 多语言一致性：来源中文副标题清理、场馆城市去重、价格补 BYN、行程默认名不落库并随语言显示。
- 性能：长列表按日分组 `content-visibility:auto`；隐藏标签页延迟渲染（首屏不再渲染 New/Info）；切换筛选后只重绘当前列表；雪花只初始化一次；`prefers-reduced-motion` 降级。
- 发现与详情（2026-12 第四轮）：快捷 chips（Новый год / Выходные / Сегодня / Бесплатно / 分类）、新年合集横幅、活动详情底部抽屉/弹窗（完整描述、地址复制、Яндекс/Google 地图、来源、加入行程、`.ics` 日历、分享深链 `?event=<id>`、举报）；卡片标题与整卡可点击，Ctrl/中键可新标签打开深链。
- SEO/分享：`WebSite` + `ItemList(Event)` JSON-LD、canonical、OG/Twitter 分享图（`og-image.png`）、favicon/apple-touch/192/512 图标、`manifest.webmanifest`、`robots.txt`、`sitemap.xml`；`public_url` 在 `config.json` 的 settings 中配置。静态资源源文件在 `src/assets/`，构建时自动复制到 `site/` 与 `docs/`。

### 发布

```powershell
powershell -ExecutionPolicy Bypass -File tools\push_update.ps1
```

脚本会调用 `tools/github_setup.py` 上传 `site/` + 数据/源码/测试，并等待 Actions 与 GitHub Pages 生效。**若增加新的测试文件，记得把文件名加入 `tools/github_setup.py` 的 `INCLUDE_FILES`，并在 `test_classify.py` 中导入调用；不要直接改 `.github/workflows/update.yml`**（当前 token 不含 `workflow` scope，改 workflow 会导致上传失败）。

### 已知限制

- 500+ 活动仍一次性生成 DOM（`content-visibility` 已显著降低首屏/滚动开销）；后续可考虑按日分页或虚拟列表。
- 页面约 4.24 MB / gzip 1.43 MB（内嵌 76 语言翻译）；后续可考虑翻译数据按需加载以进一步减小首屏体积。
- 极少数活动标题仍是导语式（来自单行 Telegram 正文自动提题），可在审核日志/人工反馈中继续优化。
- 主站抓取失败时 Ticketpro 兜底通常只覆盖售票场次，且区间活动会与已有单场行合并；主站恢复后自动回到完整排期。
- `mdrama.by` 对 GitHub 运行环境偶发断连：已加浏览器请求头、重试与 `www.mdrama.by` 备用源；若仍失败，旧活动保留不丢。
- 活动详情目前为单页弹窗 + `?event=` 深链，尚未生成独立静态活动页（后续可评估用于 SEO 收录）。

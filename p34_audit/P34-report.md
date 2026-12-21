# P34 · 执行 2026-12-21 人工审核导出（3 条待定全部采纳）

- 日期：2026-12-21（明斯克时间）
- 输入：用户导出 `D:\Downloads\byevents-audit-review-2026-12-21.json`（已复制为 `p34_audit/decisions_export_2026-12-21.json`）
- 结果：**3 条待定已全部采纳并应用** → 已复核 39 / 待定 0 / 已移出活动 7；重建数据 **597 条**（跨日自然到期 26 条），公开列表去重后 **596 张卡**（`03441…` 与 `ad7126…` 同标题同日被前端原有去重合并，正好消除重复卡片）
- 回退点：`1329d343a001d9e6b40f6806210459903c48e558`（P33 最终版本）

## 1. 输入核对

导出文件 `exported_at 2026-12-21T12:33:02.754Z`、schema 1。审核总计 630、findings 75；已复核 36、待定 3、已移出 7；已应用覆盖 36 活动 / 59 字段。其 `decisions` 中 3 条与线上 `docs/audit-review.json` 的 `pending` 完全一致（逐 ID、字段、建议值核对）：

| ID | 原待定类别 | 决定 | 字段 | 采纳后的值 |
|---|---|---|---|---|
| `03441c1979d6c521ed5a` | duplicate（置信 0.95） | approve | title, opening_hours | `Рождественская ярмарка «Каляды над Дзвиной»`；`Пн–Пт 16:00–21:00 · Сб–Вс 12:00–22:00` |
| `34524f59c69713a1e40c` | conflict（0.85） | approve | category | `quiz`（原 `concert`） |
| `7e54d7d7eb4aec60bc77` | lowconf（0.80） | approve | city, venue | city 保持 `Лида`；venue → `оздоровительный лагерь «Берёзка», д. Белогруда, Лидский р-н` |

## 2. 执行的变更

- `src/audit_decisions.json`：保留原 25 approve / 11 reject / 7 hidden / 16 活动 20 字段；合并本导出 3 条 approve → **28 approve / 11 reject / 0 undecided / 0 hold**；`unresolved_ids=[]`；`approved_overrides` 19 个活动 / 24 字段；`hidden_ids` 仍 7 条（4 ЗАГС + 2 冰球回顾 + 1 полнолуние）。
- `python run.py build`（DeepSeek 翻译 0 字符，65,993 缓存；界面翻译 71 语种）→ `site/` 重建：
  - `03441…` 标题与开放时间应用；三语文案沿用已有翻译缓存，公开站中文标题为「德维纳河畔的圣诞集市」（审核表建议译文为「圣诞集市“卡利亚德在德维纳河畔”」）；
  - `34524…` 分类 `quiz`（中文「问答」）；
  - `7e54…` 场馆应用新地址，城市仍 Лида；
  - 移出 7 条仍隐藏；`ad7126…` 等早先已应用的值保持不变。
- `src/build_audit_review.py` 重生成 `docs/audit-review.json`（并同步 `site/audit-review.json`）：
  - `pending: 0`；`resolved: 39`（28 采纳 / 11 保持）；`events_now: 597`；`decision_applied_events: 19`；自动应用仍 36 活动 / 59 字段；`hidden_events: 7`。
  - 新 3 条进入「已复核记录」表（中文/EN/RU 均有本地化标题、日期、字段与值）。
- `python run.py quality` → `docs/quality.json`（updated `2026-12-21T12:50:56Z`）：events **597**；时间 422/597（70.7%）、票价 397/597（66.5%）、场馆 578/597（96.8%）、地址 582/597（97.5%）、城市 597/597；来源 37/38 健康（`mdrama-by` 远端断连，和上一次相同）；LLM 今日额外成本 0。
- 归档/成本：`python run.py archive` 未在本次重建执行——`docs/pageviews-history.json` 保持 `2026-12-21T10:47:49Z` 的 3 天数据（12-19、12-20、12-21），`docs/ops-costs.json` 保持 P33 结束状态；P34 无新 LLM 调用。

## 3. 活动数与质量（重建后）

| 指标 | P33 末（623） | P34（597） |
|---|---|---|
| 活动 | 623 | **597 条数据 / 596 张卡**（跨日实时到期 26 条；`03441` 与 `ad7126` 同标题去重 1 条） |
| 免费 / 收费 / 未标注 | 21 / 589 / 13 | **19 / 565 / 13** |
| 时间覆盖 | 443（71.1%） | 422（70.7%） |
| 票价覆盖 | 413（66.3%） | 397（66.5%） |
| 场馆覆盖 | 601（96.5%） | 578（96.8%） |
| 地址覆盖 | 605（97.1%） | 582（97.5%） |
| 审核 | 630 审 / 36 复核 / 3 待定 / 7 移出 | **630 审 / 39 复核 / 0 待定 / 7 移出** |

> 623→597 是 2026-12-21 当天从 623 中扣掉已过期活动的自然滚动；三条审核决定本身不增删记录（只改字段）。但批准 `03441` 的标题后，它与 `ad7126` 的标题/日期/时间/城市完全一致，触发了 `src/template.html` 的前端 `dedupeEvents`（同标题+日期+时间+城市只显示一张），因此公开列表为 **596 张卡**；`data.json` 仍有 597 条，`audit-review.events_now` 仍为 597。此去重正好消除重复展示，符合 duplicate 审核的意图。

## 4. 测试与浏览器验收

- 静态/单测：`p1_audit/tools/_run_unit_all.py` **rc 0**（`p34_audit/unit_all.log`）；`tests/test_classify.py` 全过。更新：
  - `tests/test_p22.py`：3 个已跨日移出的旧样本改为断言“不在 597 当前列表”；
  - `tests/test_p27.py`：1 个已移出样本同样处理；新增 03441 / 34524 / 7e54 的已应用值断言；计数 597、免费 19 / 收费 565 / 未标注 13；
  - 其他 P15/P16/P17/P20/P21/P23/P28 等旧计数断言在首轮适配中按新真实值更新，随后全部通过（详见 `p34_audit/logs/`）。
- owner 看板 CDP（Chrome 9222 + 本地 8765）：
  - **P18 13/13**：页面打开以后 5 个 Abacus `/get`、0 `/hit`，三语/390 正常（`p34_audit/cdp/p18_2.log`）；
  - **P24 7/7**（重写为 P34 后状态）：中文 630/39(28 采纳·11 保持)/0/7、0 待定卡 + 39 已复核行 + 36 自动行；三条 12-21 采纳字段正确；无待定按钮；RU/EN 无中文残留；390 无横溢（`p24_3.log`）；
  - **P26 6/6**（重写）：三语副标题 `0 条仍待定 / 0 still pending / ждут решения 0`、`597`；已复核/自动表头；三条新记录三语字段正确（`p26_2.log`）；
  - **P25 3/3**：版块顺序不变；待复核 0 / 已复核 39 正常渲染（`p25_2.log`）；
  - **P27 4/4**：公开站 597 条数据 / 596 张卡、7 条 hidden 消失、新标题/分类/时间生效、详情页 30158「雪地水豚之谜」+ 11:00 + 亲子（`p27_2.log`）；`03441` 深链因去重不展示，标题/开放时间线上经 `ad7126` 深链验证；
  - **P31 17/17**、**P32 24/24** 全过（页面打开新口径/深色模式不受审核数据影响）。
- 截图（`p12_audit/shots/`）：`p24_review_zh_1280.png`、`p24_review_zh_390.png`、`p26_review_zh_1280.png`、`p26_review_en_1280.png`、`p26_review_ru_1280.png`、`p26_review_zh_390.png`。已人工查看：0 待复核卡不再出现，39 已复核折叠表在；已复核表的三条新记录和 7 条移出正常。

## 5. 变更文件（本次将发布）

- 数据：`src/audit_decisions.json`、`docs/index.html`（← `site/index.html`）、`docs/data.json`（← `site/data.json`）、`docs/events.csv`（← `site/events.csv`）、`docs/audit-review.json`、`docs/quality.json`。
- 测试：`tests/test_p22.py`、`tests/test_p27.py`、`tests/_cdp_p18_test.js`、`tests/_cdp_p24_test.js`、`tests/_cdp_p25_test.js`、`tests/_cdp_p26_test.js`、`tests/_cdp_p27_test.js`。
- 文档：`README.md`、`p34_audit/P34-report.md`。
- 本地备份（未发布）：`p34_audit/backup/`（src/docs/site/data 的 P33 状态）；工作脚本 `p34_audit/apply_decisions.py`、`p34_audit/tools/probe_review.mjs`。
- 未改：`src/audit_overrides.json`、`docs/audit-decisions-report.md`、`docs/owner-b159195d.html`、`src/template.html`、`src/audit_all.py`、`docs/pageviews-history.json`、`docs/ops-costs.json`、`config/`、76 语种数据与 P30/P29 归档。

## 6. 行为说明

- `03441` 与 `ad7126` 同 URL 同日的两个条目现在都使用新标题（原 P27 已改 `ad7126`；本次按导出把 `03441` 也改）。批准后两标题/日期/时间/城市一致，前端原有 `dedupeEvents` 只展示其中一张（`ad7126…`），`03441…` 不再单独出现；数据与审核表仍保留两条，未做数据层合并。若希望两条都展示需另改去重规则（不建议，重复内容会回归）。
- `7e54` 的 `city` 原本就是 `Лида`，建议值相同（noop），实际变更只有 `venue`。
- `34524` 原 `concert` → `quiz`；与同活动 `0f1b` 的 `other` 分类不同；已按导出单独应用。
- 若需撤回：回退 `src/audit_decisions.json` 到 P33（`p34_audit/backup/src/audit_decisions.json`），重新 build 并发布即可。

## 7. 上线记录

- 数据/代码提交：**`1c5a97eeeeabe7f44d21490714ef19193413e60d`**（parent `1329d343a001d9e6b40f6806210459903c48e558`，2026-12-21T13:07:05Z，16 个文件 7,601,433 B）；`p34_audit/publish_receipt.json` 记录本次及后续 docs 提交。
- 发布校验：`p34_audit/tools/verify_publish.py` 全部通过（`p34_audit/verify_code.log`）：remote main 与 receipt 一致；parent→commit 仅 16 个预期路径变化；GitHub raw 与线上 Pages 的 `index.html`（4,114,936 B）、`data.json`（2,963,753 B）、`events.csv`（247,730 B）、`audit-review.json`（110,510 B）、`quality.json`（7,158 B）全部与本地字节一致。
- 线上 owner / 公开站 CDP **15/15**（`p34_audit/live_check.log`、`p12_audit/shots_live/p34_live_report.json`）：
  - owner：统计 630 / 39（28 采纳 · 11 保持）/ 0 待定 / 7 移出；待定卡 0、已复核表 39 行、自动应用 36 行、无已选按钮；03441（新标题 + 开放时间）、34524（分类问答）、7e54（别洛格鲁达新场馆）三行均正确；1280 与 390 无横向溢出。
  - 公开站：**596 张卡**（数据 597；`03441`/`ad7126` 同标题同日被前端 `dedupeEvents` 合并，`03441` 不单独展示）；`ad7126` 深链标题「德维纳河畔的圣诞集市」+「16:00–21:00」生效；`34524` 显示「问答」；`7e54` 显示「Берёзка」新场馆；无 JS 错误、无横向溢出。
  - 截图：`p12_audit/shots_live/p34_owner_zh_1280.png`、`p34_owner_resolved_03441_zh_1280.png`、`p34_owner_zh_390.png`、`p34_public_zh_1280.png`、`p34_public_ad7126_zh_1280.png`。
- 文档/记录同步：后续 `docs(P34)` 提交（README 上线记录 + 本报告）与最终 main 见 `p34_audit/publish_receipt.json` 的 `followup.commit`。
- 回退：`1329d343a001d9e6b40f6806210459903c48e558`（P33 最终版本）；若仅撤回 3 条审核决定，恢复 `p34_audit/backup/src/audit_decisions.json` 后重新 build + publish。

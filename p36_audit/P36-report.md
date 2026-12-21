# P36 报告：开放时间（opening hours）76 语种本地化

日期：2026-12-21（明斯克）  
用户反馈（m06026–m06027）：截图里活动卡片的开放时间仍是俄文，附言「这里的时间没有进行翻译」。

## 1. 问题与复现

- 截图对应活动：`5a1645761fdaeae37e34`（Витебская ратуша，2026-12-11 → 2027-01-20，维捷布斯克）。
- 修复前（中文界面）：
  - 标题：`市政厅将为市民带来新年展览——展览将持续至1月20日`
  - 日期/时长：`12月11日 – 1月20日 · 全天/多日`
  - 开放时间：`Вт–Вс 11:00–19:00 · Пн — выходной` ← **未翻译**
- 根因：`src/template.html` 的 `eventHours(e)` 逻辑为 `if(e.ohi && e.ohi[LANG]) return e.ohi[LANG]; return e.oh || "";`。
  模板与前端一直支持 76 语种 `ohi`，但构建出来的 `ohi` 只有 P21 人工校准的 `62ca…` 有 zh/en/ru 三种；其他有 `opening_hours` 的活动 `ohi={}`，所有语言都回退俄文 `oh`。因此不是前端/语言切换问题，是**翻译数据缺口**。

## 2. 数据范围

`site/data.json`：597 条底层数据，其中 **9 条**有 `oh`、去重后 **7 条原文案**：

| # | 事件 | 原文案 |
|---|---|---|
| 1 | ad7126… / 03441… | `Пн–Пт 16:00–21:00 · Сб–Вс 12:00–22:00` |
| 2 | f3114… | `Ежедневно 08:00–20:00, без выходных · 31 декабря 08:00–16:00` |
| 3 | 62ca… | `Вт–Пт 12:00–19:00 · Сб–Вс 11:00–21:00 · Пн — выходной`（人工 override zh/en/ru） |
| 4 | e3d7… | `12:00–20:00` |
| 5 | 573b… / ec9b… | `Ежедневно 12:00–22:00 · 25 декабря, 1, 2 и 7 января — до 20:00` |
| 6 | 17fd… | `Ежедневно 11:00–20:00, без обеда и выходных` |
| 7 | 5a16… | `Вт–Вс 11:00–19:00 · Пн — выходной` |

`ad7126…` 与 `03441…` 是 P34 处理过的同 URL/同日重复：前端 `dedupeEvents` 保留 `ad7126…`（596 卡），两条底层记录都带相同 `ohi`；深链需用保留卡片 `ad7126…`。 `launch` 的 `ohi`、`oh` 之外字段未改。

## 3. 翻译管线

- 输出：`data/opening_hours_i18n.json`（`_meta` + `strings`：7 来源文案 → 76 语种，`ordered_languages` 与 `config/languages.json` 顺序一致，含 `ru` 原文）。
- 模型：`deepseek-chat`，每语种 1 批（7 条），6 并发；调用 `src.translate.Translator._ds_translate_batch`，`get_usage_totals()` 记 usage。
- **首轮**：75 calls，prompt 23,355 / completion 16,317 / total 39,672 tokens；15.6s；写入 `p36_audit/opening_hours_raw.json`。
- **质量修正**：首轮 QA 对 fa（阿拉伯数字应改拉丁）、fi（日期点号）、az（星期/日期格式）有 3 条误报；`retry_hours.py` 重译 3 语，3 calls，prompt 1,065 / completion 668 / total 1,733；其余 72 语复用首轮。最终 QA：76 语 × 7 条全部非空、`HH:MM` 时间 token 保留、日期数字不丢、非西里尔语种无西里尔。
- **合并 usage**：78 calls / prompt 24,420 / completion 16,985 / total 41,405 tokens；`p36_audit/translate_usage_total.json`。按 `ops_cost` 计价 **¥0.0997**；`docs/ops-costs.json` 更新为 `2026-12-21T20:37:08Z`，今日 ¥0.0997（1.0%）、本月 ¥4.1992（1.4%），未触发 80% 提醒（预算 ¥10/日、¥300/月）。
- 文件：`p36_audit/tools/translate_hours.py`、`retry_hours.py`、`translate_log.jsonl`、`retry_usage.json`、`retry_console.log`。

抽样：

| 原文 | zh | en | de |
|---|---|---|---|
| `Вт–Вс 11:00–19:00 · Пн — выходной` | `周二至周日 11:00–19:00 · 周一休息` | `Tue–Sun 11:00–19:00 · Mon — closed` | `Di–So 11:00–19:00 · Mo — Ruhetag` |
| `Пн–Пт 16:00–21:00 · Сб–Вс 12:00–22:00` | `周一至周五 16:00–21:00 · 周六至周日 12:00–22:00` | `Mon–Fri 16:00–21:00 · Sat–Sun 12:00–22:00` | `Mo–Fr 16:00–21:00 · Sa–So 12:00–22:00` |

ja：`火～日 11:00～19:00・月曜休み`；ar：`الثلاثاء–الأحد 11:00–19:00 · الاثنين — يوم عطلة`；ky：`Шейш–Жек 11:00–19:00 · Дүй — дем алыш`。

## 4. 构建与本次注入

`src/build_site.py` 新增：

```python
def _load_opening_hours_i18n():
    # data/opening_hours_i18n.json -> strings（缺失/损坏时返回 {}，回退原 oh）

def _merge_opening_hours_i18n(oh, existing, table=None):
    # 机翻表 + 现有 override；现有（人工）值优先
```

`render()` 开始时 `opening_hours_i18n = _load_opening_hours_i18n()`；row 构造后：

```python
if row["oh"]:
    row["ohi"] = _merge_opening_hours_i18n(row["oh"], row["ohi"], opening_hours_i18n)
```

保留原 `"oh": e.get("opening_hours") or ""` / `"ohi": e.get("opening_hours_i18n") or {}` 两行（P21 字符串断言不变）。`src/template.html` 本轮未改（`eventHours()` 本就是读 `e.ohi[LANG]`）。

为保持 2026-12-21 的 597 条底层数据 / 596 张卡片，避免跨日重建改变活动数量，本轮直接对**当前构建产物**注入：`p36_audit/tools/inject_opening_i18n.py` 读取表，复刻同一合并函数（人工 override 优先），更新 `site/data.json`、`site/index.html` 的 `events-data`，并同步复制到 `docs/index.html`、`docs/data.json`。

- 注入：**9 个 oh 事件 × 76 语种 = 684 条 `ohi`**；`62ca…` 人工 override 优先保留（如中文 `周二至周五…周一闭馆`，英文 `Tue–Fri…Mon closed`）。
- `site/index.html`：4,124,837 → **4,176,201 B**；`site/data.json`：2,963,753 → **3,021,294 B**；`docs` 两份同步一致。
- 备份：`p36_audit/backup/`（site-index、site-data、template、build_site、test_p21、README）。

## 5. 验证

- `tests/test_p36.py` **5/5**：映射覆盖 7×76 与时间 token；构建 helper/override 优先；597 事件/9 个 oh 事件/全部 76 `ohi`；用户事件 5a16、P34 03441、62ca 人工优先；`docs` 与 `site` 同步、模板契约与 224 UI key 不变；成本账本 usage 已入账。
- `tests/test_classify.py` **全过**（含 P36 5/5 与既有 P1–P35）；`p1_audit/tools/_run_unit_all.py` **rc 0**（`p36_audit/unit_all.log`）。
- CDP P36 **16/16**（`p36_audit/cdp_p36.log`、`cdp_p36_report.json`）：
  - zh 5a16 弹窗时间行：`12月11日 – 1月20日 · 周二至周日 11:00–19:00 · 周一休息 · 全天/多日`；标题/原文/机器翻译标注保留；
  - zh 列表卡片 5a16：时间行含 `周二至周日 11:00–19:00 · 周一休息`，无 `Вт–Вс`；中文 9/9 个 oh 卡片全部译出；
  - en/de/ja/ar/ky/ru 弹窗+卡片均含各自 `ohi` 文案；
  - 03441（P34 新采纳）zh/en/de/ja/ar 的新营业时间全部译出；
  - 62ca 人工 override 仍生效；
  - 深色模式弹窗（面板 `rgb(22,28,39)`、页面 `rgb(15,20,28)`）可读；390px 弹窗无横向溢出；
  - 无 JS 运行时错误；76 语种、596 卡片、9 个 oh 活动数据未回退。
- 回归：`_cdp_p21_test.js` **6/6**、`_cdp_p28_test.js` **11/11**、`_cdp_p2_test.js` **19/19**、`_cdp_p35_test.js` **18/18**（`p36_audit/runtime_*.log`/`run*.log`）。
- 截图：`p12_audit/shots/p36_zh_card_1280.png`、`p36_zh_modal_1280.png`、`p36_de_modal_1280.png`、`p36_ar_modal_1280.png`、`p36_zh_modal_dark_1280.png`、`p36_zh_modal_390.png`。

## 6. 上线记录

- 功能提交：`7509976bf77f76e5767977be08a3110032383f14`（父 `ef5a1ea93124703dea1d9aa4d8e5cc1e2b5b7a62`），13 文件 / 7,467,874 B，发布 `2026-12-21T20:49:10Z`；receipt：`p36_audit/publish_receipt.json`。
- `verify_publish_p36.py`（`p36_audit/verify_publish.log`）：remote main = receipt commit；13 个变更路径与 receipt 一致（0 unexpected）；`docs/events.csv`、`docs/audit-review.json`、`docs/quality.json`、`docs/owner-b159195d.html`、`docs/pageviews-history.json` 未变；12 个 RAW 文件与本地逐字节一致；live `index.html` 4,176,201 B、`data.json` 3,021,294 B、`ops-costs.json` 与本地一致（attempts 0）。
- 线上 CDP（`p36_audit/tools/live_check_p36.mjs`，`p36_audit/live_check.log` / `tools/live_check_report.json`）：**12/12 PASS**。zh/en/de/ja/ar/ky/ru 的 `5a1645761fdaeae37e34` 弹窗分别包含其 `ohi` 值；zh 卡片行显示「周二至周日 11:00–19:00 · 周一休息」；P34 合并条目 `ad7126` 的 03441 新营业时间已本地化；390 无横溢；深色正常；无 JS 运行时错误。
- 线上截图：`p12_audit/shots_live/p36_live_zh_card_1280.png`、`p36_live_zh_modal_1280.png`、`p36_live_de_modal_1280.png`、`p36_live_ar_modal_1280.png`、`p36_live_zh_modal_390.png`、`p36_live_zh_modal_dark_1280.png`。
- 回退：`ef5a1ea93124703dea1d9aa4d8e5cc1e2b5b7a62`（P35 最终 main）。本报告/README 上线记录为随后独立 docs 提交（仅这两文件 + `docs/.last-updated`）；最终 main 以 `p36_audit/publish_receipt.json` 的 `followup` 为准。

## 7. 改动文件

- 数据/构建：`data/opening_hours_i18n.json`（新）、`src/build_site.py`、`site/data.json`、`site/index.html`、`docs/data.json`、`docs/index.html`。
- 测试：`tests/test_p36.py`（新）、`tests/_cdp_p36_test.js`（新）、`tests/test_p21.py`（仅 docstring：其它语言由 P36 补齐）、`tests/test_classify.py`、`tools/github_setup.py`。
- 文档：`README.md`、本报告。
- 审计/工具：`p36_audit/`（tools、backup、shots、日志、`opening_hours_raw.json`、`translate_usage_total.json`）。
- **未改**：`src/template.html`、`src/event_overrides.py`、`src/audit_*.json`、owner 看板、`docs/pageviews-history.json`、所有活动数量/标题/分类/时间/价格、76 语种数据、UI 文案（仍 224 key）。

## 8. 边界与回退

- 已翻译的是 `opening_hours` 的 7 条现有文案（9 个活动）。以后新增/修改 `opening_hours` 时，若不在表内则自动回退俄文 `oh`（不报错）；需要重新翻译并在 `data/opening_hours_i18n.json` 添加。
- `event_overrides` 的人工值永远优先于机翻表；`62ca` 已验证。
- 纯数字 `12:00–20:00` 在多数语种保持原样，ja 为 `12:00～20:00`（全角读法）；所有语种数字时间一致。
- 回退点：P35 线上 `ef5a1ea93124703dea1d9aa4d8e5cc1e2b5b7a62`；本轮不做重建，只看 `site/`/`docs/` 构建产物。

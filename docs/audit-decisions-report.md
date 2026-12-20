# P27：执行人工审核决定（byevents-audit-review-2026-12-20 (3).json）

导出时间：2026-12-20T08:52:36.504Z · 39 条人工决定：**25 采纳 / 11 保持原样 / 2 待定 / 1 暂缓**

## 1. 执行结果

| 决定类别 | 数量 | 处理 |
|---|---:|---|
| 采纳 · 疑似非活动/新闻（non_event） | 7 | **移出活动列表**（构建时 hidden；DB 保留、可恢复） |
| 采纳 · 其他字段修正 | 16 个活动 / 20 个字段 | 应用到展示（见下表） |
| 采纳 · 无需改动（noop） | 2 | 建议与现状相同，不改 |
| 保持原样（reject） | 11 | 10 条 episodes + 1 条 lowconf（8a9bea 日期）不改 |
| 待定/暂缓（undecided/hold） | 3 | 03441（重复）、7e54（低置信）、34524（分类冲突 hold，仍 concert）→ 留在待复核区 |

- 活动总数：**630 → 623**（隐藏 7 条非活动：4 条 ЗАГС 接待时间、2 条冰球赛回顾、1 条 полнолуние 新闻）。
- 已复核：**36 条（采纳 25 · 保持原样 11）**；待人工复核：**3 条**。
- 审核区统计：630 已审核 / 36 已复核 / 3 待复核 / 7 已移出活动；自动应用表 36 活动/59 字段保留。

## 2. 应用的 16 个活动 / 20 个字段

| 活动 | 应用字段与值 |
|---|---|
| ad7126 (Каляды ярмарка) | 标题→«Рождественская ярмарка «Каляды над Дзвиной»»；opening_hours→«Пн–Пт 16:00–21:00 · Сб–Вс 12:00–22:00»（03441 未决，仍待定） |
| 0f1b (ДЕТЕКТИВНЫЙ КВЕСТ) | category→other（34524 hold 仍 concert） |
| 8a73 (массовые катания) | time→14:00 |
| e3d7 (ёлочные базары) | time→12:00；address→ул. Притыцкого, 146；opening_hours→12:00–20:00 |
| 30158 (Капибара) | 标题→«Тайна Снежной Капибары»；category→kids（time 已为 11:00） |
| f782 («13») | 标题→«Дурак вашего мужа» |
| dcf695 / 8ee5fd / 1b37a7 / 8453ff | category→concert |
| 88beb4 / a081db / ceea3c | category→theater |
| e8847f | category→show |
| c92458 | category→concert |
| eb368c | category→masterclass |

- 新标题（ad7126、30158、f782）已用站点既有翻译流程补齐 21 语（21 次调用、3,530 tokens、¥0.009）；成本入账今日 ¥0.3914（月 ¥0.6414），未超预算。
- 标题/译文验证：30158 中文标题「雪地水豚之谜」、英文「The Secret of the Snow Capybara」；f782「您丈夫的傻瓜」；ad7126「“德维纳河畔的圣诞集市”」。
- 质量指标刷新：**623 活动**；时间 443（71.1%）、票价 413（66.3%）、场馆 601（96.5%）、地址 605（97.1%）、来源 37/38。
- 免费/收费/未标注：21 / 589 / 13 = 623。

## 3. 待定 3 条（仍在审核区）

- 03441 — 重复条目（Каляды ярмарка）：未决；ad7126 已按采纳更新，但两条仍在（同 URL/同日期）→ 是否合并/保留 03441 待确认。
- 34524 — 分类冲突 ДЕТЕКТИВНЫЙ КВЕСТ：hold（未改，仍 concert）；同活动 0f1b 已采纳 other。
- 7e54 — 低置信城市/场馆：未决，原值保留。

如确认：可把 03441 标「保持原样」或「采纳」（其后仍可选择合并去重）；7e54/34524 再定即可。

## 4. 实现/部署

- `src/audit_decisions.json`：导出的决定、计数、`approved_overrides`、`hidden_ids`、`resolved_ids`、`unresolved_ids`。
- `src/event_overrides.py`：加载 decisions；合并覆盖；`hidden_ids` → `_hidden` 标记。
- `src/pipeline.py`：最终展示前过滤 `_hidden`（原始 DB 行保留，后续可恢复）；构建日志显示“人工审核移出活动：7 条（P27）”。
- `docs/audit-review.json`：pending 3 / resolved 36（effect: hidden/applied/noop/kept）/ applied 36；i18n 保持不变（39 已复核+待定全部三语）；看板审核区显示已复核记录表 + 统计更新。
- `tools/apply_audit_decisions.py`、`tools/build_audit_review.py` 更新；`docs/quality.json`、`docs/ops-costs.json`、`docs/index.html`/`events.csv`/`data.json`、`data/translations.json` 同步。
- 测试：`test_p27.py` 1/1、`_cdp_p27_test.js` 4/4；P24 8/8、P26 9/9、P22 5/5、P23 6/6、P17 6/6、P18 13/13、P19 10/10、P25 3/3、P20 4/4、P21 6/6；unit 全过（P15/P16/P17 计数按 623/443/413 更新）。
- 回退：上一版 `44c89c8d1d`；回退 `src/audit_decisions.json`（或置空）+ 重建即可恢复 630 活动与字段。

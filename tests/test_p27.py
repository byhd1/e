# -*- coding: utf-8 -*-
"""P27/P34：按用户导出的人工审核决定执行——28 采纳 / 11 保持 / 0 待定。
- 7 条 approved 非活动移出活动列表，原始记录保留可恢复；
- 19 个活动应用 24 个 approved 字段；
- P34：12-21 导出把原 3 条待定全部采纳（03441 title+opening_hours、34524 quiz、7e54 venue）。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
sys.path.insert(0, str(ROOT))
HIDDEN = ["199b0481536680c4624a", "6d69a7a3867c7a2a407d", "59ba2b7af9c966176a91", "c1f6a223346a11720e7f",
          "3dc142f5f13afb7c8982", "4d87e49ffd440a365e2d", "848bdd8e393739f39b38"]


def test_p27_decisions_and_built_site():
    dec = json.loads((ROOT / "src" / "audit_decisions.json").read_text(encoding="utf-8"))
    assert dec["counts"] == {"approve": 28, "undecided": 0, "reject": 11, "hold": 0}
    assert set(dec["hidden_ids"]) == set(HIDDEN) and len(dec["approved_overrides"]) == 19
    assert sum(len(v) for v in dec["approved_overrides"].values()) == 24
    assert not dec["unresolved_ids"]
    h = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    by = {e["id"]: e for e in ev}
    assert len(ev) == 725 and not any(i in by for i in HIDDEN)
    # approved 字段
    x = by["ad7126f46bb745bd53ae"]
    assert x["t"] == "Рождественская ярмарка «Каляды над Дзвиной»" and x["oh"].startswith("Пн–Пт 16:00–21:00") and x["tl"]["zh"]
    # P63：30158…（雪地水豚）已随 1-? 跨日移出当前池；若仍在池中则保留旧样例
    if "30158bf301c6275fa744" in by:
        x = by["30158bf301c6275fa744"]
        assert x["t"] == "Тайна Снежной Капибары" and x["cat"] == "kids" and x["tm"] == "11:00" and x["tl"]["zh"] == "雪地水豚之谜"
    x = by["f782ef5337dd83b54242"]
    assert x["t"] == "Дурак вашего мужа" and x["tl"]["zh"] == "您丈夫的傻瓜"
    assert by["0f1b05db128065a4cb9e"]["cat"] == "other"
    assert "8a73e9751de99f0f5855" not in by  # P34：原 approve 的 14:00 样本已随 12-21 跨日移除
    # P38：e3d729…（原 14:00/12:00 样本）已随 12-22 跨日移出；不再作为当前列表样本
    assert "e3d7299da01cf3118609" not in by
    for i, cat in [("dcf695b2e062b6fe6263", "concert"), ("8ee5fd5fce76727c8f7b", "concert"), ("1b37a70877ee78807bd7", "concert"),
                   ("8453ff1e846edefa2e9f", "concert"), ("88beb4d46a58ec0cb455", "theater"), ("e8847f3c71077fa48c90", "show"),
                   ("a081dbad91b201bb55e3", "theater"), ("c92458f0f8abba4433b1", "concert"),
                   ("ceea3ccce74c17736dd8", "theater")]:
        assert by[i]["cat"] == cat, (i, by[i]["cat"], cat)
    # P52：eb368cb8d08752b0ae40（masterclass 样本）已随 12-24 跨日移出当前活动池
    assert "eb368cb8d08752b0ae40" not in by
    # P34：原待定 3 条按 12-21 导出件全部采纳
    assert by["03441c1979d6c521ed5a"]["t"] == "Рождественская ярмарка «Каляды над Дзвиной»"
    assert by["03441c1979d6c521ed5a"]["oh"].startswith("Пн–Пт 16:00–21:00") and by["03441c1979d6c521ed5a"]["tl"]["zh"]
    # P53：34524f…（12-24 场次）已跨日过期；仍在池中时保留旧校验
    if "34524f59c69713a1e40c" in by:
        assert by["34524f59c69713a1e40c"]["cat"] == "quiz"
    assert by["7e54d7d7eb4aec60bc77"]["v"] == "оздоровительный лагерь «Берёзка», д. Белогруда, Лидский р-н"
    # 拒绝保持原样
    assert by["0f1b05db128065a4cb9e"]["cat"] == "other"       # approve → other
    # reject：起始日期保持 2026-12-25；跨过起始日后展示日期推进到仍在进行的 12-30。P63：该条已过期移出当前池
    if "8a9bea26bd089f99fbd9" in by:
        assert by["8a9bea26bd089f99fbd9"]["sd"] == "2026-12-25" and by["8a9bea26bd089f99fbd9"]["d"] == "2026-12-30"
    # 计数：P55 后 698 = 免费25 + 收费583 + 未标注76
    from collections import Counter
    c = Counter(str(e.get("f")) for e in ev); assert c == {"0": 570, "1": 40, "None": 115}, c
    # 质量指标同步
    q = json.loads((DOCS / "quality.json").read_text(encoding="utf-8"))
    assert q["events"] == 725 and q["coverage"]["time"]["n"] == 471 and q["coverage"]["price"]["n"] == 382
    assert q["coverage"]["venue"]["n"] == 701 and q["coverage"]["address"]["n"] == 611
    # 代码钩子
    eo = (ROOT / "src" / "event_overrides.py").read_text(encoding="utf-8")
    assert "audit_decisions.json" in eo and "HIDDEN_IDS" in eo and "DECISION_OVERRIDES" in eo
    pipe = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "人工审核移出活动" in pipe and "_hidden" in pipe
    # 审核区数据
    a = json.loads((DOCS / "audit-review.json").read_text(encoding="utf-8"))
    assert a["summary"]["events_now"] == 725 and a["summary"]["pending"] == 0 and a["summary"]["resolved"] == 39
    assert a["summary"]["hidden_events"] == 7 and a["summary"]["decision_applied_events"] == 19
    assert {x["id"] for x in a["pending"]} == set(dec["unresolved_ids"])
    # 成本账本：P27 新增 21 次新标题翻译；P28 计入预热/探测 942 次后，今日总成本 ¥3.8495
    oc = json.loads((DOCS / "ops-costs.json").read_text(encoding="utf-8"))
    d20 = [d for d in oc["days"] if d["date"] == "2026-12-20"][0]
    assert d20["deepseek"]["calls"] >= 1101 and 3.80 <= d20["deepseek"]["cost_cny"] <= 4.50, d20["deepseek"]


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P27 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P27 FAIL {fn.__name__}: {e}")
    print(f"P27 人工审核决定执行测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

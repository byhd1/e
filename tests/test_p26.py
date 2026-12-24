# -*- coding: utf-8 -*-
"""P26/P27：人工审核区内容三语化（选中语言 RU/EN/中文 时，标题/证据/说明/字段值/日期都用该语言；39 已复核+待定全部有 i18n）。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
sys.path.insert(0, str(ROOT))
CJK = re.compile(r"[\u3400-\u9fff]")


def test_p26_i18n_data():
    a = json.loads((DOCS / "audit-review.json").read_text(encoding="utf-8"))
    i18n = json.loads((ROOT / "src" / "audit_review_i18n.json").read_text(encoding="utf-8"))
    allitems = a["pending"] + a["resolved"]
    assert a.get("i18n_langs") == ["zh", "en"]
    assert len(a["pending"]) == 0 and len(a["resolved"]) == 39 and len(a["applied"]) == 36
    assert len(allitems) == 39 and sum(1 for x in allitems if "i18n" in x) == 39 and sum(1 for x in a["applied"] if "i18n" in x) == 36
    assert len(i18n["pending"]) == 39 and len(i18n["applied"]) == 36
    nonempty_text = ("title", "opening_hours", "price", "venue", "address", "city")
    for x in allitems:
        assert x["i18n"] == i18n["pending"][x["id"]]
        for lang in ("zh", "en"):
            q = x["i18n"][lang]
            assert q["title"] and q["what"] and q["evidence"] and q["city"], (x["id"], lang, "core")
            if lang == "zh":
                assert CJK.search(q["what"]) and CJK.search(q["evidence"]), (x["id"], q["title"][:30])
            else:
                assert not CJK.search(q["title"]) and not CJK.search(q["what"]) and not CJK.search(q["evidence"]), (x["id"], lang)
            for which in ("current", "suggested"):
                for f, v in (x[which] or {}).items():
                    if f in ("category", "is_free", "date", "start_date", "end_date", "time"):
                        continue
                    if f in nonempty_text and isinstance(v, str) and v:
                        assert f in q[which] and q[which][f], (x["id"], lang, which, f)
                        if lang == "en":
                            assert not CJK.search(q[which][f]), (x["id"], lang, which, f)
    for x in a["applied"]:
        assert x["i18n"] == i18n["applied"][x["id"]]
        for lang in ("zh", "en"):
            q = x["i18n"][lang]
            assert q["title"] and q["city"], (x["id"], lang)
            if lang == "en":
                assert not CJK.search(q["title"]), (x["id"], q["title"][:40])
            for f, v in (x["changes"] or {}).items():
                if f in ("category", "is_free", "date", "start_date", "end_date", "time"):
                    continue
                if f in nonempty_text and isinstance(v, str) and v:
                    assert f in q["changes"] and q["changes"][f], (x["id"], lang, f)
    by = {x["id"]: x for x in allitems}
    z = by["199b0481536680c4624a"]["i18n"]
    assert "接待时间" in z["zh"]["title"] and "reception schedule" in z["en"]["title"].lower()
    assert "婚姻登记处" in z["zh"]["what"] or "登记处" in z["zh"]["what"]
    assert "registry office" in z["en"]["what"].lower() or "civil registry" in z["en"]["what"].lower()
    assert z["zh"]["city"] == "巴拉诺维奇" and z["en"]["city"] == "Baranovichi"
    d = by["ad7126f46bb745bd53ae"]["i18n"]
    assert "圣诞集市" in d["zh"]["suggested"]["title"] and "christmas fair" in d["en"]["suggested"]["title"].lower()
    h = by["6d69a7a3867c7a2a407d"]["i18n"]
    assert "past match" in h["en"]["what"] and "已结束" in h["zh"]["what"] and "比赛" in h["zh"]["what"]
    # P34 已采纳的首条（03441）三语（原 P26 待定，现解析入 resolved）
    p = next(x for x in a["resolved"] if x["id"] == "03441c1979d6c521ed5a")
    assert p["id"] == "03441c1979d6c521ed5a"
    assert "圣诞集市" in p["i18n"]["zh"]["title"] and "Christmas fair" in p["i18n"]["en"]["title"]
    # 成本已记入今日账本（审核/翻译/新标题/审计 + P28 翻译预热/探测 942 次）
    oc = json.loads((DOCS / "ops-costs.json").read_text(encoding="utf-8"))
    d20 = [d for d in oc["days"] if d["date"] == "2026-12-20"][0]
    assert d20["deepseek"]["calls"] >= 1101 and 3.80 <= d20["deepseek"]["cost_cny"] <= 4.50, d20["deepseek"]
    assert oc["budget_status"]["spent_today_cny"] <= oc["budget"]["daily_cny"] and oc["budget_status"]["optional_llm_allowed"] is True


def test_p26_dashboard_support():
    h = (DOCS / "owner-b159195d.html").read_text(encoding="utf-8")
    for m in ["function auditI18nOf", "function auditText", "function auditVal", "function auditAppliedVal", "function auditFmtDate",
              "Intl.DateTimeFormat", "audit-orig", "CATVAL", "appliedFields", "Russian original", "俄语原文", "Оригинал (рус.)"]:
        assert m in h, m
    assert h == (ROOT / "src" / "assets" / "owner-b159195d.html").read_text(encoding="utf-8")
    assert (ROOT / "tools" / "translate_audit_review.py").exists() and (ROOT / "src" / "audit_review_i18n.json").exists()


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P26 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P26 FAIL {fn.__name__}: {e}")
    print(f"P26 人工审核三语化测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

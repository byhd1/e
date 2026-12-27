# -*- coding: utf-8 -*-
"""P38 条件票价说明：Витебск「玻璃手镯」2026-12-22 开幕当天免费、其余日期 3–5 BYN。

来源页原文：“В день открытия выставки – вход бесплатный. В остальные дни: детский – 3 руб. взрослый – 5 руб.”
P38 把当天开幕免费作为该场活动（974a45…）的展示事实，并用 76 语种 price_note 说明其他日期票价；
原先 P10 的“整场不能标免费”契约由本文件更新（保留 gck.by 其他活动不误标的约束）。
"""
import ast
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import build_site, event_overrides  # noqa: E402

EID = "974a45fde275b29cf64f"
CATALOG = json.loads((ROOT / "config" / "languages.json").read_text(encoding="utf-8"))["languages"]
CAT_CODES = [x["code"] for x in CATALOG]
DOCS = ROOT / "docs"
SITE = ROOT / "site"


def _site_events():
    h = (SITE / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    assert m, "events-data 缺失"
    return json.loads(m.group(1)), h


def _data_events():
    return json.loads((SITE / "data.json").read_text(encoding="utf-8"))


def test_p38_i18n_table_and_override():
    raw = json.loads((ROOT / "data" / "price_notes_i18n.json").read_text(encoding="utf-8"))
    notes = raw["notes"]
    assert list(notes) == [EID], list(notes)
    one = notes[EID]
    missing = [c for c in CAT_CODES if not (one.get(c) or "").strip()]
    assert not missing, missing[:8]
    assert len(one) == 76, len(one)
    # 三语关键信息：开幕当天免费 + 其他日期 3–5 BYN；所有语种都保留 BYN 且含数字。
    zh = one["zh"]
    assert "12月22日" in zh and "免费" in zh and "3–5 BYN" in zh, zh
    en = one["en"]
    assert "Free on 22 December" in en and "3–5 BYN" in en, en
    ru = one["ru"]
    assert "22 декабря" in ru and "бесплатн" in ru and "3–5 BYN" in ru, ru
    for c in CAT_CODES:
        v = one[c]
        assert "BYN" in v, (c, v)
        assert any(ch.isdigit() for ch in v), (c, v)
    # 人工 override 存在；应用于该活动且仅该活动改变“免费”语义。
    assert "974a45fde275b29cf64f" in event_overrides.OVERRIDES
    ov = event_overrides.OVERRIDES[EID]
    assert ov.get("is_free") == 1 and "бесплатн" in ov.get("price_note", ""), ov
    evs = [{"id": EID, "is_free": 0, "price": "3.00–5.00 BYN", "category": "exhibition"},
           {"id": "other-gck", "is_free": 0, "price": "5 BYN"}]
    event_overrides.apply_overrides(evs)
    assert evs[0]["is_free"] == 1 and evs[0].get("price_note", "").startswith("22 декабря")
    assert evs[1]["is_free"] == 0 and not evs[1].get("price_note")


def test_p38_build_helpers_and_template_contract():
    table = build_site._load_price_notes_i18n()
    assert EID in table and len(table[EID]) == 76
    # 人工 existing 优先于机翻表；空字符串仍回退到表。
    got = build_site._merge_price_note_i18n(EID, {"zh": "人工覆盖", "en": "  "}, table)
    assert got["zh"] == "人工覆盖" and got["en"] == table[EID]["en"], got.get("en")
    assert len(got) == 76 and got["ru"] == table[EID]["ru"]
    assert build_site._merge_price_note_i18n("nope", {"zh": "x"}, table) == {"zh": "x"}
    bs = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
    assert 'row["pn"] = e.get("price_note")' in bs and '_merge_price_note_i18n(row["id"]' in bs
    tpl = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
    assert "function priceNote(e)" in tpl and "e.pni" in tpl and "e.pn" in tpl
    assert ".ev-price-note{" in tpl and ".price-note{" in tpl
    # 卡片与详情都通过 priceNote() 注入；不能把说明拼成未转义 HTML。
    assert "priceNote(e)" in tpl
    assert 'class="price-note"' in tpl or "class=\\\"price-note\\\"" in tpl
    assert "ev-price-note" in tpl
    # 不新增 UI_STRINGS key（保持 224）
    m = re.search(r"UI_STRINGS\s*=\s*(\{.*?\n\s*\})\s*\n\s*UI_CATS", (ROOT / "src" / "build_site.py").read_text(encoding="utf-8"), re.S)
    assert m and len(ast.literal_eval(m.group(1))) == 224


def test_p38_built_event_price_and_counts():
    ev, h = _site_events()
    assert len(ev) == 758, len(ev)
    e = next((x for x in ev if x.get("id") == EID), None)
    # P52：2026-12-22 开幕场已过期；仅在仍于当前池时验证其展示事实。
    if e is not None:
        assert e["f"] == 1 and e["p"] == "3.00–5.00 BYN", (e.get("f"), e.get("p"))
        assert e["cat"] == "exhibition"
        assert "22 декабря — день открытия" in e["pn"] and "3–5 BYN" in e["pn"]
        pni = e["pni"]
        assert len(pni) == 76 and all((v or "").strip() for v in pni.values())
        assert "12月22日" in pni["zh"] and "3–5 BYN" in pni["zh"]
        assert "Free on 22 December" in pni["en"] and "3–5 BYN" in pni["en"]
        assert "22 декабря" in pni["ru"]
        # 免费语义仅给这一场 gck.by 活动（P10 的老约束仍保护其他活动）。
        gck_free = [x["id"] for x in ev if x.get("sid") == "gck-by" and x.get("f") == 1]
        assert gck_free == [EID], gck_free
    else:
        assert all(x.get("id") != EID for x in ev), "过期的 974a45 不应出现在当前池"
    from collections import Counter
    cnt = Counter("free" if x.get("f") == 1 else ("paid" if x.get("f") == 0 else "none") for x in ev)
    assert cnt == {"free": 52, "paid": 584, "none": 122}, cnt
    data = _data_events()
    assert len(data) == 758
    d = next((x for x in data if x["id"] == EID), None)
    if d is not None:
        assert d["pni"] == pni and d["pn"] == e["pn"] and d["f"] == 1
        assert "«СТЕКЛЯННЫЕ БРАСЛЕТЫ ВИТЕБСКА»" in (SITE / "events.csv").read_text(encoding="utf-8")
    # 76 语种文案与 P37 的 UI 数据不互相影响
    assert h.count("/* P37_UI_START */") == 1 and h.count("var P37_UI =") == 1


def test_p38_docs_quality_review_sync():
    assert (SITE / "index.html").read_bytes() == (DOCS / "index.html").read_bytes()
    assert (SITE / "data.json").read_bytes() == (DOCS / "data.json").read_bytes()
    assert (SITE / "events.csv").read_bytes() == (DOCS / "events.csv").read_bytes()
    q = json.loads((DOCS / "quality.json").read_text(encoding="utf-8"))
    assert q["events"] == 758, q.get("events")
    assert q["coverage"]["time"]["n"] == 496 and q["coverage"]["price"]["n"] == 381
    assert q["coverage"]["venue"]["n"] == 667 and q["coverage"]["address"]["n"] == 612
    assert q["sources"]["healthy"] >= 37 and q["sources"]["total"] == 38
    a = json.loads((DOCS / "audit-review.json").read_text(encoding="utf-8"))
    s = a["summary"]
    assert s["events_now"] == 758 and s["resolved"] == 39 and s["pending"] == 0
    assert s["hidden_events"] == 7 and s["decision_applied_events"] == 19
    # 文档与测试接线
    gs = (ROOT / "tools" / "github_setup.py").read_text(encoding="utf-8")
    assert "tests/test_p38.py" in gs and "tests/_cdp_p38_test.js" in gs
    tc = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert '"test_p38"' in tc and "def _run_legacy_tests" in tc and "GITHUB_ACTIONS" in tc
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P38" in rd and "974a45fde275b29cf64f" in rd


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P38 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P38 FAIL {fn.__name__}: {e}")
    print(f"P38 条件票价/开幕日免费测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

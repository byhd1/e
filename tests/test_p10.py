# -*- coding: utf-8 -*-
"""P10 票价更正回归：gck.by «Стеклянные браслеты Витебска» 是“开幕日免费、其余日 3/5 BYN”的收费展览；
列表页只写 “Вход бесплатный”，不能把整场活动标成免费。"""
import gzip
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import extract, site  # noqa: E402

SITE = ROOT / "site" / "index.html"
DB = ROOT / "data" / "events.db"
CFG = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
EID = "974a45fde275b29cf64f"


def test_p10_conditional_free_rules():
    note = "В день открытия выставки – вход бесплатный. В остальные дни: детский – 3 руб. взрослый – 5 руб."
    assert extract.classify_price("Вход бесплатный", note) == 0
    assert extract.classify_price("3.00–5.00 BYN", note) == 0
    assert extract.classify_price(None, note) == 0
    assert extract.classify_price("Вход бесплатный", "В день открытия выставки — вход бесплатный.") == 1
    assert extract.is_free_event("Вход бесплатный", note, {"id": "gck-by"}) == 0
    # 规则来自用户截图里的 gck 页面原文；不能误伤普通免费活动
    assert extract.classify_price("Вход свободный, приходите!", ) == 1


def test_p10_detail_price_parser():
    html = ("<html><body><h1>«СТЕКЛЯННЫЕ БРАСЛЕТЫ ВИТЕБСКА» 6+</h1>"
            "<div class='poster-price'>Вход бесплатный</div>"
            "<div class='body'><p>В Витебске откроется выставка «СТЕКЛЯННЫЕ БРАСЛЕТЫ ВИТЕБСКА».</p>"
            "<p>В день открытия выставки – вход бесплатный.</p>"
            "<p>В остальные дни:</p><p>детский – 3 руб.</p><p>взрослый – 5 руб.</p></div>"
            "</body></html>")
    res = site._detail_price_note(html)
    assert res, "详情页应识别出收费说明"
    price, note = res
    assert price == "3.00–5.00 BYN", price
    assert "В день открытия" in note and "выставк" in note.lower()
    assert "детский — 3 руб." in note and "взрослый — 5 руб." in note
    # 没有条件免费说明的详情页不误改
    assert site._detail_price_note("<html><body><p>Вход бесплатный.</p></body></html>") is None


def test_p10_config_and_persistence_wiring():
    src = next(s for s in CFG["sources"] if s.get("id") == "gck-by")
    assert (src.get("parser") or {}).get("verify_free_detail") is True
    stxt = (ROOT / "src" / "site.py").read_text(encoding="utf-8")
    assert "def _detail_price_note" in stxt and "def _verify_free_detail" in stxt
    assert 'it["price_verified"] = True' in stxt
    ptxt = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert 'raw.get("price_verified")' in ptxt and "apply_verified_details" in ptxt
    dbstxt = (ROOT / "src" / "store.py").read_text(encoding="utf-8")
    assert "def apply_verified_details" in dbstxt
    if not DB.exists():
        return
    con = sqlite3.connect(str(DB))
    con.row_factory = sqlite3.Row
    row = con.execute("SELECT * FROM events WHERE id=?", (EID,)).fetchone()
    assert row, "玻璃手镯活动应在库中"
    assert row["price"] == "3.00–5.00 BYN", row["price"]
    assert row["is_free"] == 0, row["is_free"]
    assert row["category"] == "exhibition", row["category"]
    # 卡片/详情不再出现“免费”说明（用户要求更正）；来源页仍可查开幕日信息
    assert not (row["description"] or ""), row["description"]
    # gck.by 其他活动不应被这条规则误改；当前不应再有 gck 免费活动
    free_gck = con.execute("SELECT id, title FROM events WHERE sources LIKE '%gck-by%' AND is_free=1").fetchall()
    assert len(free_gck) == 0, [(x["id"], x["title"]) for x in free_gck]


def test_p10_built_event_and_budget():
    if not SITE.exists():
        return  # CI 生成 site 之前
    raw = SITE.read_bytes()
    h = raw.decode("utf-8")
    ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    e = next((x for x in ev if x.get("id") == EID), None)
    assert e, "构建产物缺玻璃手镯活动"
    assert e.get("f") == 0, "不能再标免费"
    assert e.get("p") == "3.00–5.00 BYN", e.get("p")
    assert e.get("cat") == "exhibition", e.get("cat")
    assert not (e.get("ds") or ""), "卡片不再显示含“免费”的俄文说明"
    assert "免费" not in e.get("ds", "")
    assert (e.get("tl") or {}).get("zh") == "“维捷布斯克的玻璃手镯”"
    assert not [x for x in ev if x.get("sid") == "gck-by" and x.get("f") == 1], "gck.by 不应有免费活动"
    assert 600 <= len(ev) <= 700, len(ev)
    # P28：76 语种全量内嵌，预算由 2.10MB / 620KB 调到 4.50MB / 1.50MB
    assert len(raw) < 4_500_000, len(raw)
    assert len(gzip.compress(raw, 9)) < 1_500_000
    assert "verify_free_detail" in (ROOT / "config" / "config.json").read_text(encoding="utf-8")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P10 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P10 FAIL {fn.__name__}: {e}")
    print(f"P10 票价更正测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

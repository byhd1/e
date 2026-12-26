# -*- coding: utf-8 -*-
"""P55 · 日期范围选择器（日历弹层 + 76 语种）静态/构建回归。"""
import ast
import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
DOCS = ROOT / "docs"
TEMPLATE = ROOT / "src" / "template.html"

P55_KEYS = ["p55Pick", "p55Hint", "p55Apply", "p55Start", "p55End", "p55Prev", "p55Next"]
YMD = "zh fa ko lt mn kl hu se sv eu ky ja si dv".split()
MDY = ["en", "fil"]


def _j(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _html_ev():
    h = (SITE / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    return json.loads(m.group(1)), h


def _ui_strings_count():
    src = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == "UI_STRINGS":
                    return len(ast.literal_eval(node.value))
    raise AssertionError("UI_STRINGS not found")


def test_p55_ui_i18n_catalog_and_embed():
    ui = _j(ROOT / "data" / "p55_ui_i18n.json")
    cat = _j(ROOT / "config" / "languages.json")
    codes = [x["code"] for x in cat["languages"]]
    assert len(codes) == 76 and len(ui) == 76
    assert set(ui) == set(codes)
    for code in codes:
        row = ui[code]
        assert set(row) == set(P55_KEYS), code
        for k in P55_KEYS:
            assert isinstance(row[k], str) and row[k].strip(), (code, k)
    # 三语手动值
    assert ui["zh"]["p55Pick"] == "选择日期" and ui["zh"]["p55Apply"] == "应用"
    assert ui["en"]["p55Pick"] == "Choose dates" and ui["en"]["p55Apply"] == "Apply"
    assert ui["ru"]["p55Pick"] == "Выбрать даты"
    # 模板内嵌 P55_UI 与文件一致（独立新块，不进 UI_STRINGS 224）
    tpl = TEMPLATE.read_text(encoding="utf-8")
    m = re.search(r"var P55_UI = (\{.*?\});\n", tpl, re.S)
    assert m, "P55_UI inline block missing"
    assert json.loads(m.group(1)) == ui
    assert _ui_strings_count() == 224
    assert "p55Pick" not in json.dumps(_j(DOCS / "quality.json"))
    # 深色/移动端样式与原来筛选行结构
    for needle in ("p55-overlay[hidden]", ".p55-grid", ".p55-day", ".p55-dialog", "background:var(--surface)"):
        assert needle in tpl, needle


def test_p55_template_calendar_contract():
    tpl = TEMPLATE.read_text(encoding="utf-8")
    # 旧双输入框彻底移除
    for old in ('id="dateFrom"', 'id="dateTo"', 'id="applyRange"'):
        assert old not in tpl, old
    # 新触发器 + 弹层
    for i in ("p55DateBtn", "p55RangeVal", "clearRange", "p55Overlay", "p55Title", "p55Hint",
              "p55Presets", "p55Cal", "p55Preview", "p55Clear", "p55Apply", "p55Close"):
        assert f'id="{i}"' in tpl, i
    assert 'role="dialog" aria-modal="true" aria-labelledby="p55Title"' in tpl
    assert 'aria-haspopup="dialog" aria-controls="p55Overlay" aria-expanded="false"' in tpl
    for p in ("today", "tomorrow", "week", "month"):
        assert f'data-p55-preset="{p}"' in tpl, p
    # 周一优先 + 今天/区间/边缘/选中/禁用
    for cls in ("p55-dow", "p55-blank", "p55-day", "today", "in-range", "edge-start", "edge-end", "sel"):
        assert cls in tpl
    # 日期排序：60 dmy / en+fil mdy / 14 ymd（zh/ja/ko 特判为“年月日”）
    assert re.search(r'var P55_YMD = "zh fa ko lt mn kl hu se sv eu ky ja si dv"\.split\(" "\);', tpl)
    assert 'var P55_MDY = ["en", "fil"];' in tpl
    assert "p55Pad2(m) + \"/\" + p55Pad2(d) + \"/\" + y" in tpl
    assert "return p55Pad2(d) + \".\" + p55Pad2(m) + \".\" + y;" in tpl
    assert 'if(LANG === "zh" || LANG === "ja") return y + "年" + m + "月" + d + "日";' in tpl
    assert 'if(LANG === "ko") return y + "년 " + m + "월 " + d + "일";' in tpl
    # 交互函数（预设、翻月、选起止/交换、单日、应用、清除、Esc、焦点）
    for fn in ("p55Fmt", "p55MonthName", "p55MaxIso", "p55Weekdays", "p55RangeText", "p55SyncTrigger",
               "p55Preview", "p55RenderCal", "p55Open", "p55Hide", "p55Close", "p55PickDay",
               "p55ApplyDraft", "p55ClearRange", "p55Preset", "p55OnRenderAll"):
        assert f"function {fn}(" in tpl, fn
    assert 'state.from = state.to = ""; state.date = "upcoming";' in tpl
    assert 'P55_ST.from = P55_ST.to = "";' in tpl
    assert "state.from = P55_ST.from; state.to = P55_ST.to || P55_ST.from; state.date = \"range\";" in tpl
    assert "else if(iso < P55_ST.from){ P55_ST.to = P55_ST.from; P55_ST.from = iso; }" in tpl
    assert "if(ev.key === \"Escape\" && P55_ST.open)" in tpl
    assert "if(ev.target === ov){ p55Close(true); return; }" in tpl
    assert "p55OnRenderAll();" in tpl
    # 默认最多未来 180 天；后端既有上限
    assert "maxIso = p55MaxIso();" in tpl and "e._end" in tpl
    assert "p55DeleteDates" not in tpl  # 无残留旧命名


def test_p55_built_site_docs_and_i18n():
    ev, html = _html_ev()
    assert len(ev) == 671
    assert 'id="p55DateBtn"' in html and "var P55_UI = " in html
    assert "var P55_YMD = " in html and 'var P55_MDY = ["en", "fil"];' in html
    assert 'id="dateFrom"' not in html and 'id="dateTo"' not in html
    for n in ("index.html", "data.json", "events.csv", "quality.json", "audit-review.json",
              "price-audit.json", "ops-costs.json"):
        assert (SITE / n).read_bytes() == (DOCS / n).read_bytes(), n
    raw = (SITE / "index.html").read_bytes()
    assert len(raw) < 5_500_000 and len(gzip.compress(raw, 9)) < 2_000_000
    assert len(ev) == 671 and sum(1 for e in ev if str(e.get("f")) == "1") == 25
    q = _j(DOCS / "quality.json")
    assert q["events"] == 671
    assert {k: v["n"] for k, v in q["coverage"].items()} == {
        "time": 443, "price": 380, "venue": 623, "address": 600, "city": 669}
    ar = _j(DOCS / "audit-review.json")
    assert ar["summary"]["events_now"] == 671 and ar["summary"]["pending"] == 0
    pa = _j(DOCS / "price-audit.json")
    assert pa["counts"]["events"] == 671 and pa["counts"]["audited_pre_filter"] == 677
    # P55 翻译成本已入账；P56 跨日重建追加 55 calls / 15,557 tokens / ¥0.0318
    costs = _j(DOCS / "ops-costs.json")
    today = costs["days"][-1]
    assert today["date"] == "2026-12-27" and today["deepseek"]["calls"] == 55
    assert today["deepseek"]["total_tokens"] == 15557
    assert abs(costs["totals"]["total_cny"] - 11.9719) < 1e-6
    u = _j(ROOT / "p55_audit" / "p55_ui_usage.json")
    assert u["usage"]["calls"] == 73 and u["usage"]["total_tokens"] == 20121
    for f in ("build_p55.log", "probe_p55.mjs", "probe_formats.mjs", "p55_ui_usage.json"):
        assert (ROOT / "p55_audit" / f).exists(), f


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P55 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P55 FAIL {fn.__name__}: {e!r}")
    print(f"P55 日期范围测试：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

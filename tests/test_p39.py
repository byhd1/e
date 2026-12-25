# -*- coding: utf-8 -*-
"""P39「我的行程」花销预算 + 支出记账：静态契约与数据接线测试。

真实浏览器行为（表单、自动合计、撤销、持久化、导入/导出/分享）见 tests/_cdp_p39_test.js。
"""
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SITE = ROOT / "site"
DOCS = ROOT / "docs"
CATALOG = json.loads((ROOT / "config" / "languages.json").read_text(encoding="utf-8"))["languages"]
CODES = [x["code"] for x in CATALOG]
KEYS = [
    "tripBudgetPlan", "tripBudgetTab", "budgetTitle", "budgetLead", "budgetTotal", "budgetBudget",
    "budgetRemaining", "budgetOver", "budgetNoBudget", "budgetSet", "budgetEdit", "budgetBudgetPh",
    "budgetSave", "budgetCancel", "budgetErrBudget", "budgetBudgetSaved", "budgetBreakdown",
    "budgetCatStay", "budgetCatFood", "budgetCatTransport", "budgetCatShopping", "budgetCatTickets",
    "budgetCatOther", "budgetAddTitle", "budgetAmount", "budgetDate", "budgetCategory", "budgetNote",
    "budgetNotePh", "budgetAddBtn", "budgetAdded", "budgetListTitle", "budgetEmpty", "budgetDelete",
    "budgetUndo", "budgetUndoBtn", "budgetRestored", "budgetCurrHint", "budgetErrAmount",
]


def _tpl():
    return (ROOT / "src" / "template.html").read_text(encoding="utf-8")


def _site():
    return (SITE / "index.html").read_text(encoding="utf-8")


def test_p39_i18n_table():
    raw = json.loads((ROOT / "data" / "p39_ui_i18n.json").read_text(encoding="utf-8"))
    s = raw["strings"]
    assert list(s) == CODES, (len(s), len(CODES))
    assert raw["_meta"]["languages"] == 76 and raw["_meta"]["keys"] == KEYS
    for c in CODES:
        one = s[c]
        assert list(one) == KEYS, (c, list(one))
        assert all((v or "").strip() for v in one.values()), c
    zh = s["zh"]
    assert zh["tripBudgetTab"] == "花销记账" and zh["tripBudgetPlan"] == "行程安排"
    assert zh["budgetTitle"] == "旅行花销与预算"
    assert zh["budgetCatStay"] == "住宿" and zh["budgetCatFood"] == "吃喝"
    en = s["en"]
    assert en["tripBudgetTab"] == "Budget & expenses" and en["tripBudgetPlan"] == "Itinerary"
    de = s["de"]
    assert "Budget" in de["tripBudgetTab"] and de["budgetTitle"] != en["budgetTitle"]
    # 非拉丁源：脚本 sanity，防回退英文
    assert any("\u0400" <= ch <= "\u04ff" for ch in s["ru"]["budgetTitle"])
    assert any("\u0600" <= ch <= "\u06ff" for ch in s["ar"]["budgetTitle"])
    assert any("\u3040" <= ch <= "\u30ff" for ch in s["ja"]["budgetTitle"])
    assert any("\u4e00" <= ch <= "\u9fff" for ch in s["zh"]["budgetTitle"])
    assert any("\uac00" <= ch <= "\ud7af" for ch in s["ko"]["budgetTitle"])
    # 75 个非英语语种至少有一半不是英文原文
    same = sum(1 for c in CODES if c != "en" and s[c]["budgetTitle"] == en["budgetTitle"])
    assert same <= 2, same


def test_p39_template_contract():
    tpl = _tpl()
    # CSS / markup (injected UI table is huge; verify markers + structure)
    assert tpl.count('<style id="p39">') == 1 and tpl.count("/* P39_UI_START */") == 1
    assert tpl.count("var P39_UI = ") == 1
    for needle in ['id="tripSubnav"', 'id="tripPlanTab"', 'id="tripBudgetTab"', 'id="tripBudget"',
                   'id="tripBudgetTabLabel"', 'id="tripSubAmt"', 'data-tripview="plan"',
                   'data-tripview="budget"', 'aria-controls="tripBudget"']:
        assert needle in tpl, needle
    # 记账函数 / 状态
    for fn in ["function p39Cents(", "function p39Money(", "function p39Totals(", "function renderBudget(",
               "function p39DeleteExpense(", "function p39UndoDelete(", "function p39SubmitExpense(",
               "function p39SubmitBudget("]:
        assert fn in tpl, fn
    assert "var p39 = {" in tpl and 'view:"plan"' in tpl
    assert "p39Ensure" in tpl and "p39CleanList" in tpl and "p39CleanVal" in tpl
    # 预算/支出/分类：住宿 吃喝 出行 购物 门票娱乐 其他
    for cat in ["stay", "food", "transport", "shopping", "tickets", "other"]:
        assert 'data-bcat="%s"' % cat in tpl and 'data-pcat="%s"' % cat in tpl, cat
    assert tpl.count('data-bcat="stay"') >= 1
    # 金额用整数分运算；超支百分比为已用比例（114.2 修复契约）
    assert "Math.round" in tpl and "p39Cents" in tpl and "pctRaw" in tpl
    assert "budgetTotal" in tpl and "budgetOver" in tpl
    assert "aria-invalid" in tpl and "role=\"alert\"" in tpl
    # 撤销注意是 8 秒（p39.undoTimer = setTimeout(..., 8000)）
    assert re.search(r"p39\.undoTimer\s*=\s*setTimeout\(function\(\)\{[\s\S]{0,220}?\},\s*8000\)", tpl), "8s undo timer not found"
    # 集成：导入/导出/分享保留 expenses/budget；旧行程默认 0/[] 不破坏
    assert "function downloadTrip()" in tpl and "function importTripObject(obj)" in tpl
    assert "function shareTrip()" in tpl and "tripImportFromHash()" in tpl
    assert "cur.budget = p39CleanVal(raw && raw.budget)" in tpl
    assert "cur.expenses = p39CleanList(raw && raw.expenses)" in tpl
    # 旧功能与 76 语种 UI key 数未受影响
    bs = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
    m = re.search(r"UI_STRINGS\s*=\s*(\{.*?\n\s*\})\s*\n\s*UI_CATS", bs, re.S)
    assert m and len(ast.literal_eval(m.group(1))) == 224
    # P37 地图选住宿仍在
    assert "stayPick" in tpl and "trip-lodging-pick" in tpl
    # 新 key 不污染 UI_STRINGS / P37_UI
    assert "tripBudgetTab" not in m.group(1)


def test_p39_built_site_sync():
    h = _site()
    assert (SITE / "index.html").read_bytes() == (DOCS / "index.html").read_bytes()
    assert h.count("/* P39_UI_START */") == 1 and h.count("var P39_UI = ") == 1
    assert h.count('<style id="p39">') == 1
    for needle in ['id="tripSubnav"', 'id="tripBudget"', 'id="tripBudgetTab"', "function renderBudget(",
                   "function p39Totals(", 'data-bact="undo"', 'data-bact="del"']:
        assert needle in h, needle
    # P39_UI JSON in built page: 76 langs × 39 keys
    m = re.search(r"var P39_UI = (\{.*?\});\s*\n", h, re.S)
    assert m, "P39_UI JSON not found"
    ui = json.loads(m.group(1))
    assert list(ui) == CODES and all(len(v) == 39 for v in ui.values())
    assert ui["zh"]["tripBudgetTab"] == "花销记账"
    # 注入幂等（site 与已经注入过的 template 在 P39 UI 段一致）
    tpl = _tpl()
    js = 0
    for mm in re.finditer(r"<script[^>]*>(.*?)</script>", h, re.S):
        if "function p39Totals" in mm.group(1):
            js += 1
    assert js == 1
    # 站点仍为 724 活动 / 700 去重；未因注入损坏 events
    em = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    ev = json.loads(em.group(1))
    assert len(ev) == 724
    # 记录成本：P39 翻译 73 calls，今日 ≥0.2881 / 月 ≥4.4873
    c = json.loads((DOCS / "ops-costs.json").read_text(encoding="utf-8"))
    day = next(d for d in c["days"] if d["date"] == "2026-12-22")
    assert day["deepseek"]["calls"] >= 73
    bs = c["budget_status"]
    # P49 后账本已跨日到 12-23（today 可能继续前进）；历史日仍保留 P39 的调用与花费
    assert bs["today"] == c["days"][-1]["date"] and bs["today"] >= "2026-12-22", bs
    assert bs["spent_today_cny"] >= 0 and c["totals"]["total_cny"] >= 0.2881, bs
    assert bs["spent_month_cny"] >= 4.4873 and c["totals"]["total_cny"] >= 4.4873, c["totals"]
    # 体积预算（P28 4.5MB / 1.5MB；P39 后 raw ~4.40MB / gzip ~1.48MB）
    raw = (SITE / "index.html").stat().st_size
    assert 4_300_000 < raw < 6_000_000, raw
    # 旧看板/统计/公开站核心数据仍在
    for f in ["pageviews-history.json", "quality.json", "audit-review.json", "ops-costs.json"]:
        assert (DOCS / f).exists(), f
    assert "tripBudget" in tpl and "P39" in tpl


def test_p39_budget_wiring_and_docs():
    tc = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert '"test_p39"' in tc and "def _run_legacy_tests" in tc and "GITHUB_ACTIONS" in tc
    gs = (ROOT / "tools" / "github_setup.py").read_text(encoding="utf-8")
    assert "tests/test_p39.py" in gs and "tests/_cdp_p39_test.js" in gs
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P39" in rd and "_cdp_p39_test.js" in rd and "花销记账" in rd
    assert "P39" in rd.split("### P37")[0]
    # 报告与发布脚本（P39 最终交付）
    assert (ROOT / "p39_audit" / "P39报告.md").exists()
    assert (ROOT / "p39_audit" / "publish_p39.py").exists()
    # 旧 P36/P37/P38 的独立 i18n 文件未被破坏
    for f, n in [("opening_hours_i18n.json", 7), ("p37_ui_i18n.json", 9), ("price_notes_i18n.json", None)]:
        raw = json.loads((ROOT / "data" / f).read_text(encoding="utf-8"))
        assert raw, f


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P39 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P39 FAIL {fn.__name__}: {e}")
    print(f"P39 花销记账测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

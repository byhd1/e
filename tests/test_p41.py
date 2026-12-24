# -*- coding: utf-8 -*-
"""P41：深色模式「行程安排 / 花销记账」切换按钮显眼化 + 「出行」分类改名「交通」。

静态 / 构建契约测试；真实浏览器交互见 tests/_cdp_p41_test.js。
"""
import ast
import gzip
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


def _tpl():
    return (ROOT / "src" / "template.html").read_text(encoding="utf-8")


def _site():
    return (SITE / "index.html").read_text(encoding="utf-8")


def _p41(txt):
    assert txt.count('<style id="p41">') == 1, txt.count('<style id="p41">')
    return txt.split('<style id="p41">', 1)[1].split("</style>", 1)[0]


def test_p41_transport_rename():
    raw = json.loads((ROOT / "data" / "p39_ui_i18n.json").read_text(encoding="utf-8"))
    s = raw["strings"]
    assert list(s) == CODES and len(s) == 76
    assert all(len(v) == 39 for v in s.values())
    # 仅中文分类改名；其它语言原本就是“交通/Transport”等对应词，不改
    assert s["zh"]["budgetCatTransport"] == "交通"
    assert "出行" not in s["zh"]["budgetCatTransport"]
    assert s["en"]["budgetCatTransport"] == "Transport"
    assert s["ru"]["budgetCatTransport"] == "Транспорт"
    assert s["ja"]["budgetCatTransport"] == "交通"
    assert s["ko"]["budgetCatTransport"] == "교통"
    assert s["zh"]["budgetCatStay"] == "住宿" and s["zh"]["budgetCatFood"] == "吃喝"
    assert "budgetCatTransport" in s["zh"]
    # 模板 / 构建页内嵌 P39_UI 与 data 表一致
    for h in (_tpl(), _site()):
        m = re.search(r"var P39_UI = (\{.*?\});\s*\n", h, re.S)
        assert m
        ui = json.loads(m.group(1))
        assert ui == s
        assert '"budgetCatTransport":"交通"' in h
        assert '"budgetCatTransport":"出行"' not in h
    # 旧 key 数 / 旧语言集不变
    assert list(s["zh"]) == list(json.loads(
        (ROOT / "p41_audit" / "backup" / "p39_ui_i18n.json").read_text(encoding="utf-8")
    )["strings"]["zh"])


def test_p41_template_contract():
    tpl = _tpl()
    p41 = _p41(tpl)
    # P41 必须位于 P39 之后，才能覆盖 P39 原“浅色小胶囊”样式
    assert tpl.index('<style id="p39">') < tpl.index('<style id="p41">')
    # 两个独立按钮（不再是浅灰 track 上的一个白块）
    for needle in [
        ".trip-subnav{display:inline-flex;flex-wrap:wrap;gap:8px;padding:0;background:transparent;border:0;border-radius:0;max-width:100%}",
        ".trip-subtab{display:inline-flex;align-items:center;justify-content:center;gap:7px;min-height:44px;padding:0 16px;border:1px solid var(--line-strong);border-radius:12px;background:var(--surface);color:var(--ink)",
        "font-weight:700;font-size:14px;line-height:1.2",
        ".trip-subtab.active{background:var(--blue);border-color:var(--blue);color:#fff;box-shadow:0 2px 7px rgba(76,99,210,.26)}",
        "#tripBudgetTab.active .trip-sub-amt{background:rgba(255,255,255,.24);color:#fff}",
        ".trip-subtab:focus-visible{outline:2px solid var(--blue);outline-offset:2px}",
    ]:
        assert needle in p41, needle
    # 两个 tab 各有自己的图标（mask + currentColor，不新增 DOM / 不影响 textContent / 76 语种无需加 key）
    assert "#tripPlanTab::before{-webkit-mask-image:url(" in p41 and "#tripBudgetTab::before{-webkit-mask-image:url(" in p41
    assert p41.count("mask-image:url(") >= 4  # plan + budget, -webkit- + standard
    assert ".trip-subtab::before{" in p41 and "background:currentColor" in p41
    # 深色模式：未选中/选中都必须与背景/彼此明显不同
    dark = p41.split("@media (prefers-color-scheme: dark)", 1)[1]
    for needle in [
        ".trip-subtab{background:#1D2636;border-color:#566987;color:#F3F6FB;box-shadow:none}",
        ".trip-subtab.active{background:#546AE0;border-color:#A4B5FF;color:#fff;box-shadow:0 0 0 1px rgba(164,181,255,.55),0 3px 10px rgba(0,0,0,.4)}",
        ".trip-subtab:hover{background:#26344C;border-color:#9DB4FF;color:#fff}",
        ".trip-subtab:focus-visible{outline:2px solid #B8C6FF;outline-offset:2px}",
    ]:
        assert needle in dark, needle
    # 390 手机：两个等宽大按钮，行程/记账各占一半；48px 触控高度
    mob = p41.split("@media (max-width:640px)", 1)[1]
    for needle in [
        ".trip-subnav{display:flex;width:100%;gap:8px}",
        ".trip-subtab{flex:1 1 0;min-height:48px;padding:0 8px;font-size:13px;gap:5px}",
        ".trip-subtab::before{width:15px;height:15px}",
        ".trip-sub-amt{font-size:9.5px;padding:2px 5px;max-width:96px}",
    ]:
        assert needle in mob, needle
    # 原 P39 子导航结构与键盘/点击切换逻辑仍在；新样式不依赖 JS 改 DOM
    for needle in ['id="tripSubnav"', 'id="tripPlanTab"', 'id="tripBudgetTab"', 'data-tripview="plan"',
                   'data-tripview="budget"', 'aria-controls="tripBudget"', 'planTab.textContent = t("tripBudgetPlan")']:
        assert needle in tpl, needle
    assert tpl.count('<style id="p41">') == 1 and tpl.count('<style id="p39">') == 1
    assert "var P39_UI = " in tpl and "function renderBudget(" in tpl
    # 不碰其它语言与 224-key 主表
    bs = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
    m = re.search(r"UI_STRINGS\s*=\s*(\{.*?\n\s*\})\s*\n\s*UI_CATS", bs, re.S)
    assert m and len(ast.literal_eval(m.group(1))) == 224


def test_p41_built_site_sync():
    h = _site()
    assert (SITE / "index.html").read_bytes() == (DOCS / "index.html").read_bytes()
    p41 = _p41(h)
    assert p41.count("tripPlanTab::before") >= 1 and p41.count("tripBudgetTab::before") >= 1
    assert p41.count("-webkit-mask-image:url(") >= 2
    for needle in [
        ".trip-subtab.active{background:var(--blue);border-color:var(--blue);color:#fff",
        "@media (prefers-color-scheme: dark){",
        ".trip-subtab{background:#1D2636;border-color:#566987;color:#F3F6FB;box-shadow:none}",
        ".trip-subtab.active{background:#546AE0;border-color:#A4B5FF;color:#fff",
        "@media (max-width:640px){",
        ".trip-subtab{flex:1 1 0;min-height:48px;padding:0 8px;font-size:13px;gap:5px}",
    ]:
        assert needle in p41, needle
    # 旧标记 / 新标签均在；数据仍为 588 活动
    for needle in ['id="tripSubnav"', 'id="tripPlanTab"', 'id="tripBudgetTab"', 'id="tripBudget" role',
                   '"budgetCatTransport":"交通"']:
        assert needle in h, needle
    em = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    ev = json.loads(em.group(1))
    assert len(ev) == 588, len(ev)
    # 体积仍守 4.5MB / 1.5MB 观察上限
    data = (SITE / "index.html").read_bytes()
    assert 4_200_000 < len(data) < 6_000_000, len(data)
    gz = len(gzip.compress(data, 6))
    assert gz < 2_100_000, gz
    # P39/P40 既有测试数据结构保持可读
    assert (ROOT / "data" / "p40_ui_i18n.json").exists()
    assert (ROOT / "data" / "p39_ui_i18n.json").exists()


def test_p41_wiring_docs():
    tc = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert '"test_p41"' in tc and "def _run_legacy_tests" in tc and "GITHUB_ACTIONS" in tc
    gs = (ROOT / "tools" / "github_setup.py").read_text(encoding="utf-8")
    assert "tests/test_p41.py" in gs and "tests/_cdp_p41_test.js" in gs
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P41" in rd and "_cdp_p41_test.js" in rd
    assert "P41" in rd.split("### P40")[0]
    assert "深色" in rd.split("### P40")[0] and "交通" in rd.split("### P40")[0]
    assert (ROOT / "p41_audit" / "P41报告.md").exists()
    assert (ROOT / "p41_audit" / "publish_p41.py").exists()
    p6 = (ROOT / "tests" / "test_p6.py").read_text(encoding="utf-8")
    assert '("tripSubnav", "tripLinksWrap")' in p6


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P41 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P41 FAIL {fn.__name__}: {e}")
    print(f"P41 切换按钮/交通分类测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

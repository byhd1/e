# -*- coding: utf-8 -*-
"""P40：把「我的行程」里的“出行与预订工具”从页底折叠条改为醒目的前置卡片。

静态 / 构建契约测试；真实浏览器行为见 tests/_cdp_p40_test.js。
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
KEYS = ["tripToolsKicker", "tripToolsSub"]


def _tpl():
    return (ROOT / "src" / "template.html").read_text(encoding="utf-8")


def _site():
    return (SITE / "index.html").read_text(encoding="utf-8")


def _ui_from_html(h):
    m = re.search(r"var P40_UI = (\{.*?\});\s*\n", h, re.S)
    assert m, "P40_UI JSON not found"
    return json.loads(m.group(1))


def test_p40_i18n_table():
    raw = json.loads((ROOT / "data" / "p40_ui_i18n.json").read_text(encoding="utf-8"))
    s = raw["strings"]
    assert list(s) == CODES and len(s) == 76, (len(s), len(CODES))
    assert raw["_meta"]["languages"] == 76 and raw["_meta"]["keys"] == KEYS
    assert raw["_meta"]["manual"] == ["en", "ru", "zh"]
    for c in CODES:
        one = s[c]
        assert list(one) == KEYS, (c, list(one))
        assert all((v or "").strip() for v in one.values()), c
        assert len(one["tripToolsKicker"]) <= 40 and len(one["tripToolsSub"]) <= 140, c
    zh = s["zh"]
    assert zh["tripToolsKicker"] == "出发前先看"
    assert zh["tripToolsSub"] == "订票、住宿、天气、汇率，出发前常用的入口都在这里"
    en = s["en"]
    assert en["tripToolsKicker"] == "BEFORE YOU GO"
    assert en["tripToolsSub"].startswith("Tickets, stays, weather")
    assert "ПЕРЕД" in s["ru"]["tripToolsKicker"].upper()
    # 未手写的语种确实是目标语言（防英文/空串回退）
    assert s["de"]["tripToolsKicker"] != en["tripToolsKicker"]
    assert s["ja"]["tripToolsSub"] != en["tripToolsSub"]
    assert any("\u0400" <= ch <= "\u04ff" for ch in s["uk"]["tripToolsSub"])
    assert any("\u0600" <= ch <= "\u06ff" for ch in s["ar"]["tripToolsKicker"])
    assert any("\u3040" <= ch <= "\u30ff" for ch in s["ja"]["tripToolsSub"])
    assert any("\u4e00" <= ch <= "\u9fff" for ch in s["zh"]["tripToolsKicker"])
    assert any("\uac00" <= ch <= "\ud7af" for ch in s["ko"]["tripToolsKicker"])
    same = sum(1 for c in CODES if c not in ("en",) and s[c]["tripToolsSub"] == en["tripToolsSub"])
    assert same <= 2, same


def test_p40_template_contract():
    tpl = _tpl()
    assert tpl.count('<style id="p40">') == 1
    assert tpl.count("/* P40_UI_START */") == 1 and tpl.count("/* P40_UI_END */") == 1
    assert tpl.count("var P40_UI = ") == 1
    assert tpl.count('id="tripLinksWrap"') == 1
    p40 = tpl.split('<style id="p40">', 1)[1].split("</style>", 1)[0]
    for needle in [
        "linear-gradient(135deg,var(--blue-soft) 0%,var(--surface) 64%)",
        "#tripSection.trip-is-empty > #tripLinksWrap{order:1}",
        "#tripSection.trip-view-budget > #tripLinksWrap{display:none!important}",
        "#tripLinks.quick-links.trip-links{flex-wrap:wrap!important;overflow-x:visible!important",
        ".trip-links-wrap.collapsed #tripLinks{display:none}",
        ".trip-links-ico{",
        "@media (max-width:720px){",
    ]:
        assert needle in p40, needle
    # 显著卡片：图标 + 眉题 + 标题 + 说明 + 展开/收起 + 链接
    for needle in [
        'id="tripLinksWrap"', 'role="region"', 'aria-labelledby="tripToolsTitle"',
        'id="tripToolsTitle"', 'data-i18n="tripToolsKicker"', 'data-i18n="tripToolsSub"',
        'data-i18n="tripTools"', 'id="tripToolsToggle"', 'aria-controls="tripLinks"', 'id="tripLinks"',
    ]:
        assert needle in tpl, needle
    # 位置：子标签之后、预算/搜索/行程之前；不再位于 tripHint 之后
    i_sub = tpl.index('id="tripSubnav"')
    i_wrap = tpl.index('id="tripLinksWrap"')
    i_bud = tpl.index('id="tripBudget" role')
    i_pick = tpl.index('id="tripPicker"')
    i_body = tpl.index('id="tripBody"')
    i_hint = tpl.index('id="tripHint"')
    assert i_sub < i_wrap < i_bud < i_pick < i_body < i_hint
    # 默认展开，不继承旧的折叠状态；旧 key 被清理，新持久化用 v2
    assert "var tripToolsCollapsed = false;" in tpl
    assert 'localStorage.getItem("be_trip_tools_collapsed_v2")' in tpl
    assert 'localStorage.setItem("be_trip_tools_collapsed_v2"' in tpl
    assert 'localStorage.removeItem("be_trip_tools_collapsed")' in tpl
    assert 'getItem("be_trip_tools_collapsed")' not in tpl
    # renderTripLinks 的展开/收起逻辑和 aria 仍在
    assert 'btn.setAttribute("aria-expanded", tripToolsCollapsed ? "false" : "true")' in tpl
    assert 'tripToolsCollapsed ? "▾" : "▴"' in tpl
    assert "wrap.classList.toggle(\"collapsed\", !!tripToolsCollapsed)" in tpl
    # 不破坏 P39 预算 / P37 选住宿 / P38 条件票价
    assert tpl.count('<style id="p39">') == 1 and "function renderBudget(" in tpl
    assert 'id="stayPick"' in tpl and 'id="tripBudget" role' in tpl
    assert "priceNote" in tpl and "p39" in tpl
    # 224-key UI_STRINGS 不被 P40 污染；独立 P40_UI 仅 2 key
    bs = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
    m = re.search(r"UI_STRINGS\s*=\s*(\{.*?\n\s*\})\s*\n\s*UI_CATS", bs, re.S)
    assert m and len(ast.literal_eval(m.group(1))) == 224
    ui = _ui_from_html(tpl)
    assert list(ui) == CODES and all(len(v) == 2 for v in ui.values())
    assert "tripToolsKicker" not in m.group(1) and "tripToolsSub" not in m.group(1)


def test_p40_built_site_and_cost():
    h = _site()
    assert (SITE / "index.html").read_bytes() == (DOCS / "index.html").read_bytes()
    assert h.count('<style id="p40">') == 1
    assert h.count("/* P40_UI_START */") == 1 and h.count("var P40_UI = ") == 1
    assert h.count('id="tripLinksWrap"') == 1
    ui = _ui_from_html(h)
    raw = json.loads((ROOT / "data" / "p40_ui_i18n.json").read_text(encoding="utf-8"))["strings"]
    assert ui == raw
    assert ui["zh"]["tripToolsKicker"] == "出发前先看"
    for needle in ['role="region"', 'aria-labelledby="tripToolsTitle"', 'data-i18n="tripToolsKicker"',
                   'data-i18n="tripToolsSub"', 'id="tripToolsToggle"', 'aria-controls="tripLinks"',
                   'flex-wrap:wrap!important;overflow-x:visible!important',
                   'localStorage.getItem("be_trip_tools_collapsed_v2")']:
        assert needle in h, needle
    i_sub = h.index('id="tripSubnav"')
    i_wrap = h.index('id="tripLinksWrap"')
    i_bud = h.index('id="tripBudget" role')
    i_pick = h.index('id="tripPicker"')
    i_hint = h.index('id="tripHint"')
    assert i_sub < i_wrap < i_bud < i_pick < i_hint
    # 旧底部折叠条已删除
    assert 'id="tripHint"></div>\n    <div class="trip-links-wrap"' not in h
    assert 'getItem("be_trip_tools_collapsed")' not in h
    # 仍为 588 条活动（不因注入改变数据）
    em = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    ev = json.loads(em.group(1))
    assert len(ev) == 588, len(ev)
    # 记账：P39 73 + P40 73 calls；今日 ≥0.3208、累计 ≥4.52
    c = json.loads((DOCS / "ops-costs.json").read_text(encoding="utf-8"))
    day = next(d for d in c["days"] if d["date"] == "2026-12-22")
    assert day["deepseek"]["calls"] >= 146, day["deepseek"]["calls"]
    bs = c["budget_status"]
    # P49 后账本跨日（today=账本最新一天）；12-22 的历史调用数保留可查
    assert bs["today"] == c["days"][-1]["date"] and bs["today"] >= "2026-12-22", bs
    assert bs["spent_today_cny"] >= 0 and c["totals"]["total_cny"] >= 0.3208, bs
    assert bs["spent_month_cny"] >= 4.52 and c["totals"]["total_cny"] >= 4.52, c["totals"]
    # 体积预算：raw < 4.5MB，gzip < 1.5MB
    data = (SITE / "index.html").read_bytes()
    assert 4_300_000 < len(data) < 4_800_000, len(data)
    gz = len(gzip.compress(data, 6))
    assert gz < 1_600_000, gz
    # 旧报告/数据仍在
    for f in ["pageviews-history.json", "quality.json", "audit-review.json", "ops-costs.json"]:
        assert (DOCS / f).exists(), f


def test_p40_wiring_docs():
    tc = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert '"test_p40"' in tc and "def _run_legacy_tests" in tc and "GITHUB_ACTIONS" in tc
    gs = (ROOT / "tools" / "github_setup.py").read_text(encoding="utf-8")
    assert "tests/test_p40.py" in gs and "tests/_cdp_p40_test.js" in gs
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P40" in rd and "_cdp_p40_test.js" in rd and "出行与预订工具" in rd
    assert "P40" in rd.split("### P38")[0]
    assert (ROOT / "p40_audit" / "P40报告.md").exists()
    assert (ROOT / "p40_audit" / "publish_p40.py").exists()
    # 旧版本独立数据和测试仍在
    for f in ["opening_hours_i18n.json", "p37_ui_i18n.json", "price_notes_i18n.json",
              "p39_ui_i18n.json", "p40_ui_i18n.json"]:
        assert (ROOT / "data" / f).exists(), f
    assert (ROOT / "tests" / "test_p39.py").exists()
    # P6 的顺序契约已按 P40 更新；旧 P39 预算仍在
    p6 = (ROOT / "tests" / "test_p6.py").read_text(encoding="utf-8")
    assert '("tripSubnav", "tripLinksWrap")' in p6 and '("tripLinksWrap", \'id="tripBudget" role\')' in p6
    assert "test_p39_built_site_sync" in (ROOT / "tests" / "test_p39.py").read_text(encoding="utf-8")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P40 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P40 FAIL {fn.__name__}: {e}")
    print(f"P40 工具入口测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

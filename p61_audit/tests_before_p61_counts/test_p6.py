# -*- coding: utf-8 -*-
"""P6 行程体验静态/回归：紧凑行程页、搜索直接添加、空态、默认名与标签一致、22 语种 key。"""
from pathlib import Path
import gzip
import json
import re

ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
BUILD = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
SITE = ROOT / "site" / "index.html"
NEW_KEYS = ["tripPickTitle", "tripPickPh", "tripPickHint", "tripPickNo", "tripEmptyActive"]


def _trip_section():
    return TPL.split('<div id="tripSection" hidden>', 1)[1].split('<div id="infoSection" hidden>', 1)[0]


def test_p6_style_and_markup():
    assert '<style id="p6">' in TPL
    assert TPL.index('<style id="p5">') < TPL.index('<style id="p6">')
    p6 = TPL.split('<style id="p6">', 1)[1].split("</style>", 1)[0]
    for needle in [
        'html[data-tab="trip"] .hero-art{display:none}',
        '.trip-picker{',
        '.trip-pick-row{',
        '#tripSection:not(.trip-is-empty) > .trip-guide{display:none}',
        '#tripSection.trip-is-empty > #tripPicker{order:2}',
        '.trip-empty-days{',
    ]:
        assert needle in p6, needle
    sec = _trip_section()
    for needle in ['id="tripPicker"', 'id="tripSearch"', 'id="tripPickResults"', 'aria-live="polite"', 'id="tripEmpty"', 'id="tripBody"', 'id="tripLinksWrap"']:
        assert needle in sec, needle
    # P40：工具卡移到子标签之后、搜索/行程之前（不再藏在底部）；其余顺序保持 P6 结构。
    for a, b in [("tripSubnav", "tripLinksWrap"), ("tripLinksWrap", 'id="tripBudget" role'), ('id="tripBudget" role', "tripPicker"),
                 ("tripPicker", "tripEmpty"), ("tripEmpty", 'class="trip-guide"'), ('class="trip-guide"', "tripBody"), ("tripBody", "tripHint")]:
        assert sec.index(a) < sec.index(b), (a, b)


def test_p6_search_add_hooks_and_default_name():
    assert 'document.documentElement.setAttribute("data-tab"' in TPL
    assert 'function tripPickMatches(' in TPL and 'function renderTripPicker(' in TPL
    assert 'data-act="trip-pick-add"' in TPL and 'act === "trip-pick-add"' in TPL
    assert 'tripPickQuery = ""' in TPL
    # 默认行程显示与标签一致（旧默认名仍可迁移）；新建 prompt 也以标签名为默认
    assert 'return isDefaultTripName(ttl) ? t("tabTrip") : ttl;' in TPL
    assert 'window.prompt(t("tripNamePrompt"), t("tabTrip"))' in TPL
    assert 'tripEmptyActive' in TPL and 'tripPickNo' in TPL
    # 五个手写语言字典都含新 key
    for lg_line in ['tripPickTitle: "添加活动到行程"', 'tripPickTitle: "Добавить событие в маршрут"', 'tripPickTitle: "Add an event to this trip"', 'tripPickTitle: "මෙම සංචාරයට සිදුවීමක් එක් කරන්න"', 'tripPickTitle: "इस यात्रा में इवेंट जोड़ें"']:
        assert lg_line in TPL, lg_line


def test_p6_new_keys_in_build_ui():
    for k in NEW_KEYS:
        assert f'"{k}":' in BUILD, k
    if not SITE.exists():
        return
    h = SITE.read_text(encoding="utf-8")
    m = re.search(r'<script id="ui-data" type="application/json">(.*?)</script>', h, re.S)
    assert m
    ui = json.loads(m.group(1))
    assert len(ui) == 71, len(ui)  # P28
    for lg in ui:
        for k in NEW_KEYS:
            assert (ui[lg].get("strings") or {}).get(k), (lg, k)
    assert '<style id="p6">' in h and 'id="tripSearch"' in h and 'id="tripPicker"' in h
    assert 'tripPickMatches' in h
    raw = SITE.read_bytes()
    # P28：76 语种全量内嵌后预算上调（原 2.10MB / 620KB；实测 raw 4.24MB / gzip 1.43MB）
    assert len(raw) < 6_000_000, len(raw)
    assert len(gzip.compress(raw, 9)) < 2_100_000  # P28 由 620KB 调到 2.10MB


def test_p6_keeps_prior_contracts():
    # P2 官方 13 / P3 mask 图标 / P5 视觉块 仍在
    assert 'id="officialSources"' in TPL and 'id="infoList"' in TPL
    for cls in ["clock", "venue", "pin", "copy"]:
        assert f".card-info .ico-{cls}{{--ico:url(" in TPL
    assert '<style id="p5">' in TPL and 'class="hero-art"' in TPL
    for tab in ["tabEventsBtn", "tabNewBtn", "tabTripBtn", "tabInfoBtn"]:
        assert f'id="{tab}"' in TPL
    assert "content-visibility:auto" in TPL


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P6 FAIL {fn.__name__}: {e}")
    if failed:
        raise SystemExit(1)
    print(f"P6 行程体验静态/回归测试通过：{len(tests)} 组")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""P5 视觉润色静态/回归测试：暖纸天光 hero、标题高亮、日期胶囊、官方 CTA、移动工具条；不引入外链/图片/字体。"""
from pathlib import Path
import gzip
import re

ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
SITE = ROOT / "site" / "index.html"


def _p5():
    return TPL.split('<style id="p5">', 1)[1].split("</style>", 1)[0]


def test_p5_style_block_order_and_assets():
    assert '<style id="p5">' in TPL
    i1, i1b, i5 = TPL.index('<style id="p1">'), TPL.index('<style id="p1b">'), TPL.index('<style id="p5">')
    assert i1 < i1b < i5, "P5 样式必须在 P1/P1-B 之后，保证覆盖"
    p5 = _p5()
    for needle in [
        "radial-gradient(660px 320px at 92% -10%",
        ".hero h1 .title-hl",
        ".day-head",
        ".dh-date",
        ".ny-banner-btn::after",
        ".ny-go{background:var(--blue)",
        ".quick-links:not(.trip-links)",
        "@media (max-width:720px)",
        "prefers-reduced-motion:reduce",
    ]:
        assert needle in p5, needle
    # 不引入新图片/字体/CDN；不动既有单文件/离线策略
    assert "fonts.googleapis" not in p5 and "cdn." not in p5.lower() and "<img" not in p5
    # 仍保留旧视觉基色/暖白/矢车菊蓝；不回到深色 hero
    assert "--bg:#FBFAF7" in TPL and "--blue:#4C63D2" in TPL and "--orange:#E08A4E" in TPL
    assert "linear-gradient(115deg,#172554" not in p5


def test_p5_title_highlight_hook():
    assert 'id="siteTitle"' in TPL
    assert 'siteTitle").innerHTML = \'<span class="title-hl">\' + esc(t("siteTitle")) + \'</span>\'' in TPL
    assert 'siteTitle").textContent = t("siteTitle")' not in TPL, "标题需经 title-hl 包裹才能高亮"
    # 文案仍走 i18n 的 siteTitle；没有硬编码新标题
    assert 'siteTitle: "Календарь событий Беларуси"' in TPL


def test_p5_built_markers_and_budget():
    if not SITE.exists():
        return
    raw = SITE.read_bytes()
    h = raw.decode("utf-8")
    assert h.count('<style id="p5">') == 1
    assert h.index('<style id="p5">') > h.index('<style id="p1b">')
    assert 'class="hero-art"' in h and '<span class="title-hl">' in h
    # P28：76 语种全量内嵌（原 2.10MB / 620KB → 6.00MB / 2.10MB）
    assert len(raw) < 6_000_000, f"index {len(raw)} B 超过 6.00MB"
    assert len(gzip.compress(raw, 9)) < 2_100_000  # P28 预算 2.10MB
    assert not re.search(r'<img\b', h, re.I)
    assert not re.search(r'<script[^>]+\bsrc\s*=', h, re.I)
    assert not re.search(r'<link[^>]+rel=["\']stylesheet', h, re.I)


def test_p5_keeps_prior_visual_contracts():
    # P3 的 CSS mask 图标仍在；P2 的 13 条官方来源与复核字段未被视觉层改动
    for cls in ["clock", "venue", "pin", "copy"]:
        assert f".card-info .ico-{cls}{{--ico:url(" in TPL
    assert 'id="officialSources"' in TPL and 'id="infoList"' in TPL
    # 四标签、单文件关键结构未改
    for tab in ["tabEventsBtn", "tabNewBtn", "tabTripBtn", "tabInfoBtn"]:
        assert f'id="{tab}"' in TPL
    assert "content-visibility:auto" in TPL and "contain-intrinsic-size" in TPL


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P5 FAIL {fn.__name__}: {e}")
    if failed:
        raise SystemExit(1)
    print(f"P5 视觉静态/回归测试通过：{len(tests)} 组")


if __name__ == "__main__":
    main()

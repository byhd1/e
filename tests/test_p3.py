# -*- coding: utf-8 -*-
"""P3 静态/回归测试：CSS mask 卡片图标（DOM 瘦身）、单文件/无外链资源、页面上限。"""
from pathlib import Path
import gzip
import re

ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
SITE = ROOT / "site" / "index.html"


def _card_html_seg():
    return TPL.split("function cardHTML(e){", 1)[1].split("function urlParamsForState(", 1)[0]


def test_card_icons_use_css_masks_not_svg():
    seg = _card_html_seg()
    assert "<svg" not in seg, "cardHTML 仍含内联 SVG（P3 应使用 CSS mask 图标）"
    for cls in ["ico-clock", "ico-venue", "ico-pin", "ico-copy"]:
        assert cls in seg, cls
        assert f".card-info .{cls}" in TPL or f".{cls}" in TPL, cls
    assert ".card-info .ico-clock{--ico:url(\"data:image/svg+xml," in TPL
    assert "-webkit-mask:var(--ico)" in TPL and "mask:var(--ico)" in TPL
    assert ".card-info .copy-btn .ico{width:12px" in TPL
    # 图标仅装饰，仍 aria-hidden；时间/场馆/地址文本不变
    assert seg.count('class="ico ico-') >= 3
    # P63：卡片时间行改为 p63TimeTxt（多日卡只显示时间/全天多日，日期移到 .p63-when 日期徽标）
    assert 'aria-hidden="true"' in seg and ("esc(p63TimeTxt)" in seg or "esc(timeTxt)" in seg) and "esc(place)" in seg and "esc(e.a)" in seg


def test_single_file_offline_and_size_budget():
    if not SITE.exists():
        return
    raw = SITE.read_bytes()
    h = raw.decode("utf-8")
    # P28：76 语种全量内嵌（原 P11 2.10MB / 620KB 预算 → 6.00MB / 2.10MB，仍为单文件）
    assert len(raw) < 6_000_000, f"index.html {len(raw)} B 超过 6.00MB 观察上限"
    gz = len(gzip.compress(raw, 9))
    assert gz < 2_100_000, f"gzip {gz} B 超过 2.10MB 观察上限"
    # 单文件：无外部 script / stylesheet / img
    assert not re.search(r'<script[^>]+\bsrc\s*=', h, re.I), "出现外链 script"
    assert not re.search(r'<link[^>]+rel=["\']stylesheet', h, re.I), "出现外链 stylesheet"
    assert not re.search(r'<img\b', h, re.I), "出现 <img>"
    assert "content-visibility:auto" in h and "contain-intrinsic-size" in h
    # 离线数据与关键 P2 结构仍在
    for needle in ['id="events-data"', 'id="ui-data"', 'id="bootFallback"', 'id="officialSources"', 'id="list"']:
        assert needle in h, needle


def test_p3_dom_optimization_present():
    # 关键图标字符串/路径已不在渲染函数内；模板 CSS 明确有 4 个 mask 图标
    for cls in ["clock", "venue", "pin", "copy"]:
        assert f".card-info .ico-{cls}{{--ico:url(" in TPL
    assert "content-visibility:auto" in TPL and "contain-intrinsic-size:auto 640px" in TPL
    # 没有引入新外部图片/字体/CDN
    assert "fonts.googleapis" not in TPL and "cdn." not in TPL.lower()


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P3 FAIL {fn.__name__}: {e}")
    if failed:
        raise SystemExit(1)
    print(f"P3 静态/回归测试通过：{len(tests)} 组")


if __name__ == "__main__":
    main()

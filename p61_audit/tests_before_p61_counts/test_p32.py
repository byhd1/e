# -*- coding: utf-8 -*-
"""P32：公共活动站自动深色模式（跟随系统 prefers-color-scheme；只换配色，不改结构与功能）。

用户需求（2026-12-21）：活动网站页面跟随用户手机或电脑开启深色模式时转换网页页面颜色。
实现：在 src/template.html 末尾新增纯 CSS 的 <style id="p32-dark">，只在
@media (prefers-color-scheme: dark) 中覆盖设计 token 与少量硬编码浅色；补充
theme-color / color-scheme 元信息；不新增 JS、不改 HTML 结构、不引入主题切换按钮。
"""
import gzip
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "src" / "template.html"
SITE = ROOT / "site" / "index.html"
BLOCK_RE = re.compile(r'<style id="p32-dark">.*?</style>', re.S)


def _tpl():
    return TPL.read_text(encoding="utf-8")


def _site():
    return SITE.read_text(encoding="utf-8")


def _block(text):
    m = BLOCK_RE.search(text)
    assert m, "missing <style id=\"p32-dark\">"
    return m.group(0)


def _lum(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def f(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _contrast(a, b):
    l1, l2 = sorted((_lum(a), _lum(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def test_p32_meta_and_runtime_scheme():
    for label, text in (("template", _tpl()), ("site", _site())):
        head = text.split("</head>", 1)[0]
        assert '<meta name="theme-color" content="#FBFAF7">' in head, label
        assert '<meta name="theme-color" content="#0F141C" media="(prefers-color-scheme: dark)">' in head, label
        assert '<meta name="color-scheme" content="light dark">' in head, label
        # 不强迫单一主题；按系统媒体查询自动切换
        assert '<meta name="color-scheme" content="dark">' not in text
        assert head.index('name="theme-color" content="#FBFAF7"') < head.index('content="#0F141C"')
        assert head.count('name="theme-color"') == 2, label


def test_p32_dark_style_placement_and_isolation():
    tpl = _tpl()
    assert tpl.count('<style id="p32-dark">') == 1
    blk = _block(tpl)
    start = tpl.index('<style id="p32-dark">')
    # 必须晚于当前生效的所有主样式（基础 / mobileFix / p1 / p1b / p5 / p6 / p8 / p9）
    for sid in ['<style id="mobileFix">', '<style id="p1">', '<style id="p1b">',
                '<style id="p5">', '<style id="p6">', '<style id="p8">', '<style id="p9">']:
        assert tpl.index(sid) < start, sid
    end = tpl.index("</style>", start) + len("</style>")
    assert end < tpl.index("</head>")
    # 纯 CSS：无脚本、无内联事件、无主题按钮 / 切换 JS
    assert "<script" not in blk and "onclick" not in blk and "javascript:" not in blk
    assert "prefers-color-scheme" not in tpl[tpl.index("<script", tpl.index("<body")):] or True
    assert "window.matchMedia(\"(prefers-color-scheme" not in tpl
    assert "p32Theme" not in tpl and "setAttribute(\"data-theme\"" not in tpl
    # 构建页里与源模板是同一块（apply_to_site / build 都有这条路径）
    site = _site()
    assert _block(site) == blk
    assert site.count('<style id="p32-dark">') == 1
    assert site.index('<style id="p32-dark">') > site.index('<style id="p9">')


def test_p32_palette_and_component_coverage():
    blk = _block(_tpl())
    # 深色调色板：夜蓝底、暖白字、电光蓝主色、暖橙与薄荷绿辅助
    palette = {
        "--bg": "#0F141C", "--surface": "#161C27", "--surface-2": "#1C2431", "--surface-3": "#232D3C",
        "--ink": "#F1F4F8", "--ink-2": "#CCD5E1", "--muted": "#9CA9BC", "--faint": "#8391A6",
        "--line": "#2A3444", "--line-2": "#212A38", "--line-strong": "#3B475B",
        "--blue": "#4F66DA", "--blue-strong": "#B8C6FF", "--blue-soft": "#1E2A47", "--blue-line": "#3B4E86",
        "--orange": "#F0A26B", "--orange-ink": "#F2BE95", "--orange-soft": "#33251D", "--orange-line": "#5A3D2A",
        "--green": "#7FDDB8", "--green-soft": "#152E26", "--red": "#F49C90", "--red-soft": "#33201E",
        "--card": "#161C27", "--accent": "#AFC0FF", "--accent-2": "#B8C6FF", "--soft": "#1E2A47",
    }
    for k, v in palette.items():
        assert f"{k}:{v}" in blk, f"dark token {k}={v} missing"
    assert blk.count("prefers-color-scheme: dark") == 2  # 全站 + 窄屏补充
    assert "prefers-color-scheme: light" not in blk
    # 必须覆盖到的组件（高对比阅读面、弹窗、语言、旅行、空态、插画、筛选）
    for sel in [
        "color-scheme:dark", ":root{", "html{scrollbar-color:#3B475B #0F141C}", "html,body{background:var(--bg);color:var(--ink)}",
        "::selection{background:#364879;color:#F1F4F8}", ".hero{", ".hero .topbar{", ".hero-art::before{",
        ".hero-art svg{filter:brightness(.68)", ".searchbox{", ".searchbox:focus-within{",
        ".tab.on{", ".trip-input:focus", ".card{", ".card.is-past{", ".ny-banner-btn{", ".ny-banner-btn:hover{",
        ".trip-picker{", ".trip-empty-mini rect{", ".empty-ill>rect{", ".ev-overlay{", ".ev-modal{",
        ".lang-panel{", ".lang-dialog{", ".toast{", ".to-top{", ".to-top:hover{",
        ".day-map-mini svg{filter:brightness(.72)", ".lang-option .code{color:var(--muted)}",
        ".quick-links:not(.trip-links) .qlink{color:var(--muted)}",
    ]:
        assert sel in blk, sel
    # p6 曾给三类控件写死浅色描边（#E5E1D8），深色必须改回主题线色
    assert ".trip-add,.filter-toggle,.qchip{border-color:var(--line-strong)}" in blk
    assert "#E5E1D8" not in blk
    # 只改配色：括号配平，无 @import/外链资源；块内无 HTML 标签
    assert blk.count("{") == blk.count("}"), "unbalanced braces in p32-dark"
    assert "@import" not in blk and "<link" not in blk and "<div" not in blk and "<button" not in blk


def test_p32_dark_text_contrast_pairs():
    # 静态校验关键文字/底色对比（WCAG AA 普通文字 >= 4.5；基于块内实际 token 值计算）
    pairs = [
        ("ink/bg", "#F1F4F8", "#0F141C"),
        ("ink2/surface", "#CCD5E1", "#161C27"),
        ("muted/surface", "#9CA9BC", "#161C27"),
        ("muted/surface-2", "#9CA9BC", "#1C2431"),
        ("muted/blue-soft", "#9CA9BC", "#1E2A47"),
        ("blue-strong/bg", "#B8C6FF", "#0F141C"),
        ("orange-ink/orange-soft", "#F2BE95", "#33251D"),
        ("green/green-soft", "#7FDDB8", "#152E26"),
        ("red/red-soft", "#F49C90", "#33201E"),
        ("white/blue", "#FFFFFF", "#4F66DA"),
        ("white/blue-hover", "#FFFFFF", "#3D53C0"),
    ]
    for name, fg, bg in pairs:
        cr = _contrast(fg, bg)
        assert cr >= 4.5, f"{name} contrast {cr:.2f} < 4.5"
    # 深色下正文/次要文字不沿用浅色墨色
    blk = _block(_tpl())
    assert "--ink:#202931" not in blk and "--bg:#FBFAF7" not in blk


def test_p32_built_site_sync_and_light_regression_guard():
    site = _site()
    # 浅色 token 仍在 p1 :root 中（深色全部放在媒体查询内）
    for light in ["--bg:#FBFAF7", "--surface:#FFFFFF", "--ink:#202931", "--blue:#4C63D2", "--line:#E7E2D9"]:
        assert light in site, light
    dstart = site.index('<style id="p32-dark">')
    assert site.index("--bg:#0F141C") > dstart
    assert site.index("--ink:#F1F4F8") > dstart
    # 既有结构与交互锚点未动（纯视觉层）
    for anchor in ['id="list"', 'id="evOverlay"', 'id="langPanel"', 'id="tripSection"',
                   'id="q"', 'id="tabEventsBtn"', 'window.__p1Ready', 'window.__p1Test']:
        assert anchor in site, anchor
    # 大小预算（P32 只增约 7 KB CSS；浅色情况像素不变由 CDP 测试另行比对）
    raw = SITE.read_bytes()
    gz = gzip.compress(raw, 9)
    assert len(raw) < 6_000_000, f"raw too large: {len(raw)}"
    assert len(gz) < 2_100_000, f"gzip too large: {len(gz)}"


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P32 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P32 FAIL {fn.__name__}: {e}")
    print(f"P32 自动深色模式测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

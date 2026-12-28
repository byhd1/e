# -*- coding: utf-8 -*-
"""P18：统计看板三语（RU / EN / 中文），俄语第一、英语第二、中文第三，默认俄语。"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_p18_selector_order_default_and_translations():
    p = ROOT / "src" / "assets" / "owner-b159195d.html"
    s = p.read_text(encoding="utf-8")
    # 默认俄语 + URL ?lang= 覆盖 + localStorage 记忆
    assert '<html lang="ru">' in s
    assert "window.__P12LANG" in s and 'localStorage.getItem("p12lang")' in s
    assert 'new URLSearchParams(location.search)' in s and 'l=q||s||"ru"' in s
    # 语言选择器：RU 第一、EN 第二、中文 第三
    m = re.search(r'<div class="lang-sw" id="langSw"[^>]*>(.*?)</div>', s, re.S)
    assert m, "langSw selector missing"
    btns = re.findall(r'<button[^>]*data-lang="([a-z]+)"[^>]*>([^<]+)</button>', m.group(1))
    assert [b[0] for b in btns] == ["ru", "en", "zh"], btns
    assert btns[0][1] == "RU" and btns[1][1] == "EN" and btns[2][1] == "中文"
    assert 'document.documentElement.lang=l==="zh"?"zh-CN":l' in s
    assert "localStorage.setItem(\"p12lang\", nl)" in s
    # 三语翻译表与关键俄/英翻译（俄语优先）
    for ru, en in [("Просмотры страниц", "Page views"), ("Просмотры сегодня", "Views today"),
                   ("Расходы на работу сайта (ежедневные)", "Operating costs (event site · daily)"),
                   ("Качество данных · точность сбора", "Data quality · collector accuracy"),
                   ("Статистика просмотров · Панель владельца", "Page views · Owner dashboard"),
                   ("Закрытая панель владельца", "Private owner dashboard"),
                   ("География (область → город)", "By region (oblast → city)"),
                   ("Бюджет на сегодня", "Today's budget")]:
        assert ru in s, ru
        assert en in s, en
    # 页面本身仍为单文件内联、无新增外链脚本/图片/字体
    assert not re.search(r'<script[^>]+src=', s)
    assert not re.search(r'<link[^>]+href=["\']https?://', s)
    # 翻译层只对 ru/en 生效，zh 原样
    assert "if (L === \"zh\")" in s
    # 语言切换不丢口令：hash 保留在重新加载 URL 中
    assert "new URL(location.href); u.searchParams.set(\"lang\", nl)" in s
    # 切换语言时保留 hidden gate / 自动解锁路径（localStorage p12owner 未动）
    assert 'localStorage.setItem(LSKEY, key)' in s


def test_p18_mobile_css_wrap_and_small_extras():
    s = (ROOT / "src" / "assets" / "owner-b159195d.html").read_text(encoding="utf-8")
    assert ".topbar{flex-wrap:wrap}" in s
    assert ".scroll{overflow-x:auto}" in s
    assert ".geo-grid>div{min-width:0}" in s
    # RU 主名称显示时隐藏重复的俄语副标题
    assert 'html[lang="ru"] .rname small' in s
    # 与 P14/P17 面板兼容
    for key in ["budgetBox", "qualityBars", "costStats", "quality.json", "ops-costs.json"]:
        assert key in s, key


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P18 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P18 FAIL {fn.__name__}: {e}")
    print(f"P18 统计看板三语测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

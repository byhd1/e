# -*- coding: utf-8 -*-
"""P42：继续多日（跨日）活动醒目提示——今日日期头下的琥珀色横幅，筛选后≤4 条自动展开。
静态/构建契约测试；真实浏览器交互见 tests/_cdp_p42_test.js。"""
import ast
import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "src" / "template.html"
SITE = ROOT / "site" / "index.html"
DOCS = ROOT / "docs" / "index.html"


def _tpl():
    return TPL.read_text(encoding="utf-8")


def _p42(txt):
    assert txt.count('<style id="p42">') == 1, txt.count('<style id="p42">')
    return txt.split('<style id="p42">', 1)[1].split("</style>", 1)[0]


def _ui(txt):
    m = re.search(r'id="ui-data"[^>]*>(.*?)</script>', txt, re.S)
    assert m
    return json.loads(m.group(1))


def test_p42_template_and_css_contract():
    tpl = _tpl()
    p42 = _p42(tpl)
    assert tpl.index('<style id="p41">') < tpl.index('<style id="p42">')
    for needle in [
        ".day-ended.day-multi{",
        "background:linear-gradient(135deg,#fff8ea 0%,#ffefd2 100%)",
        "border:1px solid #e7bd73;border-radius:18px",
        ".day-ended.day-multi .de-ico{",
        ".day-ended.day-multi .de-kick{",
        ".day-ended.day-multi .de-title{display:block;font-size:18px",
        ".day-ended.day-multi .de-meta{",
        ".day-ended.day-multi .de-count{",
        ".day-ended.day-multi .de-cta{",
        ".day-ended.day-multi .de-cta-close{display:none}",
        ".day-ended.day-multi[open] .de-cta-open{display:none}",
        ".day-ended.day-multi[open] .de-cta-close{display:inline}",
        ".day-ended.day-multi>.grid{margin-top:0;padding:4px 14px 16px;gap:12px}",
        "@media(prefers-reduced-motion:reduce)",
    ]:
        assert needle in p42, needle
    dark = p42.split("@media(prefers-color-scheme:dark){", 1)[1]
    for needle in [
        "background:linear-gradient(135deg,#2a2119 0%,#34281c 100%);border-color:#765a32",
        ".day-ended.day-multi .de-title{color:#fff0d8}",
        ".day-ended.day-multi .de-kick{color:#f5b968}",
        ".day-ended.day-multi .de-count{background:#f0bd79;border-color:#f0bd79;color:#2a1a05}",
        ".day-ended.day-multi .de-cta{background:#3a2c1d;border-color:#7d6139;color:#ffe2b2}",
    ]:
        assert needle in dark, needle
    mob = p42.split("@media(max-width:640px){", 1)[1]
    for needle in [
        ".day-ended.day-multi>summary{gap:9px;min-height:64px;",
        ".day-ended.day-multi .de-title{font-size:15.5px;line-height:1.25}",
        ".day-ended.day-multi .de-side{gap:6px;max-width:124px;",
        ".day-ended.day-multi .de-count{padding:4px 8px;font-size:10px}",
    ]:
        assert needle in mob, needle
    # JS 契约：仅筛选后多日<=4 自动 open；横幅在 grid 之前；默认 >4 收起
    for needle in [
        "var multiOpen = collapseMulti && multiItems.length <= 4;",
        "(multiOpen ? ' open' : '')",
        "var collapseMulti = timeToday && multiItems.length > 0 && liveItems.length > 0;",
        "class=\"de-ico\"", "class=\"de-kick\"", "class=\"de-title\"", "class=\"de-meta\"",
        "class=\"de-side\"", "class=\"de-count\"", "class=\"de-cta\"",
        "class=\"de-cta-open\"", "class=\"de-cta-close\"",
        'esc(t("nowOngoing"))', 'esc(t("multiDayGroup"))', 'esc(t("multiDay"))',
        'esc(t("tripToolsExpand"))', 'esc(t("tripToolsCollapse"))',
        'DATA[LANG].unitDay(multiItems.length)',
        "</summary><div class=\"grid\">",
        "+ multiHTML + gridHTML + endedHTML +",
    ]:
        assert needle in tpl, needle
    # 顺序：返回 day-head 后先 multiHTML，再 gridHTML，再 endedHTML
    assert tpl.index("+ multiHTML + gridHTML + endedHTML +") < tpl.index("document.getElementById(\"list\").innerHTML = html;", tpl.index("var multiOpen"))


def test_p42_built_sync_and_existing_keys_only():
    h = SITE.read_text(encoding="utf-8")
    d = DOCS.read_text(encoding="utf-8")
    assert SITE.read_bytes() == DOCS.read_bytes()
    assert '<style id="p42">' in h and h.count('<style id="p42">') == 1
    assert "var multiOpen = collapseMulti && multiItems.length <= 4;" in h
    assert "+ multiHTML + gridHTML + endedHTML +" in h
    raw = SITE.read_bytes()
    gz = gzip.compress(raw, 9)
    assert len(raw) < 6_000_000, f"raw too large: {len(raw)}"
    assert len(gz) < 2_100_000, f"gzip too large: {len(gz)}"
    # 不新增任何界面翻译 key：沿用 224-key UI_STRINGS + 现有翻译
    bs = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
    m = re.search(r"UI_STRINGS\s*=\s*(\{.*?\n\s*\})\s*\n\s*UI_CATS", bs, re.S)
    assert m and len(ast.literal_eval(m.group(1))) == 224
    assert "P42_UI" not in h and "P42_UI" not in _tpl()
    ui = _ui(h)
    assert len(ui) == 71
    for k in ["nowOngoing", "multiDayGroup", "multiDay", "tripToolsExpand", "tripToolsCollapse"]:
        assert all(ui[l]["strings"].get(k) for l in ui), k
    # 中文基础文案仍正确（均在 P8/P35 时已存在）
    for s in ['nowOngoing: "正在进行"', 'multiDayGroup: "持续进行的多日活动"', 'multiDay: "全天/多日"', 'tripToolsExpand: "展开"', 'tripToolsCollapse: "收起"']:
        assert s in h, s
    # 无新文件/新数据改动
    assert not (ROOT / "data" / "p42_ui_i18n.json").exists()
    assert not list((ROOT / "data").glob("p42*"))


def test_p42_regression_contracts_updated():
    # 旧行为保留：多日折叠 <details class="day-ended day-multi"> + de-count；已结束仍在独立 details
    tpl = _tpl()
    assert "class=\"day-ended day-multi\"" in tpl
    assert "de-count" in tpl and "collapseEnded" in tpl
    # P8 CDP 仍测试默认折叠与点击展开
    p8 = (ROOT / "tests" / "_cdp_p8_test.js").read_text(encoding="utf-8")
    assert "day-multi" in p8 and "multiFoldOk" in p8 and "multiOpen.open" in p8
    # P9 首卡阈值已按 P42 横幅及 P43 移动工具卡后布局更新（desktop 980 / mobile 1500 / tablet 1020）
    p9 = (ROOT / "tests" / "_cdp_p9_test.js").read_text(encoding="utf-8")
    assert "P42" in p9 and "P43" in p9 and "D.cardTop < 980" in p9 and "M.cardTop < 1500" in p9 and "T.cardTop < 1020" in p9
    # P35 JS 段 key 白名单包含 P42 复用的既有 key
    p35 = (ROOT / "tests" / "test_p35.py").read_text(encoding="utf-8")
    assert "tripToolsExpand" in p35 and "multiDayGroup" in p35 and "nowOngoing" in p35
    # 测试接线
    tc = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert '"test_p42"' in tc and "def _run_legacy_tests" in tc and "GITHUB_ACTIONS" in tc
    gs = (ROOT / "tools" / "github_setup.py").read_text(encoding="utf-8")
    assert "tests/test_p42.py" in gs and "tests/_cdp_p42_test.js" in gs
    # 流程/证据文件
    for rel in ["p42_audit/backup/template.html", "p42_audit/tools/sync_p42.py", "p42_audit/tools/probe_p42.mjs", "p42_audit/P42报告.md"]:
        assert (ROOT / rel).is_file(), rel
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P42" in rd and "持续进行的多日活动" in rd and "p42_audit/P42报告.md" in rd


TESTS = [test_p42_template_and_css_contract, test_p42_built_sync_and_existing_keys_only, test_p42_regression_contracts_updated]


def main():
    ok = 0
    for fn in TESTS:
        fn()
        print("PASS", fn.__name__)
        ok += 1
    print("P42 静态测试：%d/%d 通过" % (ok, len(TESTS)))


if __name__ == "__main__":
    main()

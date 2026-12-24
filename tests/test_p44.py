# -*- coding: utf-8 -*-
"""P44：手机端「手机快捷入口」——花销记账页入口卡、站内悬浮记账卡片、
主屏快捷方式（manifest shortcut + beforeinstallprompt）、二次确认撤销。
静态/构建/翻译契约测试；真实浏览器交互见 tests/_cdp_p44_test.js。"""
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


def _p44(txt):
    assert txt.count('<style id="p44">') == 1, txt.count('<style id="p44">')
    return txt.split('<style id="p44">', 1)[1].split("</style>", 1)[0]


def _block(txt, start, end):
    a = txt.index(start)
    b = txt.index(end, a + len(start))
    return txt[a:b]


def _ui44(txt):
    s = _block(txt, "/* P44_UI_START */", "/* P44_UI_END */")
    m = re.search(r"var P44_UI = (\{.*?\});", s, re.S)
    assert m
    return json.loads(m.group(1))


def _ui(txt):
    m = re.search(r'id="ui-data"[^>]*>(.*?)</script>', txt, re.S)
    assert m
    return json.loads(m.group(1))


def test_p44_template_css_and_markup_contract():
    tpl = _tpl()
    p44 = _p44(tpl)
    assert tpl.index('<style id="p43">') < tpl.index('<style id="p44">') < tpl.index("</head>")
    for needle in [
        ".p44-entry{display:none}",
        "@media (max-width:720px){",
        ".p44-entry{display:flex;align-items:center;gap:10px;margin-top:11px;padding:11px 12px;",
        ".p44-float{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(10px + env(safe-area-inset-bottom));",
        "max-width:440px;z-index:70;display:none;",
        ".p44-modal{position:fixed;inset:0;z-index:110;display:flex;",
        ".p44-switch{flex:0 0 auto;position:relative;width:50px;height:30px;border-radius:999px;",
        '.p44-switch[aria-checked="true"]{background:var(--blue);border-color:var(--blue)}',
        '.p44-switch[aria-checked="true"] i{transform:translateX(20px)}',
        ".p44-float-line{display:flex;align-items:baseline;flex-wrap:wrap;gap:0 6px;margin-top:1px}",
        '.p44-float-line b{font-family:"Fraunces",Georgia,serif;font-size:20px;font-weight:600;letter-spacing:-.01em;line-height:1.1;white-space:nowrap}',
        "body.p44-float-on .toast{bottom:calc(108px + env(safe-area-inset-bottom))}",
        "body.p44-float-on .to-top{bottom:calc(112px + env(safe-area-inset-bottom))}",
        "@media (min-width:721px){.p44-float{display:none!important}}",
    ]:
        assert needle in p44, needle
    assert ".p44-float[hidden]{display:none!important}" in p44

    # 入口卡 / 悬浮卡 / 弹窗 / 二次确认结构（真实 ID）
    assert 'id="p44Entry"' in tpl and 'id="p44EntryBtn"' in tpl
    assert 'id="p44Float"' in tpl and 'role="region"' in tpl
    assert 'id="p44fTotal"' in tpl and 'id="p44fState"' in tpl and 'id="p44fBar"' in tpl and 'id="p44fKicker"' in tpl
    assert 'id="p44FloatAdd"' in tpl and 'id="p44FloatX"' in tpl
    assert 'id="p44Modal"' in tpl and 'id="p44Dialog"' in tpl and 'role="dialog"' in tpl and 'aria-modal="true"' in tpl
    assert 'id="p44FloatToggle"' in tpl and 'role="switch"' in tpl and 'aria-checked="false"' in tpl
    assert 'id="p44HomeBtn"' in tpl and 'id="p44Guide"' in tpl and 'id="p44GuideDone"' in tpl
    assert 'id="p44Undo"' in tpl and 'id="p44CopyLink"' in tpl
    assert 'id="p44Confirm"' in tpl and 'id="p44ConfirmDialog"' in tpl and 'id="p44CYes"' in tpl and 'id="p44CKeep"' in tpl
    assert 'id="p44CTitle"' in tpl and 'id="p44CText"' in tpl
    # 入口卡在 renderBudget 内、预算 hero 之后；旧预算面板未改 id
    assert "h += p44EntryHTML();" in tpl
    assert 'id="tripBudget"' in tpl and 'class="bud-hero"' in tpl


def test_p44_built_sync_sizes_i18n_and_manifest():
    h = SITE.read_text(encoding="utf-8")
    d = DOCS.read_text(encoding="utf-8")
    tpl = _tpl()
    assert SITE.read_bytes() == DOCS.read_bytes()
    assert h.count('<style id="p44">') == 1 and _p44(h) == _p44(tpl) == _p44(d)
    raw = SITE.read_bytes()
    gz = gzip.compress(raw, 9)
    assert len(raw) < 6_000_000, f"raw too large: {len(raw)}"
    assert len(gz) < 2_100_000, f"gzip too large: {len(gz)}"
    assert "P44_UI" in h and "/* P44_UI_START */" in h
    assert _ui44(h) == _ui44(d) == _ui44(tpl)

    # 76 语种 × 32 key，全部非空；沿用 P28 的 71 语种 × 224 key 不变
    ui44 = _ui44(h)
    assert len(ui44) == 76, len(ui44)
    keys = sorted(ui44["en"].keys())
    assert len(keys) == 32, len(keys)
    for l, dct in ui44.items():
        assert sorted(dct.keys()) == keys, l
        assert all(isinstance(v, str) and v.strip() for v in dct.values()), l
    for k in ["p44FloatTitle", "p44UndoTitle", "p44Keep", "p44UndoYes", "p44HomeGuideTitle", "p44FloatOnToast", "p44UndoPwaToast"]:
        assert k in keys, k
    assert ui44["zh"]["p44FloatTitle"] == "悬浮记账卡片" and "撤销" in ui44["zh"]["p44UndoTitle"]
    assert ui44["en"]["p44FloatTitle"] and "Remove" in ui44["en"]["p44UndoTitle"]
    ui = _ui(h)
    assert len(ui) == 71 and all(len(ui[l]["strings"]) == 224 for l in ui)
    src_ui44 = json.loads((ROOT / "data" / "p44_ui_i18n.json").read_text(encoding="utf-8"))
    assert src_ui44["strings"] == ui44

    # manifest：src / site / docs 一致；旧字段保留，仅加 1 条快捷方式
    mf_b = (ROOT / "src" / "assets" / "manifest.webmanifest").read_bytes()
    assert mf_b == (ROOT / "site" / "manifest.webmanifest").read_bytes() == (ROOT / "docs" / "manifest.webmanifest").read_bytes()
    mf = json.loads(mf_b.decode("utf-8"))
    assert mf["theme_color"] == "#FBFAF7" and mf["background_color"] == "#FBFAF7"
    assert mf["start_url"] == "./" and mf["display"] == "standalone"
    assert len(mf.get("shortcuts", [])) == 1
    sc = mf["shortcuts"][0]
    assert sc["url"] == "./?p44=budget"
    assert sc["name"] and sc["short_name"] and sc["description"]
    assert sc["icons"] and sc["icons"][0]["src"] == "icon-192.png"
    assert len(mf["icons"]) == 3


def test_p44_feature_contracts():
    tpl = _tpl()
    for needle in [
        "function p44IsMobile(){",
        "function p44ReadState(){",
        "function p44WriteState(s){",
        'var P44_FLOAT_KEY = "be_p44_float_v1", P44_PWA_KEY = "be_p44_pwa_v1";',
        'window.matchMedia("(max-width:720px)").matches',
        "function p44EntryHTML(){",
        "function p44SyncFloat(){",
        "var show = !!(s.float && p44IsMobile());",
        "function p44UpdateLock(){",
        "function p44OpenPanel(trigger){",
        "function p44OpenConfirm(mode, trigger){",
        "function p44CloseConfirm(){",
        "function p44ApplyUndo(mode){",
        "function p44DirectLink(){",
        "function p44ShowGuide(){",
        "function p44OpenBudget(){",
        "function p44Trap(ev, root){",
        "var p44 = {guide:false, installPrompt:null, trigger:null, confirmMode:\"\", confirmTrigger:null};",
        "var s = {float:false, pwa:false};",
    ]:
        assert needle in tpl, needle
    assert 'var p44 = {guide:false, installPrompt:null' in tpl
    # 开启后预算页也能看到浮卡（已修复“开了看不到”）
    assert "var show = !!(s.float && p44IsMobile());" in tpl and "inBudget" not in tpl.split("function p44SyncFloat(){", 1)[1].split("function p44UpdateLock(){", 1)[0]
    # 记一笔：跳到预算并聚焦金额；预算页内直接滚动+聚焦
    assert 'document.getElementById("budAmount")' in tpl and "amt.focus({preventScroll: true})" in tpl
    assert 'document.getElementById("tripBudget")' in tpl and "p39.view = \"budget\"" in tpl
    # 二次确认：浮卡/全部两种文案；保留/确定撤销；toast
    for needle in ["p44UndoText", "p44UndoPwaText", "p44Keep", "p44UndoYes", "p44FloatOffToast", "p44UndoPwaToast"]:
        assert needle in tpl, needle
    assert 'p44OpenConfirm("float"' in tpl and 'p44OpenConfirm("all", ub)' in tpl
    # 主屏：beforeinstallprompt / appinstalled / 手动引导 / 直达链接 / prompt 失败兜底
    for needle in ["beforeinstallprompt", "appinstalled", "p44.installPrompt", "p44ShowGuide()", "p44GuideDone", "p44=budget", "p44DirectLink()"]:
        assert needle in tpl, needle
    assert "pr.prompt()" in tpl and "prm.catch(function(){ p44ShowGuide(); })" in tpl
    # UI 状态类与锁滚动
    assert "p44-float-on" in tpl and "p44-lock" in tpl
    # 桌面端：entry 默认 hidden，float ≥721 隐藏
    assert ".p44-entry{display:none}" in tpl and "@media (min-width:721px){.p44-float{display:none!important}}" in tpl
    # 不新增 P28 UI_STRINGS key：build_site.py 的 UI_STRINGS 仍 224
    bs = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
    i = bs.index("UI_STRINGS = {")
    seg = bs[i:]
    m = re.search(r"\n        \}\n", seg)
    assert m
    assert len(ast.literal_eval(seg[:m.end()].split("=", 1)[1].strip())) == 224


def test_p44_regression_contracts_and_docs():
    p1b = (ROOT / "tests" / "test_p1b.py").read_text(encoding="utf-8")
    assert 'theme_color": "#FBFAF7"' in p1b and "manifest.webmanifest" in p1b
    p43 = (ROOT / "tests" / "test_p43.py").read_text(encoding="utf-8")
    assert "6_000_000" in p43 and "2_100_000" in p43
    p40 = (ROOT / "tests" / "_cdp_p40_test.js").read_text(encoding="utf-8")
    assert "s.wrap.top < s.picker.top" in p40
    p44_cdp = ROOT / "tests" / "_cdp_p44_test.js"
    assert p44_cdp.is_file() and "P44" in p44_cdp.read_text(encoding="utf-8")
    tc = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert '"test_p44"' in tc and "def _run_legacy_tests" in tc and "GITHUB_ACTIONS" in tc
    gs = (ROOT / "tools" / "github_setup.py").read_text(encoding="utf-8")
    assert "tests/test_p44.py" in gs and "tests/_cdp_p44_test.js" in gs
    for rel in [
        "p44_audit/backup/src__template.html", "p44_audit/backup/src__assets__manifest.webmanifest",
        "p44_audit/tools/translate_p44_ui.py", "p44_audit/tools/sync_p44.py",
        "p44_audit/tools/sync_float_fix.py", "p44_audit/tools/sync_guide_fix.py",
        "p44_audit/tools/sync_floatline_fix.py", "p44_audit/tools/probe_p44c.mjs",
        "p44_audit/P44报告.md",
    ]:
        assert (ROOT / rel).is_file(), rel
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P44" in rd and "p44_audit/P44报告.md" in rd and "手机快捷入口" in rd


TESTS = [test_p44_template_css_and_markup_contract, test_p44_built_sync_sizes_i18n_and_manifest, test_p44_feature_contracts, test_p44_regression_contracts_and_docs]


def main():
    ok = 0
    for fn in TESTS:
        fn()
        print("PASS", fn.__name__)
        ok += 1
    print("P44 静态测试：%d/%d 通过" % (ok, len(TESTS)))


if __name__ == "__main__":
    main()

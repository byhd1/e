# -*- coding: utf-8 -*-
"""P57 · 手机端日期范围「返回后保留」回归测试（静态 + 构建产物 + 文档）。

背景：活动页「筛选 → 日期范围」选定后，点活动原链接（新标签打开）再回到本页，
部分手机浏览器会重新加载无 date/from/to 的 URL，旧实现只认 URL，范围丢失。
P57 在 sessionStorage 记录本次会话最近一次已应用的日期范围，并仅在
`performance.navigation.type` 为 `reload` / `back_forward` 且 URL 无日期参数时恢复，
同时把范围写回 URL；显式清除/选快捷日期/普通新导航到无参数首页不会误恢复。
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEMPLATE = ROOT / "src" / "template.html"
SITE = ROOT / "site"
DOCS = ROOT / "docs"
OUT_DIR = ROOT / "p57_audit"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _site_json(sid: str):
    html = _read(SITE / "index.html")
    m = re.search(r'<script id="%s" type="application/json">(.*?)</script>' % re.escape(sid), html, re.S)
    assert m, "site/index.html missing #%s" % sid
    return json.loads(m.group(1))


def test_p57_template_contract():
    t = _read(TEMPLATE)
    assert 'var P57_RANGE_KEY = "be_p57_range_v1";' in t
    for frag in [
        "function p57NavKind(){",
        "function p57ReadSavedRange(){",
        "function p57PersistRange(){",
        "ss.getItem(P57_RANGE_KEY)",
        "ss.removeItem(P57_RANGE_KEY)",
        'if(_p57nk === "reload" || _p57nk === "back_forward")',
        "var _p57sr = p57ReadSavedRange();",
        "if(_p57sr){ state.from = _p57sr.from; state.to = _p57sr.to; state.date = \"range\"; }",
        "p57PersistRange();",
        "Date.now() - o.ts > 24 * 3600 * 1000",
    ]:
        assert frag in t, "P57 template missing: " + frag
    # 新导航到无参数 URL 不恢复：恢复条件必须同时要求导航类型为 reload/back_forward
    assert 'var _p57nk = p57NavKind();' in t
    init = t.index("(function initFromURL(){")
    read_saved = t.index("var _p57sr = p57ReadSavedRange();", init)
    assert read_saved > init
    # 清除/快捷日期走 state.date != range，persist 会删掉旧值
    assert "removeItem(P57_RANGE_KEY)" in t
    # P57 不新增 UI_STRINGS key（仍 224）；不把范围存 localStorage（不跨标签/长期粘住）
    assert "localStorage.setItem(P57_RANGE_KEY" not in t
    assert "sessionStorage" in t


def test_p57_built_sync_and_data_unchanged():
    assert (SITE / "index.html").read_bytes() == (DOCS / "index.html").read_bytes()
    for f in ("data.json", "events.csv"):
        assert (SITE / f).read_bytes() == (DOCS / f).read_bytes(), f
    raw = _site_json("events-data")
    assert len(raw) == 725, len(raw)
    html = _read(SITE / "index.html")
    assert 'var P57_RANGE_KEY = "be_p57_range_v1";' in html
    assert "p57PersistRange();" in html
    assert "p57ReadSavedRange" in html
    # 日期范围数据/质量/审计不被 P57 改动
    q = json.loads(_read(DOCS / "quality.json"))
    assert q["events"] == 725
    ar = json.loads(_read(DOCS / "audit-review.json"))
    assert ar["summary"]["events_now"] == 725 and ar["summary"]["pending"] == 0
    # 首页仍应存在 P56 绿港活动两条可见（1/2、1/9）与 P55 日期按钮
    assert "绿港新年节日活动" in html and "p55DateBtn" in html
    assert (OUT_DIR / "P57报告.md").exists()
    rep = _read(OUT_DIR / "P57报告.md")
    for k in ("P57", "be_p57_range_v1", "sessionStorage"):
        assert k in rep, k
    # 报告应说明限制：新标签/新导航不恢复，仅刷新/后退/从外部链接返回（同标签）
    assert "刷新" in rep or "reload" in rep


def test_p57_readme_and_assets():
    rd = _read(ROOT / "README.md")
    assert "P57" in rd and "be_p57_range_v1" in rd
    assert "5,155,317" in rd or "5155317" in rd
    assert (OUT_DIR / "verify_p57.mjs").exists()
    # 可复现的证据文件
    for f in ("p57_audit/repro.mjs", "p57_audit/P57报告.md"):
        assert (ROOT / f).exists(), f


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P57 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P57 FAIL {fn.__name__}: {e!r}")
    print(f"P57 日期范围保留测试：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

"""P63：首页信息架构改版 + 卡片日期显式化 的静态/数据测试。

P63 目标：首屏先看到活动；页头压缩、节日促销条/预订工具栏折叠、操作指引；
卡片只留“日期/标题/时间/地点/价格/行程”，简介/来源/举报/机翻徽章进入详情弹窗；
旧式长区间（d=开始、e=结束）与 P60 新式区间（sd=开始、d=e=结束）都在卡片顶部显式展示日期。
"""
from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

P63_KEYS = ["p63GuideTitle", "p63Guide1", "p63Guide2", "p63Guide3", "p63MultiNote"]
CN = {
    "p63GuideTitle": "怎么用",
    "p63Guide1": "选日期",
    "p63Guide2": "挑活动",
    "p63Guide3": "点开卡片看详情",
    "p63MultiNote": "跨多天的长期活动 · 今天也能参加",
}


def _j(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def _site():
    return (ROOT / "site/index.html").read_text(encoding="utf-8")


def _tpl():
    return (ROOT / "src/template.html").read_text(encoding="utf-8")


def _clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def test_p63_ui_all_76_languages_and_embedding():
    data = _j("data/p63_ui_i18n.json")
    cat = _j("config/languages.json")
    codes = [x["code"] for x in cat["languages"]]
    assert len(codes) == 76 and len(set(codes)) == 76
    assert list(data) == codes, "P63_UI 语言顺序应与目录一致"
    for code in codes:
        row = data[code]
        assert list(row) == P63_KEYS, (code, list(row))
        for k in P63_KEYS:
            v = row[k]
            assert isinstance(v, str) and 1 <= len(v.strip()) <= 120, (code, k, v)
    # 中文/英文/德文/日文/俄文人工核对
    assert data["zh"] == CN, data["zh"]
    assert data["en"]["p63GuideTitle"] == "How to use" and data["en"]["p63Guide1"] == "Pick a date"
    assert data["de"]["p63GuideTitle"] == "So wird's gemacht" and data["de"]["p63Guide1"] == "Datum auswählen"
    assert data["ja"]["p63Guide1"] == "日付を選択" and "カード" in data["ja"]["p63Guide3"]
    assert data["ru"]["p63GuideTitle"] == "Как пользоваться"
    # 非英文的新语种不应整行照抄英文（允许个别同形词，不允许多数相同）
    for code in codes:
        if code in ("en", "zh", "ru", "be"):
            continue
        same = sum(1 for k in P63_KEYS if data[code][k] == data["en"][k])
        assert same <= 2, (code, data[code])
    # 站点内嵌 P63_UI 与数据文件一致；不进入 ui-data（UI_STRINGS 仍 224 keys / 71 语）
    s = _site()
    m = re.search(r"var P63_UI = (\{.*?\});\n", s)
    assert m, "site 缺少 P63_UI"
    assert json.loads(m.group(1)) == data
    assert "var p63src = P63_UI[code] || P63_UI.en || {};" in s
    assert "for(var p63k in p63src){ if(!DATA[code][p63k]) DATA[code][p63k] = p63src[p63k]; }" in s
    ui = json.loads(re.search(r'<script id="ui-data" type="application/json">(.*?)</script>', s, re.S).group(1))
    assert len(ui) == 71
    for code, row in ui.items():
        assert len(row["strings"]) == 224
        assert not any(k in row["strings"] for k in P63_KEYS)
    bs = (ROOT / "src/build_site.py").read_text(encoding="utf-8")
    assert "p63GuideTitle" not in bs and "p63MultiNote" not in bs, "P63_UI 不应挤进 224 个 UI_STRINGS"


def test_p63_guide_markup_and_css_contract():
    for name, s in (("template", _tpl()), ("site", _site())):
        assert s.count('id="p63Guide"') == 1, name
        assert s.count('data-i18n="p63GuideTitle"') == 1, name
        for k in ("p63Guide1", "p63Guide2", "p63Guide3"):
            assert f'data-i18n="{k}"' in s, (name, k)
        # 指引在搜索框之后、tabs 之前（首屏顺序：标题 → 搜索 → 怎么用 → tabs → 筛选/列表）
        iq, ig, it = s.find('id="q"'), s.find('id="p63Guide"'), s.find('id="tabs"')
        assert 0 < iq < ig < it, (name, iq, ig, it)
        # 折叠/隐藏旧的可选内容
        for needle in [
            ".hero-art,.hero-stats,.hero-quote{display:none !important}",
            "#nyBanner{display:none !important}",
            "#svcBox .svc-toggle{display:inline-flex !important",
            "#svcBox.svc-collapsed > #svcLinks{display:none !important}",
            "#list .card-desc,#list .card .src,#list .card .card-report,#list .card .tr-badge{display:none !important}",
            ".day-multi .de-meta.p63-multi-note{display:block",
            ".p63-guide{display:flex",
            ".p63-when{display:inline-flex",
            ".p63-when-tag{",
            "color:#b7c4e2",  # 暗色指引正文
            "color:#c4d2ff",  # 暗色指引标题
            "color:#c6d5ff",  # 暗色卡片日期
        ]:
            assert needle in s, (name, needle)
        # 卡片：日期显式胶囊；旧式(d..e)与新式(sd..d)区间都用 _start/_end 归一
        for needle in [
            "var p63s = e._start || e.sd || e.d, p63e = e._end || e.e || e.d || p63s;",
            "fmtDate(p63s) + \" – \" + fmtDate(p63e)",
            'esc(t("multiDayGroup"))',
            'esc(t("labelTime"))',
            "if(e._start && e._end && e._start !== e._end){ p63TimeTxt = ohTxt || e.tm || t(\"multiDay\"); }",
            "esc(p63TimeTxt)",
            'class="de-meta p63-multi-note"',
            "e._start = e.sd || e.d;",
            "e._end = e.e || e.d;",
        ]:
            assert needle in s, (name, needle)
        # 卡片里仍保留标题/行程/地点/类别，只是隐藏了简介/来源/举报/机翻徽章
        for needle in [
            'class="trip-add', 'class="card-foot"', 'class="p63-when"', 'clamp addr-line',
            'class="card-title"', 'class="src"', 'class="card-report"',
        ]:
            assert needle in s, (name, needle)
        # 工具栏折叠的按钮与展开/收起文案仍然存在
        for needle in ['id="svcToggle"', 'id="svcToggleTxt"', 'aria-controls="svcLinks"']:
            assert needle in s, (name, needle)


def test_p63_built_site_and_data():
    ev = _j("site/data.json")
    assert len(ev) == 725, len(ev)
    # 当前池的免费/收费/未标注（P63 快照）
    assert sum(1 for e in ev if e.get("f") == 1) == 40
    assert sum(1 for e in ev if e.get("f") == 0) == 570
    assert sum(1 for e in ev if e.get("f") is None) == 115
    # 区间卡（sd 开始 / d=e 结束）在数据里统一归一；卡片显式日期由 JS 用 _start/_end 渲染。
    # 模板仍兼容旧的 d=开始、e=结束、sd="" 形态（见 test_p63_guide_markup_and_css_contract 的 _start/_end 断言）。
    old = [e for e in ev if not e.get("sd") and e.get("e") and e.get("e") != e.get("d")]
    new = [e for e in ev if e.get("sd") and e.get("d") != e.get("sd")]
    assert len(old) == 9 and len(new) == 158, (len(old), len(new))
    stalin = next(e for e in ev if e["id"] == "24927674506f4f3c865b")
    assert stalin["sd"] == "" and stalin["d"] == "2026-12-25" and stalin["e"] == "2027-01-03" and stalin["tm"] == "10:00–17:00"
    snow = next(e for e in ev if e["id"] == "f9c78674206a71e2ac5d")
    assert snow["sd"] == "2026-12-26" and snow["d"] == "2027-01-07"
    assert snow["tl"]["zh"] == "雪秀与严寒老人节目"
    # 场馆/城市/信息条仍正常
    c = json.loads(re.search(r'<script id="cities-data" type="application/json">(.*?)</script>', _site(), re.S).group(1))
    assert len(c) == 19 and "Речица" in c and "Берёза" in c and "Слуцк" not in c
    infos = json.loads(re.search(r'<script id="infos-data" type="application/json">(.*?)</script>', _site(), re.S).group(1))
    assert len(infos) == 37, len(infos)
    # 站点与 docs 三件套一致
    for a, b in (("site/index.html", "docs/index.html"), ("site/events.csv", "docs/events.csv"), ("site/data.json", "docs/data.json")):
        assert (ROOT / a).read_bytes() == (ROOT / b).read_bytes(), (a, b)


def test_p63_page_weight_and_readme_report():
    raw = (ROOT / "site/index.html").stat().st_size
    gz = len(gzip.compress((ROOT / "site/index.html").read_bytes(), 6))
    assert raw < 6_000_000, raw
    assert gz < 2_200_000, gz
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P63" in readme and "P63" in readme
    assert "信息架构" in readme or "首屏" in readme
    rp = ROOT / "p63_audit/P63报告.md"
    assert rp.exists() and "P63" in rp.read_text(encoding="utf-8")


def main():
    fns = [v for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]
    ok = 0
    for fn in fns:
        try:
            fn()
            print(f"PASS {fn.__name__}")
            ok += 1
        except Exception as e:  # noqa: BLE001
            print(f"FAIL {fn.__name__}: {e}")
            raise
    print(f"P63 首页改版测试：{ok}/{len(fns)} 通过")


if __name__ == "__main__":
    main()

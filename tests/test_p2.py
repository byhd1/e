# -*- coding: utf-8 -*-
"""P2 静态/回归测试：法规人工复核、官方来源清单、全量翻译覆盖、界面新文案。"""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
BUILD = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
REVIEW = json.loads((ROOT / "config" / "info_review.json").read_text(encoding="utf-8"))
OFFICIAL = json.loads((ROOT / "config" / "official_sources.json").read_text(encoding="utf-8"))
SITE = ROOT / "site" / "index.html"
P2_KEYS = ["editorialChecked", "scopeBelarus", "officialSourcesTitle", "officialSourcesIntro"]
CATALOG = json.loads((ROOT / "config" / "languages.json").read_text(encoding="utf-8"))["languages"]
# P28：全部 75 个非俄语配置语种（zh-CN → zh）；原 21 + 新 54
LANGS = [("zh" if x["code"] == "zh" else x["code"]) for x in CATALOG if x["code"] != "ru"]


def _built():
    h = SITE.read_text(encoding="utf-8")
    get = lambda ident: json.loads(re.search(r'<script id="' + ident + r'" type="application/json">(.*?)</script>', h, re.S).group(1))
    return h, get("events-data"), get("infos-data"), get("ui-data"), get("cities-data")


def test_review_config_and_built_info():
    items = REVIEW.get("items") or {}
    kept = [u for u, v in items.items() if v.get("keep")]
    dropped = [u for u, v in items.items() if not v.get("keep")]
    assert REVIEW.get("reviewed_at") == "2026-12-18"
    assert len(items) >= 34 and len(kept) >= 17 and len(dropped) >= 16
    for u in kept:
        v = items[u]
        assert u.startswith("https://t.me/")
        assert v.get("scope") and v.get("checked") == "2026-12-18" and v.get("reason"), u
    for u in dropped:
        assert items[u].get("reason"), u
    if not SITE.exists():
        return
    h, ev, infos, ui, cities = _built()
    # P9 起补回滑出 list_infos limit 的复核条目；P11 时 17 条复核全在 + 1 条 trusted 自动法规（未复核）
    reviewed = [i for i in infos if i.get("checked")]
    # P51：全量重抓后部分旧复核法规已过期下架；只保留仍展示的复核条目（当前 14）。
    assert len(reviewed) >= 10, len(reviewed)
    assert len(infos) >= 16
    assert all(i.get("checked") == "2026-12-18" and i.get("scope") for i in reviewed)
    urls = {i["u"] for i in infos}
    raw_scoped = [i for i in infos if i.get("scope") not in ("", "BY", "CITY")]
    # P51：全量重抓后部分带具体范围的旧复核条目已到期下架（当前 5 条）。
    assert len(raw_scoped) >= 4, len(raw_scoped)
    for i in raw_scoped:
        stl = i.get("scopeTl") or {}
        for lg in LANGS:
            assert stl.get(lg), f"适用范围未本地化：{i['scope']} / {lg}"
    for u in dropped:
        assert u not in urls, f"被复核删除的条目仍在线上数据：{u}"
    assert "https://t.me/lida_vesti/20983" in urls
    assert "https://t.me/nashkraj/106589" not in urls  # 战俘交换
    assert "https://t.me/gorodmozyr/43154" not in urls  # 医院维修
    assert "https://t.me/lida_vesti/20678" not in urls  # 建筑规范
    blob = " ".join(i.get("t", "") for i in infos).lower()
    for bad in ["военнопленн", "роддом", "строительные нормы", "валютной", "расчетный листок", "за обгон водитель"]:
        assert bad not in blob, f"不相关旧闻仍出现：{bad}"


def test_official_sources_config_and_built():
    items = OFFICIAL.get("items") or []
    assert OFFICIAL.get("checked") == "2026-12-18"
    assert len(items) == 13
    urls = [i.get("url") for i in items]
    assert len(set(urls)) == len(urls)
    assert all(u.startswith("https://") for u in urls)
    for i in items:
        assert i.get("label") and i.get("domain")
    for dom in ["belarustourism.by", "belarus.travel", "gpk.gov.by", "mfa.gov.by", "customs.gov.by", "mvd.gov.by",
                "mintrans.gov.by", "mchs.gov.by", "pravo.by", "belgidromet.by", "rw.by", "minsktrans.by", "nbrb.by"]:
        assert any(i["domain"] == dom for i in items), dom
    assert "__OFFICIAL_SOURCES__" in TPL and "__OFFICIAL_COUNT__" in TPL and "__OFFICIAL_CHECKED__" in TPL
    assert "official_sources.json" in BUILD
    if not SITE.exists():
        return
    h, ev, infos, ui, cities = _built()
    assert 'id="officialSources"' in h
    seg = h.split('id="officialSources"', 1)[1].split("</details>", 1)[0]
    links = re.findall(r'<a href="([^"]+)"[^>]*target="_blank"[^>]*rel="noopener noreferrer"', seg)
    assert len(links) == 13, len(links)
    for u in urls:
        assert u in seg, u
    assert "2026-12-18" in seg
    assert "__OFFICIAL_" not in h


def test_p2_ui_keys_all_languages():
    for k in P2_KEYS:
        assert f"      {k}:" in TPL, f"手写字典缺 {k}"
        assert f'"{k}"' in BUILD, f"UI_STRINGS 缺 {k}"
    assert 'data-i18n="officialSourcesTitle"' in TPL and 'data-i18n="officialSourcesIntro"' in TPL
    if not SITE.exists():
        return
    h, ev, infos, ui, cities = _built()
    assert len(ui) == 71, len(ui)  # P28：原 17 + 新 54
    for lg, obj in ui.items():
        s = obj.get("strings", {})
        # P2 时 213 keys；P6 +5 → 218；P8 +5 → 223；P9 地图来源说明 +1 → 224（P28 不新增 key）
        assert len(s) == 224, f"{lg} keys={len(s)}"
        for k in P2_KEYS:
            assert s.get(k), f"{lg} 缺 {k}"
        if lg == "dv":
            assert not any(0x0400 <= ord(ch) <= 0x04FF for ch in "".join(s.values())), "dv UI 含西里尔"


def test_translation_full_coverage():
    if not SITE.exists():
        return
    h, ev, infos, ui, cities = _built()
    assert len(ev) >= 580  # P34：12-21 重建后过期活动被移除（623 → 597）
    missing = []
    for lg in LANGS:
        for e in ev:
            if not (e.get("tl") and e["tl"].get(lg)):
                missing.append((lg, e["t"][:40]))
        for i in infos:
            if not (i.get("tl") and i["tl"].get(lg)):
                missing.append((lg + "/info", i["t"][:40]))
        for c in cities:
            if not cities[c].get(lg):
                missing.append((lg + "/city", c))
    assert not missing, f"仍有缺译 {len(missing)}：{missing[:8]}"
    # 优先语种：保留原文的比例应为少数（专名/拉丁/数字），不能大面积未翻译
    for lg in ["be", "kk", "mn", "uk", "dv"]:
        same = sum(1 for e in ev if e.get("tl", {}).get(lg) == e.get("t"))
        assert same / len(ev) < 0.25, f"{lg} 同原文 {same}/{len(ev)} 过高"
    # 抽查真正需要翻译的俄语短句已本地化
    by_t = {e["t"]: e for e in ev}
    for lg, src, hint in [
        ("be", "СНЕЖНАЯ КОРОЛЕВА", "КАРАЛЕВА"),
        ("kk", "ИДЕАЛЬНАЯ ЖЕНА", "ЖҰБАЙ"),
        ("mn", "Абсолютное счастье", "Төгс жаргал"),
        ("uk", "Спектакль на льду «Щелкунчик»", "Лускунчик"),
    ]:
        if src in by_t:
            got = (by_t[src].get("tl") or {}).get(lg, "")
            assert hint in got, (lg, src, got)


def test_translation_batch_retry_helper():
    # P2：DeepSeek 批次长度不匹配时递归拆小重试（旧逻辑只试前 10 条且丢弃其余）
    assert "def process(batch):" in (ROOT / "src" / "translate.py").read_text(encoding="utf-8")
    tr = (ROOT / "src" / "translate.py").read_text(encoding="utf-8")
    assert "process(batch[:mid])" in tr and "process(batch[mid:])" in tr
    assert "len(arr) == len(batch)" in tr


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P2 FAIL {fn.__name__}: {e}")
    if failed:
        raise SystemExit(1)
    print(f"P2 静态/回归测试通过：{len(tests)} 组")


if __name__ == "__main__":
    main()

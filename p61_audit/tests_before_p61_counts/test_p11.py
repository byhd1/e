# -*- coding: utf-8 -*-
"""P11：Hero 六座白模改为各州首府真实最著名建筑（v5）；保留刺绣纹样、动态日期、手机徽章、来源与 P10 票价更正。"""
import gzip
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
SITE = ROOT / "site" / "index.html"

LANDMARKS = {
    "minsk": ("Ворота Минска", "明斯克之门"),
    "brest": ("Холмские ворота", "布列斯特要塞·霍尔姆门"),
    "grodno": ("Фарный костёл", "格罗德诺·法尔内教堂"),
    "vitebsk": ("Успенский кафедральный собор", "维捷布斯克·乌斯宾斯基大教堂"),
    "mogilev": ("Могилёвская ратуша", "莫吉廖夫·市政厅"),
    "gomel": ("Дворец Румянцевых-Паскевичей", "戈梅利·鲁缅采夫—帕斯克维奇宫"),
}


def _hero(h):
    m = re.search(r'<div class="hero-art" aria-hidden="true">\s*(<svg.*?</svg>)\s*</div>', h, re.S)
    assert m, "hero SVG missing"
    return m.group(1)


def test_p11_landmark_metadata():
    svg = _hero(TPL)
    assert svg.count("data-landmark=") == 6, svg.count("data-landmark=")
    for k, (ru, zh) in LANDMARKS.items():
        assert f'id="wm-{k}"' in svg
        assert f'data-landmark="{ru}"' in svg, ru
        assert f'data-landmark-zh="{zh}"' in svg, zh
    # 六座旧“泛化地标”不再使用；minsk 必须是明斯克之门（不是图书馆塔）
    assert 'data-landmark="明斯克之门"' not in svg.replace("data-landmark-zh=", "")
    assert "Ворота Минска" in svg and "Холмские ворота" in svg and "Успенский кафедральный собор" in svg
    assert "Дворец Румянцевых-Паскевичей" in svg and "Могилёвская ратуша" in svg and "Фарный костёл" in svg
    # 标签保持拉丁城市名；P11 重排后不压模型/底座
    for txt, x, y in [("VITEBSK", "194.6", "37.8"), ("MOGILEV", "196.8", "96.2"), ("GOMEL", "190.8", "160.6"), ("BREST", "43.2", "170.8"), ("GRODNO", "46.1", "116.2")]:
        assert re.search(r'<text x="' + re.escape(x) + r'" y="' + re.escape(y) + r'"[^>]*>' + txt + r'</text>', svg), (txt, x, y)
    # MINSK 奶油标签牌（左移后）
    assert "rotate(-1.6 81 86)" in svg and ">MINSK</text>" in svg and 'font-weight="900"' in svg and "#FFF9EE" in svg
    # 不画官方徽记/国徽/国旗；照片不进入线上 SVG
    low = svg.lower()
    for bad in ["герб", "дзяржаўны сцяг", "coat of arms", "state emblem", "flag of belarus"]:
        assert bad not in low, bad
    assert "data:image" not in svg and "<image" not in svg and "refs_v5" not in svg
    assert 'http://' not in svg and 'https://' not in svg
    # 六州刺绣、7 纹样仍在；白色模型仍用共享 .wb 线
    assert svg.count('id="pat-') == 7 and svg.count('id="geo-') == 7
    assert svg.count('class="wb"') >= 250, svg.count('class="wb"')
    # 暖象牙穹顶（香槟色）与钟面/圆花饰（真实地标特征）
    assert svg.count('fill="#EFE4CB"') >= 8, svg.count('fill="#EFE4CB"')
    assert svg.count('fill="#FFFDF8"') >= 3
    assert svg.count('stroke="#BCAD8C"') >= 6  # crosses on domes
    # 节点数：v4 599 → v5 803；不超过 900，防回归成更大
    nodes = list(ET.fromstring(svg).iter())
    assert 700 < len(nodes) < 900, len(nodes)


def test_p11_landmark_geometry_signatures():
    svg = _hero(TPL)
    root = ET.fromstring(svg)
    tag = lambda e: e.tag.split("}")[-1]
    groups = {e.get("id"): e for e in root.iter() if e.get("id", "").startswith("wm-")}
    assert len(groups) == 6
    # 明斯克之门：两座塔 + 左钟右圆饰（钟面与花饰均带 ellipse），+ 下翼
    m = groups["wm-minsk"]
    ms = "".join(ET.tostring(e, encoding="unicode") for e in m.iter())
    assert ms.count("<ellipse") >= 4 and ms.count("<polygon") >= 40
    # 霍尔姆门：拱门 + 阶梯山墙 + 垛口（merlons: 一个 path 里多个子路径）
    b = groups["wm-brest"]
    bs = "".join(ET.tostring(e, encoding="unicode") for e in b.iter())
    assert 'fill="#77736B"' in bs and 'fill="#C7C0B0"' in bs  # 大拱门 + 阶梯山墙壁龛
    assert bs.count('class="wb"') >= 5
    # 格罗德诺法尔内教堂：钟面 + 巴洛克洋葱顶 + 中央穹顶
    gs = "".join(ET.tostring(e, encoding="unicode") for e in groups["wm-grodno"].iter())
    assert gs.count('fill="#FFFDF8"') >= 1 and gs.count('fill="#EFE4CB"') >= 4
    # 维捷布斯克乌斯宾斯基大教堂：三个洋葱顶（暖象牙）+ 十字
    vs = "".join(ET.tostring(e, encoding="unicode") for e in groups["wm-vitebsk"].iter())
    assert vs.count('fill="#EFE4CB"') >= 6 and vs.count('stroke="#BCAD8C"') >= 3
    # 莫吉廖夫市政厅：钟面 + 细长尖塔 + 洋葱帽
    mos = "".join(ET.tostring(e, encoding="unicode") for e in groups["wm-mogilev"].iter())
    assert mos.count('fill="#FFFDF8"') >= 1 and mos.count('fill="#EFE4CB"') >= 2
    # 戈梅利宫殿：6 根柱（6 个白色 V2.fr 柱身）+ 低穹顶
    gom = "".join(ET.tostring(e, encoding="unicode") for e in groups["wm-gomel"].iter())
    assert gom.count('fill="#F8F1E1"') >= 4 and gom.count('class="wb"') >= 10


def test_p11_budget_and_p10_preserved():
    if not SITE.exists():
        return
    raw = SITE.read_bytes()
    h = raw.decode("utf-8")
    # P28：76 语种全量内嵌，预算由 2.10MB / 620KB 调到 6.00MB / 2.10MB
    assert len(raw) < 6_000_000, len(raw)
    assert len(gzip.compress(raw, 9)) < 2_100_000
    svg = _hero(h)
    assert 80_000 < len(svg) < 90_000, len(svg)
    ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    inf = json.loads(re.search(r'<script id="infos-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    assert 580 <= len(ev) <= 800, len(ev)
    reviewed = [i for i in inf if i.get("checked")]
    assert len(reviewed) >= 12, len(reviewed)
    assert len(inf) >= 17
    # P10 原始分类：玻璃手镯是收费展览；P38 用户反馈后仅对 2026-12-22 开幕当天标免费，并附条件说明
    e = next((x for x in ev if x.get("id") == "974a45fde275b29cf64f"), None)
    if e is not None:  # P52：2026-12-22 开幕场已过期，不再在池中
        assert e.get("f") == 1 and e.get("p") == "3.00–5.00 BYN" and e.get("cat") == "exhibition"
        assert e.get("pn") and len(e.get("pni") or {}) == 76
    # P7 跨日：Снег 复盘不再复活；Orsha 复核仍在
    assert not [x for x in ev if x.get("id") == "2841d824c20e76cfe885" or "Снег! Лёд" in (x.get("t") or "")]
    assert any("official_orsha/35568" in (i.get("u") or "") for i in inf)
    # P9 动态日期/手机徽章/来源 仍保留
    for marker in ["applyMapDates", "dayMapMiniTpl", "day-map-mini", "id=\"mapCredit\"", "geoBoundaries"]:
        assert marker in h, marker
    assert "data-by=\"1\"" in h
    # UI 键与首页文案结构未变
    ui = json.loads(re.search(r'<script id="ui-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    assert len(next(iter(ui.values()))["strings"]) == 224


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P11 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P11 FAIL {fn.__name__}: {e}")
    print(f"P11 真实地标白模测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""P20：修复标题优化把完整新闻标题改成「Завтра в 17:00」的问题（52f8 活动标题回归）。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OFFICIAL = "В Художественном музее покажут новогодние игрушки и открытки из прошлого века"
DESC = ("🎄 В Художественном музее покажут новогодние игрушки и открытки из прошлого века "
        "Посетители увидят ёлочные украшения, карнавальные маски и костюмы, открытки и даже вечерние платья 1950–1990-х годов. "
        "Торжественное открытие состоится завтра в 17:00. Вход в этот день будет свободным с 16:30 до 17:30. "
        "Выставка продлится до 27 декабря в выставочном корпусе №2 на проспекте Независимости, 47.")


def test_p20_title_rule_fix():
    from src.pipeline import improve_event_title
    # 完整新闻式标题不得被正文里的 «состоится завтра в 17:00» 覆盖
    assert improve_event_title(OFFICIAL, DESC, "Минск") == OFFICIAL
    # 纯时间状语即使由 “состоится …” 抽出，也不能成为标题
    t = improve_event_title("На выходные — в музей", "Открытие состоится завтра в 17:00. Ждём вас!", "Минск")
    assert t != "Завтра в 17:00" and "музей" in t, t
    # 原有标题优化用例仍应正常（引号活动名/预告式）
    assert improve_event_title("У Ледового дворца завтра пройдёт новогодний праздник «Снег! Лёд! Новый год!»", "", "Витебск") == "Новогодний праздник «Снег! Лёд! Новый год!»"
    assert improve_event_title("На выходные — в Простоквашино. Из Гродно уезжать не придётся 🐾",
                               "В эту субботу, 19 декабря, в mooon в ТРК Triniti устроят семейный новогодний праздник.", "Гродно") == "Семейный новогодний праздник в mooon"


def test_p20_built_title_time_category_and_translations():
    p = ROOT / "site" / "index.html"
    if not p.exists():
        return
    h = p.read_text(encoding="utf-8")
    ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    assert len(ev) == 722  # P53：12-24 跨日 + 补录 12-25 教堂/斯大林防线活动后重建
    x = next((e for e in ev if e["id"] == "52f853e465ebf2883a1d"), None)
    if x is None:
        # P61 重建（12-28）后 52f8 已跨日过期；仍保证没有纯相对时间标题，且标题策略守卫存在
        pure0 = [e["t"] for e in ev if re.match(r"^(?:Завтра|Сегодня|Вчера|Послезавтра)(?:\s+в\s+\d{1,2}[:.]\d{2})?$", e.get("t") or "", re.I)]
        assert not pure0, pure0[:5]
        pipe = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
        for m in ["_TIME_ONLY_PHRASE_RE", "_HEADLINE_VERB_RE", "_keep_headline", "纯时间/日期短语不能当活动标题"]:
            assert m in pipe, m
        return
    # 标题换成官方新闻标题；时间/分类未动；免费标记按 P22 全量审核修正（仅开幕日条件免费→不全局免费）
    assert x["t"] == OFFICIAL, x["t"]
    assert x["d"] == "2026-12-27" and x["sd"] == "2026-11-26" and x["tm"] == "", (x["d"], x["sd"], x["tm"])
    assert x["cat"] == "exhibition" and x["f"] == 0 and x["p"] == "", (x["cat"], x["f"], x["p"])
    # P28：76 种语言全集（tl 不含源语言 ru，共 75 条译文）、无空缺；中文/英文用官方标题的译文，不再是“明天17:00”
    tl = x.get("tl") or {}
    assert len(tl) == 75 and all(tl.values()), (len(tl), [k for k, v in tl.items() if not v])
    assert "艺术博物馆" in tl["zh"] and "玩具" in tl["zh"] and "明天" not in tl["zh"] and "17:00" not in tl["zh"], tl["zh"]
    assert "Art Museum" in tl["en"] and "postcards" in tl["en"] and "Tomorrow" not in tl["en"], tl["en"]
    bad = [(k, v) for k, v in tl.items() if re.search(r"tomorrow|明日|明天|17[:.]00|завтра", v, re.I)]
    assert not bad, bad[:4]
    # 当前在线活动不得存在纯相对时间标题（如 “Завтра в 17:00”）
    pure = [e["t"] for e in ev if re.match(r"^(?:Завтра|Сегодня|Вчера|Послезавтра)(?:\s+в\s+\d{1,2}[:.]\d{2})?$", e.get("t") or "", re.I)]
    assert not pure, pure[:5]
    # 该活动的中文卡片标题/时间信息完整（事件详情由 CDP 验证）
    assert x["c"] == "Минск" and "Художественном музее" in (x.get("v") or "") + (x.get("ds") or "")
    # 模板标题策略守卫存在
    pipe = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    for m in ["_TIME_ONLY_PHRASE_RE", "_HEADLINE_VERB_RE", "_keep_headline", "纯时间/日期短语不能当活动标题"]:
        assert m in pipe, m


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P20 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P20 FAIL {fn.__name__}: {e}")
    print(f"P20 标题修复测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

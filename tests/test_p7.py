# -*- coding: utf-8 -*-
"""P7 采集日期精确性 + 旧行程迁移测试：Telegram 跨日复盘去重、aliases、tripReconcile。"""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
PIPE = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
BUILD = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
SITE = ROOT / "site" / "index.html"


def _ev(id, title, desc, date, time, url, posted, city="Витебск", **kw):
    d = {"id": id, "title": title, "description": desc, "city": city, "time": time,
         "date": date, "url": url, "posted_at": posted, "source_name": "Витебск · городские новости (Telegram)",
         "sources": "tg-vitebsk", "source": "tg-vitebsk"}
    d.update(kw)
    return d


def test_p7_recap_merge_synthetic():
    import sys
    sys.path.insert(0, str(ROOT))
    from src import pipeline

    title = "Новогодний праздник «Снег! Лёд! Новый год!»"
    desc0 = ("🎄 У Ледового дворца завтра пройдёт новогодний праздник «Снег! Лёд! Новый год!» "
             "У главной ёлки Первомайского района с 17:00 витеблян ждут: Концертная программа; "
             "Весёлые игры; Зажигательный флешмоб; Фаер-шоу; Выездная торговля. Вход свободный.")
    prev = _ev("orig", title, desc0, "2026-12-18", "17:00", "https://t.me/vitebsk/18264", "2026-12-17T19:01:23+03:00")
    rec = _ev("dup", title, desc0 + " 🇧🇾… 🎅 Обстановка на празднике у Ледового дворца", "2026-12-19", "17:00",
              "https://t.me/vitebsk/18289", "2026-12-18T17:50:28+03:00")
    out, dupes = pipeline.merge_telegram_recap_dupes([prev, rec])
    assert len(out) == 1 and out[0]["id"] == "orig" and out[0]["date"] == "2026-12-18"
    assert len(dupes) == 1 and dupes[0]["id"] == "dup"
    assert out[0]["_alt_ids"] == ["dup"] and "https://t.me/vitebsk/18289" in out[0]["_alt_urls"]
    assert rec["date"] == "2026-12-19" and prev["date"] == "2026-12-18"  # 原对象不被改坏

    # 正常的不同日期场次（剧院票务，提前发布、无复盘证据）不合并
    t1 = _ev("d1", "СНЕЖНАЯ КОРОЛЕВА", "спектакль", "2026-12-25", "11:00", "https://theatre.by/a", "2026-12-02T10:00:00+03:00", city="Брест")
    t2 = _ev("d2", "СНЕЖНАЯ КОРОЛЕВА", "спектакль", "2026-12-26", "11:00", "https://theatre.by/b", "2026-12-02T10:00:00+03:00", city="Брест")
    out2, dup2 = pipeline.merge_telegram_recap_dupes([t1, t2])
    assert len(out2) == 2 and not dup2

    # 同一 Telegram 帖子的多场次 (#2/#3) 不合并
    s1 = _ev("s1", "Массовые катания", "катания на коньках", "2026-12-25", "13:30", "https://t.me/vitebsk/1", "2026-12-10T10:00:00+03:00")
    s2 = _ev("s2", "Массовые катания", "катания на коньках", "2026-12-26", "13:30", "https://t.me/vitebsk/1#2", "2026-12-10T10:00:00+03:00")
    out3, dup3 = pipeline.merge_telegram_recap_dupes([s1, s2])
    assert len(out3) == 2 and not dup3

    # 后帖只是提前预告（发布早于活动开始）→ 不合并
    a1 = _ev("a1", "Новогодний концерт", "Большой новогодний концерт во дворце", "2026-12-20", "18:00", "https://t.me/vitebsk/10", "2026-12-10T10:00:00+03:00")
    a2 = _ev("a2", "Новогодний концерт", "Большой новогодний концерт во дворце", "2026-12-21", "18:00", "https://t.me/vitebsk/11", "2026-12-10T10:00:00+03:00")
    out4, dup4 = pipeline.merge_telegram_recap_dupes([a1, a2])
    assert len(out4) == 2 and not dup4

    # 复盘证据不足（无复盘词/无相对未来日词）→ 不合并
    b1 = _ev("b1", "Городской праздник", "Городской праздник на площади, вход свободный", "2026-12-20", "17:00", "https://t.me/vitebsk/20", "2026-12-19T10:00:00+03:00")
    b2 = _ev("b2", "Городской праздник", "Городской праздник на площади, вход свободный", "2026-12-21", "17:00", "https://t.me/vitebsk/21", "2026-12-20T18:00:00+03:00")
    out5, dup5 = pipeline.merge_telegram_recap_dupes([b1, b2])
    assert len(out5) == 2 and not dup5


def test_p7_pipeline_aliases_propagate():
    assert "merge_telegram_recap_dupes" in PIPE
    assert "_merge_alt_aliases" in PIPE and "_alt_ids" in PIPE and "_alt_urls" in PIPE
    # 复盘合并被调用且有日志
    assert "合并 {len(_recap_dupes)} 条 Telegram 复盘/跨日重复活动" in PIPE
    # build 输出 al/au
    assert 'row["al"] = e["_alt_ids"]' in BUILD and 'row["au"] = e["_alt_urls"]' in BUILD
    # 前端 lookup 读 aliases + 迁移函数
    for needle in ["function tripReconcile(", "function _tripUrlKey(", "if(e.al) for", "if(e.au)", "lk.byUrl[_tripUrlKey(it.u)]", "if(_t0 && tripReconcile(_t0)) saveTrips()", "if(_rec || _mig) saveTrips()"]:
        assert needle in TPL, needle


def test_p7_built_dedupe_and_aliases():
    if not SITE.exists():
        return
    h = SITE.read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    assert m
    ev = json.loads(m.group(1))
    ids = {e["id"]: e for e in ev}
    # 2026-12-18 维捷布斯克“雪！冰！新年！”的 12/19 复盘重复不再存在
    assert "2841d824c20e76cfe885" not in ids
    bad19 = [e for e in ev if "Снег! Лёд" in (e.get("t") or "") and e.get("d") == "2026-12-19"]
    assert not bad19, bad19[:2]
    # 原活动还在（若当前数据仍包含今天/未来）时，它的别名指向被合并的帖子
    if "14f7570ae22074a5a248" in ids:
        e = ids["14f7570ae22074a5a248"]
        assert e["d"] == "2026-12-18" and e["u"] == "https://t.me/vitebsk/18264"
        assert "2841d824c20e76cfe885" in (e.get("al") or [])
        assert "https://t.me/vitebsk/18289" in (e.get("au") or [])
    # 确认没有误合并常见正常跨日演出（同标题出现在相邻两天是正常的）
    snow = [e for e in ev if e.get("t") == "СНЕЖНАЯ КОРОЛЕВА"]
    assert len(snow) >= 2, "正常剧院多场次被误合并"
    assert len({e["d"] for e in snow}) >= 2


def test_p7_review_config_keeps_17():
    cfg = json.loads((ROOT / "config" / "info_review.json").read_text(encoding="utf-8"))
    keep = [k for k, v in cfg["items"].items() if v.get("keep")]
    # P63：新增 nashkraj/107614（战俘交换旧闻）keep:false → 38 项、17 条保留
    assert len(cfg["items"]) == 38
    assert cfg["items"]["https://t.me/slutskgorodby/23123"]["keep"] is False
    assert cfg["items"]["https://t.me/belaglav/2144"]["keep"] is False
    assert cfg["items"]["https://t.me/nashkraj/107614"]["keep"] is False
    assert len(keep) == 17


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P7 FAIL {fn.__name__}: {e}")
    if failed:
        raise SystemExit(1)
    print(f"P7 日期精确性/行程迁移静态与单测通过：{len(tests)} 组")


if __name__ == "__main__":
    main()

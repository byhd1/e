"""P59：重复日程解析与回填的静态/数据测试。"""
from __future__ import annotations

import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import dates  # noqa: E402


def _rec(text, ref="2026-12-27T10:00:00+03:00", cat=None, primary=None):
    dt = datetime.fromisoformat(ref)
    if primary is None:
        primary = {"date": dt.date().isoformat(), "end_date": None, "time": None}
    return dates.recurring_occurrences(text, dt, primary, None, cat)


def test_daily_snow_show_expands_all_days():
    text = ("🎄 У Дворца спорта каждый вечер будут проходить концерты, а с 26 декабря "
            "минчан ждёт снежное шоу. Развлекательные программы будут проходить ежедневно "
            "с 19:00 до 22:00. С 26 декабря по 7 января — снежное шоу и интерактивная "
            "программа. Начинаться оно будет ежедневно в 19:00.")
    rec = _rec(text, "2026-12-20T10:15:53+03:00", "show")
    assert len(rec) == 13, len(rec)
    assert [r["date"] for r in rec] == ["2026-12-%02d" % d for d in range(26, 32)] + [
        "2027-01-%02d" % d for d in range(1, 8)]
    assert all(r["time"] == "19:00" and r["end_date"] is None for r in rec)


def test_weekly_saturday_and_opening_date():
    text = ("🎄 С завтрашнего дня на бульваре Зелёной гавани, 5 стартует серия бесплатных "
            "праздников… Праздники будут проходить каждую субботу до 9 января.")
    rec = _rec(text, "2026-12-18T20:00:00+03:00", "festival")
    assert [r["date"] for r in rec] == ["2026-12-19", "2026-12-26", "2027-01-02", "2027-01-09"]
    assert all(r["time"] is None for r in rec)

    wk = ("🎅 Резиденция Деда Мороза откроется 15 декабря. Встретиться с зимним волшебником "
          "можно будет каждую пятницу, субботу и воскресенье с 18:00 до 21:00. "
          "В праздничные дни резиденция также будет работать: 15 декабря — с 19:00; "
          "31 декабря — с 17:00; 7 января — с 18:00; 13 января — с 18:00.")
    r2 = _rec(wk, "2026-12-14T12:00:00+03:00", "kids")
    ds = [r["date"] for r in r2]
    assert len(ds) == 16 and ds[0] == "2026-12-15" and ds[-1] == "2027-01-13"
    assert all(d in ds for d in ["2026-12-25", "2026-12-26", "2026-12-27", "2027-01-08",
                                 "2027-01-09", "2027-01-10"])
    assert all(r["time"] == "18:00" for r in r2)


def test_weekday_weekend_start_times_and_daily_end():
    text = ("⛸ С 19 декабря по 17 января в сквере «Манифест» зальют открытый каток. "
            "Площадка будет работать ежедневно до 22:00: в будни — с 17:00, "
            "в выходные и праздники — с 12:00.")
    rec = _rec(text, "2026-12-19T10:00:00+03:00", "sport")
    assert len(rec) == 30 and rec[0]["date"] == "2026-12-19" and rec[-1]["date"] == "2027-01-17"
    by = {r["date"]: r["time"] for r in rec}
    assert by["2026-12-28"] == "17:00"   # Monday
    assert by["2026-12-27"] == "12:00"   # Sunday
    assert by["2027-01-04"] == "17:00"   # Monday


def test_daily_until_weekday_and_short_daily():
    text = ("🎄 Когда и где ещё можно увидеть новогоднюю машину с артистами. "
            "До 30 декабря она будет колесить по улицам города. Старт каждый день в 17:00 "
            "с площади Ленина.")
    rec = _rec(text, "2026-12-27T12:00:00+03:00", "festival")
    assert [(r["date"], r["time"]) for r in rec] == [
        ("2026-12-27", "17:00"), ("2026-12-28", "17:00"),
        ("2026-12-29", "17:00"), ("2026-12-30", "17:00")]


def test_no_expand_for_static_or_no_trigger():
    assert _rec("Выставка работает ежедневно с 10:00 до 18:00 до 31 января", cat="exhibition") == []
    assert _rec("Ярмарка каждый день с 12:00 до 20:00 до 10 января", cat="fair") == []
    assert _rec("Концерт состоится 27 декабря в 19:00", cat="concert") == []


def test_extract_datetimes_keeps_range_when_start_date_repeated():
    text = ("У Дворца спорта каждый вечер концерты, а с 26 декабря минчан ждёт шоу. "
            "С 26 декабря по 7 января — снежное шоу. Начинаться будет ежедневно в 19:00.")
    ref = datetime.fromisoformat("2026-12-20T10:15:53+03:00")
    cands = dates.extract_datetimes(text, ref)
    assert any(c.get("date") == "2026-12-26" and c.get("end_date") == "2027-01-07" for c in cands)


def test_src_wiring():
    d = (ROOT / "src/dates.py").read_text(encoding="utf-8")
    e = (ROOT / "src/extract.py").read_text(encoding="utf-8")
    assert "def recurring_occurrences" in d and "_RECUR_DAILY_RE" in d
    assert "recurring_occurrences" in e and "category=cat_hint or cat" in e


def test_db_backfilled_occurrences():
    db = ROOT / "data/events.db"
    if not db.exists():
        print("  (skip: data/events.db 不存在)")
        return
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    rows = con.execute("SELECT url, date, end_date, time FROM events").fetchall()
    by = {}
    for r in rows:
        base = (r["url"] or "").split("#")[0].rstrip("/")
        by.setdefault(base, []).append((r["date"], r["end_date"], r["time"]))

    # P60：连续 7 天以上的按日循环活动折成单条长周期（DB 1 行、date..end_date）；
    # 短于 7 天的仍保留逐日行。
    assert by.get("https://t.me/minsk_gl/21688") == [("2026-12-26", "2027-01-07", None)]
    assert by.get("https://t.me/minsk_gl/21493") == [("2026-12-19", "2027-01-17", None)]
    assert by.get("https://t.me/minsk_gl/21839") == [("2026-12-26", "2027-01-04", None)]
    assert by.get("https://t.me/minsk_gl/21411") == [("2026-12-22", "2027-01-07", None)]
    # P61：LLM 只给了 3 个日期；按原帖「каждую пятницу, субботу и воскресенье」的
    # 确定性循环补全后，18146 共 10 行（12-27 历史 + 12-31..01-13 的 9 个未来日期）。
    g = by.get("https://t.me/gomel/18146") or []
    assert len(g) == 10, g
    assert sum(1 for d, _e, _t in g if d >= "2026-12-30") == 9, g
    assert by.get("https://t.me/brest_gl/18012") == [("2026-12-18", "2027-01-20", None)]
    assert len(by.get("https://t.me/mogilev/18328", [])) == 4
    # 21807：P61 归一为 12-25..01-04 区间 + 01-01/02/03/07 四场单日
    rows = by.get("https://t.me/minsk_gl/21807", [])
    assert ("2026-12-25", "2027-01-04", None) in rows
    assert ("2027-01-07", None, "18:00–19:30") in rows and ("2027-01-01", None, "18:00–19:30") in rows
    # 汇总帖与同场地重复帖不能被错误展开
    assert len(by.get("https://t.me/brest_gl/17467", [])) <= 2
    con.close()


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
    print(f"P59 重复日程测试：{ok}/{len(fns)} 通过")


if __name__ == "__main__":
    main()

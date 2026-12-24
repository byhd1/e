# -*- coding: utf-8 -*-
"""排期表解析回归测试：一条消息里多个日期/场次不能漏。"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.dates import extract_datetimes, extract_schedule  # noqa: E402
from src.extract import expand_short_ranges  # noqa: E402

REF = datetime(2026, 12, 3, 12, 0)
CINEMA = """Расписание:
26 декабря в 17:30
30 декабря
17:00 - мастер-класс
17:30 - фильмы
2 января
17:00 - мастер-класс
17:30 - фильмы
21:00 - огненное представление
7 января
17:00 - мастер-класс
17:30 - фильмы
20:00 - представление"""
RINK = """Расписание ближайших сеансов:
4 декабря - 21:00
5 декабря - 14:30, 20:45
6 декабря - 14:30, 19:30, 20:45"""
RINK_INLINE = ("Расписание ближайших сеансов: • 4 декабря - 21:00 "
               "• 5 декабря - 14:30, 20:45 • 6 декабря - 14:30, 19:30, 20:45")


def main():
    failed = 0
    got = extract_schedule(CINEMA, REF)
    dates = [x["date"] for x in got]
    expect = ["2026-12-26", "2026-12-30", "2027-01-02", "2027-01-07"]
    if dates != expect:
        failed += 1
        print(f"CINEMA FAIL: {dates} != {expect}")
    got2 = extract_schedule(RINK, REF)
    dates2 = [x["date"] for x in got2]
    expect2 = ["2026-12-04", "2026-12-05", "2026-12-06"]
    if dates2 != expect2:
        failed += 1
        print(f"RINK FAIL: {dates2} != {expect2}")
    dates3 = [x["date"] for x in extract_schedule(RINK_INLINE, REF)]
    if dates3 != expect2:
        failed += 1
        print(f"RINK-INLINE FAIL: {dates3} != {expect2}")
    # 距离（2.3 км）不能当成日期
    km_text = ("ЗАБЕГ: 14:30 – старт забег Pro (2.3 км) 15:00 – старт забег Ultra (4.6 км)")
    km_dates = extract_datetimes(km_text, REF)
    if km_dates:
        failed += 1
        print(f"KM-DATE FAIL: {km_dates}")
    # 近 45 天内的过去日期不应跳到下一年（"12月3日提及11月30日开始的活动"）
    near = extract_datetimes("с 30 ноября по 4 декабря", REF)
    if not near or near[0]["date"] != "2026-11-30" or near[0].get("end_date") != "2026-12-04":
        failed += 1
        print(f"YEAR FAIL: {near}")
    far = extract_datetimes("5 июня", REF)
    if not far or far[0]["date"] != "2027-06-05":
        failed += 1
        print(f"YEAR-FAR FAIL: {far}")
    # 体育比分轮次（1/2 финала）不能当成日期
    frac = extract_datetimes("В поединке 1/2 финала Маскевич одолел соперника", REF)
    if frac:
        failed += 1
        print(f"FRACTION-DATE FAIL: {frac}")
    # 长周期展览：开幕(завтра) + "продлится до" → 单条区间，不按天拆
    exh_text = ("В Художественном музее покажут новогодние игрушки. "
                "Торжественное открытие состоится завтра в 17:00. "
                "Выставка продлится до 27 декабря")
    exh = extract_datetimes(exh_text, datetime(2026, 11, 25, 17, 30))
    ok = (len(exh) == 1 and exh[0]["date"] == "2026-12-27"
          and exh[0].get("start_date") == "2026-11-26"
          and exh[0].get("all_day"))
    if not ok:
        failed += 1
        print(f"EXHIBITION RANGE FAIL: {exh}")
    # "19 и 20 декабря"：解析为 19→20 区间，展开成两天
    two_day = extract_datetimes("19 и 20 декабря пройдёт новогодняя ярмарка", REF)
    if not two_day or two_day[0]["date"] != "2026-12-19" \
            or two_day[0].get("end_date") != "2026-12-20":
        failed += 1
        print(f"TWO-DAY PARSE FAIL: {two_day}")
    else:
        days = expand_short_ranges(two_day)
        if [d["date"] for d in days] != ["2026-12-19", "2026-12-20"]:
            failed += 1
            print(f"TWO-DAY EXPAND FAIL: {days}")
    # "уже открыта ... будет работать до 16 января"：长集市 → 区间（开始=发帖日）
    fair_text = ("На площади Победы уже открыта рождественская ярмарка. "
                 "Ярмарка будет работать до 16 января: по будням с 16:00 до 21:00, "
                 "а в выходные — с 12:00 до 22:00.")
    fair = extract_datetimes(fair_text, datetime(2026, 12, 4, 23, 50))
    if not fair or fair[0]["date"] != "2027-01-16" \
            or fair[0].get("start_date") != "2026-12-04" \
            or fair[0].get("time") is not None:
        failed += 1
        print(f"LONG FAIR RANGE FAIL: {fair}")
    if failed:
        raise SystemExit(1)
    print(f"排期测试通过：{len(expect) + len(expect2)} 个场次")


if __name__ == "__main__":
    main()

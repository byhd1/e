# -*- coding: utf-8 -*-
"""dates.py 单元测试：直接跑，看输出。"""
import sys
import io
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\Deepseek工作区\belarus-events")

from src import dates
from src.util import MINSK_TZ

REF = datetime(2026, 12, 1, 22, 0, tzinfo=MINSK_TZ)

CASES = [
    "2 декабря в 19:00 концерт в Концертном зале «Витебск»",
    "12.12.2026 18:30 спектакль",
    "12/12 в 18.30",
    "С 3 по 10 декабря пройдёт фестиваль",
    "14 декабря можно будет наблюдать метеорный поток",
    "В субботу в 20:00 выступление",
    "Завтра в 18:00 открытие выставки",
    "Мероприятие состоится 25.12 (пятница) в 19:00",
    "3-10 января 2027 года ярмарка",
    "Концерт 2027-01-15 в 19:00",
    "Стоимость 25.00 - 50.00 BYN, начало 19:00",
    "ул. Маяковского, 1, Витебск",
]

for c in CASES:
    print("=" * 70)
    print("TEXT:", c)
    print("  DATES:", dates.extract_datetimes(c, REF))
    print("  TIME:", dates.extract_times(c))
    prim = dates.pick_primary(dates.extract_datetimes(c, REF), REF)
    print("  PRIMARY:", prim)
    print("  VENUE:", dates.extract_venue(c))
    print("  ADDR:", dates.extract_address(c))
    print("  CITY:", dates.extract_city(c))

print("=" * 70)
print("YEAR INFERENCE: ref=2026-12-01")
for t in ["2 декабря", "20 декабря", "2 января", "15 ноября"]:
    print(f"  {t!r} ->", dates.extract_datetimes(t, REF))

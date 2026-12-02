# -*- coding: utf-8 -*-
"""内容分类回归测试：防止执法新闻漏收、垃圾新闻误收。

运行：python tests/test_classify.py
"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.extract import classify_info, is_likely_event  # noqa: E402

REF = datetime(2026, 12, 2)

INFO_CASES = [
    # (文本, 期望分类 或 None)
    ("ГАИ усилила контроль на пешеходных переходах Минска", "checks"),
    ("Инспекторы будут проверять наличие зимних шин", "checks"),
    ("На трассе М1 установили новые камеры фиксации скорости", "traffic"),
    ("Сотрудники ГАИ проводят рейды по выявлению пьяных водителей", "checks"),
    ("Пешеходам напомнили о необходимости носить фликеры в темное время", "traffic"),
    ("За езду без детского кресла будут штрафовать", "traffic"),
    ("Новые правила для электросамокатов вступают в силу с 1 января", "traffic"),
    ("Скрытые патрули ГАИ ловят пешеходов с телефонами на зебре", "checks"),
    # 不该收的
    ("Водитель сбил пешехода на переходе в Минске", None),
    ("Доброе утро! Хорошего дня подписчикам", None),
    ("Выставили на продажу молокозавод за 44,4 млн рублей", None),
]

EVENT_CASES = [
    # (文本, 期望是否活动)
    ("Приглашаем вас на новогодний концерт 12 декабря в 19:00", True),
    ("На улице Петра Ивашутина хотят построить четыре дома на 387 квартир", False),
    ("1 и 2 декабря изменится расписание поездов Минск — Брест", False),
    ("В Беларуси молокозавод выставили на продажу за 44,4 млн рублей", False),
    ("Магазин одежды дарит скидку 10% на всё", False),
]


def main():
    failed = 0
    for text, expected in INFO_CASES:
        got = classify_info(text, REF)
        if got != expected:
            failed += 1
            print(f"INFO FAIL: {got} != {expected} | {text[:70]}")
    for text, expected in EVENT_CASES:
        ev, _ = is_likely_event(text, REF)
        if bool(ev) != expected:
            failed += 1
            print(f"EVENT FAIL: {ev} != {expected} | {text[:70]}")
    if failed:
        print(f"{failed} 个用例失败")
        raise SystemExit(1)
    print(f"分类测试通过：{len(INFO_CASES) + len(EVENT_CASES)} 个用例")


if __name__ == "__main__":
    main()

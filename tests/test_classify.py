# -*- coding: utf-8 -*-
"""内容分类回归测试：防止执法新闻漏收、垃圾新闻误收。

运行：python tests/test_classify.py
"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.extract import build_event, classify_info, is_likely_event  # noqa: E402
from src.dates import extract_address  # noqa: E402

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
    # 公共交通票务新闻 → 法律法规
    ("Старые талоны на проезд действуют до 24 декабря. Билеты за 1,10 и 1,15 рубля "
     "пока можно использовать без доплаты. После этой даты их можно будет обменять "
     "на новые в киосках и кассах «Минтранса»", "law"),
]

EVENT_CASES = [
    # (文本, 期望是否活动)
    ("Приглашаем вас на новогодний концерт 12 декабря в 19:00", True),
    ("На улице Петра Ивашутина хотят построить четыре дома на 387 квартир", False),
    ("1 и 2 декабря изменится расписание поездов Минск — Брест", False),
    ("В Беларуси молокозавод выставили на продажу за 44,4 млн рублей", False),
    ("Магазин одежды дарит скидку 10% на всё", False),
    # 公共交通票务新闻不算活动
    ("Старые талоны на проезд действуют до 24 декабря", False),
    # 事故新闻不算活动
    ("В парке 1 Мая мужчина провалился под лёд во время катания на коньках. "
     "Сотрудники МЧС вытащили мужчину", False),
    # 商业广告不算活动
    ("Любимую игру запустили в приложении «Еплюс» от «Евроопт»! Играйте, "
     "забирайте скидки до 42% и выигрывайте сертификаты. Розыгрыш призов", False),
    # 教育/假期新闻不算活动
    ("17 дней отдыха: когда у белорусских школьников начнутся зимние каникулы? "
     "Они продлятся 17 дней — с 25 декабря по 10 января", False),
    # 球队赛季总结不算活动
    ("«Волна» подвела итоги сезона. В горисполкоме прошло заседание "
     "Общественного наблюдательного совета ФК «Волна-Пинск»", False),
    # 商业返现促销不算活动
    ("С 3 по 6 декабря — кэшбэк 20% на карту «Мила»! Праздник начинается с "
     "СУПЕРКЭШБЭКа, скидки на товары в магазинах сети", False),
    # 个人新闻故事不算活动
    ("Белоруска рассказала про необычный способ отметить Новый год. "
     "Соцсети в восторге. Татьяна поделилась в Threads", False),
]


CONTENT_CATEGORY_CASES = [
    # 医疗检测（"гепатиты" 里包含 "пати"，不能误判成派对）
    ("В течение двух недель можно будет бесплатно и анонимно сдать тесты на ВИЧ и гепатиты В и С", "other"),
    ("Молодежная дискотека и вечеринка в эту субботу", "party"),
    ("Приглашаем на новогоднюю ярмарку 20 декабря", "fair"),
    ("Волонтеры примут участие в областном форуме", "meeting"),
    ("Хоккей. Неман — Динамо Минск, матч 12 декабря", "sport"),
]


CATEGORY_CASES = [
    # 演出场地是"冰宫/体育馆"，但内容是演唱会 → 不能判成体育
    ({"title": "SHAMAN", "text": "SHAMAN. Концерт 12 декабря в 19:00."},
     {"id": "ticketpro", "type": "event", "city": "Гродно",
      "venue": "Ледовый Дворец, г.Гродно", "date": "2026-12-12"},
     "concert"),
    # 真正的体育比赛 → 体育
    ({"title": "Хоккей. Неман — Динамо Минск",
      "text": "Хоккейный матч пройдёт 12 декабря в 19:00."},
     {"id": "ticketpro", "type": "event", "city": "Гродно",
      "venue": "Ледовый Дворец", "date": "2026-12-12"},
     "sport"),
]


CITY_CASES = [
    # 正文没写城市 → 用来源频道城市（维捷布斯克频道）
    ({"title": "5 декабря в городе стартуют первые новогодние ярмарки",
      "text": "5 декабря в городе стартуют первые новогодние ярмарки. Начало в 10:00."},
     {"id": "tg-vitebsk", "city": "Витебск", "type": "telegram"}, "Витебск"),
    # 正文明确写了别的城市（变格形式）→ 以正文为准
    ({"title": "Концерт пройдёт 12 декабря в 19:00 в Минске",
      "text": "Концерт пройдёт 12 декабря в 19:00 в Минске."},
     {"id": "tg-vitebsk", "city": "Витебск", "type": "telegram"}, "Минск"),
    ({"title": "В Витебске 12 декабря пройдёт ярмарка",
      "text": "В Витебске 12 декабря в 10:00 пройдёт ярмарка."},
     {"id": "tg-nashkraj", "type": "telegram"}, "Витебск"),
    ({"title": "Концерт пройдёт в Мозыре 12 декабря",
      "text": "Концерт пройдёт в Мозыре 12 декабря в 19:00."},
     {"id": "tg-brest-gl", "city": "Брест", "type": "telegram"}, "Мозырь"),
]


def main():
    failed = 0
    for raw, source, expected_city in CITY_CASES:
        ev = build_event(raw, source, REF)
        got_city = (ev or {}).get("city")
        if got_city != expected_city:
            failed += 1
            print(f"CITY FAIL: {got_city} != {expected_city}")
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
    addr_cases = [
        ("Традиционная ярмарка откроется 4 декабря на площади Победы", "площадь Победы"),
        ("Среди новинок — каток площадью около 1000 м², сцена и выставка", None),
    ]
    for text, expect in addr_cases:
        got = extract_address(text)
        if got != expect:
            failed += 1
            print(f"ADDR FAIL: {got!r} != {expect!r} | {text[:50]}")
    for text, expected_cat in CONTENT_CATEGORY_CASES:
        from src.extract import detect_event_category
        got = detect_event_category(text)
        if got != expected_cat:
            failed += 1
            print(f"CONTENT-CAT FAIL: {got} != {expected_cat} | {text[:50]}")
    for raw, source, expected_cat in CATEGORY_CASES:
        ev = build_event(raw, source, REF)
        got_cat = (ev or {}).get("category")
        if got_cat != expected_cat:
            failed += 1
            print(f"CAT FAIL: {got_cat} != {expected_cat} | {raw.get('title')}")
    if failed:
        print(f"{failed} 个用例失败")
        raise SystemExit(1)
    print(f"分类测试通过：{len(INFO_CASES) + len(EVENT_CASES)} 个用例")


if __name__ == "__main__":
    main()

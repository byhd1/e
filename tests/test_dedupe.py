# -*- coding: utf-8 -*-
"""去重 / 城市形容词 / 场馆地址 回归测试。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import dates, extract, venue_addresses as va  # noqa: E402
from src.pipeline import (  # noqa: E402
    _title_rank, _titles_similar, clean_infos, improve_event_title,
    improve_info_title, merge_long_range_dupes, merge_same_url_dupes,
    title_invalid_reason, venue_city,
)


def _e(title, d, end=None, city="Минск", venue="", addr="", src="s1"):
    return {"title": title, "date": d, "end_date": end, "city": city,
            "venue": venue, "address": addr, "sources": src}


def test_long_merge():
    # 同标题、区间重叠 → 合并为并集
    evs = [
        _e("Ограбление в полночь", "2026-12-02", "2027-01-24", venue="Театр-студия киноактёра", src="tska"),
        _e("Ограбление в полночь", "2027-01-17", "2027-01-24", venue="Театр-студия киноактёра", src="ticketpro"),
    ]
    res, dup = merge_long_range_dupes(evs)
    assert len(res) == 1 and len(dup) == 1, (len(res), len(dup))
    assert res[0]["start_date"] == "2026-12-02" and res[0]["date"] == "2027-01-24"
    assert res[0]["sources"] == "tska,ticketpro"

    # 不重叠的两轮演出 → 保持两条
    evs = [
        _e("Ограбление в полночь", "2026-12-02", "2027-01-25", venue="Театр-студия киноактёра"),
        _e("Ограбление в полночь", "2027-01-26", "2027-02-25", venue="Театр-студия киноактёра"),
    ]
    res, dup = merge_long_range_dupes(evs)
    assert len(res) == 2 and not dup

    # 不同城市 → 不合并
    evs = [
        _e("Новогодняя ярмарка", "2026-12-04", "2027-01-16", city="Витебск"),
        _e("Новогодняя ярмарка", "2026-12-05", "2027-01-16", city="Минск"),
    ]
    res, dup = merge_long_range_dupes(evs)
    assert len(res) == 2 and not dup

    # 不同场馆 → 不合并
    evs = [
        _e("Новогодний концерт", "2026-12-20", "2026-12-20", city="Минск", venue="Дворец Республики"),
        _e("Новогодний концерт", "2026-12-20", "2026-12-20", city="Минск", venue="Дворец культуры"),
    ]
    res, dup = merge_long_range_dupes(evs)
    assert len(res) == 2 and not dup

    # 单日活动落在长周期区间内 → 吸收
    evs = [
        _e("Волки и овцы", "2026-12-04", "2027-01-21", venue="Театр-студия киноактёра"),
        _e("Волки и овцы", "2027-01-21", venue="Театр-студия киноактёра"),
    ]
    res, dup = merge_long_range_dupes(evs)
    assert len(res) == 1 and len(dup) == 1
    assert res[0]["start_date"] == "2026-12-04" and res[0]["date"] == "2027-01-21"

    # 同义标题（不同措辞）的长周期活动 → 合并（广场圣诞集市）
    evs = [
        _e("Завтра на площади Победы открывается рождественская ярмарка «Каляды над Дзвиной»",
           "2026-12-04", "2027-01-16", city="Витебск", addr="площадь Победы", src="tg-vitebsk"),
        _e("На площади Победы уже открыта рождественская ярмарка — только посмотрите, как красиво",
           "2026-12-04", "2027-01-16", city="Витебск", src="tg-vitebsk"),
        _e("На площади Победы уже открыта рождественская ярмарка",
           "2026-12-05", "2027-01-16", city="Витебск", src="tg-vitebsk"),
    ]
    res, dup = merge_long_range_dupes(evs)
    assert len(res) == 1 and len(dup) == 2, (len(res), len(dup))
    assert res[0]["start_date"] == "2026-12-04" and res[0]["date"] == "2027-01-16"


def test_titles_similar():
    assert _titles_similar("Мышеловка", "Мышеловка")
    assert _titles_similar("Во внутреннем дворике Ратуши состоятся новогодние кинопоказы",
                           "Во внутреннем дворике Ратуши состоятся новогодние кинопоказы Расписание: 26 декабря")
    assert not _titles_similar("Концерт группы А", "Концерт группы Б")
    assert not _titles_similar("Новогодний концерт", "Новогодний концерт для детей")
    assert not _titles_similar("Выставка кошек", "Выставка собак")


def test_city_adjectives():
    cases = {
        "БРСМ приглашает жителей Барановичского региона поучаствовать": "Барановичи",
        "Делегаты от Барановичского района отправились на выставку": "Барановичи",
        "Барановичский государственный университет приглашает": "Барановичи",
        "В Витебской области пройдет проверка": "Витебск",
        "Оршанский районный исполнительный комитет": "Орша",
        "Могилевский областной театр": "Могилёв",
        "Гродненский областной театр": "Гродно",
        "Брестский академический театр": "Брест",
        "Минск, ул. Ленина": "Минск",
        "Бобруйский театр драмы": "Бобруйск",
        "Лида, ул. Советская": "Лида",
    }
    for text, exp in cases.items():
        got = dates.extract_city(text)
        assert got == exp, (text, got, exp)


def test_venue_addresses():
    cases = [
        ("Белорусский государственный театр кукол", "Минск", "", "ул. Энгельса, 20"),
        ("Брестский академический театр драмы", "Брест", "", "ул. Ленина, 21"),
        ("РТБД", "Минск", "", "ул. Кропоткина, 44"),
        ("Белорусский государственный молодежный театр", "Минск", "", "ул. Козлова, 17"),
        ("Театр-студия киноактёра", "Минск", "Мышеловка", "пр-т Машерова, 33"),
        ("Театр-студия киноактёра", "Минск", "Дурак вашего мужа (ЦДО)", "ул. Красноармейская, 3"),
        ("Гродненский областной драматический театр", "Гродно", "", "ул. Мостовая, 35"),
        ("Национальный художественный музей", "Минск", "", "ул. Ленина, 20"),
        ("Белорусская государственная эстрада", "Минск", "", "ул. Московская, 18а"),
        ("Дворец культуры Железнодорожников Витебск, Витебск", "Витебск", "", "ул. Некрасова, 2А"),
        ("Могилёвский областной театр кукол", "Могилёв", "", "ул. Первомайская, 73"),
        ("Могилёвский областной драматический театр", "Могилёв", "", "ул. Первомайская, 7"),
        ("Центральный Дом офицеров", "Минск", "", "ул. Красноармейская, 3"),
        ("Театр", "Витебск", "Во внутреннем дворике Ратуши состоятся новогодние кинопоказы", "ул. Ленина, 36"),
        ("Кобринский Дворец", "Кобрин", "", "ул. Ленина, 4"),
    ]
    for v, c, t, exp in cases:
        h = va.lookup(v, c, t)
        assert h and h.get("address") == exp, (v, h)
    assert va.lookup("Театр-студия киноактёра", "Минск", "Дурак вашего мужа (ЦДО)")["venue"] == "Центральный Дом офицеров"
    assert va.lookup("Белорусская государственная эстрада", "Минск", "")["venue"] == "Молодёжный театр эстрады"
    assert not va.lookup("Неизвестный зал", "Минск", "")
    for bad in ("Театр", "цирковое", "театрализованное", "библиотеке", "музее", "Дворец"):
        assert va.is_bad_venue(bad), bad
    assert not va.is_bad_venue("Театр-студия киноактёра")
    for a, ok in [("ул. Ленина, 21", True), ("площадь Победы", True), ("пр-т Машерова, 33", True),
                  ("проспекте Независимости, 86", True), ("Октябрьская площадь, 1", True),
                  ("трактом 15, 16", False), ("трактом язык спектакля: русский Доб", False),
                  ("", False), ("билеты от 20 рублей", False)]:
        assert va.is_valid_address(a) == ok, (a, ok)


def test_url_merge():
    def e(title, d, tm="", url="", cat="other", src="s"):
        return {"title": title, "date": d, "time": tm, "url": url,
                "category": cat, "sources": src, "city": "Витебск"}

    # 同一 Telegram 帖子、同日期同时间：不同措辞/低质量标题 → 合并，保留主标题
    res, dup = merge_same_url_dupes([
        e("Во внутреннем дворике Ратуши состоятся новогодние кинопоказы", "2026-12-26", "17:30",
          "https://t.me/vitebsk/17992"),
        e("Расписание: 26 декабря в 17:30", "2026-12-26", "17:30",
          "https://t.me/vitebsk/17992"),
    ])
    assert len(res) == 1 and len(dup) == 1
    assert res[0]["title"] == "Во внутреннем дворике Ратуши состоятся новогодние кинопоказы"

    # 同一帖子不同日期/不同场次时间 → 不合并
    res, dup = merge_same_url_dupes([
        e("Морозко", "2026-12-25", "11:00", "https://puppet-minsk.by/afisha/item/205#tickets"),
        e("Морозко", "2026-12-25", "14:00", "https://puppet-minsk.by/afisha/item/205#tickets"),
        e("Морозко", "2026-12-26", "11:00", "https://puppet-minsk.by/afisha/item/205#tickets"),
    ])
    assert len(res) == 3 and not dup

    # Ticketpro 同活动详情页两条不同标题 → 合并
    res, dup = merge_same_url_dupes([
        e("Музыкальное шоу «РОК МЕТАЛ МЕССА»", "2026-12-27", "19:00",
          "https://ticketpro.by/ru/event/rok-metal-messa"),
        e("РОК МЕТАЛ МАНИЯ", "2026-12-27", "19:00",
          "https://ticketpro.by/ru/event/rok-metal-messa"),
    ])
    assert len(res) == 1 and dup

    # 列表页 URL 上的不同活动不误合
    res, dup = merge_same_url_dupes([
        e("Спектакль А", "2026-12-25", "11:00", "http://www.teatrkukol.by/repertuar/"),
        e("Спектакль Б", "2026-12-25", "11:00", "http://www.teatrkukol.by/repertuar/"),
    ])
    assert len(res) == 2 and not dup

    # 标题质量分：“Расписание/日期”低于主标题
    assert _title_rank("Во внутреннем дворике Ратуши состоятся новогодние кинопоказы") > _title_rank("Расписание: 26 декабря в 17:30")
    assert _title_rank("МОЗЫРЬ ПРИМЕТ БОЛЬШУЮ БОРЬБУ!") > _title_rank("С 15 по 17 января 2027 года столица Полесья снова станет главным центром")
    assert _title_rank("Барановичский государственный университет приглашает учеников 11-х классов") > _title_rank("Желающие поучаствовать в олимпиаде должны самостоятельно")


def test_url_category_and_title():
    cases = [
        ("https://ticketpro.by/ru/event/bilety-na-viktor-komarov-stendap-27-yanvarya-2027", "standup"),
        ("https://ticketpro.by/ru/event/bilety-na-kontsert-viktora-komarova-28-yanvarya-2027", "concert"),
        ("https://ticketpro.by/ru/event/bilety-na-legendarnyy-pleylist-11-fevralya-2027", "concert"),
        ("https://ticketpro.by/ru/event/bilety-na-novogodnyaya-skazka-novogodnij-detektiv", "kids"),
        ("https://ticketpro.by/ru/event/bilety-na-artur-rudenko-vse-hity-1-marta-2027", "concert"),
        ("https://ticketpro.by/ru/event/bilety-na-devichnik", None),
    ]
    for url, exp in cases:
        got = extract.category_from_url(url)
        assert got == exp, (url, got, exp)
    assert extract.detect_event_category("«Девичник»") is None
    assert extract.detect_event_category("ЛЕГЕНДАРНЫЙ ПЛЕЙЛИСТ") == "concert"
    assert extract.detect_event_category("Новогодняя сказка «Новогодний детектив»") == "kids"
    # 日期型标题识别；“Аладдин/Хам”等短剧名不能被当成纯日期标题
    for t in ("19 декабря 2026 — 4 января 2027 года", "25-30 декабря 2026 года", "С 15 по 17 января 2027 года"):
        assert extract._title_is_date_only(t), t
    for t in ("МОЗЫРЬ ПРИМЕТ БОЛЬШУЮ БОРЬБУ!", "Расписание: 26 декабря в 17:30",
              "Во внутреннем дворике Ратуши состоятся новогодние кинопоказы",
              "Аладдин", "Хам", "Вий", "Кто Я?…"):
        assert not extract._title_is_date_only(t), t


def test_pipeline_helpers():
    # 短标题规则：仅 TG 拒收；站点结构化短剧名/数字标题放行
    assert title_invalid_reason({"title": "Хам", "sources": "rtbd", "venue": "РТБД", "date": "2027-02-13"}) is None
    assert title_invalid_reason({"title": "13", "sources": "tska", "venue": "Театр-студия киноактёра", "date": "2027-01-20"}) is None
    assert title_invalid_reason({"title": "Хам", "sources": "tg-minsk", "date": "2027-02-13"}) == "规则：无效标题"
    assert title_invalid_reason({"title": "...", "sources": "rtbd", "date": "2027-02-13"}) == "规则：无效标题"
    assert title_invalid_reason({"title": "...", "sources": "rtbd", "venue": "РТБД", "date": "2027-02-13"}) is None

    # 场馆城市优先（避免 "Неман - Брест" 取到客队城市）
    assert venue_city("Ледовый Дворец, г.Гродно") == "Гродно"
    assert venue_city("Ледовый Дворец, г.Гродно, Гродно") == "Гродно"
    assert venue_city("Брестский академический театр драмы") == "Брест"
    assert venue_city("Могилёвский областной драматический театр") == "Могилёв"
    assert venue_city("Могилевский областной театр драмы и комедии им В.И. Дунина-Марцинкевича, Бобруйск") == "Бобруйск"
    assert venue_city("Дворец культуры Железнодорожников Витебск, Витебск") == "Витебск"
    assert venue_city("Национальный олимпийский стадион «Динамо» (Ticketpro)") is None

    # 地址词边界：不能把 "антрактом" / "титул." / "Трактирщица" 当地址
    assert dates.extract_address("с антрактом язык спектакля: русский Добро пожаловать") is None
    assert dates.extract_address("в битве за титул. Это главный внутренний старт сезона") is None
    assert dates.extract_address("Трактирщица") is None
    assert dates.extract_address("г. Минск, ул. Ленина, 21") == "ул. Ленина, 21"
    assert dates.extract_address("пр.Космонавтов, 61") == "пр.Космонавтов, 61"
    assert dates.extract_address("на площади Победы, 5") == "площадь Победы"

    # 单行正文标题挑选：跳过 CTA/广告导语，取活动句
    desc = ("ВСЕМ!! 💥ВСЕМ!! 💥ВСЕМ!! 📢 ТЕАТР ЖЛОБИНСКОГО ГОРОДСКОГО ЦЕНТРА КУЛЬТУРЫ "
            "приглашает вместе встретить новогодние праздники. 🎭❄️ Искромётный музыкальный "
            "спектакль для всей семьи ответит на очень важный вопрос. ☃️😊 ✨Ждём вас с "
            "нетерпением 22 ДЕКАБРЯ В 19:00!! ✨ По адресу: г. Жлобин, ул. Первомайская, 65.")
    best = extract.best_title_from_text(desc)
    assert best and "Ждём вас" not in best and ("ТЕАТР" in best or "Искромётный" in best), best

    # 距离/坐标不能被当成日期
    from datetime import datetime as _dt
    assert dates.extract_datetimes(
        "ЗАБЕГ, ТАЙМИНГИ … Pro (2.3 км) … Ultra (4.6 км) … Координаты 55.639571, 27.023452",
        _dt(2026, 12, 18, 10, 0)) == []


def test_infos_and_fallback():
    from datetime import datetime as _dt
    import json
    infos = [
        {"title": "В свежем номере газеты", "description": "", "category": "road"},
        {"title": "Польша откроет ещё один пункт пропуска на границе с Беларусью",
         "description": "С 1 января через переход Кузница — Брузги снова смогут ездить автобусы и грузовики.",
         "category": "checks"},
        {"title": "Внимание, сегодня перекроют трассу Р-23 между Слуцком и Солигорском.",
         "description": "Как информирует ГАИ Минской области, с 12:00 до 12:30 движение будет закрыто.",
         "category": "checks"},
        {"title": "Ограничение движения", "description": "", "category": "road"},
    ]
    kept, dropped, fixed = clean_infos(infos, _dt(2026, 12, 18, 3, 0))
    assert len(dropped) == 1 and len(kept) == 3, (len(kept), len(dropped))
    cats = {k["title"]: k["category"] for k in kept}
    assert cats["Польша откроет ещё один пункт пропуска на границе с Беларусью"] == "law"
    assert cats["С 12:00 до 12:30 ограничат движение транспорта"] == "road"
    assert "Ограничение движения" in cats

    cfg = json.load(open(ROOT + "/config/config.json", encoding="utf-8"))
    by = {s["id"]: s for s in cfg["sources"]}
    for sid, url in [("puppet-minsk", "https://ticketpro.by/ru/venues/belorusskij-gosudarstvennyj-teatr-kukol"),
                     ("bgmteatr-by", "https://ticketpro.by/ru/venues/belorusskij-gosudarstvennyj-molodezhnyj-teatr")]:
        fb = by[sid].get("fallback") or {}
        assert fb.get("source") == "ticketpro" and fb.get("url") == url, (sid, fb)


def test_title_and_info_cleanup():
    from datetime import datetime as _dt
    # --- 活动标题 ---
    assert improve_event_title(
        "Приглашаем вас на премьеру музыкальной сказки «Аладдин» с 18 декабря по 7 января!",
        "«Аладдин» возрастной ценз: 6+ ...", "Могилёв") == "Премьера музыкальной сказки «Аладдин»"
    assert improve_event_title(
        "Огромные весы до конца недели переехали к «Экватору» В субботу здесь пройдёт фестиваль «Дары осени…",
        "⚖️ Огромные весы до конца недели переехали к «Экватору» В субботу здесь пройдёт фестиваль «Дары осени». 💫",
        "Брест") == "Фестиваль «Дары осени»"
    assert improve_event_title(
        "Кобрин, эти выходные будут жаркими! 🔥🖤💛",
        "18 и 19 декабря в PHOENIX — большая дискотека! За пультом два диджея.", "Кобрин") == "Большая дискотека в PHOENIX"
    assert improve_event_title(
        "Вы просили? - Мы услышали! Молодёжная новогодняя дискотека ждёт тебя! 🎉",
        "", "Жлобин") == "Молодёжная новогодняя дискотека"
    assert improve_event_title(
        "У Ледового дворца завтра пройдёт новогодний праздник «Снег! Лёд! Новый год!»",
        "", "Витебск") == "Новогодний праздник «Снег! Лёд! Новый год!»"
    assert improve_event_title(
        "В областных центрах страны уже зажгли главные ёлки, а в Бресте праздник ещё впереди Напоминаем, 19 д…",
        "🎄 В областных центрах страны уже зажгли главные ёлки, а в Бресте праздник ещё впереди "
        "Напоминаем, 19 декабря в 17:00 на площади Ленина засияет 24-метровая красавица", "Брест") == "Открытие главной ёлки в Бресте"
    assert improve_event_title(
        "На выходные — в Простоквашино. Из Гродно уезжать не придётся 🐾",
        "В эту субботу, 19 декабря, в mooon в ТРК Triniti устроят семейный новогодний праздник.",
        "Гродно") == "Семейный новогодний праздник в mooon"
    # 短剧名/正常标题不被改写
    assert improve_event_title("Аладдин", "«Аладдин» возрастной ценз: 6+ ... Приглашаем вас на премьеру...", "Могилёв") == "Аладдин"
    assert improve_event_title("«ВЕЧНО ЭТА 345-я!» - 18 декабря, 11:00, 14:00", "", "Могилёв") == "«ВЕЧНО ЭТА 345-я!»"

    # --- 信息标题 ---
    assert improve_info_title(
        "1️⃣4️⃣.1️⃣2️⃣.2️⃣0️⃣2️⃣6️⃣",
        "1️⃣4️⃣.1️⃣2️⃣.2️⃣0️⃣2️⃣6️⃣ С 0️⃣9️⃣.0️⃣0️⃣ ДО 1️⃣7️⃣.0️⃣0️⃣ будет отсутствовать водоснабжение🚰 Г. Слуцк ул. Козинцева",
        "Слуцк", "2026-12-13T10:00:00+03:00") == "Слуцк: 14.12.2026 с 09:00 до 17:00 не будет воды"
    assert improve_info_title(
        "Торжественное открытие главной ёлки",
        "Торжественное открытие главной ёлки ✅К СВЕДЕНИЮ ПАССАЖИРОВ!!! В связи с проведением мероприятий, "
        "посвященных открытию Главной новогодней ёлки, и закрытием для движения пл. Ленина15 декабря 2026года "
        "с 15:00 до 21:00 движение общественного транспорта",
        "Мозырь", "2026-12-11T10:00:00+03:00") == "Мозырь: 15 декабря с 15:00 до 21:00 ограничат движение транспорта"
    assert improve_info_title(
        "‼️Внимание | Оранжевый уровень",
        "‼️Внимание | Оранжевый уровень Когда: 9 декабря (среда) Где: во многих районах "
        "Что ожидается: на дорогах гололедица", "Жлобин", "2026-12-09T10:00:00+03:00") == \
        "Жлобин: 9 декабря ожидается гололедица (оранжевый уровень)"
    assert improve_info_title(
        "Минус одна головная боль для водителей и всех, кто вечно забывает про сроки документов!",
        "Минус одна головная боль для водителей и всех, кто вечно забывает про сроки документов! "
        "В Беларуси заработала единая система электронных уведомлений «Е-Вестка».",
        "Лида", "2026-12-11T10:00:00+03:00") == "В Беларуси заработала единая система электронных уведомлений «Е-Вестка»."
    assert improve_info_title(
        "В Лиде начинаются праздничные мероприятия",
        "В Лиде начинаются праздничные мероприятия — 15 декабря центр города частично станет пешеходным, "
        "а транспорт пойдет в объезд! 1️⃣ Перекрытие улиц для авто: — с 15:30 до 18:00",
        "Лида", "2026-12-11T10:00:00+03:00") == "Лида: 15 декабря с 15:30 до 18:00 ограничат движение транспорта"

    # --- 清理：住房 Q&A/个案/常规执勤/旧警报/旧法律 ---
    infos = [
        {"title": "В ЖКХ разъяснили, можно ли украшать подъезд к Новому году",
         "description": "В ЖКХ разъяснили, можно ли украшать подъезд к Новому году",
         "category": "checks", "posted_at": "2026-12-16T10:00:00+03:00"},
        {"title": "Борисовчанина оштрафовали за дрифт на парковке",
         "description": "Борисовчанина оштрафовали за дрифт на парковке В чат-бот МВД поступило сообщение",
         "category": "checks", "posted_at": "2026-12-13T10:00:00+03:00"},
        {"title": "У белоруса на границе изъяли книгу возрастом больше 380 лет — её оценили в 26 тысяч рублей",
         "description": "У белоруса на границе изъяли книгу — её оценили в 26 тысяч рублей",
         "category": "checks", "posted_at": "2026-11-28T10:00:00+03:00"},
        {"title": "В Барановичском районе сотрудники ГАИ несут службу в усиленном режиме👮",
         "description": "В Барановичском районе сотрудники ГАИ несут службу в усиленном режиме",
         "category": "checks", "posted_at": "2026-12-07T10:00:00+03:00"},
        {"title": "Завтра, 16 декабря, в Слуцком районе пройдет проверка системы оповещения с включением сирен",
         "description": "Завтра, 16 декабря, в Слуцком районе пройдет проверка системы оповещения с включением сирен",
         "category": "checks", "posted_at": "2026-12-15T10:00:00+03:00"},
        {"title": "С 25 декабря по всей стране запретят ловить налима",
         "description": "С 25 декабря по всей стране запретят ловить налима. За нарушение грозит штраф.",
         "category": "law", "posted_at": "2026-12-17T10:00:00+03:00"},
        {"title": "Указ о важных изменениях в правилах",
         "description": "Указ о важных изменениях в правилах вступает в силу с 1 января 2027 года",
         "category": "law", "posted_at": "2026-11-01T10:00:00+03:00"},
        {"title": "На время праздников ограничат движение на Ленина и Гаврилова. Участок будет закрыт 19 декабря.",
         "description": "На время праздников ограничат движение на Ленина и Гаврилова. Участок будет закрыт 19 декабря.",
         "category": "road", "posted_at": "2026-12-05T10:00:00+03:00"},
    ]
    kept, dropped, _fixed = clean_infos(infos, _dt(2026, 12, 18, 3, 0))
    titles = [k["title"] for k in kept]
    assert len(kept) == 1, titles
    assert "С 25 декабря по всей стране запретят ловить налима" in titles
    assert len(dropped) == 7


def test_assets_seo_modal():
    import json
    from src import build_site
    cfg = json.load(open(ROOT + "/config/config.json", encoding="utf-8"))
    assert cfg["settings"].get("public_url") == "https://byhd1.github.io/e/"
    by = {s["id"]: s for s in cfg["sources"]}
    md = by["mdrama-by"]
    assert md.get("fallback", {}).get("source") == "mdrama-alt"
    assert by["mdrama-alt"].get("enabled") is False
    assert sum(1 for s in cfg["sources"] if s.get("enabled", True)) == 38

    ad = ROOT + "/src/assets"
    for f in ("favicon.svg", "og-image.png", "apple-touch-icon.png", "icon-192.png",
              "icon-512.png", "manifest.webmanifest", "robots.txt", "sitemap.xml"):
        p = os.path.join(ad, f)
        assert os.path.isfile(p) and os.path.getsize(p) > 20, f

    tpl = open(ROOT + "/src/template.html", encoding="utf-8").read()
    for k in ('id="evOverlay"', 'id="quickChips"', 'id="nyBanner"', "__PUBLIC_URL__",
              "__JSONLD__", "function buildICS", "function openEventModal", "renderEventModal"):
        assert k in tpl, k
    assert "__EVENT_DETAILS__" not in tpl
    for k in ("openSource", "addToCalendar", "shareEvent", "eventLinkCopied", "collectionNewYear",
              "weekendChip", "nyBannerSub", "seeCollection", "mapLabel", "close"):
        assert (k + ":") in tpl, k

    ld = build_site._build_jsonld([
        {"id": "abc123", "t": "Тест", "d": "2026-12-20", "sd": "2026-12-20", "e": "2026-12-20",
         "tm": "19:00", "v": "Дворец", "a": "ул. Ленина, 1", "c": "Минск",
         "u": "https://example.com/e", "ds": "Описание", "f": 0},
        {"id": "def456", "t": "Бесплатно", "d": "2026-12-21", "sd": "", "e": "", "tm": "",
         "v": "", "a": "", "c": "Гомель", "u": "", "ds": "", "f": 1},
    ], cfg["settings"], "https://byhd1.github.io/e/", "2026-12-18")
    assert ld["@context"] == "https://schema.org"
    assert [g["@type"] for g in ld["@graph"]] == ["WebSite", "ItemList"]
    items = ld["@graph"][1]["itemListElement"]
    assert len(items) == 2 and items[0]["item"]["startDate"] == "2026-12-20T19:00"
    assert items[1]["item"]["offers"]["price"] == "0"
    assert items[1]["item"]["url"].startswith("https://byhd1.github.io/e/?event=def456")

    gs = open(ROOT + "/tools/github_setup.py", encoding="utf-8").read()
    assert '".png"' in gs and "assets" in gs
    # 弹窗/发现/分享的 CDP 回归脚本与资源说明
    assert os.path.isfile(ROOT + "/tests/_cdp_r4_discovery_modal_test.js")


if __name__ == "__main__":
    test_long_merge()
    test_titles_similar()
    test_city_adjectives()
    test_venue_addresses()
    test_url_merge()
    test_url_category_and_title()
    test_pipeline_helpers()
    test_infos_and_fallback()
    test_title_and_info_cleanup()
    test_assets_seo_modal()
    print("去重/城市/场馆地址/分类URL/采集规则/法规清理/来源兜底/标题清理/资源与SEO测试通过：10 组用例")

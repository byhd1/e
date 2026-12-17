# -*- coding: utf-8 -*-
"""去重 / 城市形容词 / 场馆地址 回归测试。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import dates, extract, venue_addresses as va  # noqa: E402
from src.pipeline import (  # noqa: E402
    _title_rank, _titles_similar, clean_infos, merge_long_range_dupes,
    merge_same_url_dupes, title_invalid_reason, venue_city,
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
    # 日期型标题识别
    for t in ("19 декабря 2026 — 4 января 2027 года", "25-30 декабря 2026 года", "С 15 по 17 января 2027 года"):
        assert extract._title_is_date_only(t), t
    for t in ("МОЗЫРЬ ПРИМЕТ БОЛЬШУЮ БОРЬБУ!", "Расписание: 26 декабря в 17:30",
              "Во внутреннем дворике Ратуши состоятся новогодние кинопоказы"):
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
    assert cats["Внимание, сегодня перекроют трассу Р-23 между Слуцком и Солигорском."] == "road"
    assert "Ограничение движения" in cats

    cfg = json.load(open(ROOT + "/config/config.json", encoding="utf-8"))
    by = {s["id"]: s for s in cfg["sources"]}
    for sid, url in [("puppet-minsk", "https://ticketpro.by/ru/venues/belorusskij-gosudarstvennyj-teatr-kukol"),
                     ("bgmteatr-by", "https://ticketpro.by/ru/venues/belorusskij-gosudarstvennyj-molodezhnyj-teatr")]:
        fb = by[sid].get("fallback") or {}
        assert fb.get("source") == "ticketpro" and fb.get("url") == url, (sid, fb)


if __name__ == "__main__":
    test_long_merge()
    test_titles_similar()
    test_city_adjectives()
    test_venue_addresses()
    test_url_merge()
    test_url_category_and_title()
    test_pipeline_helpers()
    test_infos_and_fallback()
    print("去重/城市/场馆地址/分类URL/采集规则/法规清理/来源兜底测试通过：8 组用例")

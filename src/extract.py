# -*- coding: utf-8 -*-
"""从原始抓取结果中判定"是不是活动"，并归一化成统一事件结构。

Telegram 新闻频道最大的噪声来源：里面有大量非活动新闻（事故、天气、物价…），
所以先做关键词打分判定，再抽日期时间场馆地址。
"""
import re
import unicodedata

from . import dates, util

# 活动类型关键词表
CATEGORY_WORDS = [
    ("concert", ["концерт", "выступ", "оркестр", "ансамбл", "солист", "вокал",
                 "песн", "музыкальн", "симфони", "джаз", "рок-", "фестиваль бард",
                 "филармони", "concert", "хит", "плейлист", "живой музык",
                 "живую музык", "живая музык"]),
    ("theater", ["спектакл", "постановк", "премьер", "театр", "драм", "актёр",
                 "актер", "сценическ", "мюзикл", "балет", "опер"]),
    ("exhibition", ["выставк", "экспозиц", "вернисаж", "картин", "фотовыставк",
                    "инсталляц", "музейн", "автовыставк", "автошоу", "мотошоу"]),
    ("festival", ["фестивал", "биеннале", "праздник", "карнавал", "шествие",
                  "парад", "гуляни", "декораци", "автопробег", "автокарнавал",
                  "автопарад"]),
    ("fair", ["ярмарк", "маркет", "распродаж", "гастрономическ", "фримаркет",
              "буккроссинг", "базар"]),
    ("cinema", ["кинопоказ", "показ фильма", "премьера фильма", "кинолектор",
                "кинозал", "документальн"]),
    ("excursion", ["экскурси", "прогулк", "обзорн", "тур выходного дня"]),
    ("masterclass", ["мастер-класс", "мастер класс", "лекц", "семинар",
                     "семінар", "воркшоп", "тренинг", "заняти", "круглы стол",
                     "круглый стол", "круглы\u0301 стол"]),
    ("kids", ["для детей", "детск", "утренник", "ёлка", "елка", "малыш",
              "сказк", "игров"]),
    ("sport", ["турнир", "соревнован", "матч", "забег", "чемпионат", "спартакиад",
               "хокке", "коньк", "катан", "фигурн", "биатлон", "лыж", "футбол",
               "волейбол", "баскетбол", "плаван", "борьб", "фехтован", "теннис",
               "шахмат", "бокс", "дзюдо", "легкоатлет", "автогонк",
               "драг-рейс", "ралли", "мотокросс", "картинг"]),
    ("party", ["вечеринк", "дискотек", " dj", "пати", "танцпол", "танцев",
               "танц", "батл"]),
    ("standup", ["стендап", "stand-up", "stand up", "юморин", "комик"]),
    ("quiz", ["квиз", "викторин", "интеллектуальн"]),
    ("show", ["шоу", "цирк", "мюзикл"]),
    ("meeting", ["встреч", "презентац", "автограф", "творческий вечер", "поэтическ", "форум"]),
]

# 新闻综述/全国性活动/多活动 афиша 汇总：不是单个可参加活动
NEWS_DIGEST_RE = re.compile(
    r"(?:откроют|открыли|зажгли)\s+(?:более\s+)?\d+\s+[^.]{0,40}"
    r"(?:ярмарок|базаров|ёлочн|ёлок)|"
    r"(?:ярмарок|базаров)\s+и\s+\d+\s+ёлочн|"
    r"(?:стартует|пройд[её]т|проводится)\s+в\s+Беларуси|"
    r"по\s+всей\s+стране|"
    r"афиша\s+праздничн\w*|программа\s+праздничн\w*|"
    r"расписание\s+праздничн\w*", re.I)

# 明显不是活动的新词语境
NEGATIVE_WORDS = [
    "дтп", "погиб", "пострадал", "задержан", "милици", "прокуратур", "спасател",
    "пожар", "авари", "тариф", "жкх", "ремонт дорог", "погод", "курс доллар",
    "санкци", "выбор", "назначен", "уволен", "банкрот", "уголовн", "штраф",
    "эпидем", "ковид", "орви", "грипп", "гололёд", "снегопад", "пробки",
    "дефицит", "подорожал", "подешевел", "кредит", "субсиди", "перепись",
    "налог", "шторм", "ветер", "заморозк", "урожай", "безработиц",
]

JUNK_PHRASES = [
    "подписывайтесь", "подписаться", "подписывайся", "присоединяйтесь",
    "реклама", "рекламодател", "по вопросам рекламы", "читайте также",
    "смотрите также", "больше новостей", "наш канал", "наш чат",
    "достоверно", "источник:", "источник :", "перейти на сайт",
]

# 过去时报道（"прошёл/состоялась/победил"）不是"即将发生的活动"
PAST_REPORT_RE = re.compile(
    r"(прош[её]л|прошла|прошли|прошло|состоял(ся|ась|ось|ись)|отгремел|"
    r"завершил|завершилась|подвели\s+итог|побывал|посетил|"
    r"сразил|победил|завоевал|одержал|выиграл|проиграл|"
    r"встретил(ся|ась|ись)|подвел\w*\s+итог|провел|провёл|провели|выступил|"
    r"наградил|обсудил|подписал|вручил|открыл[аи]?\s|"
    r"стал[аи]?\s+(?:победител|призёр|призер|лучш)|"
    r"итоги|результаты|награжден|награждён)", re.I)

# 政务/外交/官方新闻：不是普通人能参加的活动，必须过滤掉
OFFICIAL_NEWS_RE = re.compile(
    r"(официальн\w*\s+визит|с\s+официальным\s+визитом|госвизит|"
    r"делегаци|президент|премьер[-\s]?министр|министр\w*|"
    r"правительств\w*|парламент|совет\s+министров|сенат|"
    r"указ\w*|декрет\w*|постановлени|назначен\w*|отставк\w*|"
    r"выборы|выборов|референдум|съезд|пленум|прокуратур\w*|"
    r"милици\w*|следственн\w+\s+комитет|приговор|награжден\w*|"
    r"подписал\w*\s+(?:указ|соглашени|документ)|направил(?:ся|ась)|"
    r"возглавил\w*|официальн\w*\s+мероприят)", re.I)

# 政务会议/行政公告：不是面向公众的活动
OFFICIAL_MEETING_RE = re.compile(
    r"(всебелорусск\w*\s+народн\w*\s+собрани|народн\w*\s+собрани|"
    r"заседан\w*[^.]{0,60}(?:исполнительн\w*\s+комитет|областн\w*\s+совет|"
    r"районн\w*\s+совет|городск\w*\s+совет|сельск\w*\s+совет|"
    r"палат\w*\s+представител|совет\w*\s+республик|совет\w*\s+министр|"
    r"общественн\w*\s+совет|координационн\w*\s+совет)|"
    r"исполнительн\w*\s+комитет\w*[^.]{0,40}заседан|"
    r"прямая\s+телефонная\s+линия|"
    r"делегат\w*[^.]{0,60}(?:всебелорусск|народн\w*\s+собрани|съезд|форум)|"
    r"единый\s+день\s+голосован|"
    r"выборы\s+депутат|"
    r"сесси\w*\s+(?:совет|палат))", re.I)

# —— 「重要信息」板块（不是活动）：法规、交规、封路、检查 ——
INFO_RULES = [
    ("law", re.compile(
        r"(нов\w+\s+закон|закон\w*\s+(?:вступ|принят|измен)|вступает\s+в\s+силу|"
        r"вступил\w*\s+в\s+силу|указ\w*|декрет\w*|постановлени\w*|кодекс\w*|"
        r"изменени\w*\s+в\s+закон|запрет\w*|разрешени\w*|ответственност\w*|"
        r"норматив\w*|законопроект\w*)", re.I)),
    ("traffic", re.compile(
        r"(\bПДД\b|правил\w*\s+(?:дорожного\s+движени|езды|движени)|"
        r"дорожн\w+\s+знак|разметк|пешеход\w*\s+переход|переход\w*\s+дорог|"
        r"зебр|светофор|скоростн\w*\s+режим|обгон|электросамокат|самокат|"
        r"\bСИМ\b|мопед|мотоцикл|велосипедист|фликер|светоотража|"
        r"детск\w*\s+кресл|ремень\w*\s+безопасност|камер\w*\s+фиксац|"
        r"фиксац\w*\s+скорост|радар|перекр[её]ст|маневр)", re.I)),
    ("road", re.compile(
        r"(перекро\w*\s+(?:участок|движени|улиц|дорог|проезд|трасс|мост)|"
        r"перекрыт\w*|огранич\w*\s+(?:движени|проезд|парковк)|"
        r"запрещ\w*\s+(?:движени|проезд|парковк)|будет\s+закрыт\w*|"
        r"закрыт\w*\s+(?:улиц|дорог|движени|участок|трасс|мост)|ремонт\w*\s+дорог|дорожн\w+\s+работ|"
        r"объезд|движение\s+(?:ограничат|перекроют|закроют))", re.I)),
    ("checks", re.compile(
        r"(\bГАИ\b|\bГИБДД\b|инспектор\w*|патрул\w*|рейд\w*|"
        r"проверк\w*\s+(?:водител|шин|автомоб|документ|техосмотр)|"
        r"эвакуирова\w*|техосмотр\w*|зимн\w+\s+шин|шины|трезвост|алкогол|"
        r"остановк\w*\s+(?:транспорт|автомоб)|стоянк\w*\s+(?:запрещ|наруш)|"
        r"парковк\w*\s+(?:наруш|запрещ)|штраф\w*\s+за)", re.I))]
# 需要带"新规/时间节点"才算重要信息，避免普通新闻混进来
INFO_DATE_HINT = re.compile(
    r"(с\s+\d{1,2}\s+(?:январ|феврал|март|апрел|ма[йя]|июн|июл|август|сентябр|октябр|ноябр|декабр)|"
    r"с\s+\d{4}\s+года|с\s+начала\s+\d{4}|в\s+этом\s+году|в\s+следующем\s+году|"
    r"вступает|вступил|введут|введут\s+с|будет\s+действовать|начнут\s+действовать)", re.I)
INFO_STRONG = re.compile(
    r"(вступ\w*\s+в\s+силу|ввод\w*|введ\w*|запрет\w*|разреш\w*|изменени\w*|"
    r"обязан\w*|перекро\w*|огранич\w*|провер\w*|рейд\w*|контрол\w*|"
    r"нов\w+\s+правил\w*|норм\w+)", re.I)
# 必须是"预告型/即将生效"的官方信息（而不是某起具体案件/事件报道）
INFO_FUTURE = re.compile(
    r"(вступ\w*\s+в\s+силу|вступит|введут|введёт|введут|вводят|перекроют|"
    r"ограничат|запретят|разрешат|обяжут|можно будет|будут проверять|"
    r"начнут\s+(?:действовать|проверять|работать)|"
    r"с\s+\d{1,2}\s+(?:январ|феврал|март|апрел|ма[йя]|июн|июл|август|сентябр|октябр|ноябр|декабр)|"
    r"с\s+\d{4}\s+года|новые\s+правил|изменения\s+в|"
    r"планируют|готовят|могут\s+(?:разрешить|запретить)|обнов\w+\s+порядок|"
    r"будут\s+(?:обязаны|проверять)|ждут\s+(?:усиленные\s+)?проверк)", re.I)
# 创业/商业推广类新闻：不算法律信息
INFO_BUSINESS_RE = re.compile(
    r"(предпринимател|бизнес|сво[её]\s+дело|начать\s+дело|самозанят|"
    r"стартап|грант|субсиди|бизнес-школ|бизнес-иде|"
    r"микрозайм|льготн\w*\s+кредит|бухгалтер)", re.I)
INFO_PROMO_RE = re.compile(
    r"(приглаша|внимани|семинар|тренинг|вебинар|консультац|"
    r"бесплатн|регистрируйтесь|записывайтесь|расскажем|объясним)", re.I)
# 交警执法类新闻（不要求"即将生效"的措辞）——必须是明确的交管/执法语境
INFO_ENFORCE_RE = re.compile(
    r"(\bГАИ\b|\bГИБДД\b|инспектор\w*|патрул\w*|рейд\w*|"
    r"\bПДД\b|пешеход\w*|зебр\w*|фликер\w*|светоотража\w*|"
    r"камер\w*\s+фиксац|фиксац\w*\s+скорост|радар\w*|"
    r"зимн\w*\s+шин|трезвост\w*|алкогол\w*\s+за\s+рулем|"
    r"эвакуац\w*|штраф\w*\s+за|детск\w*\s+кресл)", re.I)
# 严重事故类：出现这些词时，即使含"ГАИ/пешеход"也不当作执法新闻
INFO_SEVERE_RE = re.compile(
    r"(дтп|погиб|пострадал|травмирован|сбил|авари|столкновен|убил|ограб|пожар)", re.I)

# 法规/信息栏的新闻、个案、广告类误收（不是法规/路况/检查）
INFO_SPAM_RE = re.compile(
    r"(украсил\w*\s+машину|привлекл\w*\s+внимание\s+ГАИ|"
    r"лишил\w*\s+(?:\w+\s+){0,2}прав[^.]{0,60}(?:после|видео)|"
    r"оказали\s+помощь|обновил\w*\s+(?:рентген|кабинет|поликлиник|больниц|школ|детсад)|"
    r"что\s+будет\s+с\s+рубл|трейдер|экономик\w*\s+в\s+ближайш|"
    r"в\s+свежем\s+номере|читайте\s+в\s+номере|тепло\s+без\s+опасности|"
    r"завершил\w*\s+ремонт|авиакомпани|чартер\w*|белавиа|"
    r"(?:жалуют\w*[^.]{0,40}(?:холод|окочеч)|окочеч\w*)|"
    r"в\s+первый\s+зимний\s+день|проверил\w*\s+пешеход|"
    r"планируется\s+завершить|разработку\s+программного\s+обеспечения|"
    r"(?:жкх|мжкх)[^.]{0,80}(?:подъезд|ковр|украш)|выбиван\w*\s+ковр|украшать\s+подъезд|"
    r"доброе\s+утро|хотелось\s+бы\s+осветить|оштрафовал\w*\s+за|изъяли\s+книг|оценили\s+в\s+\d|"
    r"несут\s+службу\s+в\s+усиленном|работают\s+в\s+усиленном)", re.I)

INFO_BAD = re.compile(
    r"(дтп|погиб|пострадал|травмирован|авари|столкновени|задержан|ограблен|"
    r"лишил\w*\s+прав|оштрафован|наехал|наезд\w*\s+на\s+пешеход|сбил|украл|кража|мошенн|аферист|"
    r"военнопленн|"
    r"живодер|жесток|самогон|наркотик|пьян|нетрезв|промилле|пожар|"
    r"утонул|пропал|розыск|избил|спасли|обнаружил|выяснил|рассказал|"
    r"сообщил|сальмонелл|просрочк|отрубл|орудует|перевел\w*\s+(?:деньги|рубл)|"
    r"credit|обманул|умер|скончал|вирус|ковид|"
    r"общественн\w*\s+обсужден|публичн\w*\s+обсужден|"
    r"проект\w*\s+(?:постановлени|закона|указа|декрета)|законопроект|"
    r"скидк|розыгрыш|ч[её]рная\s+пятница|распродаж|подарк|магазин|маркетплейс|"
    r"конференц|состоял\w*|актов\w*\s+зал|кругл\w+\s+стол|семинар|"
    r"могут\s+(?:разрешить|запретить)|может\s+быть\s+разрешена|"
    r"планируют|готовят|законопроект|инициатив|предлагают|рассматрива\w*|"
    r"обсужда\w*|возможно\s+разреш|возможно\s+запрет|"
    r"погод\w*|зим\w*\s+погод|мороз|снегопад|гололед|гололёд|"
    r"взятк|осужден|приговорен|получил\w*\s+\d+.*(?:года|лет)|"
    r"доброе\s+утро|добрый\s+вечер|подписывайтесь|фото:|"
    r"курс\s+доллар|базовая\s+величина|звездопад|суперлуние|гороскоп)", re.I)
FUTURE_RE = re.compile(
    r"(состоится|состоятся|пройд[её]т|пройдут|приглаша|жд[её]м|билет|"
    r"анонсир|откроется|начн[её]тся|стартует|расписание|регистрация|"
    r"запись\s+на|открыт[ао]\s+запись)", re.I)
# 白俄罗斯境外举办的活动（"в Казани"、"в Москве"…）不算本日历的内容
FOREIGN_RE = re.compile(
    r"(в\s+казан|в\s+москв|в\s+петербург|в\s+росси|в\s+польш|в\s+литв|"
    r"в\s+латви|в\s+эстони|в\s+украин|в\s+германи|в\s+турци|в\s+дуба|"
    r"в\s+казахстан|в\s+армени|в\s+грузи|в\s+израил|в\s+кита|в\s+итали|"
    r"в\s+испани|в\s+франци|в\s+финлянд|в\s+швеци|в\s+норвеги)", re.I)
HASHTAG_RE = re.compile(r"#[\w\-]+")
URL_RE = re.compile(r"(?:https?://|t\.me/)\S+")
AGE_RE = re.compile(r"\s*\(?\b\d{1,2}\s*\+\)?\s*$")
EMOJI_LEAD_RE = re.compile(r"^[\s\u2600-\u27BF\uD83C-\uDBFF\uDC00-\uDFFF\u2B00-\u2BFF\u2190-\u21FF\uFE0F\u200D\u20E3]+")
DASH_SPLIT_RE = re.compile(r"\s+[—–-]\s+")


def _norm_low(text):
    return (text or "").lower().replace("ё", "е")


# URL 路径里的体裁线索（Ticketpro 等站点常用转写 slug，如 bilety-na-kontsert-...）
URL_CATEGORY_RULES = [
    ("standup", r"(stendap|stand-?up|komik)"),
    ("theater", r"(spektakl|balet|opera|teatr)"),
    ("kids", r"(skazk|detsk|dlya-detej|novogodnyaya-elka|utrennik)"),
    ("concert", r"(kontsert|concert|filarmoni|estrad|plejlist|pleylist|hity|hit-|muzyka)"),
    ("show", r"(tsirk|cirque|shou)"),
    ("exhibition", r"(vystavk|vystav|exhibition)"),
    ("festival", r"(festival)"),
    ("fair", r"(yarmark|fair|market)"),
    ("cinema", r"(kinopokaz|kino|film)"),
    ("sport", r"(chempionat|turnir|match|hokkej|futbol|zabeg|sport)"),
    ("excursion", r"(ekskurs|progulk)"),
    ("masterclass", r"(master-klass|lekci|seminar|trening)"),
    ("quiz", r"(kviz|viktorin)"),
    ("party", r"(vecherink|disko|pati)"),
]


def category_from_url(url):
    """从活动 URL 的 slug 推断类别（无把握时返回 None）。"""
    u = (url or "").lower()
    if not u:
        return None
    path = re.sub(r"^https?://[^/]+", "", u)
    path = path.split("?")[0]
    for cat, pat in URL_CATEGORY_RULES:
        if re.search(pat, path):
            return cat
    return None


def _title_is_date_only(t):
    """标题是否只是日期/时间（如“19 декабря 2026 — 4 января 2027 года”）。"""
    s = (t or "").strip()
    if not s:
        return True
    if len(s) > 70:
        return False
    # 必须包含月份/日期/时间，避免把短剧名（"Аладдин"/"Хам"）误判为纯日期标题
    if not re.search(r"(?i)(январ|феврал|март|апрел|ма[йя]|июн|июл|август|сентябр|"
                     r"октябр|ноябр|декабр|\d{1,2}[./]\d{1,2}|\d{1,2}:\d{2})", s):
        return False
    rest = re.sub(r"(?i)(январ\w*|феврал\w*|март\w*|апрел\w*|ма[йя]\w*|июн\w*|"
                  r"июл\w*|август\w*|сентябр\w*|октябр\w*|ноябр\w*|декабр\w*|"
                  r"год\w*|г\.)", " ", s)
    rest = re.sub(r"[\d\s.,:;—–\-–/()«»\"']+", " ", rest)
    rest = re.sub(r"(?i)\b(с|по|до|и|во|в|на)\b", " ", rest)
    letters = re.findall(r"[А-Яа-яЁёA-Za-z]", rest)
    return len(letters) < 8


def detect_category(text):
    low = _norm_low(text)
    scores = {}
    for cat, words in CATEGORY_WORDS:
        s = 0
        for w in words:
            try:
                if re.search(r"(?<![а-яёa-z0-9])" + re.escape(w), low):
                    s += 1
            except re.error:
                if w in low:
                    s += 1
        if s:
            scores[cat] = s
    if not scores:
        return None, 0
    cat = max(scores, key=scores.get)
    return cat, scores[cat]


def detect_event_category(title, text="", venue=""):
    """活动分类：标题+正文优先，场馆只作兜底。"""
    cat, _ = detect_category(title or "")
    if not cat:
        cat, _ = detect_category(" ".join([title or "", text or ""]))
    # 视频/摄影/文艺作品征集竞赛（如"смотр-конкурс видеороликов"）不是音乐会/演出
    _low_all = _norm_low(" ".join([title or "", text or ""]))
    if (cat in ("concert", "theater", "show", "festival", "cinema", "party") or not cat) and re.search(
            r"(смотр-конкурс|конкурс\w*\s+(?:видеоролик|видео|фот|сочинен|чтец)|"
            r"видеоконкурс|фотоконкурс|конкурс\w*\s+на\s+90)", _low_all):
        cat = "other"
    if not cat and venue:
        _lv = venue.lower()
        if any(k in _lv for k in ("кинотеатр", "дом кино", "кинозал")):
            cat = "cinema"
        elif any(k in _lv for k in ("филармони", "эстрад", "концертн")):
            cat = "concert"
        elif "цирк" in _lv:
            cat = "show"
        elif any(k in _lv for k in ("музей", "галере")):
            cat = "exhibition"
        elif any(k in _lv for k in ("драмтеатр", "театр")):
            cat = "theater"
        else:
            cat, _ = detect_category(venue)
    if not cat:
        _blob = " ".join([title or "", text or ""])
        if re.search(r"((?<![а-яёa-z])ВИЧ(?![а-яёa-z])|гепатит|анализ\w*\s+на|обследован|вакцинац|"
                     r"диспансер|поликлиник|флюорограф|маммограф)", _blob, re.I):
            cat = "other"
    if cat == "concert" and re.search(r"(декораци|светов\w*\s+инсталляц|инсталляци)", title or "", re.I):
        cat = "festival"
    return cat


def negativity(text):
    low = _norm_low(text)
    return sum(1 for w in NEGATIVE_WORDS if w in low)


def is_junk(text):
    low = _norm_low(text)
    return any(p in low for p in JUNK_PHRASES)


# 商业/拍卖/促销类新闻：不是活动
SALE_NEWS_RE = re.compile(
    r"(выставил\w*\s+на\s+продажу|выставлен\w*\s+на\s+продажу|"
    r"прода[её]тся|продаются|с\s+молотка|аукцион\w*|приватизац\w*|"
    r"тендер\w*|госзакупк\w*|закупк\w*\s+(?:товар|услуг|работ)|дивиденд\w*|акци\w*\s+общества|"
    r"сделк\w*|инвестор\w*|бизнес-план|окупаемост)", re.I)


# 交通时刻表变更类新闻：不是活动
TRANSPORT_SCHEDULE_RE = re.compile(
    r"(расписани[а-яё]*|график[а-яё]*\s+движени|"
    r"маршрут[а-яё]*\s+(?:измен|продл|отмен)|"
    r"отмен[а-яё]*\s+(?:рейс|поезд|автобус)|"
    r"(?:рейс|поезд|автобус)[а-яё]*\s+(?:отмен|измен|перенес|продл))", re.I)

# 历史回顾类新闻（周年纪念报道）：不是活动
HISTORIC_NEWS_RE = re.compile(
    r"(исполнилось\s+\d+|исполняется\s+\d+|исполнится\s+\d+|"
    r"век\s+назад|(?:отметил\w*|отмечает)\s+\d+\s*(?:лет|год\w*))", re.I)

# 铁路票务/运力新闻：不是活动，归入法律法规
TRAIN_NEWS_RE = re.compile(
    r"(БЖД|Белорусск\w*\s+железн\w*\s+дорог\w*|железнодорожн\w*|поезд\w*)", re.I)
TRAIN_NEWS_HINT = re.compile(
    r"(билет\w*|нехватк\w*|дополнительн\w*\s+(?:поезд|вагон)\w*|"
    r"график\w*\s+движени|расписани\w*|спрос\w*|вагон\w*|назначил\w*)", re.I)
# 只有这些"新闻性"词才判定为铁路新闻（避免误伤火车主题的活动）
TRAIN_NEWS_STRONG = re.compile(
    r"(нехватк\w*|жалуются|дополнительн\w*\s+(?:поезд|вагон)\w*|"
    r"график\w*\s+движени|назначил\w*\s+более|увеличива\w*\s+количеств\w*\s+вагон)", re.I)

# 民防警报/系统测试公告：不是活动，归入执法检查
ALERT_TEST_RE = re.compile(
    r"(проверк\w*\s+(?:систем\w*\s+)?оповещени|"
    r"оповещени\w*\s+населени|электросирен|громкоговорящ\w*\s+связ|"
    r"сигнал\w*\s+«?внимание\s+всем|систем\w*\s+оповещени)", re.I)

# 新店/新场所开业类商业广告：不是活动
COMMERCIAL_OPEN_RE = re.compile(
    r"(?:открыл\w*|появил\w*|заработал\w*|запустил\w*)[^.]{0,80}?"
    r"(?:бар|ресторан|кафе|кофейн\w*|пиццери\w*|кальянн\w*|"
    r"магазин|салон|торгов\w*\s+центр|место\s+отдыха|зона\s+отдыха)", re.I)
COMMERCIAL_AD_RE = re.compile(
    r"(интерьер|дизайн|меню|кухн\w*|УНП|ООО|режим\s+работы|"
    r"ждём\s+вас|приходите|бронирован|кальян|танцпол|дегустац\w*|"
    r"торговые\s+ряды)", re.I)

# 汽车销售/车行促销广告：不是活动（真实车展/汽车活动除外）
AUTO_AD_RE = re.compile(
    r"(автоцентр\w*|автосалон\w*|автодилер\w*|официальн\w*\s+дилер\w*|"
    r"тест-драйв\w*|trade-?in|трейд-ин\w*|"
    r"первоначальн\w*\s+взнос|автокредит\w*|"
    r"покупк\w*\s+(?:нов\w*\s+)?(?:автомобил\w*|машин\w*|lada|лада)|"
    r"нов\w*\s+(?:lada|лада)|модельн\w*\s+ряд\w*|"
    r"зимние\s+шины\s+в\s+комплект|выгода\s+до\s+\d|ставк\w*\s+от\s+\d|"
    r"обменя\w*\s+(?:его|автомобил\w*|машин\w*)\s+по\s+программе)", re.I)
AUTO_EVENT_HINT_RE = re.compile(
    r"(автовыставк\w*|автошоу|автопробег\w*|автогонк\w*|драг-рейс\w*|ралли|"
    r"мотокросс\w*|картинг\w*|соревнован\w*|концерт\w*|фестивал\w*|"
    r"ярмарк\w*|встреч\w*\s+автоклуб\w*|автоклуб\w*\s+встреч\w*)", re.I)

# 企业（ООО/УНП 等）商业促销广告：不是活动
LEGAL_AD_RE = re.compile(
    r"(УНП\s*\d{6,}|ООО\s*[\"«„]|ОДО\s*[\"«„]|ЗАО\s*[\"«„]|"
    r"ИП\s+[А-ЯЁ][а-яё]+)", re.I)
COMMERCIAL_OFFER_RE = re.compile(
    r"(выгод\w*|скидк\w*|акци\w*|специальн\w*\s+предложени\w*|"
    r"trade-?in|трейд-ин\w*|рассрочк\w*|кредит\w*|первоначальн\w*\s+взнос|"
    r"покупк\w*|обменя\w*|подар\w*|розыгрыш\w*|жд[её]м\s+вас|звоните|"
    r"закажите|цена\s+от|ставк\w*\s+от|0%\s*первоначальн)", re.I)
COMMERCIAL_EVENT_GUARD_RE = re.compile(
    r"(приглаша\w*\s+на\s+|концерт\w*|спектакл\w*|выставк\w*|фестивал\w*|"
    r"ярмарк\w*|экскурси\w*|мастер-класс\w*|турнир\w*|матч\w*|чемпионат\w*|"
    r"показ\w*\s+фильм|премьер\w*|встреч\w*\s+(?:с|клуба|автоклуб)|"
    r"автовыставк\w*|автопробег\w*|соревнован\w*)", re.I)

# 招聘广告：不是活动（即使有"приглашает"也不放行）
JOB_AD_RE = re.compile(
    r"(приглаша\w*\s+на\s+работ|ваканси\w*|требу\w*\s+(?:на\s+)?работ|"
    r"комплектовщик|зарплат\w*|оклад\w*|собеседован\w*|трудоустро\w*|"
    r"резюме|работа\s+на\s+склад|сеть\s+магазинов\s+приглашает)", re.I)

# 公共交通新闻（票务/线路/票价/支付/时刻）：不是活动，归入法律法规
TRANSIT_NEWS_RE = re.compile(
    r"(общественн\w*\s+транспорт|городск\w*\s+транспорт|"
    r"талон\w*\s+на\s+проезд|проездн\w+|маршрутк\w*|"
    r"маршрут\w*\s+(?:измен|продл|отмен|закро|ввод|работ)|"
    r"перевозчик\w*|оплат\w*\s+проезда|проезд\w*\s+по\s+карт|"
    r"остановк\w*\s+(?:общественн|транспорт)|водител\w*\s+автобус)", re.I)

# 事故/灾害类新闻：不是活动
INCIDENT_NEWS_RE = re.compile(
    r"(провалил\w*[^.\n]{0,40}(?:под\s+л[её]д|в\s+вод)|утонул|под\s+л[её]д|"
    r"\bМЧС\b|спасател\w*|госпитализир\w*|травмирован|пострадал\w*|погиб\w*|"
    r"\bДТП\b|пожар\w*|столкновени|наехал|сбил\w*|авари\w*)", re.I)

# 车辆坠沟/翻车等交通事故报道：不是活动
VEHICLE_INCIDENT_RE = re.compile(
    r"(овраг\w*[^.\n]{0,60}(?:машин|автомобил|упал|падени|съехал)|"
    r"(?:машин|автомобил)\w*[^.\n]{0,60}(?:овраг|кювет|обрыв)|"
    r"кадры\s+падени|служебн\w*\s+машин|машин\w*\s+охраны|"
    r"падени\w*\s+(?:в|на))", re.I)

# 进行中的休闲活动（"уже можно покататься"）：无明确日期时按发帖日期兜底
ONGOING_ACTIVITY_RE = re.compile(
    r"(уже\s+можно|уже\s+открыт|уже\s+работает|работает\s+ежедневно|"
    r"открыт\w*\s+ежедневно|можно\s+покататься)", re.I)
ACTIVITY_WORD_RE = re.compile(
    r"(катани|лыж|каток|прокат|трасс|бассейн|экскурс|выставк|музей|"
    r"парк|аттракцион|ледов)", re.I)

# 教育/假期类新闻：不是活动
EDUCATION_NEWS_RE = re.compile(
    r"(каникул\w*|школьник\w*|учащихся|Минобразования|Минприроды|"
    r"учебн\w*\s+(?:год|неделя|четверть))", re.I)
EDUCATION_NEWS_HINT = re.compile(
    r"(начн\w+|продл\w+|когда|сколько|дней|даты|расписани|первая\s+учебная)", re.I)

# 硬广（返现/折扣/会员卡/促销）：即使文中出现"праздник"也不算活动
HARD_AD_RE = re.compile(
    r"(кэшб[еэ]к|суперкэшб|промокод|скидк\w*|распродаж\w*|акци\w*|"
    r"бонус\w*|сертификат\w*|розыгрыш\w*|приз\w*)", re.I)
AD_CONTEXT_RE = re.compile(
    r"(магазин|сет[ьи]\s|покуп\w*|товар\w*|карт[аы]|приложени\w*|"
    r"сч[её]т|каталог|супермаркет|гипермаркет|торгов\w*\s+центр|"
    r"ТРЦ|ТРК|молл|универмаг|ЦУМ)", re.I)
ORGANIZER_RE = re.compile(
    r"(приглаша|концерт|спектакл|выставк|ярмарк|фестивал|экскурси|"
    r"мастер-класс|показ|премьер|турнир|матч|чемпионат|квиз|вечеринк)", re.I)
# 体育比赛结果报道：不是活动
SPORT_RESULT_RE = re.compile(
    r"(одержал\w*\s+(?:победу|верх)|одолел\w*|победил\w*|вышел\w*\s+в\s+финал|"
    r"вышла\w*\s+в\s+финал|завоевал\w*|стал\w*\s+победител\w*|"
    r"проиграл\w*|уступил\w*|прошл\w*\s+в\s+полуфинал|"
    r"занял\w*\s+\d+\s+место)", re.I)
SPORT_CONTEXT_RE = re.compile(
    r"(чемпионат|финал|полуфинал|турнир|кубок|матч|соревнован|"
    r"борьб|футбол|хокке|волейбол|баскетбол|теннис|бокс|дзюдо|"
    r"легкоатлет|забег|первенств)", re.I)

# 个人新闻/故事（"рассказала/поделилась/соцсети"）不是活动
NEWS_STORY_RE = re.compile(
    r"(рассказал\w*|поделил\w*|соцсет\w*|восторг\w*|комментари\w*|"
    r"подписчик\w*|вирусн\w*|растрогал\w*|удивил\w*|"
    r"(?:эта\s+)?истори\w*\s+(?:о|про)\b|"
    r"threads|инстаграм|тикток|tiktok)", re.I)

# 交通行政公告（票价上涨/系统升级/站点维修/时刻调整）：不是活动
TRANSPORT_ADMIN_RE = re.compile(
    r"(подорожа\w*[^.\n]{0,90}?(?:маршрутк|проезд|билет|тариф|поездк)|"
    r"(?:маршрутк|проезд|билет|тариф|поездк)\w*[^.\n]{0,90}?подорожа\w*|"
    r"стоимость\s+проезда|оплат\w*\s+проезда|проезд\w*\s+по\s+карт|"
    r"единую\s+систем\w*\s+оплат|систем\w*\s+оплаты\s+проезда|"
    r"внедр\w*\s+оплат|тариф\w*\s+на\s+проезд|"
    r"минтранс|министерств\w*\s+транспорт|ремонтн\w*\s+работ\w*|"
    r"изменени\w*\s+(?:в\s+)?расписани|пассажир\w*\s+станц|"
    r"закрыт\w*\s+(?:станц|платформ)|не\s+будет\s+останавливаться)", re.I)

# 交通管制/封路通知：不是活动，归入"封路路况"
ROAD_RESTRICTION_RE = re.compile(
    r"(?:огранич\w*|запрет\w*|запрещ\w*)\s+(?:движени|проезд|парковк)|"
    r"(?:перекро\w*|перекрыт\w*|закро\w*)\s+(?:участок|движени|улиц|дорог|проезд|трасс|мост|переезд|путепровод)|"
    r"движение\s+(?:ограничат|перекроют|закроют)|"
    r"будет\s+закрыт\w*[^.]{0,40}(?:улиц|участок|движени|проезд)|"
    r"временн\w*\s+(?:запрещ|ограничен)\w*[^.\n]{0,60}движени|"
    r"ограничени\w*\s+проезд|закрыт\w*\s+движени|"
    r"ограничение\s+движения\s+транспортн", re.I)

# 公用事业/机构营业时间调整公告：不是活动，也不是法规信息
UTILITY_SCHEDULE_RE = re.compile(
    r"(сообща\w*\s+о\s+режиме\s+(?:рабочего\s+времени|работы)|"
    r"режим\w*\s+рабочего\s+времени|"
    r"(?:график|режим)\w*\s+работ\w*\s+(?:в|на)\s+(?:праздничн|новогодн|выходн)|"
    r"при[её]м\s+граждан\s+в\s+(?:праздничн|новогодн)|"
    r"расч[её]тно-кассов\w*\s+центр[^.\n]{0,160}?(?:режим|график|рабоч\w*\s+врем))", re.I)

# 促销/招聘/票价变动类新闻：不是活动
PROMO_NEWS_RE = re.compile(
    r"(скидк\w*|распродаж\w*|магазин\w*|купи\w*|подарок|дарит|розыгрыш|"
    r"сертификат\w*|приложени\w*|кэшбэк|бонус\w*|акци\w*\s+в|"
    r"ваканси\w*|приглашает\s+на\s+работу|требуются|зарплат\w*|"
    r"подорожа\w*\s+проезд|проезд\w*\s+подорожа|талоны\s+на\s+проезд)", re.I)

# 城市建设/规划类新闻：一律不算活动
URBAN_NEWS_RE = re.compile(
    r"(постро[а-яё]*|строительств[а-яё]*|застройк[а-яё]*|застройщик[а-яё]*|"
    r"микрорайон[а-яё]*|генплан[а-яё]*|проект[а-яё]*\s+планировк|"
    r"публичн[а-яё]*\s+обсужден|общественн[а-яё]*\s+обсужден|"
    r"обсуждени[а-яё]*\s+проект|квартир[а-яё]*|"
    r"жил(ой|ые|ых)\s+дом|многоэтаж[а-яё]*|"
    r"снос[а-яё]*|демонтаж[а-яё]*|благоустро[а-яё]*|"
    r"капитальн[а-яё]*\s+ремонт|капремонт)", re.I)
# 市政/基础设施维修新闻（有活动提示词时放行，如"после ремонта открытие выставки"）
INFRA_NEWS_RE = re.compile(
    r"(ремонт[а-яё]*\s+(дорог|улиц|мост|школ|дом)|"
    r"водопровод|теплосет|котельн|электросет|"
    r"отключени[а-яё]*\s+(воды|света|тепла|газа))", re.I)
EVENT_HINT_RE = re.compile(
    r"(приглаша|концерт|спектакл|выставк|фестивал|ярмарк|экскурси|"
    r"мастер-класс|билет|вход|мероприят|праздник|конференц|семинар|"
    r"встреч|показ|премьер|турнир|матч|чемпионат|эстафет|квиз|"
    r"вечеринк|дискотек|конкурс|акци|концертн|театр|музе|кино)", re.I)
STRONG_EVENT_HINT_RE = re.compile(
    r"(приглаша|концерт|спектакл|выставк|фестивал|ярмарк|экскурси|"
    r"мастер-класс|мероприят|праздник|показ|премьер|турнир|матч|"
    r"чемпионат|эстафет|квиз|вечеринк|дискотек|конкурс|представлен|"
    r"благотворительн)", re.I)


def is_likely_event(text, ref_dt, min_score=1):
    """粗判定：是否是"活动公告"，不是新闻。"""
    if not text or len(text) < 15:
        return False, None
    low = _norm_low(text)
    if any(p in low for p in JUNK_PHRASES) and len(low) < 80:
        return False, None
    if FOREIGN_RE.search(low) and not dates.extract_city(text):
        return False, None
    # 政务/外交/官方新闻一律不算"活动"
    if OFFICIAL_NEWS_RE.search(text):
        return False, None
    # 政务会议/行政公告不算"活动"（ВНС、исполком、прямая телефонная линия…）
    if OFFICIAL_MEETING_RE.search(text):
        return False, None
    # 新闻综述/全国性活动/афиша 汇总不算单个活动
    if NEWS_DIGEST_RE.search(text) and not re.search(
            r"(?:вход|билет|приглаша|состоится|пройд[её]т)\b[^.]{0,60}(?:свободн|бесплатн|руб|byn|\d)", text, re.I):
        return False, None
    # 拍卖/出售/招标/促销等商业新闻不算"活动"
    if SALE_NEWS_RE.search(text):
        return False, None
    # 城市建设/规划类新闻一律不算活动
    if URBAN_NEWS_RE.search(text):
        return False, None
    # 交通时刻表变更类新闻不算活动（除非有明显活动提示）
    # P53：教堂礼拜日程也会用 «расписание»，不能只凭这一个词误杀
    # （minsk_gl/21788、vitebsk/18378、gomel/18316 等圣诞礼拜日程）。
    _religious_sched = re.search(
        r"(служб|богослуж|пастерк|месс|кост[её]л|храм|собор)", low)
    if TRANSPORT_SCHEDULE_RE.search(text) and not EVENT_HINT_RE.search(text) and not _religious_sched:
        return False, None
    # 广告/促销/招聘不算活动（"билет"等弱词不算活动证据）
    if PROMO_NEWS_RE.search(text) and not STRONG_EVENT_HINT_RE.search(text):
        return False, None
    # 交通行政公告不算活动（"билет"等弱词不算活动证据）
    if TRANSPORT_ADMIN_RE.search(text) and not STRONG_EVENT_HINT_RE.search(text):
        return False, None
    # 交通管制/封路通知不算活动（即使提到"мероприятия"）
    if ROAD_RESTRICTION_RE.search(text):
        return False, None
    # 公用事业/机构营业时间公告不算活动
    if UTILITY_SCHEDULE_RE.search(text):
        return False, None
    # 事故/灾害新闻不算活动
    if INCIDENT_NEWS_RE.search(text) and not STRONG_EVENT_HINT_RE.search(text):
        return False, None
    # 车辆坠沟/翻车事故报道不算活动
    if VEHICLE_INCIDENT_RE.search(text) and not STRONG_EVENT_HINT_RE.search(text):
        return False, None
    # 历史回顾/周年报道不算活动
    if HISTORIC_NEWS_RE.search(text):
        return False, None
    # 民防警报/系统测试公告不算活动
    if ALERT_TEST_RE.search(text):
        return False, None
    # 新店/新场所开业的商业广告不算活动
    if COMMERCIAL_OPEN_RE.search(text) and COMMERCIAL_AD_RE.search(text) \
            and not STRONG_EVENT_HINT_RE.search(text):
        return False, None
    # 汽车销售/车行促销广告不算活动（真实车展/汽车活动除外）
    if AUTO_AD_RE.search(text) and not AUTO_EVENT_HINT_RE.search(text):
        return False, None
    # 企业（ООО/УНП）商业促销广告不算活动
    if LEGAL_AD_RE.search(text) and COMMERCIAL_OFFER_RE.search(text) \
            and not COMMERCIAL_EVENT_GUARD_RE.search(text):
        return False, None
    # 铁路票务/运力新闻不算活动（用新闻性词汇判断，避免误伤火车活动）
    if TRAIN_NEWS_RE.search(text) and TRAIN_NEWS_STRONG.search(text):
        return False, None
    _first = (text or "").strip().split("\n")[0]
    # 招聘广告一律不是活动
    if JOB_AD_RE.search(text):
        return False, None
    # 硬广（返现/折扣/促销）不算活动（公益慈善 акция 除外）
    if HARD_AD_RE.search(text) and AD_CONTEXT_RE.search(text) \
            and not ORGANIZER_RE.search(_first) \
            and not re.search(r"благотворительн", text, re.I):
        return False, None
    # 个人新闻/故事不算活动
    if NEWS_STORY_RE.search(_first) and not ORGANIZER_RE.search(_first):
        return False, None
    # 体育比赛结果报道不算活动
    if SPORT_RESULT_RE.search(_first) and SPORT_CONTEXT_RE.search(_first):
        return False, None
    # 教育/假期类新闻不算活动（仅限学校假期新闻；提到"каникулы"的活动不受影响）
    _school = re.search(r"(школьник\w*|учащ\w+|Минобразования|Минприроды|"
                        r"учебн\w*\s+(?:год|неделя|четверть))", text, re.I)
    _edu_news = re.search(r"(17\s+дней|дней\s+отдыха|"
                          r"(?:начнутся|продлятся|начн\w+|продл\w+)[^.]{0,60}каникул|"
                          r"каникул\w*[^.]{0,60}(?:начнут|продлят|длит))", text, re.I)
    if (_edu_news or (_school and EDUCATION_NEWS_HINT.search(text))) \
            and not ORGANIZER_RE.search(_first) \
            and not re.search(r"(программа\s+каникул|каникулы\s+в\s+(?:музее|парке|заповеднике))", text, re.I):
        return False, None
    # 公共交通新闻（票务/线路/票价/支付）不算活动
    if TRANSIT_NEWS_RE.search(text) and not STRONG_EVENT_HINT_RE.search(text):
        return False, None
    # 市政维修类新闻：没有活动提示词时不算活动
    if INFRA_NEWS_RE.search(text) and not EVENT_HINT_RE.search(text):
        return False, None
    cat, score = detect_category(text)
    has_time = bool(dates.extract_times(text))
    has_date = bool(dates.extract_datetimes(text, ref_dt))
    neg = negativity(text)
    if neg >= 2:
        return False, cat
    # 已发生的事件报道（"прошёл концерт"）不是即将到来的活动
    past = bool(PAST_REPORT_RE.search(low))
    future = bool(FUTURE_RE.search(low))
    if past and not future:
        # 只有"重建完成，最近场次/售票安排"这类才有未来场次；普通新闻总结不算
        _sched = re.search(r"(расписани|сеанс|график\s+работ|билет|вход|"
                           r"показ|концерт|выступл)", low)
        _dts = dates.extract_datetimes(text, ref_dt) or []
        _ref_iso = (ref_dt or util.now_minsk()).date().isoformat()
        if not _sched or not any(d.get("date") and d["date"] >= _ref_iso
                                 for d in _dts):
            return False, cat
    if not (has_time or has_date):
        return False, cat
    if has_time and has_date and cat:
        return True, cat
    if cat and score >= 2 and (has_time or has_date) and neg == 0:
        return True, cat
    # 有明确"活动动词 + 日期时间"
    # P53：补宗教活动与 “откроется резиденция…” 两类提示（不用泛化的 «откроется»，
    # 以免把 “откроется Fix Price / СПА-комплекс” 等商业开业新闻误收进来）。
    if re.search(r"(состоится|пройд[её]т|приглаша\w+|жд[её]м вас|билет\w+|"
                 r"богослуж\w*|пастерк\w*|"
                 r"откро\w*[^.]{0,80}резиденц\w*)", low) \
            and (has_time or has_date) and neg == 0:
        return True, cat
    return False, cat


def classify_info(text, ref_dt=None):
    """判断是否为"重要信息"（法规/交规/封路/检查），返回分类或 None。"""
    if not text or len(text) < 25:
        return None
    low = text.lower().replace("ё", "е")
    if is_junk(text):
        return None
    # 汽车/企业促销广告不是法规信息
    if AUTO_AD_RE.search(low) and not AUTO_EVENT_HINT_RE.search(low):
        return None
    if LEGAL_AD_RE.search(low) and COMMERCIAL_OFFER_RE.search(low) \
            and not COMMERCIAL_EVENT_GUARD_RE.search(low):
        return None
    # 政务会议/行政公告不是法规信息（也不应进活动）
    if OFFICIAL_MEETING_RE.search(low):
        return None
    # 新闻/个案/广告类误收不是法规信息
    if INFO_SPAM_RE.search(low):
        return None
    # 民防警报/系统测试公告 → 执法检查
    if ALERT_TEST_RE.search(low):
        return "checks"
    # 营业时间/公用事业公告不是法律法规信息
    if UTILITY_SCHEDULE_RE.search(low):
        return None
    # 活动类文案（邀请/演出/展览/舞会/放映）优先判定为活动，不进法律法规
    _event_like = re.search(
        r"(приглаша|концерт|спектакл|выставк|фестивал|ярмарк|кинопоказ|"
        r"показ|премьер|мастер-класс|экскурси|\bбал\b|дискотек|вечеринк)", low)
    _transport_like = bool(TRANSIT_NEWS_RE.search(low) or TRANSPORT_ADMIN_RE.search(low)
                           or ROAD_RESTRICTION_RE.search(low))
    if _event_like and not _transport_like:
        return None

    # 边境口岸/禁渔禁冰等规定 → 法律法规（避免被“ГАИ/штраф”等误归为检查）
    if re.search(r"(пункт\w*\s+пропуска|"
                 r"(?:запрет\w*|запрещ\w*)[^.]{0,50}(?:выход\w*[^.]{0,15}л[её]д|ловл\w*|рыбалк))", low):
        return "law"

    # 交通管制/封路通知 → 封路路况
    if ROAD_RESTRICTION_RE.search(low):
        return "road"

    # 铁路票务/运力新闻 → 交通规则
    if TRAIN_NEWS_RE.search(low) and TRAIN_NEWS_STRONG.search(low) \
            and not INFO_SEVERE_RE.search(low):
        return "traffic"

    # 公共交通新闻（票务/票价/线路/支付/时刻）→ 法律法规
    if (TRANSIT_NEWS_RE.search(low) or TRANSPORT_ADMIN_RE.search(low)) \
            and not INFO_SEVERE_RE.search(low):
        # 票价/涨价/票务变更 → 法律法规；线路/站务/维修 → 封路路况
        if re.search(r"(подорожа|талон|билет|проезд|тариф|оплат|стоимост|обмен|цен[аы])", low):
            return "law"
        if re.search(r"(ремонтн|расписани|станц|платформ|переезд|вокзал|маршрут|остановк)", low):
            return "road"
        if re.search(r"(минтранс|министерств|внедр\w*|систем\w*\s+оплат|в 20\d\d\s+году)", low):
            return "law"
        return "traffic"

    severe = bool(INFO_SEVERE_RE.search(low))
    enforce = bool(INFO_ENFORCE_RE.search(low))
    if INFO_BAD.search(low) and not (enforce and not severe):
        return None
    # 创业/商业推广类不算法律信息
    if INFO_BUSINESS_RE.search(low) and INFO_PROMO_RE.search(low):
        return None
    if INFO_BUSINESS_RE.search(low) and re.search(r"(\?|！|!)\s*$", low.strip()[:60]):
        return None
    # 不能同时是"活动"（避免把活动公告塞进信息栏）
    ok_event, _ = False, None
    if ref_dt is not None:
        try:
            ok_event, _c = is_likely_event(text, ref_dt)
        except Exception:
            ok_event = False
    if ok_event and not TRANSPORT_ADMIN_RE.search(low) and not ROAD_RESTRICTION_RE.search(low):
        return None
    scores = {}
    for cat, pat in INFO_RULES:
        n = len(pat.findall(low))
        if n:
            scores[cat] = n
    if not scores:
        return None
    # 交通行政公告（票价/支付系统/站点维修/时刻调整）→ 法律法规
    if TRANSPORT_ADMIN_RE.search(low) and not severe and not INFO_BAD.search(low):
        if re.search(r"(ремонтн|расписани|станц|платформ|переезд|вокзал)", low):
            return "road"
        if re.search(r"(министерств|внедр\w*|систем\w*\s+оплат|в 20\d\d\s+году)", low):
            return "law"
        return "traffic"

    # 交警执法类新闻（例如"隐蔽巡逻抓拍过马路玩手机"）即使没有"即将生效"措辞也收
    if enforce and not severe and ("checks" in scores or "traffic" in scores):
        return "checks" if "checks" in scores else "traffic"
    # 其余必须同时满足：① 有预告/生效信号 ② 有强规则词
    if not INFO_FUTURE.search(low):
        return None
    if not INFO_STRONG.search(low):
        return None
    return max(scores, key=scores.get)


def clean_text(text):
    """去掉订阅尾巴、链接、话题标签。"""
    t = text or ""
    lines = []
    for line in t.split("\n"):
        low = _norm_low(line)
        if any(p in low for p in JUNK_PHRASES) and len(line) < 120:
            continue
        line = URL_RE.sub("", line)
        line = HASHTAG_RE.sub("", line)
        line = line.strip(" ·•|")
        if line:
            lines.append(line)
    return "\n".join(lines).strip()


def strip_leading_symbols(s):
    """去掉标题开头的 emoji / 符号 / 空白。"""
    if not s:
        return s
    i = 0
    while i < len(s):
        ch = s[i]
        if ch.isspace() or unicodedata.category(ch) in ("So", "Sk", "Cs", "Cn"):
            i += 1
            continue
        break
    return s[i:].strip()


TITLE_LINE_RE = re.compile(
    r"(приглаша|состоится|состоятся|пройд[её]т|возобновил|откро\w*|"
    r"старту\w*|жд[её]м|начн[её]тся|выступ\w*|будет\s+проходить)", re.I)
TITLE_LINE_BAD_RE = re.compile(
    r"^(расписание|внимание|подписывайтесь|билет|реконструкц|вместо|"
    r"торжественн|вход|выход|стоимость|дата|время|адрес|где|когда|"
    r"запись|регистрац|справк|всем|жд[её]м\s+вас|приходите|"
    r"не\s+пропустите|добро\s+пожаловать|дорогие|уважаемые|"
    r"по\s+адресу|место\s+проведени|локаци|касса|билеты)", re.I)


def best_title_line(text):
    """从整段文本中选出最像活动标题的一行。"""
    lines = [l.strip(" ·•-—\t") for l in re.split(r"\n+", text or "") if l.strip()]
    best, best_score = None, -1e9
    for ln in lines:
        if len(ln) < 14 or len(ln) > 200:
            continue
        lclean = re.sub(r"^[^0-9A-Za-zА-Яа-яЁё]+", "", ln)
        score = 0.0
        if TITLE_LINE_BAD_RE.match(lclean):
            score -= 6
        if re.match(r"^(всем|жд[её]м\s+вас|приходите|не\s+пропустите|"
                    r"добро\s+пожаловать)", lclean, re.I):
            score -= 12
        if TITLE_LINE_RE.search(lclean):
            score += 6
        if re.search(r"\d{1,2}\s+(?:январ|феврал|март|апрел|ма[йя]|июн|июл|"
                     r"август|сентябр|октябр|ноябр|декабр)", lclean, re.I):
            score += 3
        score += min(len(ln), 100) / 50.0
        if score > best_score:
            best, best_score = ln, score
    return best


def best_title_from_text(text):
    """从整段文本选标题：先按行；单行正文则按句子拆开再选。"""
    best = best_title_line(text or "")
    if best:
        return best
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text or "") if p.strip()]
    if len(parts) > 1:
        return best_title_line("\n".join(parts))
    return None


def make_title(text, fallback=None):
    t = clean_text(text)
    if not t:
        return fallback
    lines = [l.strip() for l in t.split("\n") if l.strip()]
    if not lines:
        return fallback
    title = strip_leading_symbols(lines[0])
    if len(title) < 18 and len(lines) > 1:
        nxt = strip_leading_symbols(lines[1])
        if nxt and len(title) + len(nxt) < 150:
            title = f"{title} {nxt}"
    # 一句话标题：如果首行太长，截到第一个句号/分句
    if len(title) > 100:
        cut = title[:100]
        for sep in (". ", "! ", "? ", " — ", " – ", ".", "!"):
            pos = cut.rfind(sep)
            if pos > 40:
                title = title[:pos].strip()
                break
        else:
            title = cut.rstrip() + "…"
    if len(title) > 120:
        m = re.split(r"(?<=[.!?])\s", title)
        title = m[0] if m else title
    return util.one_line(title, 160)


def strip_age(t):
    """去掉标题末尾的年龄分级，如 '6+'、'(12+)'。"""
    if not t:
        return t
    out = AGE_RE.sub("", t).strip()
    return out or t


TICKET_PAID_RE = re.compile(
    r"(вход\w*\s+по\s+билет|по\s+билетам|билет\w*\s+(?:можно|обязательн|стоит|от|"
    r"на\s+сайте|онлайн|в\s+касс|продают|приобрест)|"
    r"купить\s+билет|приобрести\s+билет|продажа\s+билет|"
    r"касс[аеу]\b|ticketpro|bezkassira|квитк|"
    r"билеты\s+(?:на|в)\s+)", re.I)
ENTRY_FREE_RE = re.compile(
    r"(вход\w*\s*(?:—|-|:)?\s*(?:бесплатн|свободн)|"
    r"(?:бесплатн|свободн)\w*\s+(?:вход|посещени)|free\s+entry|"
    r"вход\w*\s+без\s+плат)", re.I)


MONEY_RE = re.compile(
    r"(\d{1,6}(?:[.,]\d{1,2})?)\s*"
    r"(?:руб|byn|бел\.?\s*руб|р\.|br\.?|бр|\$|€|usd|eur|долл|евро)", re.I)
PRICE_TITLE_RE = re.compile(r"(це[нн]\w*|прайс|стоимост\w*|тариф\w*|расценк\w*)", re.I)


def strip_non_ticket_amounts(text):
    """去掉不属于门票的金额（奖品/证书/树价等），避免被当成票价。"""
    t = text or ""
    t = re.sub(
        r"(?:сертификат\w*|приз\w*|подар\w*|розыгрыш\w*|выигрыш\w*|"
        r"джекпот\w*)[^.;\n]{0,90}?\d[\d\s.,]*\s*"
        r"(?:руб\w*|byn|бел\.?\s*руб|р\.|br\.?|бр|\$|€|usd|eur|долл\w*|евро)",
        " ", t, flags=re.I)
    t = re.sub(
        r"(?:стартов\w*\s+цена|ёлки?\s+от|цена\s+ёлки|дерев\w*)[^.;\n]{0,40}?"
        r"\d[\d\s.,]*\s*(?:руб\w*|byn|р\.|br\.?|бр)",
        " ", t, flags=re.I)
    return t


def classify_price(price, text=""):
    """0=收费, 1=免费, None=未标注。"""
    blob = f"{price or ''} {text or ''}".lower()
    ticket_blob = strip_non_ticket_amounts(blob).lower()
    # 条件免费："девушкам — бесплатно, парням — 15 BYN" → 收费
    if re.search(r"бесплат", blob) and re.search(
            r"(?:парн\w*|мужчин\w*|девушк\w*|женщин\w*)[^.]{0,50}?"
            r"\d{1,5}(?:[.,]\d{1,2})?\s*(?:руб|byn|бел|р\.|br|бр|\$|€|usd|eur|долл|евро)",
            blob):
        return 0
    money = MONEY_RE.search(ticket_blob)
    has_money = bool(money) and _num_positive(money.group(1))
    # 条件免费："в день открытия — бесплатно; в остальные дни: детский 3 руб., взрослый 5 руб."
    # 不能把整场活动标成免费（P10：gck.by «Стеклянные браслеты Витебска»）。
    if has_money and re.search(r"в\s+день\s+открыти|в\s+остальные\s+дни", blob):
        return 0
    # 价格表：出现 2 个以上带货币的数字 → 一定是收费服务
    price_items = [m.group(1) for m in MONEY_RE.finditer(ticket_blob)
                   if _num_positive(m.group(1))]
    if len(price_items) >= 2:
        return 0
    # 1) 明确免费入场
    if ENTRY_FREE_RE.search(blob):
        return 1
    # 2) "вход/билет" 后紧跟价格
    entry_paid = re.search(
        r"(?:вход|входн\w*|билет\w*)\s*(?:—|-|:)?\s*"
        r"(\d{1,6}(?:[.,]\d{1,2})?)\s*"
        r"(?:руб|byn|бел\.?\s*руб|р\.|br\.?|бр|\$|€|usd|eur|долл|евро)", blob)
    if entry_paid and _num_positive(entry_paid.group(1)):
        return 0
    # 3) 提到购票方式（但没写"免费入场"）→ 收费
    if TICKET_PAID_RE.search(blob):
        return 0
    # 4) 任意位置的价格（已剔除奖品/树价）
    if has_money:
        return 0
    # 5) 标题/正文提到"价格、资费、价目"且有任意货币数字 → 收费
    if PRICE_TITLE_RE.search(blob) and price_items:
        return 0
    # 6) 泛泛的"免费"
    if re.search(r"бесплат|свободн\w*\s+вход|free\s+admission", blob):
        return 1
    if re.search(r"вход\w*[^.]{0,60}(?:свобод|бесплат)|"
                 r"(?:свобод|бесплат)\w*\s+(?:будет\s+)?вход", blob):
        return 1
    return None


def _num_positive(s):
    try:
        return float(str(s).replace(",", ".")) > 0
    except (TypeError, ValueError):
        return False


def is_free_event(price, text, source=None):
    """优先用价格文本判断；判断不出时用来源配置的 price_hint。"""
    v = classify_price(price, text)
    if v is not None:
        return v
    hint = (source or {}).get("price_hint")
    if hint == "free":
        return 1
    if hint == "paid":
        return 0
    sid = (source or {}).get("id", "")
    if any(k in sid for k in ("ticketpro", "bezkassira", "kvartirnik", "kassir")):
        return 0
    return None


def clean_price(price):
    if not price:
        return None
    p = util.one_line(price, 80)
    # 去掉票务网站用的图标字体私用区字符（U+E000–U+F8FF）
    p = "".join(ch for ch in p if not ("\ue000" <= ch <= "\uf8ff"))
    p = re.sub(r"\s*-\s*", "–", p)
    p = p.replace("BYN", "BYN").replace("byn", "BYN")
    p = re.sub(r"\s{2,}", " ", p).strip(" ,;")
    if not p or re.fullmatch(r"[\d\s.]+", p):
        return p or None
    return p


def clean_address(addr):
    if not addr:
        return None
    a = util.one_line(addr, 120)
    a = re.sub(r"\s*,\s*", ", ", a).strip(" ,;")
    return a or None


# ---------------------------------------------------------------- 归一化

def _collapse_daily_series(occs):
    """P60：连续每日重复且跨度≥7 天时，折叠成一个区间 occurrence（长活动按多日卡片展示）。

    只在“每天都有、日期严格连续”时折叠；每周/周末等稀疏日程仍按逐日返回，
    以免把“每个周六”的活动错误显示成连续区间。若每天时间一致（如雪上秀 19:00）
    则把该时刻带入区间；平日/周末时间不同时 time 置空，按“全天/多日”展示，
    具体时段仍保留在简介原文里。
    """
    if not occs or len(occs) < 7:
        return None
    if any(o.get("end_date") for o in occs):
        return None
    from datetime import date as _date
    try:
        ds = sorted({_date.fromisoformat(o["date"]) for o in occs})
    except (KeyError, TypeError, ValueError):
        return None
    if len(ds) < 7:
        return None
    if any((b - a).days != 1 for a, b in zip(ds, ds[1:])):
        return None
    times = {o.get("time") for o in occs}
    # 固定时间保留到区间（pipeline 对 ≥7 天区间会统一清空时间）；
    # 平日/周末时间不同也没有单一时刻，按“全天/多日”展示，时间细节在简介里。
    t = next(iter(times)) if len(times) == 1 else None
    return [{"date": ds[0].isoformat(), "end_date": ds[-1].isoformat(),
             "time": t, "all_day": not bool(t)}]


def _expand_occurrences(text, primary, time_val, ref_dt, category=None):
    """优先用排期表；P59 起识别“ежедневно/каждую субботу…”类重复日程；否则展开 2–3 天短区间。"""
    occs = expand_short_ranges(dates.extract_schedule(text, ref_dt))
    rec = dates.recurring_occurrences(text, ref_dt, primary, time_val, category=category)
    if rec:
        # 排期表里明确给某天多个时间时，仅覆盖该日的时间；其余沿用重复日程时间。
        by = {}
        for o in occs:
            if o.get("date") and o.get("time"):
                by.setdefault(o["date"], []).append(o["time"])
        out = []
        for o in rec:
            t = min(by[o["date"]]) if by.get(o["date"]) else o.get("time")
            out.append({"date": o["date"], "end_date": None, "time": t, "all_day": not bool(t)})
        rng = _collapse_daily_series(out)
        if rng:
            return rng
        return out
    if not occs and primary and primary.get("end_date"):
        occs = expand_short_ranges([{
            "date": primary["date"],
            "end_date": primary.get("end_date"),
            "time": time_val,
            "all_day": primary.get("all_day"),
        }])
    return occs


def expand_short_ranges(occs):
    """把跨度 2–3 天的连续活动展开为按天条目；更长区间保持"区间"显示。"""
    from datetime import date as _date, timedelta as _td
    out = []
    for o in occs or []:
        ed = o.get("end_date")
        if ed and ed > o.get("date", ""):
            try:
                span = (_date.fromisoformat(ed) - _date.fromisoformat(o["date"])).days
            except ValueError:
                span = 0
            if 1 <= span <= 3:
                cur = _date.fromisoformat(o["date"])
                end = _date.fromisoformat(ed)
                while cur <= end:
                    out.append({"date": cur.isoformat(), "end_date": None,
                                "time": o.get("time"), "all_day": o.get("all_day")})
                    cur += _td(days=1)
                continue
        out.append(o)
    return out


def build_event(raw, source, ref_dt=None, *, skip_gate=False, category_hint=None,
                title_override=None, date_override=None, time_override=None, city_override=None):
    """把采集器原始条目转成统一事件；不是活动则返回 None。"""
    ref_dt = ref_dt or util.now_minsk()
    kind = raw.get("kind", "raw")

    # 站点已结构化的条目
    if kind == "event":
        title = strip_age(make_title(raw.get("title") or ""))
        if not title or not raw.get("date"):
            return None
        cat, _ = detect_category(raw.get("title") or "")
        return {
            "title": title,
            "description": util.one_line(clean_text(raw.get("description") or ""), 1200),
            "category": cat or source.get("default_category") or "other",
            "city": dates.extract_city(raw.get("title") or "", raw.get("city")) or raw.get("city"),
            "venue": raw.get("venue"),
            "address": clean_address(raw.get("address")),
            "date": raw.get("date"),
            "end_date": raw.get("end_date"),
            "time": raw.get("time"),
            "price": clean_price(raw.get("price")),
            "url": raw.get("url") or source.get("url"),
            "posted_at": raw.get("posted_at"),
        }

    # 站点列表页文字 / Telegram 帖子
    text = raw.get("text") or ""
    title_field = raw.get("title")
    date_field = raw.get("date_text") or ""
    time_field = raw.get("time_text") or ""

    if source.get("type") == "telegram":
        if skip_gate:
            # P54：LLM 门已判定为活动，不再被旧关键词门拦下；cat_hint 用 LLM 给的类别。
            cat_hint = category_hint if category_hint in ("theater", "concert", "festival", "exhibition",
                                                          "sport", "kids", "show", "excursion", "masterclass",
                                                          "meeting", "party", "fair", "cinema", "standup", "other") else None
        else:
            ok, cat_hint = is_likely_event(text, ref_dt)
            if not ok:
                return None
    else:
        cat_hint = None
        if raw.get("category_hint"):
            cat_hint = raw.get("category_hint")

    # 日期：优先用站点给的日期字段，其次从正文解析
    combined = " ".join(x for x in [date_field, time_field] if x)
    cands = dates.extract_datetimes(combined, ref_dt) if combined else []
    if not cands:
        cands = dates.extract_datetimes(text, ref_dt)
    if not cands and date_override:
        # P54：LLM 门给出日期（用于旧日期抽取失败的新召回）。
        cands = [{"date": date_override, "time": time_override or None,
                  "all_day": not bool(time_override)}]
    if not cands:
        if source.get("type") == "telegram" and ONGOING_ACTIVITY_RE.search(text) \
                and ACTIVITY_WORD_RE.search(text):
            _d = ref_dt.date().isoformat() if hasattr(ref_dt, "date") else str(ref_dt)[:10]
            try:
                from datetime import date as _date, timedelta as _td
                _end = (_date.fromisoformat(_d) + _td(days=30)).isoformat()
            except Exception:
                _end = None
            cands = [{"date": _d, "end_date": _end, "time": None, "all_day": True}]
        else:
            return None
    if combined.strip():
        primary = dates.pick_primary(cands, ref_dt)
    else:
        primary = dates.pick_primary(cands, ref_dt)
    if not primary:
        return None

    time_val = primary.get("time")
    if not time_val and time_override:
        time_val = time_override
    if not time_val and time_field:
        t2 = dates.extract_times(time_field)
        if t2:
            time_val = t2[0][0]

    body = clean_text(text) if text else ""
    _blocks = [b.strip() for b in text.split("\n\n") if b.strip()]
    _title_src = text
    if len(_blocks) > 1:
        _best, _best_n = None, -1
        for _idx, _b in enumerate(_blocks):
            if len(_b) < 40:
                continue
            try:
                _n = len(dates.extract_datetimes(_b, ref_dt)) * 2
            except Exception:
                _n = 0
            if _idx == 0:
                _n += 4
            if re.search(r"(расписани|сеанс|катан)", _b, re.I):
                _n += 5
            if re.match(r"^(торжественн|открыти|вход|билет|стоимост|дата|время|"
                        r"адрес|запись|регистрац)", _b.strip(), re.I):
                _n -= 7
            if re.search(r"(устанавливают|реконструкц|вместо европейской|монтаж)", _b, re.I):
                _n -= 6
            if _n > _best_n:
                _best, _best_n = _b, _n
        _picked = None
        _fl = (_blocks[0].split("\n")[0] if _blocks else "").strip()
        _flc = re.sub(r"^[^0-9A-Za-zА-Яа-яЁё]+", "", _fl)
        if len(_fl) >= 25 and not re.match(
                r"^(торжественн|открыти|вход|билет|стоимост|дата|время|адрес|"
                r"расписани|внимание|всем|жд[её]м\s+вас|приходите|не\s+пропустите|"
                r"добро\s+пожаловать)", _flc, re.I) and not re.search(
                r"(устанавливают|реконструкц|вместо европейской|монтаж)", _flc, re.I):
            _picked = _fl
        if not _picked:
            _picked = best_title_from_text("\n".join(_blocks)) if _blocks else None
        if _picked:
            _title_src = _picked
        elif _best:
            _title_src = _best
    title = strip_age(make_title(title_field or _title_src, fallback=raw.get("title")))
    if title:
        title = re.sub(r"^[\ufe0f\u200d\s]+", "", title).strip()
    if source.get("type") == "site" and title:
        # 去掉站点标题末尾的日期/场次（如 " - 18 декабря, 11:00, 14:00"）
        title = re.sub(r"\s*[-–—]\s*\d{1,2}\s+[^\d]{3,24}\s*,?\s*\d{1,2}:\d{2}"
                       r"(?:\s*,\s*\d{1,2}:\d{2})*\s*$", "", title).strip()
    # 标题只写了日期（“19 декабря 2026 — 4 января 2027 года”）→ 用正文里的第一句非日期标题
    if title and _title_is_date_only(title):
        for _line in (text or "").split("\n"):
            _cand = _line.strip()
            if len(_cand) < 12 or len(_cand) > 160:
                continue
            if _title_is_date_only(_cand):
                continue
            if re.match(r"^(расписани|внимание|торжественн|открыти|вход|билет|"
                        r"стоимост|дата|время|адрес|запись|регистрац)", _cand, re.I):
                continue
            title = strip_age(make_title(_cand, fallback=title))
            break
    if title_override:
        _ov = strip_age(make_title(title_override, fallback=raw.get("title")))
        if _ov:
            title = _ov
    if not title:
        return None

    venue = raw.get("venue") or dates.extract_venue(text)
    # 城市：优先从场馆名/正文里认，其次用来源配置的默认城市
    city = (dates.extract_city(" ".join([venue or "", text]), raw.get("city"))
            or raw.get("city") or (source or {}).get("city"))
    if city_override:
        city = city_override
    address = raw.get("address") or dates.extract_address(text)
    cat = detect_event_category(title, text + " " + (raw.get("description") or ""), venue)
    desc = body
    if title and desc.startswith(title[:40]):
        desc = desc[len(title):].lstrip(" .:—-")
    if not desc:
        desc = " ".join(x for x in [raw.get("description") or "", ""] if x).strip()

    _blob = (raw.get("title") or "") + " " + (raw.get("text") or "") + " " + (raw.get("description") or "")
    _free = is_free_event(raw.get("price"), _blob, source)
    _price = clean_price(raw.get("price"))
    if not _price and _free == 0:
        _m = MONEY_RE.search(strip_non_ticket_amounts(_blob.lower()))
        if _m:
            _price = _m.group(1).replace(",", ".") + " BYN"
    _occs = _expand_occurrences(text, primary, time_val, ref_dt,
                               category=cat_hint or cat)
    _collapsed_range = False
    if len(_occs) == 1 and _occs[0].get("end_date") and not _occs[0].get("start_date"):
        # P60：连续每日长活动折叠为区间（单 occurrence）。此时它不再按日拆分，
        # 顶层日期也必须跟随区间，否则 _split_variants 会退回旧的单日 primary。
        _ro = _occs[0]
        primary = {"date": _ro["date"], "end_date": _ro["end_date"],
                   "time": _ro.get("time"), "all_day": _ro.get("all_day")}
        time_val = _ro.get("time")
        _occs = []
        _collapsed_range = True
    _url_val = raw.get("url") or source.get("url")
    if _collapsed_range and _url_val and "#" not in _url_val:
        # 与 P59 每日变体一致：带 # 的 URL 跳过 pipeline 的“按正文重挑 primary 日期”复核，
        # 否则雪上秀这类帖子的旧节目 primary（12-24 22:00）会把区间日期改回单日。
        _url_val += "#1"
    return {
        "title": title,
        "description": util.one_line(desc, 1200),
        "category": cat_hint or cat or source.get("default_category") or "other",
        "city": city,
        "venue": venue,
        "address": clean_address(address),
        "date": primary["date"],
        "start_date": primary.get("start_date"),
        "end_date": primary.get("end_date"),
        "time": time_val,
        "price": _price,
        "is_free": _free,
        "url": _url_val,
        "posted_at": raw.get("posted_at"),
        "occurrences": _occs,
    }

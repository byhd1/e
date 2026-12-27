# -*- coding: utf-8 -*-
"""俄语/白俄语 日期、时间、场馆、地址解析。

核心入口：
    extract_datetimes(text, ref_dt) -> List[dict]
    extract_venue(text) / extract_address(text) / extract_city(text, hint)

ref_dt 用带时区的 datetime（Europe/Minsk）。
"""
import re
from datetime import datetime, timedelta

from . import util

# ---------------------------------------------------------------- 词表

MONTH_STEMS = [
    ("январ", 1), ("феврал", 2), ("март", 3), ("апрел", 4), ("ма", 5),
    ("июн", 6), ("июл", 7), ("август", 8), ("сентябр", 9), ("октябр", 10),
    ("ноябр", 11), ("декабр", 12),
]
# 单独的 "ма" 词干会误匹配太多，用完整词形表处理五月
MAY_FORMS = ("май", "мая", "маю", "маем", "мае")

BEL_MONTHS = {
    "студзен": 1, "сту": 1, "лютаг": 2, "лют": 2, "сакавік": 3, "сак": 3,
    "красавік": 4, "кра": 4, "мая": 5, "май": 5, "маі": 5, "маю": 5, "маем": 5,
    "чэрвен": 6, "чэр": 6, "ліпен": 7, "ліп": 7, "жніўн": 8, "жні": 8,
    "верасн": 9, "вер": 9, "кастрычнік": 10, "кас": 10,
    "лістапад": 11, "ліс": 11, "снежн": 12, "сне": 12,
}
EN_MONTHS = {
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3,
    "april": 4, "apr": 4, "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7,
    "august": 8, "aug": 8, "september": 9, "sept": 9, "sep": 9,
    "october": 10, "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12,
}
BEL_ABBR_RE = (r"(?:сту|лют|сак|кра|чэр|ліп|жні|вер|кас|ліс|сне)"
               r"(?![а-яё])")
EN_MONTH_RE = (r"(?:january|february|march|april|may|june|july|august|"
               r"september|october|november|december|jan|feb|mar|apr|jun|jul|"
               r"aug|sept|sep|oct|nov|dec)")
MONTH_RE = (
    r"(?:январ[а-яё]*|феврал[а-яё]*|март[а-яё]*|апрел[а-яё]*|ма[йяюе]|"
    r"июн[а-яё]*|июл[а-яё]*|август[а-яё]*|сентябр[а-яё]*|октябр[а-яё]*|"
    r"ноябр[а-яё]*|декабр[а-яё]*|"
    r"студзен[а-яё]*|лютаг[а-яё]*|сакавік[а-яё]*|красавік[а-яё]*|"
    r"чэрвен[а-яё]*|ліпен[а-яё]*|жніўн[а-яё]*|верасн[а-яё]*|"
    r"кастрычнік[а-яё]*|лістапад[а-яё]*|снежн[а-яё]*|" + BEL_ABBR_RE + r")"
)

WEEKDAYS = [
    (r"понед[а-яё]*", 0), (r"вторн[а-яё]*", 1), (r"сред[а-яё]*", 2),
    (r"четверг[а-яё]*", 3), (r"пятниц[а-яё]*", 4), (r"суббот[а-яё]*", 5),
    (r"воскресень[а-яё]*", 6),
]
WEEKDAY_RE = "|".join(f"({p})" for p, _ in WEEKDAYS)

REL_DAYS = [
    (r"послезавтра", 2), (r"\bзавтра\b", 1), (r"\bсегодня\b", 0),
    (r"\bсегодняшн[а-яё]*\b", 0),
]

CITIES = [
    "Минск", "Витебск", "Гомель", "Брест", "Гродно", "Могилёв", "Могилев",
    "Бобруйск", "Барановичи", "Борисов", "Пинск", "Орша", "Мозырь",
    "Солигорск", "Новополоцк", "Полоцк", "Молодечно", "Жодино",
    "Светлогорск", "Речица", "Лида", "Слоним", "Кобрин", "Волковыск",
    "Кричев", "Дзержинск", "Смолевичи", "Фаниполь", "Заславль", "Логойск",
    "Слуцк", "Жлобин", "Калинковичи", "Рогачёв", "Горки", "Осиповичи",
    "Берёза", "Ивацевичи", "Лунинец", "Столин", "Пружаны", "Скидель",
    "Ошмяны", "Сморгонь", "Поставы", "Глубокое", "Верхнедвинск",
    "Докшицы", "Лепель", "Чашники", "Бешенковичи", "Шумилино",
    "Городок", "Дубровно", "Лиозно", "Толочин", "Браслав", "Миоры",
    "Шарковщина", "Ушачи", "Россоны", "Ветрино", "Костюковичи",
    "Климовичи", "Чаусы", "Шклов", "Кировск", "Кличев", "Быхов",
    "Славгород", "Круглое", "Белыничи", "Хотимск", "Краснополье",
    "Горецкий", "Мстиславль", "Ельск", "Наровля", "Хойники", "Брагин",
    "Рогачев", "Житковичи", "Петриков", "Октябрьский", "Копыль",
    "Клецк", "Крупки", "Березино", "Червень", "Пуховичи", "Марьина Горка",
    "Воложин", "Ивье", "Новогрудок", "Дятлово", "Щучин", "Мосты",
    "Вороново", "Березовка", "Свислочь", "Зельва", "Дятлово",
    "Жабинка", "Каменец", "Малорита", "Дрогичин", "Столинский",
    "Ляховичи", "Ганцевичи", "Иваново", "Телеханы",
]
CITY_CANON = {}
for c in CITIES:
    CITY_CANON[c.lower().replace("ё", "е")] = c.replace("Могилев", "Могилёв")
_CITY_ALT = {"минск": "Минск", "витебск": "Витебск"}

# 场馆类关键词
VENUE_KEY = (
    r"(?:концертн\w*\s+зал\w*|филармони\w+|театр\w*|дворец\w*|дом\s+культуры|"
    r"клуб\w*|галере\w+|музе\w+|центр\w*\s+культур\w+|библиотек\w+|"
    r"кинотеатр\w*|цирк\w*|арт-?пространств\w*|(?<![а-яё])кз(?![а-яё]))"
)
VENUE_RE = re.compile(
    r"((?:[А-ЯЁ][а-яё\-]+\s+){0,3}(?i:" + VENUE_KEY + r"[\w\-]*)"
    r"(?:\s+(?:им(?:ени)?\.?\s*)?[А-ЯЁ][а-яё\-]+(?:а|я|ы|и|у)?)?"
    r"(?:\s*[«\"][^»\"]{2,60}[»\"])?)",
    re.UNICODE,
)
SQUARE_RE = re.compile(
    r"(?:на|у|около)\s+площад[иь]\s+([А-ЯЁA-Z][\w\-]+(?:\s+[А-ЯЁA-Z][\w\-]+)?)", re.U)
ADDRESS_BAD_RE = re.compile(r"(м²|м2|кв\.?\s*м|около\s*\d|площадью|^ю\b|\d{3,})", re.I)
ADDRESS_RE = re.compile(
    r"((?<![а-яёa-z0-9])(?:(?:ул\.|пр-?т\.?|пр\.|пл\.|наб\.|пер\.|мкр-?н\.?)\s*|"
    r"(?:улица|проспект|площадь|переулок|набережная|шоссе|бульвар|микрорайон|"
    r"тракт(?![а-яё]))\s+)"
    r"[^\n,;.:—]{2,50}(?:,\s*\d+[А-Яа-яA-Za-z]?(?:\s*/\s*\d+)?)?)",
    re.UNICODE | re.IGNORECASE,
)

TIME_RE = re.compile(r"(?<![\d.:])([01]?\d|2[0-3])\s*[:.．]\s*([0-5]\d)(?![\d])")
TIME_RANGE_RE = re.compile(
    r"([01]?\d|2[0-3])\s*[:.．]\s*([0-5]\d)\s*[-–—~]\s*([01]?\d|2[0-3])\s*[:.．]\s*([0-5]\d)"
)


def month_num(word):
    w = word.lower().replace("ё", "е")
    if w in MAY_FORMS:
        return 5
    for table in (BEL_MONTHS, EN_MONTHS):
        for stem, num in table.items():
            if w == stem or w.startswith(stem):
                return num
    for stem, num in MONTH_STEMS:
        if stem == "ма":
            continue
        if w.startswith(stem):
            return num
    return None


def weekday_num(word):
    w = word.lower().replace("ё", "е")
    for pat, num in WEEKDAYS:
        if re.fullmatch(pat, w):
            return num
    return None


def canonical_city(word):
    if not word:
        return None
    key = word.strip().lower().replace("ё", "е")
    if key in CITY_CANON:
        return CITY_CANON[key]
    for c in CITIES:
        if c.lower().replace("ё", "е") == key:
            return c
    return None


def _valid_date(y, m, d):
    try:
        datetime(y, m, d)
        return True
    except ValueError:
        return False


def _infer_year(month, day, ref, explicit_year=None):
    """推断年份：未写年份时，只有明显过去（超过 45 天）的日期才视为明年。

    这样"12月3日发布、11月30日开始的多日活动"不会被错误推到下一年。
    """
    if explicit_year:
        return explicit_year, False
    if not _valid_date(ref.year, month, day):
        return ref.year, False
    cand = datetime(ref.year, month, day)
    if cand.date() < ref.date() - timedelta(days=45):
        return ref.year + 1, False
    return ref.year, False


def _mk_date(y, m, d):
    if _valid_date(y, m, d):
        return f"{y:04d}-{m:02d}-{d:02d}"
    return None


def _relative_day(text, ref):
    low = text.lower()
    for pat, delta in REL_DAYS:
        if re.search(pat, low):
            return (ref.date() + timedelta(days=delta)), delta
    return None, None


def _weekday_date(text, ref):
    low = text.lower().replace("ё", "е")
    for pat, target in WEEKDAYS:
        if re.search(pat, low):
            ahead = (target - ref.weekday()) % 7
            d = ref.date() + timedelta(days=ahead)
            return d
    return None


def extract_times(text):
    """返回 [(hh:mm, start_idx, end_idx), ...]，按出现顺序。"""
    out = []
    for m in TIME_RANGE_RE.finditer(text):
        out.append((f"{m.group(1).zfill(2)}:{m.group(2)}", m.start(), m.end()))
    for m in TIME_RE.finditer(text):
        # 跳过已被范围覆盖的
        if any(s <= m.start() < e for _, s, e in out):
            continue
        out.append((f"{m.group(1).zfill(2)}:{m.group(2)}", m.start(), m.end()))
    return out


def extract_datetimes(text, ref_dt):
    """从一段文字中抽取日期时间候选。

    返回 list[dict]，每项 {"date": "YYYY-MM-DD", "end_date": str|None,
                            "time": "HH:MM"|None, "all_day": bool}
    按文本中出现的先后排序。
    """
    if not text:
        return []
    # 有些网站的卡片把文字挤在一起，如 "декабряпо 4 февраля" / "февраляот 60"
    text = re.sub(r"(?<=[а-яё])(по|от|с|до)(?=\s*\d)", r" \1", text)
    # 距离/面积（"2.3 км"、"4.6 км"、"1000 м²"）不是日期
    text = re.sub(r"\d+(?:[.,]\d+)?\s*(?:км|km|м²|м2|m²|m2)", " ", text, flags=re.I)
    # 体育比分/轮次（"1/2 финала"、"1/4 финала"）不是日期
    text = re.sub(r"\b\d{1,2}/\d{1,2}\b(?=\s*(?:финал|полуфинал|четверть|тура|тайм|"
                  r"период|сет|парт|раунд))", " ", text, flags=re.I)
    low = text.lower().replace("ё", "е")
    ref = ref_dt or util.now_minsk()
    ref_date = ref.date()
    found = []   # (start_pos, date_str, end_date_str)
    spans = []   # 已被识别为日期的文本区间，用于避免 "12.12" 被当成时间

    # 1) 日期区间：с 3 по 10 декабря / 3-10 декабря
    range_pat = re.compile(
        r"(?:\bс\s+)?(\d{1,2})\s*(?:-|–|—|по|до|и|,)\s*(\d{1,2})\s*(" + MONTH_RE + r")"
        r"(?:\s+(\d{4}))?", re.UNICODE)
    for m in range_pat.finditer(low):
        d1, d2 = int(m.group(1)), int(m.group(2))
        mon = month_num(m.group(3))
        yr = int(m.group(4)) if m.group(4) else None
        if not mon or not (1 <= d1 <= 31) or not (1 <= d2 <= 31):
            continue
        y, _ = _infer_year(mon, d1, ref, yr)
        ds = _mk_date(y, mon, d1)
        # 跨月区间简单处理：若 d2 < d1，则结束月份 +1
        if d2 >= d1:
            de = _mk_date(y, mon, d2)
        else:
            nm = mon + 1 if mon < 12 else 1
            ny = y if mon < 12 else y + 1
            de = _mk_date(ny, nm, d2)
        if ds:
            found.append((m.start(), ds, de))
            spans.append((m.start(), m.end()))

    # 1b) 重复月份的区间："С 3 декабря по 11 декабря" / "с 5 Декабря 2026 по 28 Января 2027"
    range2 = re.compile(
        r"\bс\s+(\d{1,2})\s*(" + MONTH_RE + r")(?:\s+(\d{4}))?\s*(?:по|до)\s+"
        r"(\d{1,2})\s*(" + MONTH_RE + r")(?:\s+(\d{4}))?", re.UNICODE)
    for m in range2.finditer(low):
        d1, m1n = int(m.group(1)), month_num(m.group(2))
        d2, m2n = int(m.group(4)), month_num(m.group(5))
        if not (m1n and m2n) or not (1 <= d1 <= 31 and 1 <= d2 <= 31):
            continue
        y1o = int(m.group(3)) if m.group(3) else None
        y2o = int(m.group(6)) if m.group(6) else None
        y1, _ = _infer_year(m1n, d1, ref, y1o)
        ds = _mk_date(y1, m1n, d1)
        de = _mk_date(y2o or y1, m2n, d2)
        if de and ds and de < ds:
            de = _mk_date((y2o or y1) + 1, m2n, d2)
        if ds:
            found.append((m.start(), ds, de))
            spans.append((m.start(), m.end()))

    # 2) 绝对日期：2 декабря / 2 декабря 2026
    abs_pat = re.compile(
        r"(?<!\d)(\d{1,2})\s*(" + MONTH_RE + r")\s*(?:(\d{4})\s*)?", re.UNICODE)
    for m in abs_pat.finditer(low):
        d = int(m.group(1))
        mon = month_num(m.group(2))
        if not mon or not (1 <= d <= 31):
            continue
        # 如果已被区间覆盖则跳过
        if any(s <= m.start() < e for s, e in spans):
            continue
        y, _ = _infer_year(mon, d, ref, int(m.group(3)) if m.group(3) else None)
        ds = _mk_date(y, mon, d)
        if ds:
            found.append((m.start(), ds, None))
            spans.append((m.start(), m.end()))

    # 2.5) 英语月份：December 5 / December 20 - January 7
    en_range = re.compile(
        r"\b(" + EN_MONTH_RE + r")\s+(\d{1,2})\s*(?:-|–|—|to)\s*("
        + EN_MONTH_RE + r")\s+(\d{1,2})(?:,?\s*(\d{4}))?", re.I)
    for m in en_range.finditer(low):
        m1, d1 = month_num(m.group(1)), int(m.group(2))
        m2, d2 = month_num(m.group(3)), int(m.group(4))
        if not (m1 and m2 and 1 <= d1 <= 31 and 1 <= d2 <= 31):
            continue
        y = int(m.group(5)) if m.group(5) else None
        y1, _ = _infer_year(m1, d1, ref, y)
        ds = _mk_date(y1, m1, d1)
        de_y = y1
        de = _mk_date(de_y, m2, d2)
        if de and ds and de < ds:
            de = _mk_date(de_y + 1, m2, d2)
        if ds:
            found.append((m.start(), ds, de))
            spans.append((m.start(), m.end()))
    en_abs = re.compile(
        r"\b(" + EN_MONTH_RE + r")\s+(\d{1,2})(?:,?\s*(\d{4}))?\b", re.I)
    for m in en_abs.finditer(low):
        mon, d = month_num(m.group(1)), int(m.group(2))
        if not mon or not (1 <= d <= 31):
            continue
        if any(s <= m.start() < e for s, e in spans):
            continue
        y, _ = _infer_year(mon, d, ref, int(m.group(3)) if m.group(3) else None)
        ds = _mk_date(y, mon, d)
        if ds:
            found.append((m.start(), ds, None))
            spans.append((m.start(), m.end()))

    # 3) 数字日期：2.12 / 2.12.2026 / 2026-12-02
    iso_pat = re.compile(r"(?<!\d)(20\d{2})-(\d{2})-(\d{2})(?!\d)")
    for m in iso_pat.finditer(low):
        y, mon, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        ds = _mk_date(y, mon, d)
        if ds:
            found.append((m.start(), ds, None))
            spans.append((m.start(), m.end()))
    num_pat = re.compile(r"(?<!\d)(\d{1,2})[./](\d{1,2})(?:[./](\d{2,4}))?(?![\d])")
    for m in num_pat.finditer(low):
        d, mon = int(m.group(1)), int(m.group(2))
        if not (1 <= d <= 31 and 1 <= mon <= 12):
            continue
        if m.end() < len(low) and low[m.end()] == ":":
            continue
        if _valid_date(ref.year, mon, d) is False:
            continue
        yr = None
        if m.group(3):
            yr = int(m.group(3))
            if yr < 100:
                yr += 2000
        if any(s <= m.start() < e for s, e in spans):
            continue
        y, _ = _infer_year(mon, d, ref, yr)
        ds = _mk_date(y, mon, d)
        if ds:
            found.append((m.start(), ds, None))
            spans.append((m.start(), m.end()))

    # 4) 若一个绝对日期都没有，尝试相对日期 / 星期
    if not found:
        rel_date, delta = _relative_day(low, ref)
        if rel_date is not None:
            found.append((0, rel_date.isoformat(), None))
        else:
            wd = _weekday_date(low, ref)
            if wd:
                found.append((0, wd.isoformat(), None))

    if not found:
        return []

    found.sort(key=lambda x: x[0])
    # 时间只取不在日期区间内的（避免 "12.12" 被解析成 12:12）
    def _in_date_span(t):
        return any(s <= t[1] < e for s, e in spans)
    times = [t for t in extract_times(text) if not _in_date_span(t)]
    out = []
    for i, (pos, ds, de) in enumerate(found):
        t = times[i][0] if i < len(times) else None
        out.append({
            "date": ds,
            "end_date": de,
            "time": t,
            "all_day": t is None,
        })
    # 长周期展览/庄园：开幕日期（相对/绝对）+ 结束日期 → 合并成一条区间
    if out and re.search(r"(выставк|экспозици|продлится|будет работать|резиденц)", low):
        _end_max = max(o["date"] for o in out)
        _m_open = re.search(r"(?:открыти\w*|начн\w*|старту\w*)[^.\n]{0,150}", low)
        _start = None
        if _m_open:
            _seg = _m_open.group(0)
            _rel, _ = _relative_day(_seg, ref)
            if _rel is not None:
                _start = _rel.isoformat()
            else:
                _mm = re.search(r"(?<!\d)(\d{1,2})\s*(" + MONTH_RE + r")(?:\s*(\d{4}))?",
                                _seg, re.UNICODE)
                if _mm:
                    _mon = month_num(_mm.group(2))
                    _d = int(_mm.group(1))
                    if _mon and 1 <= _d <= 31:
                        _yy, _ = _infer_year(_mon, _d, ref,
                                             int(_mm.group(3)) if _mm.group(3) else None)
                        _start = _mk_date(_yy, _mon, _d)
        if not _start and re.search(r"(уже\s+открыт\w*|уже\s+работ\w*|открыл\w*ся)", low):
            _start = ref.date().isoformat()
        if _start and _start < _end_max:
            try:
                _span = (datetime.fromisoformat(_end_max) - datetime.fromisoformat(_start)).days
            except ValueError:
                _span = 0
            if _span >= 7:
                return [{
                    "date": _end_max,
                    "start_date": _start,
                    "end_date": _end_max,
                    "time": None,
                    "all_day": True,
                }]

    # P59 去重：同一天可能被多次提及（如 "с 26 декабря ..." 和 "с 26 декабря по 7 января"）。
    # 若其中一项带 end_date/start_date，保留跨度更大的那项，并用所有提及里最早的时间；
    # 否则按 (date,time) 去重，保留一天多个场次。
    spanned = {}
    for o in out:
        if o.get("end_date") or o.get("start_date"):
            try:
                _span = (datetime.fromisoformat(o.get("end_date") or o["date"]) -
                         datetime.fromisoformat(o.get("start_date") or o["date"])).days
            except ValueError:
                _span = 0
            cur = spanned.get(o["date"])
            if cur is None or _span > cur[0]:
                spanned[o["date"]] = (_span, o)
    seen = set()
    uniq = []
    for o in out:
        d = o["date"]
        if d in spanned:
            if any(u["date"] == d for u in uniq):
                continue
            best = dict(spanned[d][1])
            times_for = sorted({x["time"] for x in out if x["date"] == d and x.get("time")})
            if times_for:
                best["time"] = times_for[0]
                best["all_day"] = False
            uniq.append(best)
            continue
        k = (d, o["time"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(o)
    uniq.sort(key=lambda x: x["date"])
    return uniq


def pick_primary(cands, ref_dt):
    """从候选里挑一个"最可能代表这条消息"的日期：未来的最近的；否则第一个。"""
    if not cands:
        return None
    today = (ref_dt or util.now_minsk()).date()
    # P59：已经进行中的多日区间（end_date 仍 >= 今天）也算未来候选。
    future = [c for c in cands if (c.get("end_date") or c["date"]) >= today.isoformat()]
    pool = future or cands
    return sorted(pool, key=lambda c: (c["date"], c["time"] or "99:99"))[0]


# 中文数字/时间常见干扰：先粗过滤，避免把 "12:34" 当日期等

def extract_venue(text):
    if not text:
        return None
    m = VENUE_RE.search(text)
    if m:
        v = util.one_line(m.group(1), 90)
        v = v.strip(" ,.;:-")
        if len(v) >= 3:
            return v
    return None


def extract_address(text):
    if not text:
        return None
    # 1) 优先识别"на площади Победы"这类广场地址
    sq = SQUARE_RE.search(text)
    if sq:
        name = util.one_line(sq.group(1), 60).strip(" ,.;:-")
        if len(name) >= 3 and not ADDRESS_BAD_RE.search(name):
            return "площадь " + name
    m = ADDRESS_RE.search(text)
    if m:
        a = util.one_line(m.group(1), 90)
        a = a.strip(" ,.;:-")
        if len(a) >= 5 and not ADDRESS_BAD_RE.search(a):
            return a
    return None


def _city_pattern(name):
    """城市名 + 俄语变格词尾的正则（Минск/Минске/Минска…）。"""
    low = name.lower().replace("ё", "е")
    if low.endswith("а"):
        stem, ends = low[:-1], ["а", "е", "ы", "и", "у", "ю", "ой", "ей",
                                "ами", "ах", "ам", "ею"]
    elif low.endswith("я"):
        stem, ends = low[:-1], ["я", "е", "и", "ю", "ей", "й", "ями", "ях"]
    elif low.endswith("ь"):
        stem, ends = low[:-1], ["ь", "я", "ю", "е", "ем", "ём", "и", "ью"]
    elif low.endswith(("и", "ы")):
        last = low[-1]
        stem, ends = low[:-1], [last, "ей", "ам", "ами", "ах", "е", "ов"]
    elif low.endswith(("о", "е")):
        stem, ends = low, [""]
    else:
        stem, ends = low, ["", "а", "у", "е", "ом", "ем", "ы", "и",
                           "ов", "ам", "ами", "ах"]
    return re.compile(r"(?<![а-яё])" + re.escape(stem) +
                      r"(?:" + "|".join(ends) + r")?(?![а-яё])")


_CITY_PATTERNS = [(name, _city_pattern(name)) for name in CITIES]
# 城市形容词（Барановичского региона / Витебской области / Оршанский район …）
_CITY_ADJ_RAW = [
    ("Барановичи", r"барановичск\w*"), ("Борисов", r"борисовск\w*"),
    ("Витебск", r"витебск\w*"), ("Гомель", r"гомельск\w*"),
    ("Гродно", r"гродненск\w*"), ("Брест", r"брестск\w*"),
    ("Могилёв", r"могилевск\w*"), ("Бобруйск", r"бобруйск\w*"),
    ("Орша", r"оршанск\w*"), ("Жлобин", r"жлобинск\w*"),
    ("Мозырь", r"мозырск\w*"), ("Полоцк", r"полоцк\w*"),
    ("Пинск", r"пинск\w*"), ("Лида", r"лидск\w*"), ("Слуцк", r"слуцк\w*"),
    ("Молодечно", r"молодечненск\w*"), ("Кобрин", r"кобринск\w*"),
    ("Солигорск", r"солигорск\w*"), ("Светлогорск", r"светлогорск\w*"),
    ("Кричев", r"кричевск\w*"), ("Рогачёв", r"рогачевск\w*"),
    ("Осиповичи", r"осиповичск\w*"), ("Горки", r"горецк\w*"),
    ("Дзержинск", r"дзержинск\w*"), ("Смолевичи", r"смолевичск\w*"),
    ("Заславль", r"заславск\w*"), ("Логойск", r"логойск\w*"),
    ("Берёза", r"березовск\w*"), ("Ивацевичи", r"ивацевичск\w*"),
    ("Лунинец", r"лунинецк\w*"), ("Столин", r"столинск\w*"),
    ("Пружаны", r"пружанск\w*"), ("Сморгонь", r"сморгонск\w*"),
    ("Ошмяны", r"ошмянск\w*"), ("Поставы", r"поставск\w*"),
    ("Глубокое", r"глубокск\w*"), ("Лепель", r"лепельск\w*"),
    ("Браслав", r"браславск\w*"), ("Шклов", r"шкловск\w*"),
    ("Чаусы", r"чаусск\w*"), ("Климовичи", r"климовичск\w*"),
    ("Костюковичи", r"костюковичск\w*"), ("Хойники", r"хойникск\w*"),
    ("Калинковичи", r"калинковичск\w*"), ("Речица", r"речицк\w*"),
]
_CITY_ADJ_PATTERNS = [(name, re.compile(r"(?<![а-яё])" + pat)) for name, pat in _CITY_ADJ_RAW]


def extract_city(text, hint=None):
    """优先从文本里找城市（含变格形式）；找不到再用来源的默认城市 hint。"""
    if text:
        low = text.lower().replace("ё", "е")
        best = None
        best_pos = 10 ** 9
        for name, pat in _CITY_PATTERNS:
            m = pat.search(low)
            if m and m.start() < best_pos:
                best_pos = m.start()
                best = name
        for name, pat in _CITY_ADJ_PATTERNS:
            m = pat.search(low)
            if m and m.start() < best_pos:
                best_pos = m.start()
                best = name
        if best:
            return canonical_city(best)
    return canonical_city(hint) if hint else None


TIME_HHMM_RE = re.compile(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)\b")
SCHED_DATE_RE = re.compile(
    r"(\d{1,2})\s+(" + MONTH_RE + r")(?:\s+(\d{4}))?", re.UNICODE)


def extract_schedule(text, ref_dt=None):
    """从"排期表"式文本中抽取多场次：每个日期取最早时间。

    支持任意排版（换行/•列表/挤成一行）：
        "Расписание: • 4 декабря - 21:00 • 5 декабря - 14:30, 20:45"
        "26 декабря в 17:30\n30 декабря\n17:00 - мастер-класс"
    返回 [{"date": "YYYY-MM-DD", "time": "HH:MM"}, ...]（按出现顺序去重）
    """
    if not text:
        return []
    ref = ref_dt or util.now_minsk()
    low = text.lower().replace("ё", "е")
    matches = list(SCHED_DATE_RE.finditer(low))
    out, order = {}, []
    for i, m in enumerate(matches):
        day = int(m.group(1))
        mon = month_num(m.group(2))
        if not mon or not (1 <= day <= 31):
            continue
        yr = int(m.group(3)) if m.group(3) else None
        y, _ = _infer_year(mon, day, ref, yr)
        ds = _mk_date(y, mon, day)
        seg_end = matches[i + 1].start() if i + 1 < len(matches) else len(low)
        segment = low[m.start():seg_end]
        times = ["%02d:%02d" % (int(h), int(mi))
                 for h, mi in TIME_HHMM_RE.findall(segment)]
        if not times:
            continue
        t = min(times)
        if ds not in out:
            out[ds] = t
            order.append(ds)
        elif t < out[ds]:
            out[ds] = t
    return [{"date": d, "time": out[d]} for d in order]


_RECUR_DAILY_RE = re.compile(
    r"(?:ежедневн\w*|ежевечерн\w*|кажд\w+\s+(?:день|вечер\w*|ноч\w*|утр\w*)|"
    r"каждый\s+(?:день|вечер\w*)|каждодневн\w*)", re.I)
_RECUR_WEEKDAY_STEMS = [
    (r"понед[а-яё]*", 0), (r"вторн[а-яё]*", 1), (r"сред[а-яё]*", 2),
    (r"четверг[а-яё]*", 3), (r"пятниц[а-яё]*", 4), (r"суббот[а-яё]*", 5),
    (r"воскресень[а-яё]*", 6),
]
_RECUR_NON_EXPAND_CATS = {"exhibition", "excursion", "fair"}


def _recur_weekdays(low):
    """返回重复星期集合；没有“每…”类触发时返回 None。"""
    days = set()
    if re.search(r"\bпо\s+выходным\b", low):
        days |= {5, 6}
    if re.search(r"\bпо\s+будням\b", low):
        days |= {0, 1, 2, 3, 4}
    for m in re.finditer(r"кажд\w+\s+([^.;!?\n]{0,90})", low):
        chunk = m.group(1)
        for pat, num in _RECUR_WEEKDAY_STEMS:
            if re.search(r"\b" + pat, chunk):
                days.add(num)
    for m in re.finditer(
            r"\bпо\s+((?:понед[а-яё]*|вторн[а-яё]*|сред[а-яё]*|четверг[а-яё]*|"
            r"пятниц[а-яё]*|суббот[а-яё]*|воскресень[а-яё]*)[^.;!?\n]{0,80})", low):
        chunk = m.group(1)
        for pat, num in _RECUR_WEEKDAY_STEMS:
            if re.search(r"\b" + pat, chunk):
                days.add(num)
    return days or None


def _recur_time(low, trig_pos, default):
    """从触发词后的短语里取开始时间（“каждую субботу с 18:00 …”）。"""
    seg = low[trig_pos:trig_pos + 140]
    m = re.search(r"(?:\bс|\bв)\s*([01]?\d|2[0-3])[:.]([0-5]\d)", seg)
    if m:
        return "%02d:%02d" % (int(m.group(1)), int(m.group(2)))
    return default


def _recur_start_override(low, trig_pos, ref):
    """触发词前最近一处 “с 22 декабря” 可作为开始日期（如不是区间右端）。"""
    seg = low[:trig_pos]
    ms = list(re.finditer(r"\bс\s+(\d{1,2})\s*(" + MONTH_RE + r")(?:\s+(\d{4}))?", seg, re.UNICODE))
    if not ms:
        return None
    m = ms[-1]
    mon = month_num(m.group(2))
    d = int(m.group(1))
    if not mon or not 1 <= d <= 31:
        return None
    y, _ = _infer_year(mon, d, ref, int(m.group(3)) if m.group(3) else None)
    return _mk_date(y, mon, d)


def recurring_occurrences(text, ref_dt, primary, time_val=None, category=None):
    """P59：把 “ежедневно с 26 декабря по 7 января” / “каждую субботу до 9 января”
    这类重复日程展开为逐日/逐周 occurrence 列表。

    只在识别出重复触发词且能确定起止范围时返回；展览/集市这类长期场馆用区间展示，
    不做逐日拆分。返回 [{date,end_date:None,time,all_day}] 或 []。
    """
    if not text:
        return []
    if (category or "").lower() in _RECUR_NON_EXPAND_CATS:
        return []
    low = text.lower().replace("ё", "е")
    wd = _recur_weekdays(low)
    dm = _RECUR_DAILY_RE.search(low)
    daily = bool(dm)
    if not wd and not daily:
        return []
    trig = dm.start() if (daily and dm) else low.find("кажд")
    if trig < 0:
        trig = 0
    ref = ref_dt or util.now_minsk()
    ref_day = ref.date() if hasattr(ref, "date") else datetime.fromisoformat(str(ref)[:10]).date()
    cands = extract_datetimes(text, ref)
    rngs = [c for c in cands if c.get("end_date") and c["end_date"] > c["date"]]
    start = end = None
    if rngs:
        def _span(c):
            try:
                return (datetime.fromisoformat(c["end_date"]) - datetime.fromisoformat(c["date"])).days
            except ValueError:
                return 0
        r = max(rngs, key=_span)
        start, end = r["date"], r["end_date"]
        if daily:
            ov = _recur_start_override(low, trig, ref)
            if ov and ov < start:
                start = ov
    else:
        dates_only = sorted({c["date"] for c in cands if c.get("date")})
        if not dates_only:
            return []
        end = dates_only[-1]
        if daily:
            start = min([ref_day.isoformat()] + [d for d in dates_only if d <= end])
            ov = _recur_start_override(low, trig, ref)
            if ov and ov <= end:
                start = min(start, ov)
        else:
            start = ref_day.isoformat()
            ov = _recur_start_override(low, trig, ref)
            if ov and ov <= end:
                start = min(start, ov)
    # “откроется 15 декабря” / “открытие состоится 18 декабря” 这类开场日期不早于发帖日。
    mo = re.search(r"(?:откро\w+|начн[её]т\w*|старту\w+|открытие\s+(?:состоится|пройд[её]т|запланирован\w*))"
                   r"[^.]{0,50}?(\d{1,2})\s*(" + MONTH_RE + r")(?:\s+(\d{4}))?", low[:max(trig, 80)], re.UNICODE)
    if mo:
        _mon = month_num(mo.group(2))
        _d = int(mo.group(1))
        if _mon and 1 <= _d <= 31:
            _y, _ = _infer_year(_mon, _d, ref, int(mo.group(3)) if mo.group(3) else None)
            _od = _mk_date(_y, _mon, _d)
            if _od and start and end and start < _od <= end:
                start = _od
    if not start or not end or start > end:
        return []
    try:
        s = datetime.fromisoformat(start).date()
        e = datetime.fromisoformat(end).date()
    except ValueError:
        return []
    if (e - s).days > 62:
        return []
    days = set()
    cur = s
    while cur <= e:
        if daily or (wd and cur.weekday() in wd):
            days.add(cur.isoformat())
        cur += timedelta(days=1)
    if wd:
        # 节假日/特别场次可能在非周末：把文本里明确出现的日期也纳入。
        for c in cands:
            if c.get("date") and start <= c["date"] <= end:
                days.add(c["date"])
    if not days:
        return []
    t = _recur_time(low, trig, time_val)
    # P59：个别日常场地“в будни — с 17:00, в выходные … — с 12:00”，按星期取开始时间。
    wk = re.search(r"в\s+будни[^.;]{0,25}?с\s*([01]?\d|2[0-3])[:.]([0-5]\d)", low)
    we = re.search(r"в\s+выходн\w*[^.;]{0,60}?с\s*([01]?\d|2[0-3])[:.]([0-5]\d)", low)
    out = []
    for d in sorted(days):
        td = t
        if daily and wk and we:
            try:
                wd = datetime.fromisoformat(d).weekday()
            except ValueError:
                wd = 0
            if wd < 5:
                td = "%02d:%02d" % (int(wk.group(1)), int(wk.group(2)))
            else:
                td = "%02d:%02d" % (int(we.group(1)), int(we.group(2)))
        out.append({"date": d, "end_date": None, "time": td, "all_day": not bool(td)})
    return out


def weekday_ru(date_str):
    d = datetime.strptime(date_str[:10], "%Y-%m-%d")
    return ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][d.weekday()]

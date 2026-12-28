# -*- coding: utf-8 -*-
"""P61 采集器 2.0 的纯函数契约：LLM 输出清洗 + 日程展开 + 校验。

这里不依赖网络/数据库，便于单测；`gate.py` 只负责调用 LLM、缓存和批处理。
"""
import re
from datetime import date as _date, datetime as _datetime, time as _time, timedelta as _td

from .. import dates, util

CATEGORIES = [
    "theater", "concert", "festival", "exhibition", "sport", "kids", "show",
    "excursion", "masterclass", "meeting", "party", "fair", "cinema", "standup", "other",
]
_CAT_ALIASES = {
    "театр": "theater", "спектакль": "theater", "концерт": "concert", "фестиваль": "festival",
    "выставка": "exhibition", "спорт": "sport", "дети": "kids", "детям": "kids", "шоу": "show",
    "экскурсия": "excursion", "мастер-класс": "masterclass", "мастер класс": "masterclass",
    "встреча": "meeting", "вечеринка": "party", "ярмарка": "fair", "кино": "cinema",
    "стендап": "standup", "другое": "other", "лекция": "meeting", "праздник": "festival",
}
_MAX_EVENTS_PER_POST = 12
_MAX_OCCURRENCES = 150
_COLLAPSE_DAYS = 7
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TIME_TOKEN_RE = re.compile(r"(\d{1,2})[:.](\d{2})")


def content_hash(text: str) -> str:
    import hashlib
    return hashlib.sha1((text or "").strip().encode("utf-8")).hexdigest()[:16]


def norm_text(s, limit=140) -> str:
    """去掉表情/控制字符、压缩空白；null 字面量视为空。"""
    s = str(s or "").strip()
    if s.lower() in ("null", "none", "-", "—", "нет", "n/a"):
        return ""
    try:
        s = util.strip_emoji(s)
    except Exception:  # noqa: BLE001
        pass
    s = re.sub(r"[\ufe0f\u200d]+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:limit].strip()


def norm_title(s) -> str:
    t = norm_text(s, 160)
    # 只在标题整体被引号包裹时去掉外层引号；不要把 “Выставка «Моя Беларусь»” 的右引号剪掉。
    if len(t) >= 2 and ((t[0] == "«" and t[-1] == "»") or (t[0] in "\"'“”„" and t[-1] in "\"'“”„")):
        t = t[1:-1].strip()
    return t[:140]


def norm_city(s) -> str:
    s = norm_text(s, 60)
    s = re.sub(r"^(?:г\.|город)\s*", "", s, flags=re.I).strip(" .,;")
    if not s:
        return ""
    try:
        got = dates.extract_city(s, None)
        if got:
            return got
    except Exception:  # noqa: BLE001
        pass
    return s[:40]


def valid_date(s) -> str:
    s = str(s or "").strip()[:10]
    if not _DATE_RE.match(s):
        return ""
    try:
        return _date.fromisoformat(s).isoformat()
    except ValueError:
        return ""


def norm_time(s) -> str:
    """规范时间：HH:MM / HH:MM–HH:MM / 多个用逗号分隔。保留原文的时段范围。"""
    raw = str(s or "").strip().replace("—", "–").replace("−", "–").replace(".", ":")
    if not raw or raw.lower() in ("null", "none", "весь день", "круглосуточно"):
        return ""
    parts = []
    for seg in re.split(r"\s*[,;]\s*", raw):
        seg = seg.strip()
        if not seg:
            continue
        m = re.fullmatch(r"(\d{1,2}):(\d{2})\s*(?:[–-]\s*(\d{1,2}):(\d{2}))?", seg)
        if not m:
            return ""
        hh1, mm1 = int(m.group(1)), int(m.group(2))
        if hh1 > 23 or mm1 > 59:
            return ""
        if m.group(3) is not None:
            hh2, mm2 = int(m.group(3)), int(m.group(4))
            if hh2 > 23 or mm2 > 59:
                return ""
            parts.append(f"{hh1:02d}:{mm1:02d}–{hh2:02d}:{mm2:02d}")
        else:
            parts.append(f"{hh1:02d}:{mm1:02d}")
    return ", ".join(parts)[:80]


def _as_bool(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    s = str(v or "").strip().lower()
    if s in ("true", "1", "yes", "да", "так"):
        return True
    if s in ("false", "0", "no", "нет", "не"):
        return False
    return None


def norm_is_free(v, text: str):
    """只有原文明确出现“免费/вход свободный”等字样才保留 is_free=1，避免模型误标。"""
    b = _as_bool(v)
    if b is None:
        return None
    low = (text or "").lower().replace("ё", "е")
    free_cue = bool(re.search(r"бесплат|свободн\w*\s+вход|вход\s+свободн|free|бясплатн|безкоштов", low))
    if b:
        return 1 if free_cue else None
    # 明确 false（收费）：若原文同时没有付费/价格词，不强行覆盖为空
    paid_cue = bool(re.search(r"билет|вход|плат|цен|стоимост|руб|byn|бесплат", low))
    return 0 if paid_cue else None


def norm_price(v) -> str:
    s = norm_text(v, 80)
    if s.lower() in ("null", "none", "0", "0.0", "0,0"):
        return ""
    return s[:60]


def _ints(v):
    out = []
    if isinstance(v, (list, tuple)):
        for x in v:
            try:
                n = int(x)
            except (TypeError, ValueError):
                continue
            if 1 <= n <= 7 and n not in out:
                out.append(n)
    return sorted(out)


def _weekday_iso(d: _date) -> int:
    return d.isoweekday()


def _iter_days(a: _date, b: _date):
    cur = a
    while cur <= b:
        yield cur
        cur += _td(days=1)


def expand_schedule(ev: dict, today: _date, days_ahead: int = 180, default_start: str = "",
                    text: str = ""):
    """把结构化日程规格展开成 occurrences（ISO 日期），纯函数、可单测。

    规格优先级：`dates` 明确日期列表 > `start_date` + `end_date` + `weekdays` > 单日。
    连续每日且 ≥7 天 → 折叠为一个区间 occurrence（与 P60 的長活动约定一致）；
    2–6 天短区间逐日拆开；每周/周末等稀疏日程逐日列出（不折叠成区间）。
    过去日期被过滤（区间开始日可早于今天，以便正确显示“12月26日 – 1月7日”）。
    """
    horizon = today + _td(days=max(1, int(days_ahead or 180)))
    floor = today - _td(days=90)
    time_s = norm_time(ev.get("time"))
    wd = _ints(ev.get("weekdays"))
    all_days = len(wd) >= 7
    if all_days:
        wd = []

    raw_dates = ev.get("dates")
    if isinstance(raw_dates, list) and raw_dates:
        ds = []
        for x in raw_dates:
            d = valid_date(x)
            if d and today <= _date.fromisoformat(d) <= horizon and d not in ds:
                ds.append(d)
        ds.sort()
        if not ds:
            return []
        return [{"date": d, "end_date": None, "time": time_s, "all_day": not bool(time_s)} for d in ds]

    s = valid_date(ev.get("start_date") or ev.get("date"))
    e = valid_date(ev.get("end_date"))
    if not s and e:
        # Модель иногда возвращает только «до <даты>» для уже идущего события.
        # В таком случае началом считаем дату публикации поста (или сегодня).
        s = valid_date(default_start) or today.isoformat()
    if not s:
        return []
    sd = _date.fromisoformat(s)
    ed = _date.fromisoformat(e) if e else None
    if ed is None and all_days and text:
        # «Ежедневно с 22 декабря», без явного окончания: берём последнюю дату,
        # упомянутую в тексте (например, сокращённые дни «…1 и 7 января»).
        try:
            ds = []
            for x in dates.extract_datetimes(text, _datetime.combine(sd, _time(12, 0))):
                if not isinstance(x, dict):
                    continue
                # «1 и 7 января» возвращается как interval 01.01–07.01: берём конец.
                ds.append(x.get("end_date") or x.get("date"))
            ds = [x for x in ds if valid_date(x)]
            if ds:
                mx = max(ds)
                if _date.fromisoformat(mx) > sd:
                    ed = _date.fromisoformat(mx)
        except Exception:  # noqa: BLE001 — эвристика только дополняет, не ломает
            pass
    if ed and ed < sd:
        ed = sd
    if ed and ed > horizon:
        ed = horizon
    if sd > horizon or (ed and ed < today):
        return []

    if ed and wd:
        out = []
        for d in _iter_days(sd, ed):
            if _weekday_iso(d) in wd and d >= today:
                out.append({"date": d.isoformat(), "end_date": None, "time": time_s,
                            "all_day": not bool(time_s)})
                if len(out) >= _MAX_OCCURRENCES:
                    break
        return out

    if ed:
        if (ed - sd).days + 1 >= _COLLAPSE_DAYS:
            # 長活动区间：原样保留开始日（可早于今天）；时间置空（与 P60/前端“全天/多日”一致）。
            return [{"date": sd.isoformat(), "end_date": ed.isoformat(), "time": None, "all_day": True}]
        out = []
        for d in _iter_days(sd, ed):
            if d < today:
                continue
            out.append({"date": d.isoformat(), "end_date": None, "time": time_s,
                        "all_day": not bool(time_s)})
        return out

    if wd:
        # “каждую субботу” 没有写截止日：抓取此后 4 周（与旧 recurring 的经验范围一致），不折叠。
        end2 = min(sd + _td(days=27), horizon)
        out = []
        for d in _iter_days(sd, end2):
            if _weekday_iso(d) in wd and d >= today:
                out.append({"date": d.isoformat(), "end_date": None, "time": time_s,
                            "all_day": not bool(time_s)})
        return out

    if sd < today:
        return []
    return [{"date": sd.isoformat(), "end_date": None, "time": time_s, "all_day": not bool(time_s)}]


def normalize_event(ev: dict, text: str, today: _date, days_ahead: int = 180, src_city: str = "",
                    src_start: str = ""):
    """清洗单个 LLM 事件对象；无效返回 None。"""
    ev = ev or {}
    title = norm_title(ev.get("title"))
    if len(title) < 2:
        return None
    cat = str(ev.get("category") or "").strip().lower()
    cat = _CAT_ALIASES.get(cat, cat)
    if cat not in CATEGORIES:
        cat = "other"
    occs = expand_schedule(ev, today, days_ahead, default_start=src_start, text=text)
    if not occs:
        return None
    city = norm_city(ev.get("city")) or norm_city(src_city)
    venue = norm_text(ev.get("venue"), 100)
    address = norm_text(ev.get("address"), 120)
    try:
        conf = max(0.0, min(1.0, float(ev.get("confidence") or 0.0)))
    except (TypeError, ValueError):
        conf = 0.0
    return {
        "title": title, "category": cat, "city": city, "venue": venue, "address": address,
        "time": norm_time(ev.get("time")), "is_free": norm_is_free(ev.get("is_free"), text),
        "price": norm_price(ev.get("price")), "confidence": conf,
        "occurrences": occs,
    }


def _covered_dates(occs):
    """Every calendar date covered by an event's occurrences (ranges included)."""
    out = set()
    for o in occs or []:
        a = o.get("date")
        if not a:
            continue
        b = o.get("end_date") or a
        try:
            d0 = _date.fromisoformat(a)
            d1 = _date.fromisoformat(b) if b else d0
        except ValueError:
            continue
        for d in _iter_days(d0, d1):
            out.add(d.isoformat())
    return out


def merge_recurring_occurrences(ne: dict, text: str, today: _date, ref_dt=None,
                                allow=False):
    """P61 → P59 fallback: LLM 漏掉 «каждую субботу/ежедневно» 时补全确定性的重复日期。

    只对单活动帖、且 LLM 没有给 weekdays 的情况调用。已有显式日期/区间优先；
    若补出的日期连续 ≥7 天，则按 P60 约定折叠为一个区间 occurrence。
    返回本次补到的日期列表（已存在的日期不计）。
    """
    if not allow or not text:
        return []
    try:
        rec = dates.recurring_occurrences(text, ref_dt or _datetime.combine(today, _time(12, 0)),
                                          None, ne.get("time"), ne.get("category"))
    except Exception:  # noqa: BLE001 — 重复解析只是补全，不能破坏主流程
        return []
    if not rec:
        return []
    covered = _covered_dates(ne.get("occurrences"))
    today_s = today.isoformat()
    missing = [o for o in rec if o.get("date") and o["date"] >= today_s and o["date"] not in covered]
    if not missing:
        return []
    ds = sorted(o["date"] for o in rec if o.get("date"))
    try:
        first = _date.fromisoformat(ds[0])
        last = _date.fromisoformat(ds[-1])
    except (ValueError, IndexError):
        return []
    span = (last - first).days + 1
    if len(ds) == span and span >= _COLLAPSE_DAYS:
        ne["occurrences"] = [{"date": ds[0], "end_date": ds[-1], "time": None, "all_day": True}]
        return [o["date"] for o in missing]
    for o in missing:
        t = ne.get("time") or o.get("time") or ""
        ne["occurrences"].append({"date": o["date"], "end_date": None,
                                  "time": t, "all_day": not bool(t)})
    ne["occurrences"].sort(key=lambda x: (x.get("date") or "", x.get("end_date") or ""))
    return [o["date"] for o in missing]


def normalize_decision(d: dict, text: str, today: _date, days_ahead: int = 180,
                       src_city: str = "", src_default_category: str = "",
                       src_start: str = "") -> dict:
    """把单个帖子的 LLM 输出清洗成固定 decision（含 events_norm / 兼容旧字段）。"""
    d = d or {}
    raw_ev = d.get("events")
    events = []
    ref_dt = None
    if src_start:
        try:
            ref_dt = _datetime.fromisoformat(src_start[:10] + "T12:00:00")
        except ValueError:
            ref_dt = None
    if isinstance(raw_ev, list):
        raw_dicts = [e for e in raw_ev if isinstance(e, dict)]
        single_post_event = len(raw_dicts) == 1
        for e in raw_dicts:
            ne = normalize_event(e, text, today, days_ahead, src_city, src_start)
            if ne:
                # P61 真实发现：LLM 可能只列特殊日期而漏掉 «каждую субботу…»。
                # 仅单活动帖 + LLM 没给 weekdays 时，用 P59 的确定性解析补日期。
                merge_recurring_occurrences(
                    ne, text, today, ref_dt,
                    allow=bool(single_post_event and not e.get("weekdays")),
                )
                events.append(ne)
            if len(events) >= _MAX_EVENTS_PER_POST:
                break
    is_event = bool(events)
    # 同一帖多个重复事件/同一天重复：去重（按标题归一 + 日期 + 时间）
    seen = set()
    uniq = []
    for ne in events:
        occs2 = []
        for o in ne["occurrences"]:
            key = (util.norm_key(ne["title"])[:70], o["date"], o.get("end_date") or "", o.get("time") or "")
            if key in seen:
                continue
            seen.add(key)
            occs2.append(o)
        if occs2:
            ne2 = dict(ne)
            ne2["occurrences"] = occs2
            uniq.append(ne2)
    events = uniq
    is_event = bool(events)
    first = events[0] if events else {}
    try:
        conf = max([float(e.get("confidence") or 0) for e in events] or [0.0])
    except (TypeError, ValueError):
        conf = 0.0
    if not events:
        try:
            conf = float(d.get("confidence") or 0.0)
        except (TypeError, ValueError):
            conf = 0.0
    # 兼容旧 collector_decisions 字段（构建期 _verified_urls 需要 is_event=1）
    occ0 = (first.get("occurrences") or [{}])[0]
    date0 = occ0.get("end_date") if occ0.get("end_date") else (occ0.get("date") or "")
    return {
        "is_event": is_event,
        "events": events,
        "category": (first.get("category") or (src_default_category if is_event else "") or ""),
        "title": first.get("title") or "",
        "is_free": first.get("is_free"),
        "price": first.get("price") or "",
        "venue": first.get("venue") or "",
        "address": first.get("address") or "",
        "date": date0 or "",
        "time": (first.get("time") or ""),
        "city": first.get("city") or "",
        "confidence": float(conf or 0.0),
        "reason": norm_text(d.get("reason"), 240) or ("event" if is_event else "not_event"),
        "info_category": str(d.get("info_category") or "").strip().lower() or "",
        "info_title": norm_text(d.get("info_title"), 200),
        "llm_used": 1, "manual_protect": 0, "fallback": False,
        "warnings": [],
        # Сохраняем исходное мнение LLM: если оно «событие», но расписание не
        # разобралось, core обязан откатиться на старый экстрактор, а не удалять
        # уже существующие события.
        "llm_claimed_event": bool(d.get("is_event")),
    }


def scheduled_dates(decision: dict):
    """返回 decision 中所有 occurrence 的 date 集合（兼容旧单事件 decision）。"""
    out = set()
    for ev in decision.get("events") or []:
        for o in ev.get("occurrences") or []:
            if o.get("date"):
                out.add(o["date"])
            if o.get("end_date"):
                out.add(o["end_date"])
    return out

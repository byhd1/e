# -*- coding: utf-8 -*-
"""把库里的活动渲染成一个可直接双击打开的可搜索静态网站。"""
import csv
import json
import re
from datetime import datetime, timedelta

from . import util

CAT_LABELS = {
    "concert": "音乐会", "theater": "戏剧", "exhibition": "展览",
    "festival": "节庆", "fair": "集市", "cinema": "电影",
    "excursion": "导览", "masterclass": "课程/讲座", "kids": "亲子",
    "sport": "体育", "party": "派对", "standup": "脱口秀",
    "quiz": "问答", "show": "演出/秀", "meeting": "见面会", "other": "其他",
}
CAT_ORDER = ["concert", "theater", "exhibition", "festival", "fair", "cinema",
             "show", "standup", "party", "kids", "masterclass", "excursion",
             "sport", "quiz", "meeting", "other"]

WEEKDAY_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def _weekday_cn(date_str):
    try:
        d = datetime.strptime(date_str[:10], "%Y-%m-%d")
        return WEEKDAY_CN[d.weekday()]
    except ValueError:
        return ""


def _apply_filters(events, settings, extra_rejected=None, verified_urls=None):
    """人工审核机制：按配置里的关键词/标题/来源黑名单过滤活动。"""
    filt = settings.get("filters") or {}
    block_kw = [str(k).lower() for k in (filt.get("block_keywords") or []) if k]
    block_titles = [str(k).lower() for k in (filt.get("block_titles") or []) if k]
    block_sources = {str(s) for s in (filt.get("block_sources") or [])}
    kept, blocked = [], []
    for e in events:
        if verified_urls and (e.get("url") or "").split("#")[0].rstrip("/") in verified_urls:
            kept.append(e)
            continue
        blob = ((e.get("title") or "") + " " + (e.get("description") or "")).lower()
        src_ids = {s for s in (e.get("sources") or "").split(",") if s}
        reason = None
        if block_sources & src_ids:
            reason = "来源黑名单"
        elif any(k in blob for k in block_kw):
            reason = "关键词黑名单"
        elif any(t in blob for t in block_titles):
            reason = "标题黑名单"
        if reason:
            blocked.append({"title": e.get("title"), "reason": reason,
                            "source": e.get("source_name")})
            continue
        kept.append(e)
    all_blocked = (extra_rejected or []) + blocked
    if all_blocked:
        util.log(f"审核过滤：已隐藏 {len(all_blocked)} 条不符合的活动")
        try:
            util.save_json(util.DATA_DIR / "rejected.json", all_blocked[:300])
        except Exception:
            pass
    return kept, all_blocked


def _load_opening_hours_i18n():
    """P36: 7 个开放时间文案 × 76 语种的人工机翻表（缺失时静默回退到原俄文）。"""
    try:
        data = json.loads((util.DATA_DIR / "opening_hours_i18n.json").read_text(encoding="utf-8"))
        strings = data.get("strings") or {}
        return strings if isinstance(strings, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _merge_opening_hours_i18n(oh, existing, table=None):
    """合并机翻表和人工覆盖；人工值优先级最高。"""
    merged = dict((table if table is not None else _load_opening_hours_i18n()).get(oh) or {})
    existing = existing or {}
    if isinstance(existing, dict):
        merged.update({k: v for k, v in existing.items() if isinstance(v, str) and v.strip()})
    return merged


def _load_price_notes_i18n():
    """P38: 条件价格说明（如开幕日免费、其他日期收费）的 76 语种表，按 event id 索引。"""
    try:
        data = json.loads((util.DATA_DIR / "price_notes_i18n.json").read_text(encoding="utf-8"))
        notes = data.get("notes") or {}
        return notes if isinstance(notes, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _merge_price_note_i18n(eid, existing, table=None):
    """按 event id 合并价格说明机翻表与人工覆盖；人工值优先。"""
    merged = dict((table if table is not None else _load_price_notes_i18n()).get(eid) or {})
    existing = existing or {}
    if isinstance(existing, dict):
        merged.update({k: v for k, v in existing.items() if isinstance(v, str) and v.strip()})
    return merged


def render(cfg, events, sources_meta, infos=None, rule_rejected=None, verified_urls=None):
    settings = cfg.get("settings", {})
    util.ensure_dirs()
    events, rejected = _apply_filters(events, settings, rule_rejected, verified_urls=verified_urls)
    infos = infos or []

    # ---- 翻译活动标题 + 城市名（结果带缓存，不会重复请求） ----
    tr_cfg = settings.get("translation") or {}
    codes = tr_cfg.get("langs") or ["zh-CN", "en", "hi", "si"]
    lang_map = {}
    for code in codes:
        short = "zh" if code.lower().startswith("zh") else code.lower().split("-")[0]
        lang_map[short] = code
    translated = {}
    cities_i18n = {}
    try:
        from .translate import Translator
        tr = Translator(settings)
        titles = [e.get("title") or "" for e in events]
        # P2：人工复核条目的具体适用范围也做本地化（BY/CITY 由前端用现有本地化标签/城市名）
        try:
            _review_cfg = util.load_json(util.CONFIG_DIR / "info_review.json", {}) or {}
        except Exception:  # noqa: BLE001
            _review_cfg = {}
        _scope_srcs = sorted({str(v.get("scope") or "") for v in (_review_cfg.get("items") or {}).values()
                              if v.get("keep") and str(v.get("scope") or "") not in ("", "BY", "CITY")})
        titles += _scope_srcs
        titles = [t for t in titles if t]
        codes_list = list(lang_map.values())
        if tr.enabled and titles:
            all_tr = tr.translate_all(titles, codes_list)
            for short, full in lang_map.items():
                translated[short] = all_tr.get(full) or {}
        # 城市名翻译（数量少、一次性）
        city_names = sorted({e.get("city") for e in events if e.get("city")})
        if tr.enabled and city_names:
            city_tr = tr.translate_all(city_names, codes_list)
            for city in city_names:
                per = {}
                for short, full in lang_map.items():
                    v = (city_tr.get(full) or {}).get(city)
                    if v:
                        per[short] = v
                if per:
                    cities_i18n[city] = per
        tr.save()
        util.log(f"翻译：本次处理 {tr.used} 字符，缓存 {len(tr.cache)} 条，"
                 f"城市 {len(cities_i18n)} 个")
    except Exception as e:  # noqa: BLE001
        util.log(f"翻译跳过：{e}")

    # ---- 界面文字翻译（P28：71 种生成语言；原有 17 + 新增 54） ----
    ui_i18n = {}
    try:
        from .translate import Translator
        tr = Translator(settings)
        NEW_CODES = [
            "be", "ta", "bn", "ar", "fr", "he", "fa", "kk", "ko", "lt",
            "dv", "mn", "ur", "tk", "tr", "uz", "uk", "sq", "hy", "az",
            "bs", "bg", "ca", "hr", "cs", "da", "nl", "et", "fo", "fi",
            "gl", "ka", "de", "el", "kl", "hu", "is", "ga", "it", "lv",
            "lb", "mk", "mt", "cnr", "se", "no", "pl", "pt", "ro", "rm",
            "gd", "sr", "sk", "sl", "es", "sv", "cy", "eu", "ky", "tg",
            "kaa", "ms", "id", "th", "vi", "km", "lo", "my", "fil", "tet",
            "ja",
        ]
        UI_STRINGS = {
            "siteTitle": "Belarus Events Calendar",
            "subtitle": "Auto-aggregated from venue websites and public Telegram channels",
            "heroQuote": "The world deserves a closer look; life deserves to be savored slowly.",
            "heroQuote2": "Take a break and enjoy life.",
            "heroQuote3": "Scheduling happiness is also an important thing to do.",
            "heroQuote4": "Even when busy, leave a little blank space for life.",
            "heroQuote5": "May every today be worth remembering gently.",
            "heroQuote6": "Clouds drift at their own ease; winds blow in their own direction.",
            "heroQuote7": "Some good things need no waiting — they are hidden in today.",
            "heroQuote8": "Life's brilliance is often hidden in the unknown.",
            "heroQuote9": "Every stretch of landscape brings its own breeze; the whole journey is beautiful.",
            "heroQuote10": "Don't schedule everything — leave some time for yourself.",
            "updated": "Updated",
            "minskTime": "Minsk time",
            "futureEvents": "Upcoming",
            "totalEvents": "In database",
            "sources": "Sources",
            "newCountFmt": "Published today: {n}",
            "clearFilters": "Clear all filters",
            "browseAll": "Browse all events",
            "openSource": "Open source page",
            "addToCalendar": "Add to calendar",
            "shareEvent": "Share event",
            "eventLinkCopied": "Event link copied",
            "close": "Close",
            "eventDetails": "Event details",
            "mapLabel": "Map",
            "collectionNewYear": "New Year & Christmas",
            "newYearChip": "New Year",
            "weekendChip": "Weekend",
            "nyBannerSub": "Trees, shows, fairs & concerts",
            "seeCollection": "See all",
            "tripToolsCollapse": "Collapse",
            "tripToolsExpand": "Expand",
            "tripRemoved": "Removed from trip",
            "tripAddTitle": "Add to my trip",
            "tripRemoveTitle": "Click again to remove",
            "tripTools": "Travel & booking tools",
            "tripOngoing": "Ongoing · until {date}",
            "tripLocating": "Locating addresses…",
            "tripMore": "⋯ More",
            "tripGuide1": "Search above to add an event, or tap “＋ Trip” on the events page",
            "tripGuide2": "Fill in your stay address for each day",
            "tripGuide3": "Tap “Transit route” for live directions",
            "tripGoEvents": "Browse events",
            "tripPlanOpen": "＋ Add travel plan",
            "tripPlanEdit": "Edit travel plan",
            "tripPlanClose": "Hide travel plan",
            "tripOriginHint": "Routes start from today's stay address; you can set another start in the travel plan",
            "tripFromShort": "From",
            "tripLodgingHint": "Fill it once — all routes for the day start here; no need to type the city, it is added automatically",
            "tabTrip": "My trip",
            "tripAdd": "＋ Trip",
            "tripAdded": "✓ In trip",
            "tripNoTrips": "No trips yet. Search above to add an event, or tap “＋ Trip” on the events page.",
            "tripEmptyActive": "This trip is empty. Search above to add an event, or browse the events page.",
            "tripPickTitle": "Add an event to this trip",
            "tripPickPh": "Search event, venue or city…",
            "tripPickHint": "Type a keyword — up to 6 results; tap one to add it to your trip",
            "tripPickNo": "No matching events — try another keyword",
            "nowOngoing": "Happening now",
            "endedLabel": "Ended",
            "endedToday": "Ended today",
            "multiDayGroup": "Multi-day events",
            "backToTop": "Back to top",
            "mapCreditPrefix": "Schematic map — not official and not for navigation. Outline:",
            "tripNew": "＋ New trip",
            "tripRename": "Rename",
            "tripDelete": "Delete",
            "tripExport": "Export",
            "tripImport": "Import",
            "tripShare": "Share",
            "tripNamePrompt": "Trip name",
            "tripDefaultName": "My trip",
            "tripConfirmDelete": "Delete this trip?",
            "tripConfirmShare": "Import shared trip “{title}”?",
            "tripImported": "Trip imported: {title}",
            "tripShareCopied": "Share link copied",
            "tripShareFail": "Could not copy automatically — copy the link manually",
            "tripBadImport": "Import failed: invalid file",
            "tripStorageHint": "Trips are stored only in this browser and are never uploaded; export a backup regularly.",
            "tripLodging": "🏨 Stay address (for routes)",
            "tripNotes": "📝 Notes for the day (optional)",
            "tripAddCustom": "＋ Add custom item",
            "tripCustomPrompt": "Custom item title (e.g. airport, groceries)",
            "tripEmptyDay": "Nothing planned for this day",
            "tripFrom": "From (defaults to stay address)",
            "tripMode": "Transport",
            "tripModeAny": "Not set",
            "tripModeBus": "Bus/metro",
            "tripModeWalk": "Walk",
            "tripModeCar": "Car/taxi",
            "tripModeTrain": "Train/coach",
            "tripLine": "Route/line (e.g. bus 1, metro line 2)",
            "tripNote": "Note (what first, tips)",
            "tripBooking": "Booking (ref/phone)",
            "tripRouteBus": "🚌 Transit route",
            "tripRouteWalk": "🚶 Walking route",
            "tripRouteCar": "🚗 Driving route",
            "tripMap": "📍 Map",
            "tripDayRoute": "🗺 Day route",
            "tripNeedOrigin": "Set today's stay address or the item's “From” first",
            "tripEnded": "Ended",
            "tripTbd": "Time TBD",
            "tripRemove": "Remove",
            "tripDone": "Done",
            "tripMoveUp": "Up",
            "tripMoveDown": "Down",
            "tripCustom": "Custom",
            "tripNoData": "No trip data to export",
            "tripCustomTitle": "Title",
            "searchPh": "Search events, venues, addresses or cities…",
            "labelTime": "When",
            "labelCat": "Category",
            "labelCity": "City",
            "labelPrice": "Price",
            "labelSource": "Source",
            "all": "All",
            "today": "Today",
            "tomorrow": "Tomorrow",
            "week": "Next 7 days",
            "month": "Next 30 days",
            "upcomingAll": "Upcoming",
            "pastEvents": "Past",
            "allTime": "All time",
            "free": "Free",
            "paid": "Paid",
            "unlabeled": "Unlabeled",
            "trainTickets": "Train tickets",
            "busTickets": "Bus tickets",
            "flightRoutes": "Global flight routes",
            "travelKufar": "Hotel & guesthouse booking (Kufar Travel)",
            "hostelBooking": "Hostel booking (Yandex Maps)",
            "internetCafe": "Internet cafés (overnight stay) (Yandex Maps)",
            "weather": "Weather (Ventusky)",
            "currency": "Currency rates",
            "lawLink": "Belarusian legislation",
            "kfc": "KFC (kfc.by)",
            "feedback": "Feedback",
            "tabEvents": "Events",
            "tabInfo": "Laws & rules",
            "infoLaw": "Laws",
            "infoTraffic": "Traffic rules",
            "infoRoad": "Roads",
            "infoChecks": "Checks",
            "infoEmptyTitle": "No new laws or rules yet",
            "infoEmptySub": "New laws, traffic rules, road closures and checks appear here automatically",
            "infoPosted": "posted",
            "copyAddress": "Copy address",
            "copied": "Address copied",
            "exportCsv": "Download CSV ↓",
            "filtered": "filtered / {n} upcoming in total",
            "emptyTitle": "No matching events",
            "emptySub": "Try another keyword or tap All to reset filters",
            "tbd": "Time TBD",
            "multiDay": "All day / multi-day",
            "typeSite": "Website",
            "typeTelegram": "Telegram",
            "srcSummary": "Source status ({n})",
            "thSource": "Source",
            "thType": "Type",
            "thLastRun": "Last run",
            "thFetched": "Fetched",
            "thKept": "Events",
            "thTotal": "In DB",
            "filters": "Filters",
            "fine1": "This page is generated automatically from public sources. There may be omissions or changes — please verify with the source page.",
            "fine2": "The page works offline; run run.bat to refresh the data.",
            "tabNew": "New",
            "newTitle": "New today",
            "newEmpty": "No events published today",
            "newSub": "Grouped by city · only events published today",
            "dateFrom": "From",
            "dateTo": "To",
            "clearRange": "Clear",
            "labelRange": "Date range",
            "datePh": "YYYY-MM-DD",
            "newCountTpl": "{n} new events (last 3 days)",
            "auditTitle": "Auto-moderation log",
            "auditIntro": "These items were filtered out by automatic rules. If it is a mistake, tap the flag on the event card.",
            "auditEmpty": "Nothing blocked yet",
            "report": "Report a problem",
            "unitTpl": "{n} events",
            "countTpl": "{n} events found",
            "infoTpl": "{n} updates",
            "skipTo": "Skip to search and events",
            "langTitle": "Interface language",
            "langSearchPh": "Find a language…",
            "langHint": "Language names are shown in their own language. Your choice is remembered on this device and kept in the link.",
            "langNoMatch": "No language found",
            "mtLabel": "Machine translation",
            "origLabel": "Original",
            "transLabel": "Translation",
            "noTrans": "No translation yet — showing the Russian original",
            "originalRu": "Russian original",
            "transNote": "Machine translation — for reference only; check the original",
            "placeNote": "Venue, address and description are kept in the original language.",
            "offlineTitle": "You're offline",
            "offlineNote": "Showing the last saved copy of the page.",
            "retry": "Retry",
            "quickChipsLabel": "Quick picks",
            "priceFromTpl": "from {price}",
            "copyLink": "Copy link",
            "shareNative": "Share…",
            "qualityShort": "Needs proofreading",
            "qualityNote": "Some translations for this language are still being added or reviewed.",
            "sourceType": "Source type",
            "sourceLink": "Source link",
            "scope": "Applies to",
            "checkedDate": "Checked on",
            "originalEntry": "Original",
            "notProvided": "Not provided",
            "notChecked": "Not checked",
            "noOriginalLink": "No original link",
            "telegramChannel": "Telegram city/news channel",
            "unverified": "Not verified",
            "checkOfficial": "Check official sources before relying on this.",
            "sourceDetails": "Source & verification",
            "machineRefOnly": "Machine translation — for reference only",
            "originalTitle": "Original title",
            "editorialChecked": "Editorially reviewed",
            "scopeBelarus": "Belarus",
            "officialSourcesTitle": "Official portals",
            "officialSourcesIntro": "These cards come from city and news Telegram channels and are not official notices. For laws, border, transport and safety, check the official portals below.",
        }
        UI_CATS = {"concert": "Concert", "theater": "Theatre", "exhibition": "Exhibition",
                   "festival": "Festival", "fair": "Fair", "cinema": "Cinema",
                   "excursion": "Tour", "masterclass": "Workshop", "kids": "Kids",
                   "sport": "Sports", "party": "Party", "standup": "Stand-up",
                   "quiz": "Quiz", "show": "Show", "meeting": "Meetup", "other": "Other"}
        UI_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
                     "August", "September", "October", "November", "December"]
        UI_WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday",
                       "Friday", "Saturday"]
        DV_UI_FIX = {
            "siteTitle": "ބެލަރުސް އިވެންޓް ކަލަންޑަރ",
            "subtitle": "ވެނިއު ވެބްސައިޓްތަކާއި އާންމު Telegram ޗެނަލްތަކުން އޮޓޯމެޓިކުން އެއްކުރެވިފައި",
            "updated": "އަޕްޑޭޓްކުރެވިފައި",
            "minskTime": "މިންސްކް ގަޑި",
            "futureEvents": "ކުރިއަށް އޮތް",
            "totalEvents": "ޑޭޓާބޭސްގައި",
            "sources": "ސޯސްތައް",
            "searchPh": "އިވެންޓް، ވެނިއު، އެޑްރެސް ނުވަތަ ސިޓީ ހޯދާ…",
            "labelTime": "ގަޑި",
            "labelCat": "ބާވަތް",
            "labelCity": "ސިޓީ",
            "labelPrice": "އަގު",
            "labelSource": "ސޯސް",
            "all": "ހުރިހާ",
            "today": "މިއަދު",
            "tomorrow": "މާދަމާ",
            "week": "ދެން އަންނަ 7 ދުވަސް",
            "month": "ދެން އަންނަ 30 ދުވަސް",
            "upcomingAll": "ކުރިއަށް އޮތް",
            "pastEvents": "ނިމިފައި",
            "allTime": "ހުރިހާ ދުވަސް",
            "free": "ހިލޭ",
            "paid": "ފައިސާދޭންޖެހޭ",
            "unlabeled": "ލޭބަލް ނެތް",
            "trainTickets": "ޓްރެއިން ޓިކެޓް",
            "busTickets": "ބަސް ޓިކެޓް",
            "weather": "މޫސުން (Ventusky)",
            "currency": "ފައިސާގެ ރޭޓް",
            "lawLink": "ބެލަރުސް ގާނޫނުތައް",
            "feedback": "ފީޑްބެކް",
            "tabEvents": "އިވެންޓްތައް",
            "infoLaw": "ގާނޫނުތައް",
            "infoTraffic": "ޓްރެފިކް ގަވައިދުތައް",
            "infoRoad": "މަގުތައް",
            "infoChecks": "ޗެކްތައް",
            "infoEmptySub": "އައު ގާނޫނުތައް، ޓްރެފިކް ގަވައިދުތައް، މަގު ބަންދުކުރުންތައް އަދި ޗެކްތައް މިތަނަށް އޮޓޯމެޓިކުން އަންނާނެ",
            "infoPosted": "ޕޯސްޓްކުރެވިފައި",
            "copyAddress": "އެޑްރެސް ކޮޕީކުރޭ",
            "copied": "އެޑްރެސް ކޮޕީކުރެވިއްޖެ",
            "thSource": "ސޯސް",
            "thKept": "އިވެންޓްތައް",
        }
        ui_tr = True  # 缓存命中即可，无 Key 的 CI 环境也能复用已翻译文案
        if ui_tr:
            for code in NEW_CODES:
                srcs = (list(UI_STRINGS.values()) + list(UI_CATS.values())
                        + UI_MONTHS + UI_WEEKDAYS)
                got = tr.translate(srcs, code)
                strings = {k: got.get(v, v) for k, v in UI_STRINGS.items()}
                if code == "dv":
                    strings.update(DV_UI_FIX)
                cats = {k: got.get(v, v) for k, v in UI_CATS.items()}
                months = [got.get(m, m) for m in UI_MONTHS]
                weekdays = [got.get(w, w) for w in UI_WEEKDAYS]
                ui_i18n[code] = {"strings": strings, "cats": cats,
                                 "months": months, "weekdays": weekdays}
            tr.save()
            util.log(f"界面翻译：{len(ui_i18n)} 种语言")
        else:
            util.log("界面翻译跳过：未配置 API Key")
    except Exception as e:  # noqa: BLE001
        util.log(f"界面翻译跳过：{e}")

    # ---- 特色来源（例如自己的学校频道），前端会显示成独立筛选选项 ----
    featured = []
    for s in cfg.get("sources", []):
        if s.get("featured"):
            featured.append({"id": s["id"], "name": s.get("name") or s["id"]})

    rows = []
    opening_hours_i18n = _load_opening_hours_i18n()
    price_notes_i18n = _load_price_notes_i18n()
    for e in events:
        cat = e.get("category") or "other"
        if cat not in CAT_LABELS:
            cat = "other"
        title = e.get("title", "")
        row = {
            "id": e.get("id", ""),
            "fs": (e.get("first_seen") or "")[:10],
            "pd": ((e.get("posted_at") or "")[:10] or (e.get("first_seen") or "")[:10]),
            "t": title,
            "d": e.get("date", "")[:10],
        "sd": (e.get("start_date") or "")[:10],
            "e": (e.get("end_date") or "")[:10],
            "tm": e.get("time") or "",
            "v": e.get("venue") or "",
            "a": e.get("address") or "",
            "c": e.get("city") or "",
            "cat": cat,
            "p": e.get("price") or "",
            "f": e.get("is_free"),
            "u": e.get("url") or "",
            "s": e.get("source_name") or "",
            "sid": e.get("sources") or "",
            "ds": (e.get("description") or "")[:700],
            "wd": _weekday_cn(e.get("date", "")),
            "oh": e.get("opening_hours") or "",
            "ohi": e.get("opening_hours_i18n") or {},
        }
        # P36：保留 P21 的人工覆盖优先，同时用 76 语种机翻表补齐此前会回退俄文的开放时间。
        if row["oh"]:
            row["ohi"] = _merge_opening_hours_i18n(row["oh"], row["ohi"], opening_hours_i18n)
        # P38：条件价格说明 —— 免费票（f=1）时随价格显示；76 语种来自 data/price_notes_i18n.json。
        if e.get("price_note"):
            row["pn"] = e.get("price_note") or ""
            row["pni"] = _merge_price_note_i18n(row["id"], e.get("price_note_i18n") or {}, price_notes_i18n)
        tl = {}
        for short in lang_map:
            v = (translated.get(short) or {}).get(title)
            if v:
                tl[short] = v
        if tl:
            row["tl"] = tl
        # P7：被合并重复活动的 id / URL；前端用它们把旧行程条目迁到保留活动
        if e.get("_alt_ids"):
            row["al"] = e["_alt_ids"]
        if e.get("_alt_urls"):
            row["au"] = e["_alt_urls"]
        rows.append(row)

    # ---- 重要信息（法规/交规/封路/检查） ----
    # 已废止的法律信息、已超过 10 天的封路信息自动移除
    from datetime import date, timedelta
    today_d = util.now_minsk().date()
    clean_infos = []
    info_cat_fixed = 0
    # P2：人工复核清单（config/info_review.json）。未列入的新条目仍走下面自动规则，保持“未核对”。
    try:
        _info_review = util.load_json(util.CONFIG_DIR / "info_review.json", {}) or {}
    except Exception:  # noqa: BLE001
        _info_review = {}
    _review_items = _info_review.get("items") or {}
    _reviewed_kept = 0
    _reviewed_dropped = 0
    for it in infos:
        _rev = _review_items.get(it.get("url") or "")
        if _rev:
            if not _rev.get("keep"):
                _reviewed_dropped += 1
                continue
            _vu = str(_rev.get("valid_until") or "")
            if _vu and _vu < today_d.isoformat():
                _reviewed_dropped += 1
                continue
            it = dict(it)
            if _rev.get("category"):
                it["category"] = _rev["category"]
            it["scope"] = _rev.get("scope") or ""
            it["checked"] = _rev.get("checked") or ""
            it["_p2_reviewed"] = True
            clean_infos.append(it)
            _reviewed_kept += 1
            continue
        if it.get("_trusted"):
            clean_infos.append(it)
            continue
        blob = ((it.get("title") or "") + " " + (it.get("description") or "")).lower()
        if re.search(r"(утратил\w*\s+силу|признан\w*\s+утративш|отмен[её]н\w*\s+(закон|норм)|"
                     r"приостановлен\w*\s+действи)", blob):
            continue
        from . import extract as _ex
        # 商业/创业推广类：直接移除
        if _ex.INFO_BUSINESS_RE.search(blob) and _ex.INFO_PROMO_RE.search(blob):
            continue
        if re.search(r"(предпринимател|бизнес|стартап|грант|самозанят)", blob) and not re.search(
                r"(закон|указ|постановлени|кодекс|вступ|изменени|норм|штраф)", blob):
            continue
        # 用最新规则重新核验：不再符合"法律/交管"的条目自动剔除，并纠正分类
        try:
            _cat_now = _ex.classify_info((it.get("title") or "") + " " + (it.get("description") or ""))
            if _cat_now is None:
                continue
            if _cat_now != it.get("category"):
                it["category"] = _cat_now
                info_cat_fixed += 1
        except Exception:
            pass
        # 案件/事故类新闻：不是法律信息
        if _ex.INFO_BAD.search(blob):
            continue
        # 频道推广/订阅类
        if re.search(r"(дорогие\s+подписчик|премиум-аккаунт|подписывайтесь|"
                     r"наш\s+канал|телеграм-канал)", blob):
            continue
        # 军事/志愿者招募类：不属于法规交管
        if re.search(r"(добровольц|ополчени|призыв|военн\w*\s+сбор|мобилизац)", blob):
            continue
        # 草案/公众讨论类：不是已生效法规
        if re.search(r"(общественн\w*\s+обсужден|публичн\w*\s+обсужден|"
                     r"проект\w*\s+(?:постановлени|закона|указа|декрета)|"
                     r"законопроект|обсуждени\w*\s+проект)", blob):
            continue
        # 商业促销类
        if re.search(r"(скидк|розыгрыш|ч[её]рная\s+пятница|распродаж|"
                     r"подарк|магазин|маркетплейс|купи\w*)", blob):
            continue
        # 交通时刻表/铁路新闻（不是法规）；但站点维修/站台/道口公告属于法规信息
        if re.search(r"(график\w*\s+движени|расписани|поезд|рейс)", blob) and \
                not re.search(r"(перекрыт|ограничени|дорожн|станц|платформ|переезд|вокзал|ремонтн)", blob):
            continue
        # 必须含法律/交管关键词，否则不是"法律信息"
        LEGAL_KEYS = re.compile(
            r"(закон|указ|постановлени|кодекс|норм|правил|требовани|штраф|"
            r"ответственност|обязан|запрет|разреш|ГАИ|ГИБДД|ПДД|рейд|"
            r"проверк|перекрыт|ограничени|дорожн\w*\s+движени|шин|"
            r"техосмотр|патрул|пешеход|переход|стоянк|эвакуац|"
            r"станц|платформ|переезд|вокзал|ремонтн|маршрутк|оплат|"
            r"график|тариф|минтранс|огранич|закрыт\w*\s+для\s+движени|"
            r"движени\w*\s+общественн|транспорт|маршрут|светофор|остановк|объезд|пешеходн)")
        if not LEGAL_KEYS.search(blob):
            continue
        if it.get("category") == "road":
            posted = (it.get("posted_at") or "")[:10]
            if posted and posted < (today_d - timedelta(days=10)).isoformat():
                continue
        clean_infos.append(it)
    infos = clean_infos
    # P61：只为最终保留的信息条目补翻译。旧写法把 list_infos(200) 全部 200 条都送去
    # 翻 75 种语言（其中 160+ 条马上被过滤掉），会耗尽 240s 翻译预算。
    _info_titles = [i.get("title") or "" for i in infos if i.get("title")]
    if _info_titles:
        try:
            from .translate import Translator
            _tr_info = Translator(settings)
            if _tr_info.enabled:
                _more_tr = _tr_info.translate_all(_info_titles, codes_list)
                for _short, _full in lang_map.items():
                    translated.setdefault(_short, {}).update(_more_tr.get(_full) or {})
                _tr_info.save()
        except Exception as _e:  # noqa: BLE001
            util.log(f"信息翻译跳过：{_e}")
    if _reviewed_kept or _reviewed_dropped:
        util.log(f"P2 法规人工复核：保留 {_reviewed_kept} 条、隐藏 {_reviewed_dropped} 条")
    if info_cat_fixed:
        util.log(f"法规分类纠正：{info_cat_fixed} 条信息分类已更新")
    info_rows = []
    seen_info = set()
    for it in infos:
        title = it.get("title") or ""
        key = util.norm_key(title)[:32]
        if key in seen_info:
            continue
        seen_info.add(key)
        row = {
            "id": it.get("id", ""),
            "t": title,
            "cat": it.get("category") or "law",
            "c": it.get("city") or "",
            "d": (it.get("posted_at") or "")[:10],
            "u": it.get("url") or "",
            "s": it.get("source_name") or "",
            # P1-B/P2：可信度字段。人工复核条目的 scope/checked 来自 config/info_review.json；未复核条目为空（前端显示“未提供/未核对”）。
            "st": ("telegram" if ("t.me/" in (it.get("url") or "") or "telegram.me/" in (it.get("url") or "")) else "site"),
            "scope": it.get("scope") or "",
            "checked": it.get("checked") or "",
        }
        tl = {}
        for short in lang_map:
            v = (translated.get(short) or {}).get(title)
            if v:
                tl[short] = v
        if tl:
            row["tl"] = tl
        _sc = row.get("scope") or ""
        if _sc and _sc not in ("BY", "CITY"):
            stl = {}
            for short in lang_map:
                v = (translated.get(short) or {}).get(_sc)
                if v:
                    stl[short] = v
            if stl:
                row["scopeTl"] = stl
        info_rows.append(row)

    src_rows = []
    for m in sources_meta:
        src_rows.append({
            "name": m.get("name") or m.get("source_id"),
            "type": m.get("type") or "",
            "ok": m.get("last_ok"),
            "last_run": (m.get("last_run") or "")[:16].replace("T", " "),
            "fetched": m.get("fetched") or 0,
            "kept": m.get("kept") or 0,
            "total": m.get("total") or 0,
            "error": (m.get("last_error") or "")[:160],
        })

    # P2：官方来源清单（config/official_sources.json；仅列已核对可达的官方门户）
    try:
        _os_cfg = util.load_json(util.CONFIG_DIR / "official_sources.json", {}) or {}
    except Exception:  # noqa: BLE001
        _os_cfg = {}
    _os_items = _os_cfg.get("items") or []
    _os_checked = str(_os_cfg.get("checked") or "")
    _os_html = []
    for _o in _os_items:
        _url = str(_o.get("url") or "").strip()
        if not re.match(r"^https?://", _url):
            continue
        _label = _o.get("label") or _o.get("domain") or _url
        _domain = _o.get("domain") or re.sub(r"^https?://(?:www\.)?", "", _url).split("/")[0]
        _os_html.append(
            '<li><a href="' + _esc_html(_url) + '" target="_blank" rel="noopener noreferrer">'
            '<span class="os-name" lang="en">' + _esc_html(_label) + '</span>'
            '<span class="os-domain">' + _esc_html(_domain) + ' <span aria-hidden="true">↗</span></span></a></li>'
        )
    official_sources_html = "".join(_os_html)
    official_sources_count = str(len(_os_html))

    title = settings.get("site_title", "白俄罗斯活动日历")
    subtitle = settings.get("site_subtitle", "自动汇总场馆官网与 Telegram 频道")
    gen_time = util.now_minsk().strftime("%Y-%m-%d %H:%M")
    today = util.now_minsk().date().isoformat()
    public_url = str(settings.get("public_url") or "https://byhd1.github.io/e/").rstrip("/") + "/"
    jsonld = _jsonld_for_script(_build_jsonld(rows, settings, public_url, today))
    upcoming = sum(1 for r in rows if (r["e"] or r["d"]) >= today)

    tpl_path = util.ROOT / "src" / "template.html"
    tpl = tpl_path.read_text(encoding="utf-8")
    # 审核日志：同一(标题,原因)只保留一条；规则拒收优先展示，避免被合并/改类挤出上限
    _seen_rej = set()
    _clean_rej = []
    for r in (rejected or []):
        k = (r.get("title"), r.get("reason"))
        if k in _seen_rej:
            continue
        _seen_rej.add(k)
        _clean_rej.append(r)

    def _rej_prio(r):
        rs = r.get("reason") or ""
        if "合并" in rs:
            return 3
        if "分类复核" in rs or "价格核查" in rs:
            return 2
        if rs.startswith("规则：") or "日期复核" in rs or "关键词" in rs:
            return 0
        return 1

    _clean_rej.sort(key=_rej_prio)
    rejected = _clean_rej

    html = (tpl
            .replace("__SITE_TITLE__", _esc_html(title))
            .replace("__SITE_SUBTITLE__", _esc_html(subtitle))
            .replace("__PUBLIC_URL__", _esc_html(public_url))
            .replace("__JSONLD__", jsonld)
            .replace("__GEN_TIME__", gen_time)
            .replace("__TOTAL__", str(len(rows)))
            .replace("__UPCOMING__", str(upcoming))
            .replace("__SRC_COUNT__", str(len(src_rows)))
            .replace("__OFFICIAL_SOURCES__", official_sources_html)
            .replace("__OFFICIAL_CHECKED__", _esc_html(_os_checked))
            .replace("__OFFICIAL_COUNT__", official_sources_count)
            .replace("__EVENTS_JSON__", _json_for_script(rows))
            .replace("__INFOS_JSON__", _json_for_script(info_rows))
            .replace("__CITIES_JSON__", _json_for_script(cities_i18n))
            .replace("__GEO_JSON__", _json_for_script(__import__("src.geo_catalog", fromlist=["geo_payload"]).geo_payload()))
            .replace("__UI_JSON__", _json_for_script(ui_i18n))
            .replace("__REJECTED_JSON__", _json_for_script(
                [{"t": r.get("title"), "r": r.get("reason"), "s": r.get("source"),
                  "u": r.get("url")} for r in (rejected or [])[:200]]))
            .replace("__FEATURED_JSON__", _json_for_script(featured))
            .replace("__SOURCES_JSON__", _json_for_script(src_rows)))

    index_path = util.SITE_DIR / "index.html"
    index_path.write_text(html, encoding="utf-8")

    util.save_json(util.SITE_DIR / "data.json", rows)
    _write_csv(util.SITE_DIR / "events.csv", rows)
    # 静态资源（favicon / OG 图 / manifest / robots / sitemap）同时写入 site 与 docs
    assets_src = util.ROOT / "src" / "assets"
    if assets_src.exists():
        import shutil as _shutil
        for _d in (util.SITE_DIR, util.ROOT / "docs"):
            try:
                _d.mkdir(parents=True, exist_ok=True)
                for _p in assets_src.iterdir():
                    if _p.is_file():
                        _shutil.copy2(_p, _d / _p.name)
            except Exception:
                pass
    return index_path


def _build_jsonld(rows, settings, public_url, today):
    """WebSite + ItemList(Event) 结构化数据，便于搜索与分享收录。"""
    title = settings.get("site_title") or "Календарь событий Беларуси"
    desc = settings.get("site_subtitle") or "Афиша Беларуси: концерты, спектакли, выставки, ярмарки и фестивали"
    future = [r for r in rows if (r.get("e") or r.get("d") or "") >= today]
    items = []
    for i, r in enumerate(future[:24], 1):
        start = r.get("sd") or r.get("d") or ""
        end = r.get("e") or r.get("d") or ""
        sd = start + ("T" + r["tm"] if (r.get("tm") and start == end) else "")
        loc = {"@type": "Place", "name": r.get("v") or r.get("c") or "Беларусь",
               "address": {"@type": "PostalAddress", "addressLocality": r.get("c") or "",
                           "streetAddress": r.get("a") or "", "addressCountry": "BY"}}
        ev = {"@type": "Event", "name": r.get("t") or "", "startDate": sd,
              "eventStatus": "https://schema.org/EventScheduled",
              "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
              "location": loc,
              "url": r.get("u") or (public_url + "?event=" + r.get("id", "")),
              "description": (r.get("ds") or "")[:220]}
        if end and end != start:
            ev["endDate"] = end
        if r.get("f") == 1:
            ev["offers"] = {"@type": "Offer", "price": "0", "priceCurrency": "BYN",
                            "availability": "https://schema.org/InStock"}
        items.append({"@type": "ListItem", "position": i, "item": ev})
    graph = [
        {"@type": "WebSite", "@id": public_url + "#website", "url": public_url,
         "name": title, "description": desc, "inLanguage": "ru",
         "potentialAction": {"@type": "SearchAction",
                             "target": {"@type": "EntryPoint",
                                        "urlTemplate": public_url + "?q={search_term_string}"},
                             "query-input": "required name=search_term_string"},
         "publisher": {"@type": "Organization", "name": "ByEvents", "url": public_url}},
        {"@type": "ItemList", "@id": public_url + "#events",
         "name": "Ближайшие события Беларуси", "numberOfItems": len(items),
         "itemListElement": items},
    ]
    return {"@context": "https://schema.org", "@graph": graph}


def _jsonld_for_script(obj):
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("</", "<\\/").replace("<!--", "<\\!--")


def _esc_html(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _json_for_script(obj):
    """安全嵌入 <script> 的 JSON（转义 </script 与 <!--）。"""
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("</", "<\\/").replace("<!--", "<\\!--")


def _write_csv(path, rows):
    hdr = ["日期", "星期", "时间", "结束日期", "城市", "场馆", "地址",
           "类别", "活动", "票价", "免费/收费", "来源", "链接", "简介"]
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        for r in rows:
            w.writerow([
                r["d"], r["wd"], r["tm"], r["e"], r["c"], r["v"], r["a"],
                CAT_LABELS.get(r["cat"], r["cat"]), r["t"], r["p"],
                {1: "免费", 0: "收费"}.get(r.get("f"), "未标注"),
                r["s"], r["u"], r["ds"],
            ])

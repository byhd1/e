# -*- coding: utf-8 -*-
"""P61 采集器 2.0 的 LLM 结构化抽取层。

与 P54 的“一条帖子只判一个活动”不同，这里让 DeepSeek 一次返回 0..N 个活动，
每个活动带完整日程规格（dates / start_date / end_date / weekdays / time / city /
venue / address / price / is_free），再由 `contracts` 用确定性代码校验、展开。

- 结果按 `(source_id, external_id, content_hash, prompt_version)` 缓存于
  `collector_decisions`（完整 `result_json`），同一帖内容不变不重复花钱；
- 模型/预算/API 失败时 `fallback=True`，core 走旧 `extract.build_event`（保持“绝不漏”的安全网）；
- 手工保护（src/extra_events.json）与 manual_reject 仍优先于 LLM；
- prompt 输出要求 JSON：{"decisions":[{"id":..., "is_event":..., "events":[...], ...}]}。
"""
import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from .. import llm_extract, ops_cost, util
from . import contracts
from .schema import ensure_schema

PROMPT_VERSION = "p61-extract-v2"
CATEGORIES = list(contracts.CATEGORIES)

SYSTEM_TEMPLATE = """Ты — старший редактор афиши событий Беларуси. Сегодня {today}. Тебе дают посты из Telegram-каналов. Для КАЖДОГО поста определи, какие конкретные публичные события (0, 1 или несколько) он анонсирует, и извлеки их расписание.

ВКЛЮЧАЙ (is_event=true):
- концерты, спектакли, выставки, фестивали, ярмарки/маркеты, экскурсии, мастер-классы, встречи, лекции, вечеринки, стендап, шоу, спорт, детские события, массовые катания, резиденции Деда Мороза, новогодние площадки, ёлочные открытия;
- богослужения и праздничные службы в храмах — это события афиши;
- многодневные события, события с расписанием по датам/дням недели, а также анонсы, где в одном посте перечислено несколько отдельных событий/площадок.

НЕ ВКЛЮЧАЙ (is_event=false, events=[]):
- открытие/презентация/реклама коммерческих и сервисных объектов (СПА, бани, санатории, магазины, салоны, рестораны, кафе, ТЦ, офисы, клиники, автосалоны) — даже с датой и временем;
- продажа ёлок/товаров, скидки, распродажи, реклама, вакансии, опросы, конкурсы, розыгрыши;
- расписания транспорта/автовокзалов/касс, изменения маршрутов, графики работы, ремонт, ограничения (кроме самих событий, если в посте есть и события — тогда извлеки события);
- новости, политика, кадры, происшествия, криминал, погода, курсы валют; подборки «куда пойти» без конкретики;
- события, ВСЕ даты которых раньше {today} («уже прошло»). Если событие началось раньше, но идёт сегодня/позже — включай.

ИЗВЛЕКАЙ ПО КАЖДОМУ СОБЫТИЮ:
- title: краткий русский заголовок 2–12 слов, без эмодзи, дат и времени;
- category: одна из {cats};
- dates: массив конкретных дат "YYYY-MM-DD", если в посте перечислены отдельные даты/сессии (например «25 и 26 декабря», «1, 2 и 3 января»). Иначе null;
- start_date, end_date: для непрерывного периода («с 26 декабря по 7 января» → обе даты; один день → обе равны этой дате); иначе null. НЕ используй start_date/end_date для «каждую субботу» — там только start_date + weekdays;
- если событие уже идёт, а в посте указано только окончание («до 31 января», «до 4 января»), началом считай дату публикации поста (поле posted, формат YYYY-MM-DD) и обязательно заполни и start_date, и end_date;
- weekdays: массив номеров дней ISO (1=пн … 7=вс), ТОЛЬКО если повторяется по дням недели («каждую субботу», «по выходным», «ежедневно» = [1,2,3,4,5,6,7]). Для «каждую субботу с 19 декабря по 9 января» → start_date=2026-12-19, end_date=2027-01-09, weekdays=[6];
- time: "HH:MM" или "HH:MM–HH:MM" (диапазон), несколько сессий через запятую; "" если не указано. Если по выходным/будням разное время — раздели на отдельные events с одинаковым title;
- city: стандартное русское название города Беларуси (Минск, Гомель, Гродно, Витебск, Могилёв, Брест, Барановичи, Бобруйск, Орша, Полоцк, Пинск, Лида, Кобрин, Слуцк, Молодечно, Борисов, Браслав, Мозырь, Жлобин, Солигорск, Барановичи и т.п.); если в посте несколько площадок в разных городах — отдельные events; город площадки важнее города канала;
- venue: название площадки (концертный зал, театр, парк, дворец, улица/площадь) или "";
- address: улица, дом/номер, при наличии; иначе "";
- is_free: true только если в тексте явно сказано «бесплатно/вход свободный/свободный вход»; иначе false или null;
- price: кратко как в тексте («3–5 BYN», «10 BYN», «от 20 BYN»); "" если бесплатно/не указано;
- confidence: 0.0–1.0.

ЕСЛИ В ПОСТЕ НЕСКОЛЬКО РАЗНЫХ СОБЫТИЙ (например, «Город мастеров», ярмарка и площадка на площади Ленина; или 7 костёлов с расписанием): верни НЕСКОЛЬКО events. Если это одно событие с разными сессиями — один event с dates/time.
ЕСЛИ ЭТО НЕ СОБЫТИЕ: is_event=false, events=[], по возможности укажи info_title (кратко) и info_category (одно из: law, road, weather, health, utility, transport, other) для важных информационных постов (законы, дороги, коммунальные работы, безопасность); иначе info_category="".

Верни СТРОГО JSON-объект:
{{"decisions":[{{"id":"<id>","is_event":true,"events":[{{"title":"...","category":"festival","dates":null,"start_date":"YYYY-MM-DD","end_date":"YYYY-MM-DD","weekdays":null,"time":"11:00–20:00","city":"Минск","venue":"...","address":"...","is_free":false,"price":"","confidence":0.9}}],"info_title":"","info_category":"","confidence":0.9,"reason":"кратко по-русски"}}]}}
В decisions должен быть ровно один объект на каждый пост, в том же порядке, с тем же id. Никакого текста вне JSON."""


def content_hash(text: str) -> str:
    return hashlib.sha1((text or "").strip().encode("utf-8")).hexdigest()[:16]


def _system(today: str) -> str:
    return SYSTEM_TEMPLATE.format(today=today, cats=", ".join(CATEGORIES))


# ---- 兼容 P54 工具/测试的薄包装 -------------------------------------------------
def _norm_text(s, limit=140):
    return contracts.norm_text(s, limit)


def _norm_city(s) -> str:
    return contracts.norm_city(s)


def normalize_decision(d: dict) -> dict:
    """兼容旧 gate 调用：旧扁平对象走旧语义；带 events 的新对象走 contracts。

    新采集器内部一律调用 `normalize_result`（见下），不依赖这里的旧语义。
    """
    d = d or {}
    if "events" in d:
        return normalize_result(d, "", util.now_minsk().date(), 180)
    ev = d.get("is_event")
    if isinstance(ev, str):
        ev = ev.strip().lower() in ("true", "1", "yes", "да")
    ev = bool(ev)
    cat = str(d.get("category") or "").strip().lower()
    cat = contracts._CAT_ALIASES.get(cat, cat)
    if cat not in CATEGORIES:
        cat = "other" if ev else ""
    if not ev:
        return {"is_event": False, "category": "", "title": "", "date": "", "time": "",
                "city": "", "confidence": 0.0, "reason": _norm_text(d.get("reason"), 200) or "not_event"}
    title = _norm_text(d.get("title"), 120)
    date_s = contracts.valid_date(d.get("date"))
    time_s = contracts.norm_time(d.get("time"))
    try:
        conf = max(0.0, min(1.0, float(d.get("confidence") or 0)))
    except (TypeError, ValueError):
        conf = 0.0
    return {"is_event": True, "category": cat, "title": title, "date": date_s, "time": time_s,
            "city": _norm_city(d.get("city")), "confidence": conf,
            "reason": _norm_text(d.get("reason"), 200)}


def normalize_result(d: dict, text: str, today, days_ahead: int = 180,
                     src_city: str = "", src_default_category: str = "",
                     src_start: str = "") -> dict:
    """P61 正规化：多活动 + 完整日程校验/展开。"""
    return contracts.normalize_decision(d, text, today, days_ahead, src_city, src_default_category,
                                        src_start)


def _parse_response(raw, ids):
    """解析 LLM JSON；只接受本批 id 的原始 decision 字典（未做业务校验）。"""
    s = (raw or "").strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.I)
        s = re.sub(r"\s*```$", "", s)
    try:
        obj = json.loads(s)
    except Exception:  # noqa: BLE001
        return {}
    arr = obj.get("decisions") if isinstance(obj, dict) else None
    if not isinstance(arr, list):
        return {}
    allowed = set(ids)
    out = {}
    for d in arr:
        if not isinstance(d, dict):
            continue
        i = str(d.get("id") or "")
        if i not in allowed or i in out:
            continue
        out[i] = d
    return out


def _post_payload(c):
    text = util.one_line(c.get("text") or "", 3200)
    return {"id": c["external_id"], "source": c.get("source_name") or c.get("source_id"),
            "city_hint": c.get("city_hint") or "",
            "default_category": c.get("default_category") or "",
            "posted": (c.get("posted_local") or "")[:16], "text": text}


def _call_batch(batch, key, model, base, today, log):
    """调用一次 LLM；失败/缺 id 重试一次，仍失败则二分递归；单条也失败返回 {}。"""
    ids = [c["external_id"] for c in batch]
    payload = {"today": today, "posts": [_post_payload(c) for c in batch]}
    messages = [{"role": "system", "content": _system(today)},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]
    last = ""
    for attempt in range(2):
        try:
            content, _ = llm_extract._chat(messages, key, base=base, model=model,
                                           timeout=180, max_tokens=7000)
            out = _parse_response(content, ids)
            if len(out) == len(ids):
                return out
            last = f"missing {len(ids) - len(out)}/{len(ids)} decisions"
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {e}"
        if attempt == 0:
            time.sleep(1.2)
    if len(batch) > 1:
        mid = len(batch) // 2
        log(f"    ! P61 gate 批次 {len(batch)} 条失败（{last[:90]}），拆成 {mid}+{len(batch) - mid} 重试")
        left = _call_batch(batch[:mid], key, model, base, today, log)
        right = _call_batch(batch[mid:], key, model, base, today, log)
        left.update(right)
        return left
    log(f"    ! P61 gate 单条 {ids[0]} 失败：{last[:120]}")
    return {}


def _row_to_decision(row):
    """DB row → decision dict。优先读 P61 的完整 result_json；旧行按旧字段还原。"""
    d = dict(row)
    raw = d.get("result_json") or ""
    if raw:
        try:
            dec = json.loads(raw)
            if isinstance(dec, dict):
                dec.setdefault("events", [])
                dec["is_event"] = bool(dec.get("is_event"))
                dec["llm_used"] = int(d.get("llm_used") or 0)
                dec["manual_protect"] = int(d.get("manual_protect") or 0)
                dec["fallback"] = not bool(d.get("llm_used"))
                dec["prompt_version"] = d.get("prompt_version") or ""
                dec["content_hash"] = d.get("content_hash") or ""
                return dec
        except Exception:  # noqa: BLE001
            pass
    return {"is_event": bool(d.get("is_event")), "events": [], "category": d.get("category") or "",
            "title": d.get("title") or "", "date": d.get("date") or "", "time": d.get("time") or "",
            "city": d.get("city") or "", "confidence": float(d.get("confidence") or 0),
            "reason": d.get("reason") or "", "llm_used": int(d.get("llm_used") or 0),
            "manual_protect": int(d.get("manual_protect") or 0), "fallback": not bool(d.get("llm_used")),
            "prompt_version": d.get("prompt_version") or "", "content_hash": d.get("content_hash") or ""}


def _save_decision(conn, c, dec, prompt_version, model, now_s):
    rj = json.dumps(dec, ensure_ascii=False) if dec.get("events") is not None else ""
    n_events = len(dec.get("events") or []) if dec.get("is_event") else 0
    conn.execute(
        "INSERT INTO collector_decisions(source_id,external_id,url,content_hash,prompt_version,rule_ok,rule_category,dates_json,"
        "is_event,category,title,date,time,city,confidence,reason,model,llm_used,manual_protect,decided_at,last_seen,"
        "result_json,events_count,warnings_json) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(source_id,external_id) DO UPDATE SET url=excluded.url,content_hash=excluded.content_hash,"
        "prompt_version=excluded.prompt_version,rule_ok=excluded.rule_ok,rule_category=excluded.rule_category,"
        "dates_json=excluded.dates_json,is_event=excluded.is_event,category=excluded.category,title=excluded.title,"
        "date=excluded.date,time=excluded.time,city=excluded.city,confidence=excluded.confidence,reason=excluded.reason,"
        "model=excluded.model,llm_used=excluded.llm_used,manual_protect=excluded.manual_protect,"
        "decided_at=excluded.decided_at,last_seen=excluded.last_seen,result_json=excluded.result_json,"
        "events_count=excluded.events_count,warnings_json=excluded.warnings_json",
        (c["source_id"], c["external_id"], c.get("url") or "", c.get("content_hash") or "",
         prompt_version, 1 if c.get("rule_ok") else 0, c.get("rule_category") or "",
         json.dumps(c.get("dates") or [], ensure_ascii=False), 1 if dec.get("is_event") else 0,
         dec.get("category") or "", dec.get("title") or "", dec.get("date") or "", dec.get("time") or "",
         dec.get("city") or "", float(dec.get("confidence") or 0), dec.get("reason") or "",
         model, int(dec.get("llm_used") or 0), int(dec.get("manual_protect") or 0), now_s, now_s,
         rj, n_events, json.dumps(dec.get("warnings") or [], ensure_ascii=False)))


def _manual_dec(reason: str, protect: int = 0) -> dict:
    return {"is_event": False, "events": [], "category": "", "title": "", "date": "", "time": "",
            "city": "", "confidence": 0.0, "reason": reason, "llm_used": 0,
            "manual_protect": protect, "fallback": False, "warnings": []}


def evaluate_candidates(store, cfg, candidates, now, *, log=None, key=None, model=None, base=None, force=False):
    """对候选帖做 P61 LLM 结构化抽取（缓存/手工保护/预算降级）。

    返回 {"decisions": {(source_id, external_id): decision}, "stats": {...}}。
    `fallback=True` 表示没有拿到合法 LLM 结果，核心应走旧 `extract.build_event` 安全网。
    """
    log = log or util.log
    ensure_schema(store.conn)
    settings = cfg.get("settings") or {}
    cc = settings.get("collector") or {}
    tr = settings.get("translation") or {}
    dates_cfg = settings.get("dates") or {}
    prompt_version = str(cc.get("prompt_version") or PROMPT_VERSION)
    batch_size = max(1, int(cc.get("batch_size", 10) or 10))
    workers = max(1, min(8, int(cc.get("workers", 3) or 3)))
    max_items = int(cc.get("max_llm_items_per_run", 5000) or 5000)
    days_ahead = int(cc.get("days_ahead") or dates_cfg.get("days_ahead") or 180)
    model = model or cc.get("model") or tr.get("deepseek_model") or llm_extract.MODEL
    base = base or tr.get("deepseek_base_url") or "https://api.deepseek.com"
    if key is None:
        key = llm_extract._find_key(cfg)
    today_s = now.strftime("%Y-%m-%d")
    today_d = now.date()
    now_s = now.isoformat(timespec="seconds")

    rows = {}
    for r in store.conn.execute("SELECT * FROM collector_decisions").fetchall():
        rows[(r["source_id"], r["external_id"])] = dict(r)

    decisions = {}
    pending = []
    cache_hits = 0
    manual_n = 0
    manual_reject_n = 0
    for c in candidates:
        c.setdefault("content_hash", content_hash(c.get("text") or ""))
        k = (c["source_id"], c["external_id"])
        if c.get("manual_reject"):
            dec = _manual_dec("manual_reject")
            decisions[k] = dec
            _save_decision(store.conn, c, dec, prompt_version, model, now_s)
            manual_reject_n += 1
            continue
        if c.get("protected"):
            dec = _manual_dec("manual_extra", protect=1)
            decisions[k] = dec
            _save_decision(store.conn, c, dec, prompt_version, model, now_s)
            manual_n += 1
            continue
        row = rows.get(k)
        cached_ok = bool(
            (not force) and row and row.get("content_hash") == c["content_hash"]
            and row.get("prompt_version") == prompt_version
            and int(row.get("llm_used") or 0) == 1 and (row.get("result_json") or "")
        )
        if cached_ok:
            dec = _row_to_decision(row)
            if dec.get("is_event") is not None and "events" in dec:
                decisions[k] = dec
                cache_hits += 1
                continue
        pending.append(c)
    pending_total = len(pending)

    use_llm = bool(key) and pending_total > 0 and bool(cc.get("use_llm", True))
    if use_llm:
        try:
            bs = ops_cost.budget_status(now=now)
            if not bs.get("optional_llm_allowed"):
                use_llm = False
                log(f"    ! 今日/本月可选 LLM 预算已用完（今日 ¥{bs.get('spent_today_cny')}），P61 gate 退回旧规则")
        except Exception as e:  # noqa: BLE001
            log(f"    ! 读取预算失败，继续尝试 LLM：{e}")

    llm_result = {}
    u_before = llm_extract.usage_totals()
    deferred_n = 0
    if use_llm:
        todo = pending
        if max_items > 0 and len(todo) > max_items:
            deferred_n = len(todo) - max_items
            todo = todo[:max_items]
            log(f"    ! 本次 P61 抽取超过单次上限 {max_items}，余下 {deferred_n} 条暂用旧规则（不缓存，下次再判）")
        batches = [todo[i:i + batch_size] for i in range(0, len(todo), batch_size)]
        log(f"    P61 gate: {len(todo)} 条候选 → {len(batches)} 批（模型 {model}，并发 {workers}，prompt {prompt_version}）…")
        if batches:
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = {ex.submit(_call_batch, b, key, model, base, today_s, log): b for b in batches}
                for fut in as_completed(futs):
                    batch = futs[fut]
                    try:
                        got = fut.result()
                    except Exception as e:  # noqa: BLE001
                        log(f"    ! P61 gate 批次异常 {len(batch)} 条: {e}")
                        got = {}
                    for c in batch:
                        if c["external_id"] in got:
                            llm_result[(c["source_id"], c["external_id"])] = got[c["external_id"]]
    u_after = llm_extract.usage_totals()
    u_delta = {k2: int(u_after.get(k2, 0)) - int(u_before.get(k2, 0)) for k2 in u_after}
    cost_cny = float(ops_cost.price_usage(u_delta, now).get("cost_cny") or 0.0) if int(u_delta.get("calls") or 0) else 0.0

    fallback_n = 0
    invalid_n = 0
    for c in pending:
        k = (c["source_id"], c["external_id"])
        got = llm_result.get(k)
        if got is not None:
            dec = normalize_result(got, c.get("text") or "", today_d, days_ahead,
                                   src_city=c.get("city_hint") or "",
                                   src_default_category=(c.get("default_category") or ""),
                                   src_start=(c.get("posted_local") or "")[:10])
            if got.get("is_event") and not dec.get("is_event"):
                invalid_n += 1
            dec["llm_used"] = 1
            dec["manual_protect"] = 0
            dec["fallback"] = False
            dec["prompt_version"] = prompt_version
            dec["model"] = model
            dec["content_hash"] = c.get("content_hash") or ""
            dec["warnings"] = list(dec.get("warnings") or [])
            if got.get("is_event") and not dec.get("is_event"):
                dec["reason"] = (dec.get("reason") or "") + " | schedule_invalid"
            # 回填兼容旧统计字段（同日多条时 date 用最后一天；仅用于展示/兼容）
            dec.setdefault("events", [])
            if dec["events"]:
                ev0 = dec["events"][0]
                occ0 = (ev0.get("occurrences") or [{}])[0]
                dec["category"] = dec.get("category") or ev0.get("category") or ""
                dec["title"] = dec.get("title") or ev0.get("title") or ""
                dec["date"] = dec.get("date") or (occ0.get("end_date") or occ0.get("date") or "")
                dec["time"] = dec.get("time") or ev0.get("time") or ""
                dec["city"] = dec.get("city") or ev0.get("city") or ""
        else:
            fallback_n += 1
            ok = bool(c.get("rule_ok"))
            dec = {"is_event": ok, "events": [], "category": (c.get("rule_category") or "") if ok else "",
                   "title": "", "date": "", "time": "", "city": "", "confidence": 0.0,
                   "reason": "fallback_rule" + ("" if key else " (no api key)"), "llm_used": 0,
                   "manual_protect": 0, "fallback": True, "prompt_version": prompt_version,
                   "warnings": []}
        decisions[k] = dec
        _save_decision(store.conn, c, dec, prompt_version, model, now_s)

    store.conn.commit()
    accepted_posts = [d for d in decisions.values() if d.get("is_event") and not d.get("manual_protect")]
    events_total = sum(len(d.get("events") or []) for d in accepted_posts)
    stats = {"candidates": len(candidates), "cache_hits": cache_hits, "manual_protected": manual_n,
             "manual_rejected": manual_reject_n,
             "llm_items": len(llm_result), "fallback": fallback_n, "invalid_llm": invalid_n,
             "deferred": deferred_n, "pending_total": pending_total,
             "llm_calls": int(u_delta.get("calls") or 0),
             "prompt_tokens": int(u_delta.get("prompt_tokens") or 0),
             "completion_tokens": int(u_delta.get("completion_tokens") or 0),
             "total_tokens": int(u_delta.get("total_tokens") or 0),
             "usage": u_delta, "cost_cny": cost_cny,
             "accepted": len(accepted_posts),
             "events_accepted": events_total,
             "rejected": sum(1 for d in decisions.values() if not d.get("is_event") and not d.get("manual_protect")),
             "protected": manual_n, "model": model, "prompt_version": prompt_version}
    return {"decisions": decisions, "stats": stats}

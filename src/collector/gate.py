# -*- coding: utf-8 -*-
"""P54 Telegram 事件门：候选（旧规则/日期/时间）→ DeepSeek 结构化门 → 预算/缓存。

设计要点：
- 旧 `extract.is_likely_event` 只作为**候选产生器**；新帖子由 LLM 逐条裁定是否演出/活动；
- LLM 同时返回规范化 title / category / date / time / city，供 core 覆盖旧抽取的坏标题/错城市；
- 决策按 `(source_id, external_id, content_hash, prompt_version)` 落 `collector_decisions`，后续运行
  直接复用（不再花 token）；内容变更或 prompt 版本升级自动重判；
- 手补活动 URL（`src/extra_events.json`）永不进入自动删除/覆盖；
- 可选并发（默认 3 批），用量汇总在 `llm_extract.USAGE`，由 run.py 记入运营成本账本；
- 预算：`ops_cost.budget_status()` 显示当日/月可选 LLM 不可用时，自动退回旧规则路径（不缓存，下次重试）。
"""
import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date as _date
from pathlib import Path

from .. import dates, llm_extract, ops_cost, util

PROMPT_VERSION = "p54-gate-v1"

CATEGORIES = [
    "theater", "concert", "festival", "exhibition", "sport", "kids", "show",
    "excursion", "masterclass", "meeting", "party", "fair", "cinema", "standup", "other",
]
_CAT_ALIASES = {
    "театр": "theater", "концерт": "concert", "фестиваль": "festival", "выставка": "exhibition",
    "спорт": "sport", "дети": "kids", "шоу": "show", "экскурсия": "excursion",
    "мастер-класс": "masterclass", "встреча": "meeting", "вечеринка": "party", "ярмарка": "fair",
    "кино": "cinema", "стендап": "standup", "другое": "other",
}

SYSTEM_TEMPLATE = """Ты — редактор афиши событий Беларуси. Сегодня {today}. Для каждого поста из списка реши, является ли он конкретным событием (мероприятием) для афиши.

ВКЛЮЧАЙ (is_event=true):
- концерты, спектакли, выставки, фестивали, ярмарки и тематические маркеты, экскурсии, мастер-классы, встречи, лекции, вечеринки, стендап, шоу, спортивные и детские события, массовые катания, праздничные гуляния, ёлочные открытия, резиденции Деда Мороза, новогодние программы;
- богослужения, пастерки и рождественские/праздничные службы в храмах (это афишные события);
- многодневные события и события с расписанием на несколько дат или несколько мест, если это афишное событие.

НЕ ВКЛЮЧАЙ (is_event=false):
- анонсы открытия/презентации коммерческих и сервисных объектов: СПА, санаториев, бань и их отделений, магазинов, салонов, ресторанов, кафе, ТЦ, офисов, клиник, автосалонов — даже если указаны дата и время;
- продажу ёлок, ёлочные базары, распродажи, рекламу товаров/услуг/скидок;
- расписания транспорта, автовокзалов, касс, изменения маршрутов, графики работы бань/ЖКХ, ремонт, ограничения;
- новости об открытии/строительстве/реконструкции/закрытии объектов, политику, кадры, происшествия, криминал, погоду, курсы валют;
- подборки «куда пойти» без конкретного события, опросы, конкурсы, розыгрыши, вакансии, объявления;
- события, ВСЕ даты которых раньше сегодняшней даты {today} — «уже прошло». Если событие началось раньше, но идёт сегодня или позже — включай.

Верни СТРОГО JSON-объект вида:
{{"decisions":[{{"id":"<id>","is_event":true,"category":"<одна из: {cats}>","title":"<краткий русский заголовок 2–10 слов, без эмодзи, без даты/времени>","date":"YYYY-MM-DD или null — дата начала ближайшего/главного события","time":"HH:MM или null","city":"<стандартное русское название города Беларуси: Минск, Гомель, Гродно, Витебск, Могилёв, Брест, Барановичи, Бобруйск, Орша, Полоцк, Пинск, Лида, Кобрин, Слуцк, Молодечно, Борисов, Браслав, Мозырь, Жлобин и т.п.; или null>","confidence":0.0,"reason":"<коротко по-русски>"}}]}}
В decisions должен быть ровно один объект на каждый пост, в том же порядке, с тем же id. Никакого текста вне JSON."""


def content_hash(text: str) -> str:
    return hashlib.sha1((text or "").strip().encode("utf-8")).hexdigest()[:16]


def _system(today: str) -> str:
    return SYSTEM_TEMPLATE.format(today=today, cats=", ".join(CATEGORIES))


def _norm_text(s, limit=140):
    s = util.strip_emoji(str(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:limit].strip()


def _norm_city(s) -> str:
    s = util.norm_space(str(s or ""))
    s = re.sub(r"^(?:г\.|город)\s*", "", s, flags=re.I).strip(" .,;")
    if not s or s.lower() in ("null", "none", "-", "—"):
        return ""
    try:
        got = dates.extract_city(s, None)
        if got:
            return got
    except Exception:  # noqa: BLE001
        pass
    return s[:40]


def normalize_decision(d: dict) -> dict:
    """把 LLM 单条结果清洗成固定字段；防御性处理缺字段/类型错误。"""
    d = d or {}
    ev = d.get("is_event")
    if isinstance(ev, str):
        ev = ev.strip().lower() in ("true", "1", "yes", "да")
    ev = bool(ev)
    cat = str(d.get("category") or "").strip().lower()
    cat = _CAT_ALIASES.get(cat, cat)
    if cat not in CATEGORIES:
        cat = "other" if ev else ""
    if not ev:
        return {"is_event": False, "category": "", "title": "", "date": "", "time": "",
                "city": "", "confidence": 0.0, "reason": _norm_text(d.get("reason"), 200) or "not_event"}
    title = _norm_text(d.get("title"), 120)
    date_s = str(d.get("date") or "").strip()[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_s):
        date_s = ""
    else:
        try:
            _date.fromisoformat(date_s)
        except ValueError:
            date_s = ""
    time_s = str(d.get("time") or "").strip()
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", time_s)
    if m and int(m.group(1)) <= 23 and int(m.group(2)) <= 59:
        time_s = f"{int(m.group(1)):02d}:{m.group(2)}"
    else:
        time_s = ""
    try:
        conf = max(0.0, min(1.0, float(d.get("confidence") or 0)))
    except (TypeError, ValueError):
        conf = 0.0
    return {"is_event": True, "category": cat, "title": title, "date": date_s, "time": time_s,
            "city": _norm_city(d.get("city")), "confidence": conf,
            "reason": _norm_text(d.get("reason"), 200)}


def _parse_response(raw, ids):
    """解析 LLM JSON；只接受本批 id；返回 {id: normalized}。"""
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
        out[i] = normalize_decision(d)
    return out


def _post_payload(c):
    text = util.one_line(c.get("text") or "", 1400)
    return {"id": c["external_id"], "source": c.get("source_name") or c.get("source_id"),
            "city_hint": c.get("city_hint") or "", "posted": (c.get("posted_local") or "")[:16],
            "text": text}


def _call_batch(batch, key, model, base, today, log):
    """调用一次 LLM；失败重试一次，仍失败则二分递归；单个也失败返回 {}。"""
    ids = [c["external_id"] for c in batch]
    payload = {"today": today, "posts": [_post_payload(c) for c in batch]}
    messages = [{"role": "system", "content": _system(today)},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]
    last = ""
    for attempt in range(2):
        try:
            content, _ = llm_extract._chat(messages, key, base=base, model=model, timeout=120)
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
        log(f"    ! gate 批次 {len(batch)} 条失败（{last[:90]}），拆成 {mid}+{len(batch) - mid} 重试")
        left = _call_batch(batch[:mid], key, model, base, today, log)
        right = _call_batch(batch[mid:], key, model, base, today, log)
        left.update(right)
        return left
    log(f"    ! gate 单条 {ids[0]} 失败：{last[:120]}")
    return {}


def _row_to_decision(row):
    return {"is_event": bool(row["is_event"]), "category": row["category"] or "", "title": row["title"] or "",
            "date": row["date"] or "", "time": row["time"] or "", "city": row["city"] or "",
            "confidence": float(row["confidence"] or 0), "reason": row["reason"] or "",
            "llm_used": int(row["llm_used"] or 0), "manual_protect": int(row["manual_protect"] or 0),
            "fallback": not bool(row["llm_used"]), "prompt_version": row["prompt_version"] or "",
            "content_hash": row["content_hash"] or ""}


def _save_decision(conn, c, dec, prompt_version, model, now_s):
    conn.execute(
        "INSERT INTO collector_decisions(source_id,external_id,url,content_hash,prompt_version,rule_ok,rule_category,dates_json,"
        "is_event,category,title,date,time,city,confidence,reason,model,llm_used,manual_protect,decided_at,last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(source_id,external_id) DO UPDATE SET url=excluded.url,content_hash=excluded.content_hash,"
        "prompt_version=excluded.prompt_version,rule_ok=excluded.rule_ok,rule_category=excluded.rule_category,"
        "dates_json=excluded.dates_json,is_event=excluded.is_event,category=excluded.category,title=excluded.title,"
        "date=excluded.date,time=excluded.time,city=excluded.city,confidence=excluded.confidence,reason=excluded.reason,"
        "model=excluded.model,llm_used=excluded.llm_used,manual_protect=excluded.manual_protect,"
        "decided_at=excluded.decided_at,last_seen=excluded.last_seen",
        (c["source_id"], c["external_id"], c.get("url") or "", c.get("content_hash") or "",
         prompt_version, 1 if c.get("rule_ok") else 0, c.get("rule_category") or "",
         json.dumps(c.get("dates") or [], ensure_ascii=False), 1 if dec.get("is_event") else 0,
         dec.get("category") or "", dec.get("title") or "", dec.get("date") or "", dec.get("time") or "",
         dec.get("city") or "", float(dec.get("confidence") or 0), dec.get("reason") or "",
         model, int(dec.get("llm_used") or 0), int(dec.get("manual_protect") or 0), now_s, now_s))


def evaluate_candidates(store, cfg, candidates, now, *, log=None, key=None, model=None, base=None, force=False):
    """对候选 Telegram 帖子做 LLM 裁定（含缓存/手补保护/预算降级）。

    返回 {"decisions": {(source_id, external_id): decision}, "stats": {...}}。
    决策里 `fallback=True` 表示未获得 LLM 决议（无 key/预算/API 失败/超限），core 应走旧 build_event。
    """
    log = log or util.log
    cc = ((cfg.get("settings") or {}).get("collector") or {})
    tr = (cfg.get("settings") or {}).get("translation") or {}
    prompt_version = str(cc.get("prompt_version") or PROMPT_VERSION)
    batch_size = max(1, int(cc.get("batch_size", 10) or 10))
    workers = max(1, min(8, int(cc.get("workers", 3) or 3)))
    max_items = int(cc.get("max_llm_items_per_run", 5000) or 5000)
    model = model or cc.get("model") or tr.get("deepseek_model") or llm_extract.MODEL
    base = base or tr.get("deepseek_base_url") or "https://api.deepseek.com"
    if key is None:
        key = llm_extract._find_key(cfg)
    today = now.strftime("%Y-%m-%d")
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
            dec = {"is_event": False, "category": "", "title": "", "date": "", "time": "", "city": "",
                   "confidence": 0.0, "reason": "manual_reject", "llm_used": 0, "manual_protect": 0,
                   "fallback": False, "prompt_version": prompt_version}
            decisions[k] = dec
            _save_decision(store.conn, c, dec, prompt_version, model, now_s)
            manual_reject_n += 1
            continue
        if c.get("protected"):
            dec = {"is_event": False, "category": "", "title": "", "date": "", "time": "", "city": "",
                   "confidence": 0.0, "reason": "manual_extra", "llm_used": 0, "manual_protect": 1,
                   "fallback": False, "prompt_version": prompt_version}
            decisions[k] = dec
            _save_decision(store.conn, c, dec, prompt_version, model, now_s)
            manual_n += 1
            continue
        row = rows.get(k)
        if (not force) and row and row.get("content_hash") == c["content_hash"] \
                and row.get("prompt_version") == prompt_version and int(row.get("llm_used") or 0) == 1:
            dec = _row_to_decision(row)
            decisions[k] = dec
            cache_hits += 1
            continue
        pending.append((c, c["content_hash"]))
    pending_total = len(pending)

    use_llm = bool(key) and pending_total > 0 and bool(cc.get("use_llm", True))
    if use_llm:
        try:
            bs = ops_cost.budget_status(now=now)
            if not bs.get("optional_llm_allowed"):
                use_llm = False
                log(f"    ! 今日/本月可选 LLM 预算已用完（今日 ¥{bs.get('spent_today_cny')}），gate 退回旧规则")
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
            log(f"    ! 本次 gate 超过单次上限 {max_items}，余下 {deferred_n} 条暂用旧规则（不缓存，下次再判）")
        todo_items = [c for c, _h in todo]
        batches = [(todo_items[i:i + batch_size],) for i in range(0, len(todo_items), batch_size)]
        log(f"    gate: {len(todo)} 条候选 → {len(batches)} 批（模型 {model}，并发 {workers}）…")
        if batches:
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = {ex.submit(_call_batch, b[0], key, model, base, today, log): b[0] for b in batches}
                for fut in as_completed(futs):
                    batch = futs[fut]
                    try:
                        got = fut.result()
                    except Exception as e:  # noqa: BLE001
                        log(f"    ! gate 批次异常 {len(batch)} 条: {e}")
                        got = {}
                    for c in batch:
                        if c["external_id"] in got:
                            llm_result[(c["source_id"], c["external_id"])] = got[c["external_id"]]
    u_after = llm_extract.usage_totals()
    u_delta = {k2: int(u_after.get(k2, 0)) - int(u_before.get(k2, 0)) for k2 in u_after}
    cost_cny = float(ops_cost.price_usage(u_delta, now).get("cost_cny") or 0.0) if int(u_delta.get("calls") or 0) else 0.0

    fallback_n = 0
    for c, _h in pending:
        k = (c["source_id"], c["external_id"])
        got = llm_result.get(k)
        if got is not None:
            dec = dict(got)
            dec["llm_used"] = 1
            dec["manual_protect"] = 0
            dec["fallback"] = False
            dec["prompt_version"] = prompt_version
        else:
            fallback_n += 1
            ok = bool(c.get("rule_ok"))
            dec = {"is_event": ok, "category": (c.get("rule_category") or "") if ok else "",
                   "title": "", "date": "", "time": "", "city": "", "confidence": 0.0,
                   "reason": "fallback_rule" + ("" if key else " (no api key)"), "llm_used": 0,
                   "manual_protect": 0, "fallback": True, "prompt_version": prompt_version}
        decisions[k] = dec
        _save_decision(store.conn, c, dec, prompt_version, model, now_s)

    store.conn.commit()
    stats = {"candidates": len(candidates), "cache_hits": cache_hits, "manual_protected": manual_n,
             "manual_rejected": manual_reject_n,
             "llm_items": len(llm_result), "fallback": fallback_n, "deferred": deferred_n,
             "pending_total": pending_total, "llm_calls": int(u_delta.get("calls") or 0),
             "prompt_tokens": int(u_delta.get("prompt_tokens") or 0),
             "completion_tokens": int(u_delta.get("completion_tokens") or 0),
             "total_tokens": int(u_delta.get("total_tokens") or 0),
             "usage": u_delta, "cost_cny": cost_cny,
             "accepted": sum(1 for d in decisions.values() if d.get("is_event") and not d.get("manual_protect")),
             "rejected": sum(1 for d in decisions.values() if not d.get("is_event") and not d.get("manual_protect")),
             "protected": manual_n, "model": model, "prompt_version": prompt_version}
    return {"decisions": decisions, "stats": stats}

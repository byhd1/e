# -*- coding: utf-8 -*-
"""P61 采集器 2.0 主流程。

抓取 → 保存原始帖（可追溯）→ P61 多活动/日程 LLM 抽取（缓存/预算/安全网）→
0..N 个活动变体入库（按帖安全替换：覆盖本帖子变体、未覆盖旧事件保留、过期不误删）→
重要信息 → 统计/审计表/报告。

对外入口仍是 `collect(cfg, only=None, quiet=False)`；`pipeline.update` 只委托到这里。
站点源保持旧 `extract.build_event` 路径（含 fallback / 多 URL 合并）。
"""
import hashlib
import re
from datetime import datetime

from .. import dates, extract, store as store_mod, util
from . import contracts, fetchers, gate
from .schema import ensure_schema

INFO_CATS = {"law", "road", "weather", "health", "utility", "transport", "other"}


def _log(log, msg):
    (log or util.log)(msg)


def _base_url(u):
    return (u or "").split("#")[0].rstrip("/")


def protected_urls():
    """手补活动（src/extra_events.json）的 URL 基地。新采集器对其永不自动删除/覆盖。"""
    path = util.ROOT / "src" / "extra_events.json"
    arr = util.load_json(path, default=[]) or []
    out = set()
    for e in arr:
        if isinstance(e, dict) and e.get("url"):
            out.add(_base_url(e["url"]))
    return out


def _split_variants(ev):
    """旧路径（站点/fallback）的排期展开；返回 (variants, expanded, multi)。"""
    ev = dict(ev)
    occs = ev.pop("occurrences", None) or []
    if len(occs) >= 2:
        variants = []
        for i, occ in enumerate(occs):
            v = dict(ev)
            v["date"] = occ["date"]
            v["start_date"] = occ.get("start_date") or ev.get("start_date")
            v["end_date"] = occ.get("end_date")
            v["time"] = occ.get("time")
            base = (ev.get("url") or "").split("#")[0]
            v["url"] = base + ("" if i == 0 else f"#{i + 1}")
            variants.append(v)
        return variants, True, len(variants)
    return [ev], False, 0


def _make_candidates(src, items, now, reject_urls=None):
    out = []
    prot = protected_urls()
    rej = reject_urls or set()
    for raw in items:
        text = raw.get("text") or ""
        posted = raw.get("posted_at")
        ref_dt = now
        if posted:
            try:
                ref_dt = datetime.fromisoformat(posted)
            except ValueError:
                ref_dt = now
        try:
            rule_ok, rule_cat = extract.is_likely_event(text, ref_dt)
        except Exception:  # noqa: BLE001
            rule_ok, rule_cat = False, ""
        try:
            dts = dates.extract_datetimes(text, ref_dt)
        except Exception:  # noqa: BLE001
            dts = []
        try:
            tm = dates.extract_times(text)
        except Exception:  # noqa: BLE001
            tm = []
        base = _base_url(raw.get("url"))
        ext = raw.get("external_id") or raw.get("id") or base.rsplit("/", 1)[-1] or util.sha1(text)[:12]
        raw["external_id"] = ext
        out.append({
            "source_id": src["id"], "source_name": src.get("name") or src["id"],
            "external_id": ext, "url": raw.get("url") or "",
            "posted_local": posted or "", "text": text,
            "city_hint": src.get("city") or "",
            "default_category": src.get("default_category") or "",
            "rule_ok": bool(rule_ok), "rule_category": rule_cat or "",
            "dates": [d.get("date") for d in dts if isinstance(d, dict) and d.get("date")],
            "has_time": bool(tm),
            "content_hash": gate.content_hash(text),
            "protected": base in prot,
            "manual_reject": base in rej,
        })
    return out


def _llm_only_event(raw, src, dec):
    """旧兜底（P54 缓存行/老测试可能用到）：LLM 单事件字段构造。"""
    if not (dec.get("title") and dec.get("date")):
        return None
    text = raw.get("text") or ""
    try:
        desc = util.one_line(extract.clean_text(text), 1200)
    except Exception:  # noqa: BLE001
        desc = util.one_line(text, 1200)
    try:
        venue = dates.extract_venue(text)
        address = extract.clean_address(dates.extract_address(text))
    except Exception:  # noqa: BLE001
        venue, address = None, ""
    return {
        "title": dec["title"], "description": desc,
        "category": dec.get("category") or src.get("default_category") or "other",
        "city": dec.get("city") or src.get("city") or "", "venue": venue,
        "address": address or "", "date": dec["date"], "start_date": None, "end_date": None,
        "time": dec.get("time") or None, "price": "", "is_free": None,
        "url": raw.get("url") or src.get("url"), "posted_at": raw.get("posted_at"),
        "occurrences": [],
    }


def _build_event(raw, src, ref_dt, dec):
    """旧路径 fallback：不信任 LLM 时用旧 extract；P54 缓存行保留覆盖逻辑。"""
    llm = bool(dec.get("llm_used") and not dec.get("fallback") and not dec.get("manual_protect")
               and not dec.get("events"))
    if not llm:
        return extract.build_event(raw, src, ref_dt)
    ev = extract.build_event(
        raw, src, ref_dt, skip_gate=True,
        title_override=dec.get("title") or None,
        category_hint=dec.get("category") or None,
        date_override=dec.get("date") or None,
        time_override=dec.get("time") or None,
        city_override=dec.get("city") or None,
    )
    if ev is None:
        ev = _llm_only_event(raw, src, dec)
    if ev is not None:
        ev["_llm_gate"] = True
    return ev


def _delete_events_at(store, base, today=None):
    """删除同一帖子的旧自动活动；仅当它仍有未过期场次时才删（过期留 prune）。"""
    if not base:
        return 0
    today = today or util.now_minsk().date().isoformat()
    rows = store.conn.execute(
        "SELECT id,url,date,end_date FROM events WHERE url LIKE ?", (base + "%",)).fetchall()
    mine = [r for r in rows if _base_url(r["url"]) == base]
    if not mine:
        return 0
    if not any((r["end_date"] or r["date"] or "") >= today for r in mine):
        return 0
    for r in mine:
        store.conn.execute("DELETE FROM events WHERE id=?", (r["id"],))
    return len(mine)


def _replace_covered_events(store, base, new_urls, today, new_rows=None):
    """P61 安全替换：删掉本帖子名下、未出现在新变体集合中的**未来**旧行。

    只覆盖当前抓取到的这一帖的旧自动活动；旧数据里未被本轮覆盖的（窗口外/手补/其他帖）
    不动，过期历史也不动（交给 prune）。返回删除数。
    """
    if not base or not new_urls:
        return 0
    rows = store.conn.execute(
        "SELECT id,url,date,end_date,time FROM events WHERE url LIKE ?", (base + "%",)).fetchall()
    n = 0
    for r in rows:
        if _base_url(r["url"]) != base:
            continue
        if new_rows is not None:
            # P61：同一 URL（含主 URL + #n）只有“URL+日期+时间”与新变体一致时保留；
            # 同一主 URL 改日期/时间也属于被替换的旧行（否则 upsert 按日期找不到旧行会重复）。
            if (r["url"], r["date"] or "", r["time"] or "") in new_rows:
                continue
        elif r["url"] in new_urls:
            continue
        if (r["end_date"] or r["date"] or "") < today:
            continue
        store.conn.execute("DELETE FROM events WHERE id=?", (r["id"],))
        n += 1
    return n


def _classify_info(store, raw, src, ref_dt, dec=None):
    """非活动 → 重要信息（法规/封路/检查等）。LLM 若给出 info_title/info_category 优先使用。"""
    text = raw.get("text") or ""
    if src.get("type") != "telegram" or (not text and not dec):
        return 0
    dec = dec or {}
    try:
        cat = str(dec.get("info_category") or "").strip().lower()
        title = util.one_line(str(dec.get("info_title") or ""), 140)
        if not (cat in INFO_CATS and title):
            candidate = extract.classify_info(text, ref_dt)
            if not candidate:
                return 0
            cat = candidate
            title = extract.strip_age(extract.make_title(text))
        if not title:
            return 0
        _, created = store.upsert_info({
            "title": title,
            "description": util.one_line(extract.clean_text(text), 700),
            "category": cat,
            "city": dates.extract_city(text, src.get("city")),
            "url": raw.get("url"),
            "posted_at": ref_dt.isoformat(timespec="seconds"),
        }, src)
        return 1 if created else 0
    except Exception as e:  # noqa: BLE001
        _log(util.log, f"    ! 信息入库异常: {e}")
        return 0


def _prune_orphan_decisions(store, src_id, seen_ext):
    if not seen_ext:
        return 0
    rows = store.conn.execute(
        "SELECT external_id FROM collector_decisions WHERE source_id=?", (src_id,)).fetchall()
    old = [r["external_id"] for r in rows if r["external_id"] not in seen_ext]
    for ext in old:
        store.conn.execute("DELETE FROM collector_decisions WHERE source_id=? AND external_id=?", (src_id, ext))
    return len(old)


def _record_posts(store, src, items, now_s):
    """保留每帖文本/URL/首次-最近出现（P61 可追溯）：同一帖子内容变化时也更新 last_seen。"""
    if (src.get("type") or "").lower() != "telegram":
        return 0
    n = 0
    for raw in items:
        ext = raw.get("external_id") or raw.get("id")
        if not ext:
            continue
        try:
            text = raw.get("text") or ""
            row = store.conn.execute(
                "SELECT first_seen FROM collector_posts WHERE source_id=? AND external_id=?",
                (src["id"], str(ext))).fetchone()
            if row:
                store.conn.execute(
                    "UPDATE collector_posts SET url=?, posted_at=?, content_hash=?, text=?, last_seen=? "
                    "WHERE source_id=? AND external_id=?",
                    (raw.get("url") or "", raw.get("posted_at") or "",
                     contracts.content_hash(text), text, now_s, src["id"], str(ext)))
            else:
                store.conn.execute(
                    "INSERT INTO collector_posts(source_id,external_id,url,posted_at,content_hash,text,first_seen,last_seen) "
                    "VALUES (?,?,?,?,?,?,?,?)",
                    (src["id"], str(ext), raw.get("url") or "", raw.get("posted_at") or "",
                     contracts.content_hash(text), text, now_s, now_s))
            n += 1
        except Exception as e:  # noqa: BLE001
            _log(util.log, f"    ! 保存原始帖失败 {ext}: {e}")
    return n


def _event_from_norm(raw, src, ne, ref_dt, probe_holder):
    """把一个正规化事件 + occurrence 变成存储形状的 variant。"""
    text = raw.get("text") or ""
    try:
        desc = util.one_line(extract.clean_text(text), 1200)
    except Exception:  # noqa: BLE001
        desc = util.one_line(text, 1200)
    venue = ne.get("venue") or ""
    address = ne.get("address") or ""
    city = ne.get("city") or ""
    if (not venue or not address or not city) and probe_holder[0] is None:
        try:
            probe_holder[0] = extract.build_event(raw, src, ref_dt, skip_gate=True) or {}
        except Exception:  # noqa: BLE001
            probe_holder[0] = {}
    probe = probe_holder[0] or {}
    if not venue:
        venue = probe.get("venue") or ""
    if not address:
        address = probe.get("address") or ""
    if not city:
        city = probe.get("city") or src.get("city") or ""
    return {
        "title": ne["title"],
        "description": desc,
        "category": ne.get("category") or src.get("default_category") or "other",
        "city": city,
        "venue": venue or None,
        "address": address or "",
        "time": ne.get("time") or None,
        "is_free": ne.get("is_free"),
        "price": ne.get("price") or "",
        "url": raw.get("url") or src.get("url"),
        "posted_at": raw.get("posted_at"),
        "_llm_gate": True,
    }


def _variants_from_decision(raw, src, dec, ref_dt, today_s, base):
    """P61 一个 accepted decision → variants（0..N 个事件 × occurrences）+ 过期计数。"""
    variants = []
    probe = [None]
    idx = 0
    past_n = 0
    ev_n = 0
    for ne in dec.get("events") or []:
        occs = ne.get("occurrences") or []
        if not occs:
            continue
        ev_n += 1
        for occ in occs:
            idx += 1
            v = _event_from_norm(raw, src, ne, ref_dt, probe)
            v["date"] = occ.get("date")
            v["end_date"] = occ.get("end_date") or None
            v["start_date"] = None
            v["time"] = occ.get("time") or None
            v["url"] = base + ("" if idx == 1 else f"#{idx}")
            variants.append(v)
            if (v.get("end_date") or v.get("date") or "") < today_s:
                past_n += 1
    return variants, past_n, ev_n


def collect(cfg, only=None, quiet=False, *, store=None, fetcher=None, gate_runner=None,
            now=None, log=None, dry_run=False, write_report=True):
    """P61 新采集主流程。返回新增活动数（兼容旧 pipeline.update 的返回值）。"""
    log = log or util.log
    settings = cfg.get("settings") or {}
    cc = settings.get("collector") or {}
    reject_urls = {_base_url(u) for u in (cc.get("manual_reject_urls") or []) if u}
    now = now or util.now_minsk()
    started_s = util.iso_now()
    now_s = now.isoformat(timespec="seconds")
    today_s = now.date().isoformat()
    own_store = store is None
    st = store or store_mod.Store()
    ensure_schema(st.conn)
    fetcher = fetcher or fetchers.fetch_source
    gate_runner = gate_runner or gate.evaluate_candidates
    delete_rejected = bool(cc.get("delete_rejected_events", True))

    sources = [s for s in cfg.get("sources", []) if s.get("enabled", True)]
    if only:
        sources = [s for s in sources if s.get("id") == only]
        if not sources:
            raise SystemExit(f"没有 id={only} 的来源")
    if not sources:
        raise SystemExit("没有启用的来源，请在 config/config.json 的 sources 里添加")

    src_stats = []
    tot = {"fetched": 0, "raw_posts": 0, "candidates": 0, "cache_hits": 0, "llm_items": 0, "llm_calls": 0,
           "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "cost_cny": 0.0,
           "accepted": 0, "events_accepted": 0, "events_found": 0, "events_updated": 0,
           "events_replaced": 0, "events_uncovered_kept": 0, "rejected": 0, "manual_protected": 0,
           "fallback": 0, "fallback_posts": 0, "invalid_llm": 0,
           "new": 0, "removed": 0, "info_new": 0, "past_skipped": 0, "errors": 0}
    errors = []
    seen_by_src = {}
    ok_sources = 0

    for idx, src in enumerate(sources, 1):
        sid = src["id"]
        name = src.get("name") or sid
        stype = (src.get("type") or "").lower()
        rec = {"id": sid, "name": name, "type": stype, "ok": False, "fetched": 0, "candidates": 0,
               "cache_hits": 0, "llm_items": 0, "llm_calls": 0, "cost_cny": 0.0,
               "accepted": 0, "new": 0, "updated": 0, "removed": 0, "replaced": 0,
               "events_found": 0, "info_new": 0, "fallback_posts": 0, "error": ""}
        _log(log, f"[{idx}/{len(sources)}] {name} <{stype}>")
        try:
            items, meta = fetcher(src, settings, cfg.get("sources", []), log=log)
        except Exception as e:  # noqa: BLE001
            err = str(e)[:500]
            _log(log, f"    ✗ 抓取失败: {err[:200]}")
            st.save_source_meta(src, False, error=err)
            st.conn.commit()
            rec["error"] = err
            errors.append(f"{sid}: {err[:200]}")
            src_stats.append(rec)
            continue

        rec["fetched"] = len(items)
        tot["fetched"] += len(items)
        kept = new = info_new = removed = past_skipped = replaced = fallback_posts = 0
        try:
            if stype == "telegram":
                raw_posts = _record_posts(st, src, items, now_s)
                tot["raw_posts"] += raw_posts
                candidates = _make_candidates(src, items, now, reject_urls)
                seen_by_src[sid] = {c["external_id"] for c in candidates}
                rec["candidates"] = len(candidates)
                tot["candidates"] += len(candidates)
                gd = gate_runner(st, cfg, candidates, now, log=log) if candidates else {"decisions": {}, "stats": {}}
                decs = gd.get("decisions") or {}
                gs = gd.get("stats") or {}
                rec.update({"cache_hits": gs.get("cache_hits", 0), "llm_items": gs.get("llm_items", 0),
                            "llm_calls": gs.get("llm_calls", 0), "cost_cny": gs.get("cost_cny", 0.0)})
                for k in ("cache_hits", "llm_items", "llm_calls", "prompt_tokens", "completion_tokens",
                          "total_tokens", "accepted", "events_accepted", "rejected", "manual_protected",
                          "fallback", "invalid_llm"):
                    tot[k] += int(gs.get(k, 0) or 0)
                tot["cost_cny"] += float(gs.get("cost_cny", 0.0) or 0.0)
                for raw in items:
                    ext = raw.get("external_id")
                    dec = decs.get((sid, ext))
                    if dec is None:
                        rule_ok = any(c["external_id"] == ext and c["rule_ok"] for c in candidates)
                        dec = {"is_event": rule_ok, "fallback": True, "llm_used": 0, "events": []}
                    if dec.get("manual_protect"):
                        continue
                    posted = raw.get("posted_at")
                    try:
                        ref_dt = datetime.fromisoformat(posted) if posted else now
                    except ValueError:
                        ref_dt = now
                    base = _base_url(raw.get("url"))
                    use_old = bool(dec.get("fallback")) or bool(dec.get("manual_protect"))
                    # LLM 说“是活动”但日程规格全无效：安全网走旧抽取（绝不因新契约误杀）。
                    # normalize_decision 的 is_event 会被清成 false，所以同时看
                    # llm_claimed_event（LLM 原始判断）。
                    if (not use_old) and (dec.get("is_event") or dec.get("llm_claimed_event")) \
                            and not dec.get("events"):
                        use_old = True
                    if not use_old and not dec.get("is_event"):
                        if delete_rejected:
                            n = _delete_events_at(st, base, today_s)
                            if n:
                                removed += n
                                _log(log, f"    − LLM 判定非活动，移除旧自动活动 {n} 条: {raw.get('url')}")
                        info_new += _classify_info(st, raw, src, ref_dt, dec)
                        continue
                    if use_old:
                        fallback_posts += 1
                        try:
                            ev = _build_event(raw, src, ref_dt, dec)
                        except Exception as e:  # noqa: BLE001
                            _log(log, f"    ! 解析异常: {e}")
                            ev = None
                        if not ev:
                            continue
                        variants, expanded, multi = _split_variants(ev)
                        new_urls = None  # 安全网不替换，不删旧
                    else:
                        variants, pn, ev_n = _variants_from_decision(raw, src, dec, ref_dt, today_s, base)
                        if not variants:
                            continue
                        new_urls = {v["url"] for v in variants}
                    keep = [v for v in variants if (v.get("end_date") or v.get("date") or "") >= today_s]
                    if not keep:
                        past_skipped += 1
                        continue
                    kept += 1
                    if new_urls:
                        nrows = {(v.get("url") or "", v.get("date") or "", v.get("time") or "")
                                 for v in variants}
                        nrepl = _replace_covered_events(st, base, new_urls, today_s, new_rows=nrows)
                        replaced += nrepl
                    for v in keep:
                        try:
                            if raw.get("price_verified"):
                                v["_price_verified"] = True
                            eid, created = st.upsert_event(v, src)
                            if v.get("_price_verified"):
                                st.apply_verified_details(eid, v)
                            if created:
                                new += 1
                        except Exception as e:  # noqa: BLE001
                            _log(log, f"    ! 入库异常: {e}")
                    rec["events_found"] = rec.get("events_found", 0) + ev_n
                rec["accepted"] = kept
                _log(log, f"    P61 gate: 候选 {gs.get('candidates', 0)}｜缓存 {gs.get('cache_hits', 0)}｜"
                          f"LLM {gs.get('llm_calls', 0)} 次 / {gs.get('llm_items', 0)} 条｜"
                          f"¥{float(gs.get('cost_cny', 0) or 0):.4f}｜兜底 {gs.get('fallback', 0)}｜"
                          f"手补保护 {gs.get('manual_protected', 0)}｜接受帖 {gs.get('accepted', 0)} / 活动 {gs.get('events_accepted', 0)}")
            else:
                # 站点源：保持旧路径（含 fallback、多 URL 合并）
                for raw in items:
                    posted = raw.get("posted_at")
                    try:
                        ref_dt = datetime.fromisoformat(posted) if posted else now
                    except ValueError:
                        ref_dt = now
                    try:
                        ev = extract.build_event(raw, src, ref_dt)
                        if raw.get("price_verified"):
                            ev["_price_verified"] = True
                    except Exception as e:  # noqa: BLE001
                        _log(log, f"    ! 解析异常: {e}")
                        continue
                    if not ev:
                        continue
                    variants, expanded, multi = _split_variants(ev)
                    kept += 1
                    for v in variants:
                        try:
                            eid, created = st.upsert_event(v, src)
                            if v.get("_price_verified"):
                                st.apply_verified_details(eid, v)
                            if created:
                                new += 1
                        except Exception as e:  # noqa: BLE001
                            _log(log, f"    ! 入库异常: {e}")
                rec["accepted"] = kept

            rec["ok"] = True
            ok_sources += 1
            st.save_source_meta(src, True, fetched=len(items), kept=kept)
        except Exception as e:  # noqa: BLE001 — 单源失败不拖垮整轮
            rec["error"] = str(e)[:500]
            errors.append(f"{sid}: {rec['error'][:200]}")
            _log(log, f"    ✗ 处理异常: {rec['error'][:200]}")
            try:
                st.save_source_meta(src, False, error=rec["error"])
            except Exception:  # noqa: BLE001
                pass
        st.conn.commit()
        rec.update({"new": new, "removed": removed, "replaced": replaced, "info_new": info_new,
                    "fallback_posts": fallback_posts})
        tot["new"] += new
        tot["removed"] += removed
        tot["events_replaced"] += replaced
        tot["events_found"] += int(rec.get("events_found") or 0)
        tot["events_updated"] += max(0, got_updated := (kept - new)) if False else 0
        tot["fallback_posts"] += fallback_posts
        tot["info_new"] += info_new
        tot["past_skipped"] += past_skipped
        if rec["error"]:
            tot["errors"] += 1
        src_stats.append(rec)
        _log(log, f"    抓取 {len(items)} 条 → 保留帖 {kept}｜重要信息 {info_new}｜新增 {new}｜替换旧行 {replaced}｜移除 {removed}"
                  + (f"｜已过期跳过 {past_skipped}" if past_skipped else "")
                  + (f"｜✗ {rec['error'][:90]}" if rec["error"] else ""))
        try:
            st.conn.execute(
                "INSERT OR REPLACE INTO collector_run_items(run_id,source_id,ok,fetched,candidates,cache_hits,llm_items,"
                "llm_calls,cost_cny,events_found,events_new,events_removed,events_uncovered_kept,info_new,error) "
                "VALUES ((SELECT COALESCE(MAX(run_id),0)+1 FROM collector_runs),?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (sid, 1 if rec["ok"] else 0, len(items), int(rec["candidates"]), int(rec["cache_hits"]),
                 int(rec["llm_items"]), int(rec["llm_calls"]), float(rec["cost_cny"]),
                 int(rec.get("events_found") or 0), int(new), int(removed + replaced), 0, int(info_new),
                 rec["error"][:300]))
        except Exception:  # noqa: BLE001
            pass

    # 决策缓存随窗口滚动清理；失败的源不动缓存
    for sid, seen in seen_by_src.items():
        try:
            _prune_orphan_decisions(st, sid, seen)
        except Exception:  # noqa: BLE001
            pass
    st.conn.commit()
    try:
        st.conn.execute("PRAGMA wal_checkpoint(PASSIVE)")
    except Exception:  # noqa: BLE001
        pass
    pruned = st.prune(int(settings.get("purge_past_days", 90)))
    if pruned:
        _log(log, f"清理过期活动 {pruned} 条")
    st2 = st.stats()
    finished_s = util.iso_now()
    total_new = int(tot["new"])
    _log(log, f"完成：库内共 {st2['total']} 个活动，未来 {st2['upcoming']} 个；本次新增活动 {total_new}，"
              f"重要信息 {tot['info_new']}，移除 {tot['removed']}，替换 {tot['events_replaced']}，过期跳过 {tot['past_skipped']}；"
              f"LLM {tot['llm_calls']} 次 / ¥{tot['cost_cny']:.4f}")

    report = {
        "schema": 1, "collector": 2, "started_at": started_s, "finished_at": finished_s,
        "now": now_s, "dry_run": bool(dry_run), "sources_total": len(sources), "sources_ok": ok_sources,
        "sources": src_stats, "totals": tot,
        "usage": {"calls": int(tot["llm_calls"]), "prompt_tokens": int(tot["prompt_tokens"]),
                  "completion_tokens": int(tot["completion_tokens"]), "total_tokens": int(tot["total_tokens"])},
        "cost_cny": round(float(tot["cost_cny"]), 4), "errors": errors,
        "prompt_version": (cc.get("prompt_version") or gate.PROMPT_VERSION),
        "version": 2,
    }
    if write_report:
        try:
            util.save_json(util.DATA_DIR / "collector-last-run.json", report)
        except Exception as e:  # noqa: BLE001
            _log(log, f"! 写入 collector-last-run.json 失败: {e}")
    try:
        st.conn.execute(
            "INSERT INTO collector_runs(started_at,finished_at,ok,dry_run,sources,sources_ok,fetched,candidates,"
            "cache_hits,llm_items,llm_calls,prompt_tokens,completion_tokens,total_tokens,cost_cny,accepted,rejected,"
            "manual_protected,new_events,removed_events,info_new,errors,raw_posts,events_found,events_updated,"
            "events_replaced,events_uncovered_kept,fallback_posts,warnings) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (started_s, finished_s, 1 if ok_sources == len(sources) else 0, 1 if dry_run else 0,
             len(sources), ok_sources, int(tot["fetched"]), int(tot["candidates"]), int(tot["cache_hits"]),
             int(tot["llm_items"]), int(tot["llm_calls"]), int(tot["prompt_tokens"]), int(tot["completion_tokens"]),
             int(tot["total_tokens"]), float(tot["cost_cny"]), int(tot["accepted"]), int(tot["rejected"]),
             int(tot["manual_protected"]), int(tot["new"]), int(tot["removed"]), int(tot["info_new"]),
             "; ".join(errors)[:1000], int(tot["raw_posts"]), int(tot["events_found"]), int(tot["events_updated"]),
             int(tot["events_replaced"]), int(tot["events_uncovered_kept"]), int(tot["fallback_posts"]), 0))
        st.conn.commit()
    except Exception:  # noqa: BLE001
        pass
    if own_store:
        st.close()
    return total_new

# -*- coding: utf-8 -*-
"""P54 采集主流程：抓取 → 候选 → LLM 门（Telegram）/旧抽取（站点）→ 入库/信息/清理/统计。

对外入口 `collect(cfg, only=None, quiet=False)`；`pipeline.update` 仅委托到此。
"""
import hashlib
import re
from datetime import datetime

from .. import dates, extract, store as store_mod, util
from . import fetchers, gate
from .schema import ensure_schema, usage_price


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
    """复刻旧 pipeline.update 的排期展开；返回 (variants, expanded, multi)。"""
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
            "rule_ok": bool(rule_ok), "rule_category": rule_cat or "",
            "dates": [d.get("date") for d in dts if isinstance(d, dict) and d.get("date")],
            "has_time": bool(tm),
            "content_hash": gate.content_hash(text),
            "protected": base in prot,
            "manual_reject": base in rej,
        })
    return out


def _llm_only_event(raw, src, dec):
    """build_event 无结果时，用 LLM 的结构化字段兜底构造（保守：必须有 title+date）。"""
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
        "title": dec["title"],
        "description": desc,
        "category": dec.get("category") or src.get("default_category") or "other",
        "city": dec.get("city") or src.get("city") or "",
        "venue": venue,
        "address": address or "",
        "date": dec["date"],
        "start_date": None,
        "end_date": None,
        "time": dec.get("time") or None,
        "price": "",
        "is_free": None,
        "url": raw.get("url") or src.get("url"),
        "posted_at": raw.get("posted_at"),
        "occurrences": [],
    }


def _build_event(raw, src, ref_dt, dec):
    """有 LLM 决议且为活动时：用 LLM 的 title/category/city 覆盖旧抽取；否则走旧 build_event。"""
    llm = bool(dec.get("llm_used") and not dec.get("fallback") and not dec.get("manual_protect"))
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
    """删除同一帖子的旧自动活动；仅当它仍有未过期场次时才删。

    旧活动过期后即使被 LLM 判为非活动（例如规则要求“过去的活动不算活动”），
    也应留给 prune 自然清理，而不是当成误报删除历史数据。
    """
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


def _classify_info(store, raw, src, ref_dt):
    """非活动 → 重要信息（法规/封路/检查），与旧 pipeline 相同。"""
    text = raw.get("text") or ""
    if src.get("type") != "telegram" or not text:
        return 0
    try:
        cat = extract.classify_info(text, ref_dt)
        if not cat:
            return 0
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
    """删除已从抓取窗口滚出的旧决策（防止长期膨胀）；当前窗口内保留。"""
    if not seen_ext:
        return 0
    rows = store.conn.execute(
        "SELECT external_id FROM collector_decisions WHERE source_id=?", (src_id,)).fetchall()
    old = [r["external_id"] for r in rows if r["external_id"] not in seen_ext]
    for ext in old:
        store.conn.execute("DELETE FROM collector_decisions WHERE source_id=? AND external_id=?", (src_id, ext))
    return len(old)


def collect(cfg, only=None, quiet=False, *, store=None, fetcher=None, gate_runner=None,
            now=None, log=None, dry_run=False, write_report=True):
    """新采集主流程。返回新增活动数（兼容旧 pipeline.update 的返回值）。"""
    log = log or util.log
    settings = cfg.get("settings") or {}
    cc = settings.get("collector") or {}
    reject_urls = {_base_url(u) for u in (cc.get("manual_reject_urls") or []) if u}
    now = now or util.now_minsk()
    started_s = util.iso_now()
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
    tot = {"fetched": 0, "candidates": 0, "cache_hits": 0, "llm_items": 0, "llm_calls": 0,
           "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "cost_cny": 0.0,
           "accepted": 0, "rejected": 0, "manual_protected": 0, "fallback": 0,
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
               "accepted": 0, "new": 0, "removed": 0, "info_new": 0, "error": ""}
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
        kept = new = info_new = removed = past_skipped = 0
        try:
            if stype == "telegram":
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
                          "total_tokens", "accepted", "rejected", "manual_protected", "fallback"):
                    tot[k] += int(gs.get(k, 0) or 0)
                tot["cost_cny"] += float(gs.get("cost_cny", 0.0) or 0.0)
                today = now.date().isoformat()
                for raw in items:
                    ext = raw.get("external_id")
                    dec = decs.get((sid, ext))
                    if dec is None:
                        rule_ok = any(c["external_id"] == ext and c["rule_ok"] for c in candidates)
                        dec = {"is_event": rule_ok, "fallback": True, "llm_used": 0}
                    if dec.get("manual_protect"):
                        continue
                    if not dec.get("is_event"):
                        if delete_rejected:
                            n = _delete_events_at(st, _base_url(raw.get("url")), today)
                            if n:
                                removed += n
                                _log(log, f"    − 人工/LLM 判定非活动，移除旧自动活动 {n} 条: {raw.get('url')}")
                        posted = raw.get("posted_at")
                        try:
                            ref_dt = datetime.fromisoformat(posted) if posted else now
                        except ValueError:
                            ref_dt = now
                        info_new += _classify_info(st, raw, src, ref_dt)
                        continue
                    posted = raw.get("posted_at")
                    try:
                        ref_dt = datetime.fromisoformat(posted) if posted else now
                    except ValueError:
                        ref_dt = now
                    try:
                        ev = _build_event(raw, src, ref_dt, dec)
                    except Exception as e:  # noqa: BLE001
                        _log(log, f"    ! 解析异常: {e}")
                        ev = None
                    if not ev:
                        continue
                    variants, expanded, multi = _split_variants(ev)
                    keep = [v for v in variants if (v.get("end_date") or v.get("date") or "") >= today]
                    if not keep:
                        past_skipped += 1
                        continue
                    kept += 1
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
                rec["accepted"] = kept
                _log(log, f"    gate: 候选 {gs.get('candidates', 0)}｜缓存 {gs.get('cache_hits', 0)}｜"
                          f"LLM {gs.get('llm_calls', 0)} 次 / {gs.get('llm_items', 0)} 条｜"
                          f"¥{float(gs.get('cost_cny', 0) or 0):.4f}｜兜底 {gs.get('fallback', 0)}｜"
                          f"手补保护 {gs.get('manual_protected', 0)}")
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
        rec.update({"new": new, "removed": removed, "info_new": info_new})
        for k in ("new", "removed", "info_new", "past_skipped"):
            pass
        new += 0
        tot["new"] += new
        tot["removed"] += removed
        tot["info_new"] += info_new
        tot["past_skipped"] += past_skipped
        if rec["error"]:
            tot["errors"] += 1
        src_stats.append(rec)
        _log(log, f"    抓取 {len(items)} 条 → 活动 {kept} 条｜重要信息 {info_new}｜新增 {new}｜移除 {removed}"
                  + (f"｜已过期跳过 {past_skipped}" if past_skipped else "")
                  + (f"｜✗ {rec['error'][:90]}" if rec["error"] else ""))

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
              f"重要信息 {tot['info_new']}，移除 {tot['removed']}，过期跳过 {tot['past_skipped']}；"
              f"LLM {tot['llm_calls']} 次 / ¥{tot['cost_cny']:.4f}")

    report = {
        "schema": 1, "started_at": started_s, "finished_at": finished_s, "now": now.isoformat(timespec="seconds"),
        "dry_run": bool(dry_run), "sources_total": len(sources), "sources_ok": ok_sources,
        "sources": src_stats, "totals": tot, "usage": {
            "calls": int(tot["llm_calls"]), "prompt_tokens": int(tot["prompt_tokens"]),
            "completion_tokens": int(tot["completion_tokens"]), "total_tokens": int(tot["total_tokens"])},
        "cost_cny": round(float(tot["cost_cny"]), 4), "errors": errors,
        "prompt_version": ((settings.get("collector") or {}).get("prompt_version") or gate.PROMPT_VERSION),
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
            "manual_protected,new_events,removed_events,info_new,errors) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (started_s, finished_s, 1 if ok_sources == len(sources) else 0, 1 if dry_run else 0,
             len(sources), ok_sources, int(tot["fetched"]), int(tot["candidates"]), int(tot["cache_hits"]),
             int(tot["llm_items"]), int(tot["llm_calls"]), int(tot["prompt_tokens"]), int(tot["completion_tokens"]),
             int(tot["total_tokens"]), float(tot["cost_cny"]), int(tot["accepted"]), int(tot["rejected"]),
             int(tot["manual_protected"]), int(tot["new"]), int(tot["removed"]), int(tot["info_new"]),
             "; ".join(errors)[:1000]))
        st.conn.commit()
    except Exception:  # noqa: BLE001
        pass
    if own_store:
        st.close()
    return total_new

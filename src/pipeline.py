# -*- coding: utf-8 -*-
"""主流程：抓取 -> 判定/抽取 -> 入库 -> 生成网站。

用法（在项目根目录）：
    python run.py update                 只抓取入库
    python run.py update --source gck-by 只更新某一个来源
    python run.py build                  只重新生成网站
    python run.py all                    抓取 + 生成（默认）
    python run.py stats                  看各来源状态
    python run.py inspect <url>          分析一个新来源，自动推荐解析配置
"""
import argparse
import re
import sys
from datetime import date, datetime, timedelta

from . import dates, extract, site, store, telegram, util


def load_config():
    cfg = util.load_json(util.CONFIG_DIR / "config.json")
    if not cfg:
        raise SystemExit("找不到 config/config.json，请检查项目目录")
    cfg.setdefault("settings", {})
    cfg.setdefault("sources", [])
    return cfg


def _dispatch_fetch(src, settings):
    """返回 (items, meta)。"""
    stype = (src.get("type") or "").lower()
    if stype == "telegram":
        channel = src.get("channel") or telegram.channel_from_url(src["url"])
        if not channel:
            raise RuntimeError(f"无法从 URL 解析频道名: {src['url']}")
        pages = src.get("pages") or settings.get("tg_pages", 2)
        items = telegram.fetch_channel(channel, pages=pages)
        for it in items:
            it["kind"] = "raw"
            it["text"] = it.get("text")
            it["posted_at"] = telegram.posted_local(it).isoformat(timespec="seconds")
        return items, {"channel": channel}
    if stype == "site":
        urls = src.get("urls") or [src["url"]]
        if len(urls) == 1:
            return site.fetch_site(src)
        items, metas = [], []
        seen = set()
        for u in urls:
            sub = dict(src)
            sub["url"] = u
            try:
                part, meta = site.fetch_site(sub)
            except Exception as e:  # noqa: BLE001
                util.log(f"    ! 子页面失败 {u}: {e}")
                continue
            for it in part:
                key = it.get("url") or it.get("external_id")
                if key in seen:
                    continue
                seen.add(key)
                items.append(it)
            metas.append(meta)
        return items, {"urls": len(urls), "sub_metas": len(metas)}
    raise RuntimeError(f"未知来源类型: {stype}")


def update(cfg, only=None, quiet=False):
    settings = cfg["settings"]
    st = store.Store()
    sources = [s for s in cfg["sources"] if s.get("enabled", True)]
    if only:
        sources = [s for s in sources if s["id"] == only]
        if not sources:
            raise SystemExit(f"没有 id={only} 的来源")
    if not sources:
        raise SystemExit("没有启用的来源，请在 config/config.json 的 sources 里添加")

    total_new = total_kept = total_info = 0
    for idx, src in enumerate(sources, 1):
        name = src.get("name") or src["id"]
        util.log(f"[{idx}/{len(sources)}] {name} <{src.get('type')}>")
        try:
            items, meta = _dispatch_fetch(src, settings)
        except Exception as e:  # noqa: BLE001
            util.log(f"    ✗ 抓取失败: {e}")
            st.save_source_meta(src, False, error=str(e)[:500])
            continue

        ref_dt = util.now_minsk()
        kept = new = info_new = expanded = multi = 0
        for raw in items:
            try:
                if raw.get("posted_at"):
                    try:
                        from datetime import datetime
                        ref_dt = datetime.fromisoformat(raw["posted_at"])
                    except ValueError:
                        ref_dt = util.now_minsk()
                ev = extract.build_event(raw, src, ref_dt)
            except Exception as e:  # noqa: BLE001
                util.log(f"    ! 解析异常: {e}")
                continue
            if ev:
                occs = ev.pop("occurrences", None) or []
                variants = [ev]
                if len(occs) >= 2:
                    variants = []
                    for i, occ in enumerate(occs):
                        v = dict(ev)
                        v["date"] = occ["date"]
                        v["start_date"] = occ.get("start_date") or ev.get("start_date")
                        v["end_date"] = occ.get("end_date")
                        v["time"] = occ.get("time")
                        v["url"] = (ev.get("url") or "") + ("" if i == 0 else f"#{i + 1}")
                        variants.append(v)
                    expanded += 1
                    multi += len(variants)
                kept += 1
                for v in variants:
                    try:
                        _, created = st.upsert_event(v, src)
                        if created:
                            new += 1
                    except Exception as e:  # noqa: BLE001
                        util.log(f"    ! 入库异常: {e}")
                continue
            # 不是活动 → 看是否能归入「重要信息」（法规/交规/封路/检查）
            text = raw.get("text") or ""
            if src.get("type") == "telegram" and text:
                try:
                    cat = extract.classify_info(text, ref_dt)
                    if cat:
                        title = extract.strip_age(extract.make_title(text))
                        if title:
                            _, created = st.upsert_info({
                                "title": title,
                                "description": util.one_line(extract.clean_text(text), 700),
                                "category": cat,
                                "city": dates.extract_city(text, src.get("city")),
                                "url": raw.get("url"),
                                "posted_at": ref_dt.isoformat(timespec="seconds"),
                            }, src)
                            if created:
                                info_new += 1
                except Exception as e:  # noqa: BLE001
                    util.log(f"    ! 信息入库异常: {e}")
        st.save_source_meta(src, True, fetched=len(items), kept=kept)
        st.conn.commit()

        total_new += new
        total_kept += kept
        total_info += info_new
        util.log(f"    抓取 {len(items)} 条 -> 识别活动 {kept} 条，"
                 f"重要信息 {info_new} 条，新增活动 {new} 条")
        if expanded:
            util.log(f"    排期展开：{expanded} 条多场次消息 -> {multi} 场活动")

    pruned = st.prune(int(settings.get("purge_past_days", 90)))
    if pruned:
        util.log(f"清理过期活动 {pruned} 条")
    st2 = st.stats()
    util.log(f"完成：库内共 {st2['total']} 个活动，未来 {st2['upcoming']} 个；"
             f"本次新增活动 {total_new}，重要信息 {total_info}")
    st.close()
    return total_new


def build(cfg):
    from . import build_site
    settings = cfg["settings"]
    st = store.Store()
    today = util.now_minsk().date()
    days_ahead = int(settings.get("days_ahead", 180))
    events = st.list_events(
        from_date=(today - timedelta(days=7)).isoformat(),
        to_date=(today + timedelta(days=days_ahead)).isoformat(),
    )
    # 只保留未结束的活动（多日活动按结束日期判断）
    today_iso = today.isoformat()
    # 进行中的休闲活动：历史数据没有结束日期时，按开始日期+30天补齐，避免被当成已结束
    _ongo_ext = 0
    for e in events:
        if e.get("end_date"):
            continue
        _d = (e.get("date") or "")[:10]
        _blob = (e.get("title") or "") + " " + (e.get("description") or "")
        if _d and _d < today_iso \
                and extract.ONGOING_ACTIVITY_RE.search(_blob) \
                and extract.ACTIVITY_WORD_RE.search(_blob):
            try:
                e["end_date"] = (date.fromisoformat(_d) + timedelta(days=30)).isoformat()
                _ongo_ext += 1
            except ValueError:
                pass
    if _ongo_ext:
        util.log(f"进行中活动：为 {_ongo_ext} 条补齐结束日期")
    # 标题清理：去掉开头的变体选择符/零宽字符（历史数据）
    _title_fixed = 0
    for e in events:
        _t = e.get("title") or ""
        _nt = re.sub(r"^[\ufe0f\u200d\s]+", "", _t).strip()
        if _nt != _t:
            e["title"] = _nt
            _title_fixed += 1
    if _title_fixed:
        util.log(f"标题清理：{_title_fixed} 条标题已规范化")
    events = [e for e in events
              if (e.get("end_date") or e.get("date") or "") >= today_iso]
    # 内容迁移：本质是法规/交管/行政公告的"活动"改放入法律法规栏
    moved_infos = []
    kept_after_move = []
    for e in events:
        blob = (e.get("title") or "") + " " + (e.get("description") or "")
        ref = util.now_minsk()
        if e.get("posted_at"):
            try:
                from datetime import datetime as _dt
                ref = _dt.fromisoformat(str(e["posted_at"]))
            except ValueError:
                pass
        cat = extract.classify_info(blob, ref)
        if cat:
            moved_infos.append({
                "id": (e.get("id") or "") + "-info",
                "title": e.get("title"),
                "description": e.get("description"),
                "category": cat,
                "city": e.get("city"),
                "url": e.get("url"),
                "posted_at": e.get("posted_at"),
                "source_name": e.get("source_name"),
                "_trusted": True,
            })
        else:
            kept_after_move.append(e)
    if moved_infos:
        util.log(f"内容迁移：{len(moved_infos)} 条活动改写为法律法规信息")
    events = kept_after_move

    # 兜底清理 + 审核日志：历史库里误收的"伪活动"
    def _pseudo_reason(e):
        title = (e.get("title") or "").strip()
        letters = re.findall(r"[А-Яа-яЁёA-Za-z]", title)
        if len(letters) < 3 or len(title) < 6:
            return "规则：无效标题"
        blob = title + " " + (e.get("description") or "")
        if extract.SALE_NEWS_RE.search(blob):
            return "规则：拍卖/出售/招标"
        if extract.URBAN_NEWS_RE.search(blob):
            return "规则：城建/规划新闻"
        if extract.TRANSPORT_SCHEDULE_RE.search(blob) and not extract.EVENT_HINT_RE.search(blob):
            return "规则：交通时刻表"
        if extract.ROAD_RESTRICTION_RE.search(blob):
            return "规则：交通管制通知"
        if extract.UTILITY_SCHEDULE_RE.search(blob):
            return "规则：营业时间公告"
        if extract.INFRA_NEWS_RE.search(blob) and not extract.EVENT_HINT_RE.search(blob):
            return "规则：市政维修新闻"
        if extract.PROMO_NEWS_RE.search(blob) and not extract.STRONG_EVENT_HINT_RE.search(blob):
            return "规则：广告/促销"
        if extract.INCIDENT_NEWS_RE.search(blob) and not extract.STRONG_EVENT_HINT_RE.search(blob):
            return "规则：事故/灾害新闻"
        if extract.VEHICLE_INCIDENT_RE.search(blob) and not extract.STRONG_EVENT_HINT_RE.search(blob):
            return "规则：交通事故新闻"
        if extract.HISTORIC_NEWS_RE.search(blob):
            return "规则：历史回顾新闻"
        if extract.ALERT_TEST_RE.search(blob):
            return "规则：民防警报测试"
        if extract.COMMERCIAL_OPEN_RE.search(blob) and extract.COMMERCIAL_AD_RE.search(blob) \
                and not extract.STRONG_EVENT_HINT_RE.search(blob):
            return "规则：商业广告（新店开业）"
        if extract.AUTO_AD_RE.search(blob) and not extract.AUTO_EVENT_HINT_RE.search(blob):
            return "规则：汽车广告"
        if extract.LEGAL_AD_RE.search(blob) and extract.COMMERCIAL_OFFER_RE.search(blob) \
                and not extract.COMMERCIAL_EVENT_GUARD_RE.search(blob):
            return "规则：商业广告（企业促销）"
        if extract.HARD_AD_RE.search(blob) and extract.AD_CONTEXT_RE.search(blob) \
                and not extract.ORGANIZER_RE.search(title):
            return "规则：商业促销广告"
        if extract.JOB_AD_RE.search(blob):
            return "规则：招聘广告"
        if extract.NEWS_STORY_RE.search(title) and not extract.ORGANIZER_RE.search(title):
            return "规则：个人新闻/故事"
        if extract.SPORT_RESULT_RE.search(title) and extract.SPORT_CONTEXT_RE.search(title):
            return "规则：体育比赛结果"
        _school = re.search(r"(школьник\w*|учащ\w+|Минобразования|Минприроды|"
                            r"учебн\w*\s+(?:год|неделя|четверть))", blob, re.I)
        _edu_news = re.search(r"(17\s+дней|дней\s+отдыха|"
                              r"(?:начнутся|продлятся|начн\w+|продл\w+)[^.]{0,60}каникул|"
                              r"каникул\w*[^.]{0,60}(?:начнут|продлят|длит))", blob, re.I)
        if (_edu_news or (_school and extract.EDUCATION_NEWS_HINT.search(blob))) \
                and not extract.ORGANIZER_RE.search(title) \
                and not re.search(r"(программа\s+каникул|каникулы\s+в\s+(?:музее|парке|заповеднике))", blob, re.I):
            return "规则：教育/假期新闻"
        if re.search(r"(подвел\w*\s+итог|итоги\s+сезона)", title, re.I) \
                and not extract.STRONG_EVENT_HINT_RE.search(title):
            return "规则：新闻总结"
        if extract.INCIDENT_NEWS_RE.search(blob) and not extract.STRONG_EVENT_HINT_RE.search(blob):
            return "规则：事故/灾害新闻"
        return None
    rule_rejected = []
    kept_events = []
    for e in events:
        reason = _pseudo_reason(e)
        if reason:
            rule_rejected.append({
                "title": e.get("title"), "reason": reason,
                "source": e.get("source_name"), "url": e.get("url"),
            })
        else:
            kept_events.append(e)
    events = kept_events
    # 地址纠错：按正文重新提取地址（排除"面积"等误判）
    addr_fixed = 0
    for e in events:
        blob = (e.get("title") or "") + " " + (e.get("description") or "")
        new_addr = dates.extract_address(blob)
        old_addr = e.get("address")
        if new_addr and new_addr != old_addr:
            e["address"] = new_addr
            addr_fixed += 1
        elif not new_addr and old_addr and re.search(r"(м²|м2|площадью|около\s*\d)", old_addr, re.I):
            e["address"] = None
            addr_fixed += 1
    if addr_fixed:
        util.log(f"地址纠正：{addr_fixed} 条活动地址已更新")

    # 分类审查：按最新关键词重新判定活动类别，并把纠正记录写入审核日志
    cat_fixed = 0
    cat_audit = []
    for e in events:
        _title = e.get("title") or ""
        _desc = e.get("description") or ""
        _venue = (e.get("venue") or "").lower()
        _src = (e.get("source_name") or "").lower()
        new_cat = extract.detect_event_category(_title, _desc, e.get("venue") or "")
        if not new_cat:
            _blob = (_title + " " + _desc).lower()
            _sport_words = ("матч", "турнир", "чемпионат", "хокке", "футбол",
                            "волейбол", "баскетбол", "борьб", "забег", "спартакиад")
            if ("ticketpro" in _src) and ("ледов" in _venue or "дворец спорта" in _venue) \
                    and not any(w in _blob for w in _sport_words):
                new_cat = "concert"
        if new_cat and new_cat != e.get("category"):
            cat_audit.append({
                "title": e.get("title"),
                "reason": f"分类复核：{e.get('category') or '-'} → {new_cat}",
                "source": e.get("source_name"), "url": e.get("url"),
            })
            e["category"] = new_cat
            cat_fixed += 1
        elif not new_cat and e.get("category") == "sport":
            # 完全无法判定却被标成体育的多半是误判，降级为"其他"
            _blob = (_title + " " + _desc).lower()
            _sport_words = ("матч", "турнир", "чемпионат", "хокке", "футбол",
                            "волейбол", "баскетбол", "борьб", "забег", "спартакиад",
                            "катан", "коньк")
            if not any(w in _blob for w in _sport_words):
                e["category"] = "other"
                cat_fixed += 1
    if cat_fixed:
        util.log(f"分类纠正：{cat_fixed} 条活动类别已更新")
        rule_rejected.extend(cat_audit)

    # 城市识别：正文里明确写了城市 → 以正文为准（纠正历史误分类）
    city_corrected = 0
    for e in events:
        blob = (e.get("title") or "") + " " + (e.get("description") or "")
        c = dates.extract_city(blob)
        if c and c != e.get("city"):
            e["city"] = c
            city_corrected += 1
    if city_corrected:
        util.log(f"城市纠正：{city_corrected} 条活动按正文重新归类")

    # 城市补全：正文没写城市的，用来源频道所在城市（仅当来源城市唯一）
    src_city = {s.get("id"): s.get("city") for s in cfg.get("sources", [])
                if s.get("id") and s.get("city")}
    city_fixed = 0
    for e in events:
        if e.get("city"):
            continue
        ids = [x for x in (e.get("sources") or "").split(",") if x]
        cities = {src_city[i] for i in ids if i in src_city}
        if len(cities) == 1:
            e["city"] = next(iter(cities))
            city_fixed += 1
    if city_fixed:
        util.log(f"城市补全：{city_fixed} 条活动按来源城市归类")

    # 短区间（2–3 天）按单日展示：确保每天一张卡片，而不是"区间+某一天"
    for e in events:
        ed, dd = e.get("end_date"), e.get("date")
        if ed and dd and ed > dd:
            try:
                span = (date.fromisoformat(ed) - date.fromisoformat(dd)).days
            except ValueError:
                span = 99
            if 1 <= span <= 3:
                e["end_date"] = None
                e["start_date"] = None

    # 去重：同一活动被多个来源/重复发布时只保留信息最完整的一条
    from difflib import SequenceMatcher

    def _norm_title(t):
        return re.sub(r"[^a-zа-яё0-9]+", "", (t or "").lower())

    def _completeness(e):
        return sum(1 for k in ("venue", "address", "time", "price", "description")
                   if e.get(k)) + (2 if e.get("end_date") else 0)

    seen = {}
    slots = {}
    deduped = []
    merged_dupes = []
    for e in events:
        nt = _norm_title(e.get("title"))
        key = (nt, e.get("date") or "", e.get("time") or "", e.get("city") or "")
        prev = seen.get(key)
        slot = (e.get("date") or "", e.get("time") or "", e.get("city") or "")
        if prev is None:
            # 同日期/时间/城市下，标题高度相似视为同一活动（标题略有差异的重复发布）
            for cand in slots.get(slot, []):
                ckey = _norm_title(cand.get("title"))
                if abs(len(ckey) - len(nt)) > 20 or not ckey or not nt:
                    continue
                if SequenceMatcher(None, ckey, nt).ratio() >= 0.7:
                    prev = cand
                    break
        if prev is None:
            seen[key] = e
            slots.setdefault(slot, []).append(e)
            deduped.append(e)
        else:
            merged_dupes.append(e)
            if _completeness(e) > _completeness(prev):
                idx = deduped.index(prev)
                deduped[idx] = e
                seen[key] = e
                lst = slots.get(slot, [])
                if prev in lst:
                    lst[lst.index(prev)] = e
    if merged_dupes:
        util.log(f"去重：合并 {len(merged_dupes)} 条重复活动")
        rule_rejected.extend([{"title": d.get("title"), "reason": "重复合并",
                               "source": d.get("source_name"), "url": d.get("url")}
                              for d in merged_dupes])
    events = deduped

    # 城市识别：正文里明确写了城市 → 以正文为准（纠正历史误分类）
    city_corrected = 0
    for e in events:
        blob = (e.get("title") or "") + " " + (e.get("description") or "")
        c = dates.extract_city(blob)
        if c and c != e.get("city"):
            e["city"] = c
            city_corrected += 1
    if city_corrected:
        util.log(f"城市纠正：{city_corrected} 条活动按正文重新归类")

    # 城市补全：正文没写城市的，用来源频道所在城市（仅当来源城市唯一）
    src_city = {s.get("id"): s.get("city") for s in cfg.get("sources", [])
                if s.get("id") and s.get("city")}
    city_fixed = 0
    for e in events:
        if e.get("city"):
            continue
        ids = [x for x in (e.get("sources") or "").split(",") if x]
        cities = {src_city[i] for i in ids if i in src_city}
        if len(cities) == 1:
            e["city"] = next(iter(cities))
            city_fixed += 1
    if city_fixed:
        util.log(f"城市补全：{city_fixed} 条活动按来源城市归类")

    # 去重：同一活动被多个来源/重复发布时只保留信息最完整的一条
    def _norm_title(t):
        return re.sub(r"[^a-zа-яё0-9]+", "", (t or "").lower())

    def _completeness(e):
        return sum(1 for k in ("venue", "address", "time", "price", "description")
                   if e.get(k)) + (2 if e.get("end_date") else 0)

    seen = {}
    deduped = []
    merged_dupes = []
    for e in events:
        key = (_norm_title(e.get("title")), e.get("date") or "",
               e.get("time") or "", e.get("city") or "")
        alt_key = ("|alt|", e.get("date") or "", e.get("time") or "",
                   e.get("source_name") or "")
        prev = seen.get(key) or seen.get(alt_key)
        if prev is None:
            seen[key] = e
            seen[alt_key] = e
            deduped.append(e)
        else:
            merged_dupes.append(e)
            if _completeness(e) > _completeness(prev):
                idx = deduped.index(prev)
                deduped[idx] = e
                seen[key] = e
                seen[alt_key] = e
    if merged_dupes:
        util.log(f"去重：合并 {len(merged_dupes)} 条重复活动")
        rule_rejected.extend([{"title": d.get("title"), "reason": "重复合并",
                               "source": d.get("source_name"), "url": d.get("url")}
                              for d in merged_dupes])
    events = deduped

    # 价格核查：每次生成时按正文重新判定收费/免费，纠正历史误标
    price_fixes = []
    for e in events:
        blob = (e.get("title") or "") + " " + (e.get("description") or "")
        v = extract.classify_price(e.get("price"), blob)
        if v is None:
            continue
        cur = e.get("is_free")
        if cur != v:
            price_fixes.append({
                "title": e.get("title"),
                "reason": "价格核查：免费→收费" if v == 0 else "价格核查：收费→免费",
                "source": e.get("source_name"), "url": e.get("url"),
            })
            e["is_free"] = v
            if v == 0 and not e.get("price"):
                m = extract.MONEY_RE.search(blob.lower())
                if m:
                    e["price"] = m.group(1).replace(",", ".") + " BYN"
    if price_fixes:
        util.log(f"价格核查：纠正 {len(price_fixes)} 条收费/免费标注")
    default_free = 0
    for e in events:
        if e.get("is_free") is None:
            e["is_free"] = 1
            default_free += 1
    if default_free:
        util.log(f"价格默认：{default_free} 条无价格信息的活动按免费处理")
    # 去重：同一活动被多个来源/重复发布时只保留信息最完整的一条
    from difflib import SequenceMatcher

    def _norm_title(t):
        return re.sub(r"[^a-zа-яё0-9]+", "", (t or "").lower())

    def _completeness(e):
        return sum(1 for k in ("venue", "address", "time", "price", "description")
                   if e.get(k)) + (2 if e.get("end_date") else 0)

    seen = {}
    slots = {}
    deduped = []
    merged_dupes = []
    for e in events:
        nt = _norm_title(e.get("title"))
        key = (nt, e.get("date") or "", e.get("time") or "", e.get("city") or "")
        prev = seen.get(key)
        slot = (e.get("date") or "", e.get("time") or "", e.get("city") or "")
        if prev is None:
            # 同日期/时间/城市下，标题高度相似视为同一活动（标题略有差异的重复发布）
            for cand in slots.get(slot, []):
                ckey = _norm_title(cand.get("title"))
                if abs(len(ckey) - len(nt)) > 20 or not ckey or not nt:
                    continue
                if SequenceMatcher(None, ckey, nt).ratio() >= 0.7:
                    prev = cand
                    break
        if prev is None:
            seen[key] = e
            slots.setdefault(slot, []).append(e)
            deduped.append(e)
        else:
            merged_dupes.append(e)
            if _completeness(e) > _completeness(prev):
                idx = deduped.index(prev)
                deduped[idx] = e
                seen[key] = e
                lst = slots.get(slot, [])
                if prev in lst:
                    lst[lst.index(prev)] = e
    if merged_dupes:
        util.log(f"去重：合并 {len(merged_dupes)} 条重复活动")
        rule_rejected.extend([{"title": d.get("title"), "reason": "重复合并",
                               "source": d.get("source_name"), "url": d.get("url")}
                              for d in merged_dupes])
    events = deduped

    # 城市识别：正文里明确写了城市 → 以正文为准（纠正历史误分类）
    city_corrected = 0
    for e in events:
        blob = (e.get("title") or "") + " " + (e.get("description") or "")
        c = dates.extract_city(blob)
        if c and c != e.get("city"):
            e["city"] = c
            city_corrected += 1
    if city_corrected:
        util.log(f"城市纠正：{city_corrected} 条活动按正文重新归类")

    # 城市补全：正文没写城市的，用来源频道所在城市（仅当来源城市唯一）
    src_city = {s.get("id"): s.get("city") for s in cfg.get("sources", [])
                if s.get("id") and s.get("city")}
    city_fixed = 0
    for e in events:
        if e.get("city"):
            continue
        ids = [x for x in (e.get("sources") or "").split(",") if x]
        cities = {src_city[i] for i in ids if i in src_city}
        if len(cities) == 1:
            e["city"] = next(iter(cities))
            city_fixed += 1
    if city_fixed:
        util.log(f"城市补全：{city_fixed} 条活动按来源城市归类")

    # 去重：同一活动被多个来源/重复发布时只保留信息最完整的一条
    def _norm_title(t):
        return re.sub(r"[^a-zа-яё0-9]+", "", (t or "").lower())

    def _completeness(e):
        return sum(1 for k in ("venue", "address", "time", "price", "description")
                   if e.get(k)) + (2 if e.get("end_date") else 0)

    seen = {}
    deduped = []
    merged_dupes = []
    for e in events:
        key = (_norm_title(e.get("title")), e.get("date") or "",
               e.get("time") or "", e.get("city") or "")
        alt_key = ("|alt|", e.get("date") or "", e.get("time") or "",
                   e.get("source_name") or "")
        prev = seen.get(key) or seen.get(alt_key)
        if prev is None:
            seen[key] = e
            seen[alt_key] = e
            deduped.append(e)
        else:
            merged_dupes.append(e)
            if _completeness(e) > _completeness(prev):
                idx = deduped.index(prev)
                deduped[idx] = e
                seen[key] = e
                seen[alt_key] = e
    if merged_dupes:
        util.log(f"去重：合并 {len(merged_dupes)} 条重复活动")
        rule_rejected.extend([{"title": d.get("title"), "reason": "重复合并",
                               "source": d.get("source_name"), "url": d.get("url")}
                              for d in merged_dupes])
    events = deduped

    # 价格核查：每次生成时按正文重新判定收费/免费，纠正历史误标
    price_fixes = []
    for e in events:
        blob = (e.get("title") or "") + " " + (e.get("description") or "")
        v = extract.classify_price(e.get("price"), blob)
        if v is None:
            continue
        cur = e.get("is_free")
        if cur != v:
            price_fixes.append({
                "title": e.get("title"),
                "reason": "价格核查：免费→收费" if v == 0 else "价格核查：收费→免费",
                "source": e.get("source_name"), "url": e.get("url"),
            })
            e["is_free"] = v
            if v == 0 and not e.get("price"):
                m = extract.MONEY_RE.search(blob.lower())
                if m:
                    e["price"] = m.group(1).replace(",", ".") + " BYN"
    if price_fixes:
        util.log(f"价格核查：纠正 {len(price_fixes)} 条收费/免费标注")
    default_free = 0
    for e in events:
        if e.get("is_free") is None:
            e["is_free"] = 1
            default_free += 1
    if default_free:
        util.log(f"价格默认：{default_free} 条无价格信息的活动按免费处理")
    # 日期复核：按正文重新解析日期，修正误判、移除实际已结束的活动
    date_fixed = 0
    date_dropped = 0
    _today_iso = today_iso
    _ref = util.now_minsk()
    _keep = []
    for e in events:
        url = e.get("url") or ""
        srcs = (e.get("sources") or "")
        if "#" in url or not any(x.startswith("tg-") for x in srcs.split(",")):
            _keep.append(e)
            continue
        blob = (e.get("title") or "") + " " + (e.get("description") or "")
        _ref_e = _ref
        if e.get("posted_at"):
            try:
                _ref_e = datetime.fromisoformat(str(e["posted_at"]))
            except ValueError:
                _ref_e = _ref
        try:
            cands = dates.extract_datetimes(blob, _ref_e)
        except Exception:
            cands = []
        if not cands:
            # 距离/尺寸（2.3 км）被误当成日期 → 该日期不可信，直接移除
            _dd = e.get("date") or ""
            _bad = False
            if len(_dd) == 10:
                _mo, _day = int(_dd[5:7]), int(_dd[8:10])
                for _m in re.finditer(r"(\d{1,2})[.,](\d{1,2})\s*(?:км|km|м²|м2)", blob, re.I):
                    _a, _b = int(_m.group(1)), int(_m.group(2))
                    if (_mo, _day) in ((_a, _b), (_b, _a)):
                        _bad = True
                        break
            if _bad:
                date_dropped += 1
                rule_rejected.append({"title": e.get("title"),
                                      "reason": "日期复核：距离/尺寸被误判为日期",
                                      "source": e.get("source_name"), "url": url})
                continue
            _keep.append(e)
            continue
        fut = [c for c in cands if (c.get("end_date") or c["date"]) >= _today_iso]
        if not fut:
            date_dropped += 1
            rule_rejected.append({"title": e.get("title"), "reason": "日期复核：实际已结束",
                                  "source": e.get("source_name"), "url": url})
            continue
        prim = dates.pick_primary(cands, _ref_e)
        if prim and prim.get("start_date"):
            e["start_date"] = e.get("start_date") or prim["start_date"]
            if prim.get("end_date"):
                e["end_date"] = e["end_date"] or prim["end_date"]
            if not prim.get("time"):
                e["time"] = None
        if prim and prim["date"] != e.get("date"):
            _p_start = prim["date"]
            _p_end = prim.get("end_date") or prim["date"]
            _cur = e.get("date") or ""
            if _p_start <= _cur <= _p_end:
                # 当前日期落在解析区间内（如按天展开的条目）→ 保留，不改成区间起点
                pass
            else:
                e["date"] = prim["date"]
                if prim.get("start_date") and not e.get("start_date"):
                    e["start_date"] = prim["start_date"]
                e["end_date"] = prim.get("end_date")
                if prim.get("time"):
                    e["time"] = prim["time"]
                date_fixed += 1
        _keep.append(e)
    events = _keep
    if date_fixed:
        util.log(f"日期复核：{date_fixed} 条活动日期已修正")
    if date_dropped:
        util.log(f"日期复核：移除 {date_dropped} 条实际已结束的活动")

    # 长周期活动（≥7 天）统一显示为区间：日期取结束日，开始日单独保存，不显示单日时间
    for e in events:
        ed, dd = e.get("end_date"), e.get("date")
        if ed and dd and ed > dd:
            try:
                span = (date.fromisoformat(ed) - date.fromisoformat(dd)).days
            except ValueError:
                span = 0
            if span >= 7:
                e["start_date"] = e.get("start_date") or dd
                e["date"] = ed
                e["time"] = None

    infos = st.list_infos(int(settings.get("infos_limit", 200)))
    infos = list(infos) + moved_infos
    out = build_site.render(cfg, events, st.sources_meta(), infos,
                            rule_rejected + price_fixes)
    st.close()
    util.log(f"网站已生成：{out}")
    return out


def cmd_stats(cfg):
    st = store.Store()
    metas = st.sources_meta()
    s = st.stats()
    print(f"\n库内活动：{s['total']} 个（未来 {s['upcoming']} 个）\n")
    print(f"{'来源':<28}{'类型':<10}{'抓取':>6}{'识别':>6}{'入库':>6}  状态")
    print("-" * 76)
    for m in metas:
        flag = "OK" if m["last_ok"] else ("ERR" if m["last_ok"] == 0 else "-")
        err = (m["last_error"] or "")[:30]
        print(f"{(m['name'] or m['source_id'])[:26]:<28}{(m['type'] or ''):<10}"
              f"{m['fetched'] or 0:>6}{m['kept'] or 0:>6}{m['total'] or 0:>6}  {flag} {err}")
    if not metas:
        print("（还没有任何来源运行过）")
    st.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description="白俄罗斯活动汇总工具")
    ap.add_argument("command", nargs="?", default="all",
                    choices=["update", "build", "all", "stats", "inspect", "share"])
    ap.add_argument("url", nargs="?", help="inspect 模式下的 URL")
    ap.add_argument("--source", help="只更新指定来源 id")
    args = ap.parse_args(argv)

    if args.command == "share":
        from . import share
        share.serve()
        return

    cfg = load_config()
    if args.command == "inspect":
        from . import inspecter
        if not args.url:
            raise SystemExit("用法: python run.py inspect <url>")
        inspecter.inspect(args.url)
        return
    if args.command in ("update", "all"):
        update(cfg, only=args.source)
    if args.command in ("build", "all"):
        build(cfg)
    if args.command == "stats":
        cmd_stats(cfg)


if __name__ == "__main__":
    main()

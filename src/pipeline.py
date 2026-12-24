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


def _dispatch_fetch(src, settings, all_sources=None):
    """返回 (items, meta)。主站失败/为空时，若配置了 fallback（如 Ticketpro 场馆页）则自动兜底。"""
    fb = src.get("fallback")
    try:
        items, meta = _dispatch_fetch_primary(src, settings)
        if items or not fb:
            return items, meta
        err = "主站未返回条目"
    except Exception as e:  # noqa: BLE001
        if not fb or not all_sources:
            raise
        err = str(e)
    tmpl = next((s for s in (all_sources or []) if s.get("id") == fb.get("source")), None)
    if not tmpl:
        raise RuntimeError(f"主站失败（{str(err)[:120]}），且找不到备用来源模板 {fb.get('source')}")
    util.log(f"    ! 主站失败：{str(err)[:90]}；改用备用来源 {fb.get('source')} …")
    sub = dict(tmpl)
    for k in ("url", "venue", "city", "address", "default_category", "price_hint", "request"):
        if fb.get(k) is not None:
            sub[k] = fb[k]
    sub["urls"] = [sub["url"]] if sub.get("url") else sub.get("urls")
    items, meta = site.fetch_site(sub)
    if not items:
        raise RuntimeError(f"主站失败（{str(err)[:100]}），备用来源也无数据")
    meta = dict(meta or {})
    meta["fallback"] = f"{fb.get('source')}:{fb.get('url')}"
    util.log(f"    ↳ 备用来源成功：{len(items)} 条")
    return items, meta


def _dispatch_fetch_primary(src, settings):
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
            items, meta = _dispatch_fetch(src, settings, cfg.get("sources", []))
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
                if raw.get("price_verified"):
                    ev["_price_verified"] = True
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
                        eid, created = st.upsert_event(v, src)
                        if v.get("_price_verified"):
                            st.apply_verified_details(eid, v)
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


_TITLE_STOP = {
    "новогодн", "новогодний", "новогодняя", "новогодние", "праздник", "праздничн",
    "концерт", "встреча", "вечер", "открытие", "программа", "афиша", "события",
    "мероприятие", "будет", "состоится", "пройдет", "приглашает", "только",
    "посмотрите", "красиво", "завтра", "уже", "открывается", "открыта", "ждет",
    "ждём", "ждать", "город", "городе", "минске", "минск", "беларуси", "беларусь",
}


def _title_norm(t):
    return re.sub(r"[^a-zа-яё0-9]+", "", (t or "").lower())


def _title_tokens(t):
    words = re.findall(r"[a-zа-яё0-9]{4,}", (t or "").lower())
    return {w for w in words if w not in _TITLE_STOP}


def _titles_similar(t1, t2):
    """标题是否指向同一活动：完全相同 / 包含 / 高相似 / 较长标题且实词重合度高。"""
    from difflib import SequenceMatcher
    a, b = _title_norm(t1), _title_norm(t2)
    if not a or not b:
        return False
    if a == b:
        return True
    _m = min(len(a), len(b))
    _thr = 0.94 if _m < 30 else (0.88 if _m < 45 else 0.85)
    if SequenceMatcher(None, a, b).ratio() >= _thr:
        return True
    if len(a) >= 20 and len(b) >= 20 and (a in b or b in a):
        return True
    if len(a) >= 30 and len(b) >= 30:
        ta, tb = _title_tokens(t1), _title_tokens(t2)
        if ta and tb:
            inter = len(ta & tb)
            union = len(ta | tb)
            if inter >= 2 and union and inter / union >= 0.5:
                return True
    return False


_CITY_PREP = {
    "Минск": "Минске", "Брест": "Бресте", "Витебск": "Витебске", "Гродно": "Гродно",
    "Гомель": "Гомеле", "Могилёв": "Могилёве", "Могилев": "Могилеве", "Бобруйск": "Бобруйске",
    "Барановичи": "Барановичах", "Борисов": "Борисове", "Пинск": "Пинске", "Орша": "Орше",
    "Мозырь": "Мозыре", "Лида": "Лиде", "Слуцк": "Слуцке", "Полоцк": "Полоцке",
    "Новополоцк": "Новополоцке", "Жлобин": "Жлобине", "Кобрин": "Кобрине", "Молодечно": "Молодечно",
}


def _city_in(city):
    city = (city or "").strip()
    return _CITY_PREP.get(city, city)


_EVENT_KW_RE = re.compile(
    r"(концерт|спектакл|выставк|фестивал|ярмарк|праздник|дискотек|вечеринк|кинопоказ|"
    r"мастер-класс|экскурси|турнир|матч|чемпионат|показ|премьер|бал\b|лекци|семинар|"
    r"конференц|олимпиад|конкурс|квест|шоу|цирк|опера|мюзикл|поединк|кубок|игр[аы]|"
    r"путешеств|программа|встреч|выступлен|гастрол)", re.I)
_EMOJI_END_RE = re.compile(r"\s*[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]+\s*$")
# P20：防止标题优化把已完整的新闻标题改成「Завтра в 17:00」这类纯时间短语
_TIME_ONLY_PHRASE_RE = re.compile(
    r"^(?:завтра|сегодня|вчера|послезавтра|уже\s+(?:завтра|сегодня)|"
    r"в\s+(?:этот|эти)\s+(?:день|выходные)|"
    r"в\s+(?:понедельник|вторник|среду|четверг|пятницу|субботу|воскресенье)\b|"
    r"(?:в|с|до|после)\s+\d{1,2}[:.]\d{2}\b|"
    r"в\s+\d{1,2}\s+(?:января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\b|"
    r"утром|дн[её]м|вечером|ночью|тогда|там|здесь)", re.I)
_HEADLINE_VERB_RE = re.compile(
    r"(?:покажут|расскажут|приглашает|приглашают|показывает|представит|пройд[её]т|состоится|откро[её]тся|начн[её]тся)", re.I)
_RELATIVE_TIME_START_RE = re.compile(
    r"^(?:завтра|сегодня|вчера|послезавтра|с\s+завтрашнего|на\s+этой\s+неделе|в\s+эти\s+выходные)\b", re.I)


def improve_event_title(t, desc="", city=""):
    """清理/优化活动标题（历史库与新增都适用）。返回可能更好的标题。"""
    t = (t or "").strip()
    if not t:
        return t
    desc = desc or ""
    city = city or ""
    # 1) 末尾 emoji
    _x = _EMOJI_END_RE.sub("", t).strip()
    if _x and len(_x) >= 3:
        t = _x
    # 2) 末尾场次日期/时间（如 "- 18 декабря, 11:00, 14:00"）
    _t2 = re.sub(r"\s*[-–—]\s*\d{1,2}\s+[^\d]{3,24}\s*,?\s*\d{1,2}:\d{2}"
                 r"(?:\s*,\s*\d{1,2}:\d{2})*\s*$", "", t).strip()
    if _t2 and _t2 != t and len(_t2) >= 3:
        t = _t2
    # 3) "Расписание: …" 截断
    if re.search(r"Расписани[ея]\s*:", t):
        _cut = re.split(r"\s*Расписани[ея]\s*:", t)[0].strip()
        if len(_cut) >= 12:
            t = _cut
    _clean = re.sub(r"^[^0-9A-Za-zА-Яа-яЁё]+", "", t).strip()
    # 4) 纯日期/CTA 开头 → 从正文选更像标题的一句
    if re.match(r"^(?:всем|жд[её]м\s+вас|приходите|не\s+пропустите|добро\s+пожаловать)",
                _clean, re.I) or extract._title_is_date_only(t):
        _alt = extract.best_title_from_text(desc)
        if _alt and not extract._title_is_date_only(_alt) and len(_alt) >= 12:
            t = extract.strip_age(extract.make_title(_alt, fallback=t))
    # 5) 去掉开头 CTA（Приглашаем вас на… / Вы просили? — Мы услышали!）
    if re.match(r"^(?:приглашаем|вы\s+просили)", _clean, re.I):
        _cta = re.sub(r"^приглашаем\s+(?:вас\s+|всех\s+)?(?:на\s+)?", "", t, flags=re.I)
        _cta = re.sub(r"^вы\s+просили\s*[?？]?\s*[-–—]?\s*мы\s+услышали\s*[!.]*\s*",
                      "", _cta, flags=re.I).strip()
        if _cta:
            _cta = _cta[0].upper() + _cta[1:]
            _cta = re.sub(r"^Премьеру\b", "Премьера", _cta)
            if len(_cta) >= 10:
                t = _cta
    # 6) 结尾 "ждёт тебя/вас" 与 CTA 日期尾巴
    _x = re.sub(r"\s*(?:жд[её]т|жд[её]м|ждут)\s+(?:тебя|вас|всех)\s*[!.]*\s*$", "", t, flags=re.I).strip()
    if len(_x) >= 12:
        t = _x
    _x = re.sub(r"\s+с\s+\d{1,2}\s+[а-яё]+\s+по\s+\d{1,2}\s+[а-яё]+(?:\s+\d{4})?\s*[!.]*\s*$",
                "", t, flags=re.I).strip()
    if len(_x) >= 12:
        t = _x

    def _kw(s):
        return bool(_EVENT_KW_RE.search(s or ""))

    # 7) 从 "пройдёт/состоится … «Название»" 提取活动名
    _unclosed = ("«" in t and ("»" not in t or "«" in t.split("»")[-1]))
    if not _kw(t) or len(t) > 60 or _unclosed:
        _src = desc if _unclosed else t
        _m = re.search(r"(?:пройд[её]т|состоится|откро[её]тся|начн[её]тся|организуют|устроят|жд[её]т)\s+"
                       r"([^.!?]{0,45}?(?:«[^»]{3,70}»|\"[^\"]{3,70}\"))", _src, re.I)
        if _m:
            _seg = _m.group(1).strip(" ,—–-")
            if _seg:
                _seg = _seg[0].upper() + _seg[1:]
                if 10 <= len(_seg) <= 90:
                    t = _seg

    # 8) 预告片式/问句式标题 → 从正文提取活动
    _teaser = bool(re.search(r"(Напоминаем|уже\s+зажгли|праздник\s+ещё\s+впереди|выходные|уезжать|"
                             r"жаркими|просили|уезжать\s+не\s+прид[её]тся)", t, re.I))
    # P20：已是完整新闻式标题（如 «В Художественном музее покажут …»）时，不再用正文里的
    # «состоится завтра в 17:00» 这类时间状语覆盖标题
    _keep_headline = bool(25 <= len(t) <= 90 and _HEADLINE_VERB_RE.search(t)
                          and not _RELATIVE_TIME_START_RE.search(t) and not _teaser)
    if (not _kw(t) or _teaser) and desc and not _keep_headline:
        _m = re.search(r"в\s+([A-ZА-ЯЁ][\w-]{2,24})\s*[—–-]\s*([^.!?]{0,40}?(?:дискотек|вечеринк)[^.!?]{0,10})",
                       desc)
        if _m and re.search(r"(выходные|жарк|дискотек|вечеринк|танц|жд[её]т)", t, re.I):
            _seg = _m.group(2).strip(" !.,")
            if _seg:
                _seg = _seg[0].upper() + _seg[1:]
                t = f"{_seg} в {_m.group(1)}"
        else:
            _m = re.search(r"(?:устроят|организуют|проведут|пройд[её]т|состоится)\s+([^.!?]{8,70})", desc, re.I)
            _seg = _m.group(1).strip(" ,—–-") if _m else ""
            if _seg:
                _seg = _seg[0].upper() + _seg[1:]
                if _TIME_ONLY_PHRASE_RE.match(_seg):
                    _seg = ""  # 纯时间/日期短语不能当活动标题
                if _seg:
                    _mv = re.search(r"в\s+([A-Za-z][\w-]{2,20})\s+в\s+(?:ТРК|ТРЦ|ТЦ)\b", desc)
                    if _mv and _mv.group(1) not in _seg:
                        _seg += " в " + _mv.group(1)
                    if 8 <= len(_seg) <= 90:
                        t = _seg
            elif re.search(r"главн\w*\s+ёлк|засияет\s+[^.]{0,30}красавиц", desc, re.I):
                t = "Открытие главной ёлки" + ((" в " + _city_in(city)) if city else "")

    # 9) 长导语：截到第一句 / "Напоминаем"
    if len(t) > 90:
        _sp = re.split(r"\s+(?=Напоминаем\b|На\s+участке\b)", t)[0].strip()
        if 25 <= len(_sp) < len(t):
            t = _sp
        _m = re.match(r"^(.{25,100}?(?:[.!?]|»))\s+[А-ЯЁA-Z«\"]", t)
        if _m and len(_m.group(1).strip()) >= 25:
            t = _m.group(1).strip()

    # 10) 原有导语提取："В субботу … пройдёт …"
    if len(t) > 60:
        _m = re.search(r"((?:В|На|Сегодня|Завтра)\s+(?:субботу|воскресенье|пятницу|четверг|среду|"
                       r"понедельник|выходных)[^.!?]{0,40}?(?:пройд[её]т|состоится|откро[её]тся|"
                       r"начн[её]тся)[^.!?]{0,90})", t)
        if _m:
            _seg = _m.group(1).strip()
            if len(_seg) >= 25:
                t = _seg
    return t.strip()


_INFO_EMOJI_RE = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d\u2B00-\u2BFF\u2190-\u21FF]+")


def _info_clean(s):
    """信息标题/正文清理：keycap 数字还原、去 emoji、压缩空白。"""
    s = re.sub(r"([0-9])\ufe0f?\u20e3", r"\1", s or "")
    s = _INFO_EMOJI_RE.sub(" ", s)
    s = re.sub(r"[\s\u2000-\u206F\u2B00-\u2BFF\uFE0F\u20E3\u2190-\u21FF]+", " ", s)
    s = re.sub(r"^[\s\u2000-\u206F\u2B00-\u2BFF\uFE0F\u20E3\u2190-\u21FF]+", "", s)
    s = re.sub(r"\s+", " ", s).strip(" ·•-—–\t")
    return s


def improve_info_title(title, desc="", city="", posted_at=""):
    """把日期 emoji / 通知式 / 预告式等低质量信息标题改成可读的一句话。"""
    orig = (title or "").strip()
    t = _info_clean(orig)
    d = _info_clean(desc)
    if not t:
        return orig
    low = (t + " " + d).lower()
    letters = len(re.findall(r"[А-Яа-яЁёA-Za-z]", t))
    weak = bool(
        letters < 12
        or re.match(r"^(?:К\s+СВЕДЕНИЮ|Внимание\b|Торжественное\s+открытие|"
                    r"В\s+связи\s+с\s+проведением\s+мероприятий|В\s+Лиде\s+начинаются|"
                    r"Оранжевый\s+уровень|Сегодня\s*[-–—]|Сегодня\s+(?:большое\s+)?(?:отключен|воды|ремонтн)|"
                    r"Минус\s+одна|Вы\s+просили|"
                    r"Что\s+будет|А\s+вы\s+знали|Как\s+вам)", t, re.I)
        or re.match(r"^\d{1,2}\.\d{1,2}\.\d{4}", t)
    )
    if not weak:
        if len(t) > 90:
            _sp = re.split(r"\s+(?=Напоминаем\b|На\s+участке\b)", t)[0].strip()
            if 25 <= len(_sp) < len(t):
                return util.one_line(_sp, 160)
        return util.one_line(t, 160)
    # 日期/时间
    date_s = ""
    m = re.search(r"(\d{1,2})[.](\d{1,2})[.](\d{4})", low)
    if m:
        date_s = f"{int(m.group(1)):02d}.{int(m.group(2)):02d}.{m.group(3)}"
    else:
        m = re.search(r"(\d{1,2})\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)", low)
        if m:
            date_s = f"{int(m.group(1))} {m.group(2)}"
    if not date_s and posted_at:
        try:
            date_s = f"{posted_at[8:10]}.{posted_at[5:7]}.{posted_at[0:4]}"
        except Exception:
            date_s = ""
    time_s = ""
    m = re.search(r"(\d{1,2})[:.](\d{2})\s*(?:до|[-–—])\s*(\d{1,2})[:.](\d{2})", low)
    if m and 0 <= int(m.group(1)) <= 23 and 0 <= int(m.group(3)) <= 24:
        time_s = f"с {int(m.group(1)):02d}:{m.group(2)} до {int(m.group(3)):02d}:{m.group(4)}"
    else:
        m = re.search(r"(?:до|[-–—])\s*(\d{1,2})[:.](\d{2})", low)
        if m and 0 <= int(m.group(1)) <= 24:
            time_s = f"до {int(m.group(1)):02d}:{m.group(2)}"
    pref = f"{city}: " if city else ""
    seg = " ".join(x for x in (date_s, time_s) if x)
    base = ""
    if re.search(r"водоснабж|воды\s+не\s+будет|отключен\w*\s+вод", low):
        base = (seg + " не будет воды") if seg else "отключение водоснабжения"
    elif re.search(r"уровень\s+опасност|гидрометеоролог|гололед|гололедиц|сильный\s+снег|мокрый\s+снег|метел|мороз", low):
        phen = []
        if re.search(r"сильный\s+снег", low):
            phen.append("сильный снег")
        elif re.search(r"снег", low):
            phen.append("снег")
        if re.search(r"гололед|гололедиц", low):
            phen.append("гололедица")
        if not phen:
            phen = ["сложные погодные условия"]
        verb = "ожидаются" if len(phen) > 1 else "ожидается"
        base = (seg + " " + verb + " " + " и ".join(phen)) if seg else ("внимание: " + " и ".join(phen))
        if re.search(r"оранжев", low):
            base += " (оранжевый уровень)"
    elif re.search(r"проверк\w*\s+(?:систем\w*\s+)?оповещени|сирен", low):
        base = (seg + " проверка системы оповещения") if seg else "проверка системы оповещения"
    elif re.search(r"огранич\w*\s+движени|перекрыт|перекроют|пешеходн|объезд|"
                   r"закрыт\w*\s+для\s+движени|движени\w*\s+общественн|пл\.?\s*ленина", low):
        if re.search(r"расписани|маршрут", low) and not re.search(
                r"перекрыт|огранич\w*\s+движени|пешеходн|объезд|закрыт", low):
            base = (seg + " изменения в расписании транспорта") if seg else "изменения в расписании транспорта"
        else:
            base = (seg + " ограничат движение транспорта") if seg else "ограничение движения транспорта"
    elif re.search(r"расписани|маршрут|остановочн|рейс|автобус", low):
        base = (seg + " изменения в расписании транспорта") if seg else "изменения в расписании транспорта"
    if base:
        out = (pref + base).strip()
        return util.one_line(out[0].upper() + out[1:] if out else out, 140)
    # 通用兜底：取正文中不同于原标题的第一句
    cands = [x.strip() for x in re.split(r"(?<=[.!?])\s+", d) if x.strip()]
    pick = ""
    for cand in cands:
        cand = re.sub(r"^(?:К\s+СВЕДЕНИЮ\s+ПАССАЖИРОВ[!.]*|Внимание[!.]*|[-–—])\s*", "", cand, flags=re.I).strip()
        if len(cand) >= 15 and util.norm_key(cand)[:24] != util.norm_key(t)[:24]:
            pick = cand
            break
    if not pick and cands:
        pick = cands[0]
    if pick and len(pick) >= 12:
        return util.one_line(pick[:130], 140)
    return util.one_line(t, 140)


def clean_infos(infos, ref_dt=None):
    """法规栏清理：改善标题、剔除新闻/个案/广告误收、过期清理、重判分类。"""
    from datetime import date as _date
    ref_d = (ref_dt or util.now_minsk())
    if hasattr(ref_d, "date"):
        ref_d = ref_d.date()
    kept, dropped, cat_fixed = [], [], 0
    for i in infos:
        i = dict(i)
        old_title = i.get("title") or ""
        i["title"] = improve_info_title(old_title, i.get("description") or "",
                                        i.get("city") or "", i.get("posted_at") or "")
        blob = (i.get("title") or "") + " " + (i.get("description") or "")
        if extract.INFO_SPAM_RE.search(blob):
            dropped.append(i)
            continue
        try:
            cat = extract.classify_info(blob, ref_dt)
        except Exception:
            cat = None
        low = blob.lower()
        if cat is None or cat in ("checks", "traffic"):
            if "пункт пропуска" in low:
                cat = "law"
            elif "запрет" in low and ("выход" in low or "ловл" in low or "лед" in low):
                cat = "law"
        # 过期清理：天气预警 3 天、警报测试 2 天、路况 10 天、检查/交规 12 天、法律 30 天
        posted = (i.get("posted_at") or "")[:10]
        expired = False
        if posted:
            try:
                age = (ref_d - _date.fromisoformat(posted)).days
            except Exception:
                age = 0
            eff_cat = cat or i.get("category") or ""
            if re.search(r"уровень\s+опасност|гидрометеоролог|гололед|гололедиц|сильный\s+снег|мокрый\s+снег",
                         low) and eff_cat in ("traffic", "checks"):
                expired = age > 2
            elif re.search(r"проверк\w*\s+(?:систем\w*\s+)?оповещени|сирен", low):
                expired = age > 1
            elif re.search(r"водоснабж|воды\s+не\s+будет|отключен\w*\s+вод", low):
                expired = age > 2
            elif eff_cat == "law":
                expired = age > 30
            elif eff_cat in ("checks", "traffic"):
                expired = age > 12
            else:
                expired = age > 10
        if expired:
            dropped.append(i)
            continue
        if cat and cat != i.get("category"):
            i["category"] = cat
            cat_fixed += 1
        kept.append(i)
    return kept, dropped, cat_fixed


def title_invalid_reason(e):
    """无效标题判定：短标题规则只针对 Telegram；站点结构化短剧名/数字标题放行。"""
    title = (e.get("title") or "").strip()
    letters = re.findall(r"[А-Яа-яЁёA-Za-z]", title)
    srcs = [x for x in (e.get("sources") or "").split(",") if x]
    is_tg = any(x.startswith("tg-") for x in srcs)
    has_place = bool((e.get("venue") or e.get("address")) and e.get("date"))
    if is_tg and (len(letters) < 3 or len(title) < 6):
        return "规则：无效标题"
    if not is_tg and not letters and not has_place:
        return "规则：无效标题"
    return None


def venue_city(venue):
    """从场馆名取城市：优先末尾城市（"... , г.Гродно"），其次场馆名里的城市/形容词。"""
    v = (venue or "").strip()
    if not v:
        return None
    names = sorted(dates.CITIES, key=len, reverse=True)
    m = re.search(r"(?:,\s*|\s+)(?:г\.\s*)?(" + "|".join(re.escape(x) for x in names) + r")\s*$", v, re.I)
    if m:
        return dates.canonical_city(m.group(1))
    return dates.extract_city(v)


def _title_rank(t):
    """标题质量分：用于同链接重复时选更好的标题（避开“Расписание: …”“日期范围”等）。"""
    s = (t or "").strip()
    if not s:
        return -20.0
    score = 0.0
    if re.match(r"(?i)^(расписание|дата|время|адрес|вход|билет|стоимость|начало|место|"
                r"телефон|контакты|внимание|возрастной\s+ценз|режисс|художник|композитор|"
                r"продолжительн|язык\s+спектакл|жанр|описание|цена|стоимость)", s):
        score -= 10
    if extract._title_is_date_only(s):
        score -= 8
    if re.match(r"(?i)^(с\s+\d|\d{1,2}\s+[а-яё]+\s+\d{4}\s*[—–-])", s):
        score -= 6
    if re.match(r"^(Желающие|Участники|Гости|Все,|Каждый|Внимание|Дорогие|Уважаемые|"
                r"Напоминаем|Сообщаем|Уже\s)", s):
        score -= 4
    if len(s) < 12:
        score -= 4
    if len(s) > 100:
        score -= 3
    if len(s) > 160:
        score -= 5
    if re.search(r"[А-ЯЁ]", s):
        score += 1
    if s.isupper() or len(re.findall(r"[А-ЯЁA-Z]{2,}", s)) >= 2:
        score += 2
    if s.endswith(("!", "?")):
        score += 0.5
    if re.search(r"(концерт|спектакл|выставк|ярмарк|фестивал|мастер-класс|показ|турнир|"
                 r"матч|праздник|встреч|экскурси|игров|сказк|шоу|вечер|программа|олимпиад|"
                 r"дискотек|бал|забег|каток|кинопоказ|приключен|конкурс|чемпионат|фест|"
                 r"балет|опер|борьб|хокке|футбол)", s, re.I):
        score += 2
    if re.search(r"(приглаша|состоится|пройд[её]т|откро[её]тся|начн[её]тся|жд[её]т|ждут|"
                 r"открыва\w*)", s, re.I):
        score += 2
    score += min(len(s), 80) / 50.0
    return score


def _merge_alt_aliases(dst, src):
    """记录被合并活动的 id/URL，供前端把旧行程条目迁移到保留下来的活动。"""
    ids = set(dst.get("_alt_ids") or [])
    urls = set(dst.get("_alt_urls") or [])
    if src.get("id"):
        ids.add(str(src["id"]))
    if src.get("url"):
        urls.add(str(src["url"]))
    for x in (src.get("_alt_ids") or []):
        if x:
            ids.add(str(x))
    for x in (src.get("_alt_urls") or []):
        if x:
            urls.add(str(x))
    ids.discard(str(dst.get("id") or ""))
    urls.discard(str(dst.get("url") or ""))
    if ids:
        dst["_alt_ids"] = sorted(ids)
    if urls:
        dst["_alt_urls"] = sorted(urls)


def merge_same_url_dupes(events):
    """同一链接（同日期+时间）的重复条目合并。

    - 同一 Telegram 帖子（t.me）或同一活动详情页（/event/、/events/、/spectacles/、/item/ 等）
      同日期同时间出现两条 → 合并，标题取质量分更高的（避开“Расписание: …”）；
    - 不合并同一页面的不同场次（日期或时间不同），也不合并列表页 URL 上的不同活动。
    返回 (保留列表, 被合并列表)。
    """
    def _base(u):
        u = (u or "").strip()
        return re.sub(r"#\d+$", "", u)

    def _unique_page(u):
        return ("t.me/" in u or "/event/" in u or "/events/" in u or
                "/spectacles/" in u or "/item/" in u or "newsdesk_id=" in u)

    def _ok(a, b):
        if _titles_similar(a.get("title"), b.get("title")):
            return True
        # 明显低质量标题（日期范围、“Расписание: …”等）允许与同帖主标题合并
        if _title_rank(a.get("title")) <= -5 or _title_rank(b.get("title")) <= -5:
            return True
        return _unique_page(_base(a.get("url")))

    out = []
    dupes = []
    seen = {}
    for e in events:
        u = _base(e.get("url"))
        key = (u, e.get("date") or "", e.get("time") or "") if u else None
        prev = seen.get(key) if key else None
        if prev is not None and _ok(prev, e):
            dupes.append(e)
            _merge_alt_aliases(prev, e)
            # 标题：取质量分更高者
            if _title_rank(e.get("title")) > _title_rank(prev.get("title")) and e.get("title"):
                prev["title"] = e["title"]
            # 字段补全：缺失/更短描述用更完整的
            for k in ("venue", "address", "price", "description", "posted_at", "source_name"):
                if not prev.get(k) and e.get(k):
                    prev[k] = e[k]
            if e.get("description") and len(str(e["description"])) > len(str(prev.get("description") or "")):
                prev["description"] = e["description"]
            if (prev.get("category") in (None, "", "other")) and e.get("category") not in (None, "", "other"):
                prev["category"] = e["category"]
            if prev.get("is_free") is None and e.get("is_free") is not None:
                prev["is_free"] = e["is_free"]
            srcs = []
            for x in ((prev.get("sources") or "").split(",") + (e.get("sources") or "").split(",")):
                x = x.strip()
                if x and x not in srcs:
                    srcs.append(x)
            prev["sources"] = ",".join(srcs)
            continue
        if key and key not in seen:
            seen[key] = e
        out.append(e)
    return out, dupes


def merge_long_range_dupes(events):
    """合并长周期（多日）重复活动。

    - 同标题/同城/同场馆（地址不冲突）且日期区间重叠的长活动 → 合并为并集区间；
    - 长活动区间内（或恰好在起止日）的同名单日活动 → 吸收进长活动，避免同一活动出现两张卡片；
    - 单日活动不在此合并（由 build 中的单日去重处理）。
    返回 (保留列表, 被合并列表)。
    """
    from difflib import SequenceMatcher

    def _norm_title(t):
        return _title_norm(t)

    def _venue_key(v):
        return re.sub(r"[^a-zа-яё0-9]+", "", (v or "").lower())

    def _completeness(e):
        return sum(1 for k in ("venue", "address", "time", "price", "description")
                   if e.get(k)) + (2 if e.get("end_date") else 0)

    def _range_of(e):
        # DB 行：date=开始日、end_date=结束日；构建后：start_date=开始日、date=结束日
        s = (e.get("start_date") or e.get("date") or "")[:10]
        t = (e.get("end_date") or e.get("date") or s)[:10]
        if s and t and s > t:
            s, t = t, s
        return s, t

    def _merge_sources(a, b):
        out = []
        for x in ((a.get("sources") or "").split(",") + (b.get("sources") or "").split(",")):
            x = x.strip()
            if x and x not in out:
                out.append(x)
        return ",".join(out)

    def _place_ok(a, b):
        # 城市必须一致；场馆/地址若双方都有值则必须一致（单边缺失放行）
        if (a.get("city") or "") != (b.get("city") or ""):
            return False
        va, vb = _venue_key(a.get("venue")), _venue_key(b.get("venue"))
        if va and vb and va != vb:
            return False
        aa, ab = _venue_key(a.get("address")), _venue_key(b.get("address"))
        if aa and ab and aa != ab:
            return False
        return True

    def _absorb_fields(found, e, keep_time=False):
        """把 e 的缺失字段补进 found；标题优先保留更简洁的那个；区间保持并集。"""
        _merge_alt_aliases(found, e)
        keep_title = found.get("title")
        for k in ("title", "venue", "address", "price", "description", "url",
                  "category", "is_free", "source_name"):
            if not found.get(k) and e.get(k):
                found[k] = e[k]
        # 若 e 信息更完整，采用其字段，但保留更简洁标题
        if _completeness(e) > _completeness(found):
            for k in ("title", "venue", "address", "price", "description", "url",
                      "category", "is_free", "source_name", "posted_at"):
                if e.get(k) not in (None, ""):
                    found[k] = e[k]
        # 标题：若一方是另一方的前缀/子串，选更短更干净的
        a, b = _norm_title(keep_title), _norm_title(e.get("title"))
        if len(a) >= 10 and len(b) >= 10:
            if a in b and len(a) < len(b):
                found["title"] = keep_title
            elif b in a and len(b) < len(a):
                found["title"] = e.get("title")
        if keep_time and not found.get("time") and e.get("time"):
            found["time"] = e["time"]
        found["sources"] = _merge_sources(found, e)

    groups = []
    dupes = []
    singles = []
    for e in events:
        s, t = _range_of(e)
        if not (s and t and s < t):
            singles.append(e)
            continue
        found = None
        for g in groups:
            gs, gt = _range_of(g)
            if not (gs <= t and s <= gt):
                continue
            if not _place_ok(g, e):
                continue
            if not _titles_similar(g.get("title"), e.get("title")):
                continue
            found = g
            break
        if found is None:
            groups.append(e)
            continue
        dupes.append(e)
        gs, gt = _range_of(found)
        ns, nt2 = min(gs, s), max(gt, t)
        _absorb_fields(found, e)
        found["start_date"] = ns
        found["end_date"] = nt2
        found["date"] = nt2
        found["time"] = None

    # 吸收落在长活动区间内 / 起止日的同名单日活动
    remain_singles = []
    for e in singles:
        s, t = _range_of(e)
        d = s or t
        found = None
        for g in groups:
            gs, gt = _range_of(g)
            if not (gs and gt and gs <= d <= gt):
                continue
            if not _place_ok(g, e):
                continue
            if not _titles_similar(g.get("title"), e.get("title")):
                continue
            found = g
            break
        if found is None:
            remain_singles.append(e)
            continue
        dupes.append(e)
        gs, gt = _range_of(found)
        _absorb_fields(found, e, keep_time=False)
        found["start_date"] = gs
        found["end_date"] = gt
        found["date"] = gt
        found["time"] = None

    return groups + remain_singles, dupes


_TG_RECAP_EVIDENCE_RE = re.compile(
    r"(обстановк\w*\s+на\s+праздник|обстановка\s+на\s+|как\s+прош[её]л|как\s+прошло|"
    r"как\s+это\s+было|праздник\s+(?:уже\s+)?прош[её]л|праздник\s+состоялся|"
    r"атмосфер\w+\s+праздник|фоторепортаж|видеорепортаж|делимся\s+фото|"
    r"делимся\s+видео|смотрите\s+как\s+прош|как\s+проходят)", re.I)
_TG_RELATIVE_FUTURE_RE = re.compile(r"\b(завтра|послезавтра|сегодня)\b", re.I)


def merge_telegram_recap_dupes(events):
    """合并 Telegram 跨日“复盘/重复发布”产生的假未来活动。

    典型：原帖 12/17 预告“завтра”（12/18 17:00）的活动；12/18 17:50 又发一条
    带同一段“завтра”文案 + “Обстановка на празднике…”的复盘帖。后者按发布时间
    “завтра”被机械地算到 12/19，形成同活动两张卡。这里仅在当时满足以下全部证据时
    把后帖并入原活动：
      - 两条均为 t.me 的不同帖子（不是同帖多场次 #n）；同城、同时间；日期相差 1–3 天；
      - 标题相似（含截断/包含）且描述高重叠（前 260 字符包含或相似）；
      - 较早的活动是提前预告（posted_at 早于活动开始）；较晚的帖子在活动开始后发布；
      - 后帖文本含复盘标记或相对未来日词（завтра/сегодня/послезавтра）。
    不合并不同日期、提前发布的剧院/票务正常场次，也不合并同帖多场次。
    返回 (保留列表, 被合并列表)；保留活动带 _alt_ids/_alt_urls 供旧行程迁移。
    """
    from datetime import datetime as _dt, time as _time
    from difflib import SequenceMatcher

    def _base(u):
        return re.sub(r"#\d+$", "", (u or "").strip())

    def _start(e, tz):
        try:
            hh, mm = (e.get("time") or "00:00").split(":")[:2]
            return _dt.combine(_dt.fromisoformat(e["date"]).date(),
                               _time(int(hh), int(mm)), tzinfo=tz)
        except Exception:
            return None

    def _dt_of(e):
        try:
            return _dt.fromisoformat(str(e.get("posted_at")))
        except Exception:
            return None

    def _rec_norm(s):
        return re.sub(r"[^a-zа-яё0-9]+", "", (s or "").lower())

    def _is_recap_dup(prev, e):
        pu, eu = prev.get("url") or "", e.get("url") or ""
        if "t.me/" not in pu or "t.me/" not in eu:
            return False
        if _base(pu) == _base(eu):
            return False  # 同帖多场次（#n）是排期，不合并
        if (prev.get("city") or "") != (e.get("city") or "") or not (prev.get("city") or ""):
            return False
        if (prev.get("time") or "") != (e.get("time") or "") or not (prev.get("time") or ""):
            return False
        try:
            d1 = _dt.fromisoformat(prev["date"]).date()
            d2 = _dt.fromisoformat(e["date"]).date()
        except Exception:
            return False
        dd = (d2 - d1).days
        if dd < 1 or dd > 3:
            return False
        p1, p2 = _dt_of(prev), _dt_of(e)
        if not p1 or not p2:
            return False
        start1 = _start(prev, p1.tzinfo)
        if not start1:
            return False
        if not (p1 < start1 and p2 >= start1):
            return False  # 原帖须提前预告；后帖须在活动开始后（复盘）
        if not _titles_similar(prev.get("title"), e.get("title")):
            return False
        da = _rec_norm((prev.get("description") or "")[:260])
        db = _rec_norm((e.get("description") or "")[:260])
        if not da or not db:
            return False
        if not (da in db or db in da or SequenceMatcher(None, da, db).ratio() >= 0.86):
            return False
        rec = (e.get("title") or "") + " " + (e.get("description") or "")
        return bool(_TG_RECAP_EVIDENCE_RE.search(rec) or _TG_RELATIVE_FUTURE_RE.search(rec))

    order = sorted(range(len(events)),
                   key=lambda i: ((events[i].get("date") or ""), (events[i].get("time") or ""), i))
    drop = set()
    by_key = {}
    for idx in order:
        if idx in drop:
            continue
        e = events[idx]
        key = (e.get("city") or "", e.get("time") or "")
        found = None
        for pidx in by_key.get(key, []):
            if _is_recap_dup(events[pidx], e):
                found = pidx
                break
        if found is not None:
            _merge_alt_aliases(events[found], e)
            drop.add(idx)
            continue
        by_key.setdefault(key, []).append(idx)
    out = [e for i, e in enumerate(events) if i not in drop]
    dupes = [events[i] for i in range(len(events)) if i in drop]
    return out, dupes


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
    # 标题优化（历史库 + 新增）：CTA/导语式标题提取活动名；长导语截句；清理 emoji/日期尾巴
    _title_cta = 0
    for e in events:
        _t = (e.get("title") or "").strip()
        _new = improve_event_title(_t, e.get("description") or "", e.get("city") or "")
        if _new and _new != _t:
            e["title"] = _new
            _title_cta += 1
    if _title_cta:
        util.log(f"标题修正：{_title_cta} 条标题已从正文优化")
    # P9/P7 跨日保护：复盘帖（如 12/18 17:50 转发 12/17 预告）必须在“只留今天及以后”过滤前
    # 与原活动合并；否则次日原活动过期后，错误日期的复盘帖会重新成为唯一记录。
    events, _pre_recap = merge_telegram_recap_dupes(events)
    if _pre_recap:
        util.log(f"去重：合并 {len(_pre_recap)} 条 Telegram 复盘/跨日重复活动（日期过滤前）")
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
        _inv = title_invalid_reason(e)
        if _inv:
            return _inv
        blob = title + " " + (e.get("description") or "")
        if extract.OFFICIAL_MEETING_RE.search(blob):
            return "规则：政务会议/公告"
        if extract.NEWS_DIGEST_RE.search(blob) and not re.search(
                r"(?:вход|билет|приглаша|состоится|пройд[её]т)\b[^.]{0,60}"
                r"(?:свободн|бесплатн|руб|byn|\d)", blob, re.I):
            return "规则：新闻综述/活动汇总"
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
                and not extract.ORGANIZER_RE.search(title) \
                and not re.search(r"благотворительн", blob, re.I):
            return "规则：商业促销广告"
        if extract.JOB_AD_RE.search(blob):
            return "规则：招聘广告"
        if extract.NEWS_STORY_RE.search(title) and not extract.ORGANIZER_RE.search(title):
            return "规则：个人新闻/故事"
        if extract.SPORT_RESULT_RE.search(title) and extract.SPORT_CONTEXT_RE.search(title):
            return "规则：体育比赛结果"
        if re.search(r"(?:максимум\s+в\s+серии|с\s+победой[^.]{0,40}(?:серия|максимум|билеты))",
                     blob, re.I) and not re.search(r"(приглаша|состоится|пройд[её]т|начн[её]тся)", blob, re.I):
            return "规则：体育评论/赛果"
        # P8：城市频道早安/问候帖（"Доброе утро… С пятницей всех!"）不是活动
        if re.search(r"(доброе\s+утро|добрый\s+(?:день|вечер)|с\s+пятницей\s+(?:всех|вас)|"
                     r"пусть\s+этот\s+день\s+пройд[её]т\s+легко)", blob, re.I) \
                and not extract.STRONG_EVENT_HINT_RE.search(blob):
            return "规则：问候语/早安帖"
        # P8：体育赛果/赛后回顾（"Очередную встречу … провела … победу 0:3"）
        if re.search(r"(очередную\s+встречу[^.]{0,90}(?:провел|сыграл)|"
                     r"одержал[аи]?\s+победу\s+со\s+сч[её]том|"
                     r"впереди\s+у\s+[^.]{0,40}(?:поединк|матч))", blob, re.I) \
                and re.search(r"(провел|сыграл|победу|сч[её]т|итог)", blob, re.I) \
                and not re.search(r"(приглаша|состоится|пройд[её]т|начн[её]тся|билет)", blob, re.I):
            return "规则：体育赛果/赛后回顾"
        # P8：景点装饰/亮灯新闻（"Новогодние декорации … ожили"），无活动动作
        if re.search(r"(декораци\w+[^.]{0,40}ожил|"
                     r"теперь\s+у\s+них\s+есть\s+сво[ёе]\s+музыкальное\s+сопровождение)", blob, re.I) \
                and not extract.STRONG_EVENT_HINT_RE.search(blob):
            return "规则：景点/装饰新闻"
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
    rule_rejected.extend([{"title": d.get("title"), "reason": "重复合并（Telegram 复盘/跨日）",
                           "source": d.get("source_name"), "url": d.get("url")}
                          for d in _pre_recap])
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
    # 地址纠错：按正文重新提取地址（排除"面积"等误判与明显噪声）
    from . import venue_addresses as _va
    addr_fixed = 0
    for e in events:
        blob = (e.get("title") or "") + " " + (e.get("description") or "")
        new_addr = dates.extract_address(blob)
        old_addr = e.get("address")
        if new_addr and not _va.is_valid_address(new_addr):
            new_addr = None
        if new_addr and new_addr != old_addr:
            e["address"] = new_addr
            addr_fixed += 1
        elif not new_addr and old_addr and (
                not _va.is_valid_address(old_addr)
                or re.search(r"(м²|м2|площадью|около\s*\d)", old_addr, re.I)):
            e["address"] = None
            addr_fixed += 1
    if addr_fixed:
        util.log(f"地址纠正：{addr_fixed} 条活动地址已更新")

    # 场馆→地址补齐 + 场馆名清洗（官方地址表见 src/venue_addresses.py）
    addr_by_venue = 0
    venue_fixed = 0
    for e in events:
        v = (e.get("venue") or "").strip()
        title = e.get("title") or ""
        hit = _va.lookup(v, e.get("city"), title)
        if not hit:
            hit = _va.lookup(e.get("source_name") or "", e.get("city"), title)
        if not hit:
            for _sid in (e.get("sources") or "").split(","):
                _sid = _sid.strip()
                hit = _va.lookup_source(_sid, e.get("city"), title)
                if hit:
                    break
        if hit:
            if hit.get("venue") and (hit.get("force_venue") or not v or _va.is_bad_venue(v)):
                if e.get("venue") != hit["venue"]:
                    e["venue"] = hit["venue"]
                    venue_fixed += 1
            cur_a = (e.get("address") or "").strip()
            if hit.get("address") and (not cur_a or not _va.is_valid_address(cur_a)):
                e["address"] = hit["address"]
                addr_by_venue += 1
        if e.get("venue") and _va.is_bad_venue(e.get("venue")):
            e["venue"] = ""
            venue_fixed += 1
    if addr_by_venue:
        util.log(f"场馆地址补全：{addr_by_venue} 条活动按场馆补齐街道地址")
    if venue_fixed:
        util.log(f"场馆名清理：{venue_fixed} 条场馆名已修正/清空")

    # 分类审查：按最新关键词重新判定活动类别，并把纠正记录写入审核日志
    cat_fixed = 0
    cat_audit = []
    for e in events:
        _title = e.get("title") or ""
        _desc = e.get("description") or ""
        _venue = (e.get("venue") or "").lower()
        _src = (e.get("source_name") or "").lower()
        # 标题+正文优先；其次 URL 体裁 slug；再次场馆兜底（场馆类型明确时覆盖旧分类，如音乐剧院→theater）
        new_cat = extract.detect_event_category(_title, _desc, "")
        if not new_cat:
            new_cat = extract.category_from_url(e.get("url"))
        if not new_cat:
            new_cat = extract.detect_event_category("", "", e.get("venue") or "")
        if not new_cat and (e.get("category") in (None, "", "other")):
            # 场馆/来源兜底（只纠正 other，不动已有明确分类）
            if any(k in _venue for k in ("эстрад", "филармони", "концертн")):
                new_cat = "concert"
            elif "цирк" in _venue:
                new_cat = "show"
            elif "кукол" in _venue:
                new_cat = "theater"
            elif "театр" in _venue or "театр" in _src:
                new_cat = "theater"
            elif any(k in _venue for k in ("арена", "стадион", "ледов", "спорт")):
                new_cat = "sport"
            elif "музей" in _venue:
                new_cat = "exhibition"
        if not new_cat:
            _blob = (_title + " " + _desc).lower()
            _sport_words = ("матч", "турнир", "чемпионат", "хокке", "футбол",
                            "волейбол", "баскетбол", "борьб", "забег", "спартакиад")
            _team = re.search(r"^[А-ЯЁA-Z][\w-]+\s*[-–—]\s*[А-ЯЁA-Z]", _title) or re.search(
                r"(?:^|[\s«\"])(?:Неман|Динамо|БАТЭ|Шахт[её]р|Торпедо|Юность|Металлург|"
                r"Авиатор|Искра|РГУОР)(?:$|[\s»\"\-–—])", _title)
            if ("ticketpro" in _src) and ("ледов" in _venue or "дворец спорта" in _venue):
                # 冰宫既办演唱会也办冰球赛：队名对阵/体育词 → sport，其余按 concert
                if _team or any(w in _blob for w in _sport_words):
                    new_cat = "sport"
                else:
                    new_cat = "concert"
            elif _team and any(k in _venue for k in ("ледов", "арена", "стадион", "дворец спорта")):
                new_cat = "sport"
        # 剧场/音乐厅保护：舞蹈类词不把戏剧/音乐会误标成 party
        if new_cat == "party":
            _vt = _venue + " " + _src
            if ("театр" in _vt or "концертн" in _vt or "филармони" in _vt) \
                    and not re.search(r"(вечеринк|дискотек|пати|танцпол|\bdj\b|батл|шоу)", _title, re.I):
                new_cat = "theater" if "театр" in _vt else "concert"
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

    # 城市识别：场馆所在城市优先（演出/比赛以场馆为准），再按正文纠正
    city_corrected = 0
    _from_venue = set()
    for _idx, e in enumerate(events):
        _vc = venue_city(e.get("venue") or "")
        if _vc:
            _from_venue.add(_idx)
            if _vc != e.get("city"):
                e["city"] = _vc
                city_corrected += 1
    for _idx, e in enumerate(events):
        if _idx in _from_venue:
            continue
        blob = (e.get("title") or "") + " " + (e.get("description") or "")
        c = dates.extract_city(blob)
        if c and c != e.get("city"):
            e["city"] = c
            city_corrected += 1
    if city_corrected:
        util.log(f"城市纠正：{city_corrected} 条活动按场馆/正文重新归类")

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
    # 长周期（多日）重复活动合并：同标题/同城/同场馆且区间重叠 → 合并为并集区间
    events, _long_dupes = merge_long_range_dupes(events)
    if _long_dupes:
        util.log(f"去重：合并 {len(_long_dupes)} 条长周期重复活动")
        rule_rejected.extend([{"title": d.get("title"), "reason": "重复合并（长周期区间）",
                               "source": d.get("source_name"), "url": d.get("url")}
                              for d in _long_dupes])
    # 同链接重复（同一帖子/详情页、同日期同时间）→ 合并，标题取质量更高者
    events, _url_dupes = merge_same_url_dupes(events)
    if _url_dupes:
        util.log(f"去重：合并 {len(_url_dupes)} 条同链接重复活动")
        rule_rejected.extend([{"title": d.get("title"), "reason": "重复合并（同链接）",
                               "source": d.get("source_name"), "url": d.get("url")}
                              for d in _url_dupes])


    # 去重：同一活动被多个来源/重复发布时只保留信息最完整的一条
    from difflib import SequenceMatcher

    def _norm_title(t):
        return re.sub(r"[^a-zа-яё0-9]+", "", (t or "").lower())

    def _venue_key(v):
        return re.sub(r"[^a-zа-яё0-9]+", "", (v or "").lower())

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
            # 同日期/时间/城市下，标题相同/包含/高相似/实词重合 → 视为同一活动
            for cand in slots.get(slot, []):
                ckey = _norm_title(cand.get("title"))
                if not ckey or not nt:
                    continue
                if _titles_similar(cand.get("title"), e.get("title")):
                    # 场地/地址不冲突才合并（避免同名活动在不同场馆被误合）
                    cv, ev = _venue_key(cand.get("venue")), _venue_key(e.get("venue"))
                    if cv and ev and cv != ev:
                        continue
                    ca, ea = _venue_key(cand.get("address")), _venue_key(e.get("address"))
                    if ca and ea and ca != ea:
                        continue
                    prev = cand
                    break
        if prev is None:
            seen[key] = e
            slots.setdefault(slot, []).append(e)
            deduped.append(e)
        else:
            merged_dupes.append(e)
            # 标题：一方为另一方前缀/子串时，保留更简洁的标题
            pa, pb = _norm_title(prev.get("title")), _norm_title(e.get("title"))
            short_t = None
            if len(pa) >= 10 and len(pb) >= 10:
                if pa in pb and len(pa) < len(pb):
                    short_t = prev.get("title")
                elif pb in pa and len(pb) < len(pa):
                    short_t = e.get("title")
            # 补全缺失字段 + 合并来源
            for k in ("venue", "address", "price", "description", "sources"):
                if not prev.get(k) and e.get(k):
                    prev[k] = e[k]
                if not e.get(k) and prev.get(k):
                    e[k] = prev[k]
            out_src = []
            for x in ((prev.get("sources") or "").split(",") + (e.get("sources") or "").split(",")):
                x = x.strip()
                if x and x not in out_src:
                    out_src.append(x)
            merged_src = ",".join(out_src)
            if _completeness(e) > _completeness(prev):
                idx = deduped.index(prev)
                if short_t:
                    e["title"] = short_t
                e["sources"] = merged_src
                _merge_alt_aliases(e, prev)
                deduped[idx] = e
                seen[key] = e
                lst = slots.get(slot, [])
                if prev in lst:
                    lst[lst.index(prev)] = e
            else:
                if short_t:
                    prev["title"] = short_t
                prev["sources"] = merged_src
                _merge_alt_aliases(prev, e)
    if merged_dupes:
        util.log(f"去重：合并 {len(merged_dupes)} 条重复活动")
        rule_rejected.extend([{"title": d.get("title"), "reason": "重复合并",
                               "source": d.get("source_name"), "url": d.get("url")}
                              for d in merged_dupes])
    events = deduped

    # Telegram 跨日复盘/重复发布：后帖复制“завтра”文案 → 误生成次日假活动；并入原活动并记录别名
    events, _recap_dupes = merge_telegram_recap_dupes(events)
    if _recap_dupes:
        util.log(f"去重：合并 {len(_recap_dupes)} 条 Telegram 复盘/跨日重复活动")
        rule_rejected.extend([{"title": d.get("title"), "reason": "重复合并（Telegram 复盘/跨日）",
                               "source": d.get("source_name"), "url": d.get("url")}
                              for d in _recap_dupes])

    # 价格核查：按正文/票价/来源提示重新判定收费/免费；无依据的历史“默认免费”改回未标注
    src_hint = {s.get("id"): (s.get("price_hint") or "") for s in cfg.get("sources", [])
                if s.get("id")}
    price_fixes = []
    for e in events:
        blob = (e.get("title") or "") + " " + (e.get("description") or "")
        v = extract.classify_price(e.get("price"), blob)
        if v is None:
            if e.get("price"):
                v = 0
            else:
                hints = {src_hint.get(x, "") for x in (e.get("sources") or "").split(",") if x}
                if "free" in hints:
                    v = 1
                elif "paid" in hints:
                    v = 0
        cur = e.get("is_free")
        if v is None:
            if cur == 1:
                price_fixes.append({
                    "title": e.get("title"), "reason": "价格核查：免费→未标注",
                    "source": e.get("source_name"), "url": e.get("url"),
                })
                e["is_free"] = None
            continue
        if cur != v:
            price_fixes.append({
                "title": e.get("title"),
                "reason": "价格核查：免费→收费" if v == 0 else "价格核查：收费→免费",
                "source": e.get("source_name"), "url": e.get("url"),
            })
            e["is_free"] = v
            if v == 0 and not e.get("price"):
                m = extract.MONEY_RE.search(extract.strip_non_ticket_amounts(blob.lower()))
                if m:
                    e["price"] = m.group(1).replace(",", ".") + " BYN"
    if price_fixes:
        util.log(f"价格核查：纠正 {len(price_fixes)} 条收费/免费标注")
    default_paid = 0
    for e in events:
        if e.get("is_free") is None and e.get("price"):
            e["is_free"] = 0
            default_paid += 1
    if default_paid:
        util.log(f"价格默认：{default_paid} 条有票价的活动按收费处理")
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
    # 复核可能把日期改回过去（如综述帖取到最早日期）→ 再次过滤
    _expired = [e for e in events if (e.get("end_date") or e.get("date") or "") < today_iso]
    if _expired:
        _exp_ids = {id(x) for x in _expired}
        for x in _expired:
            rule_rejected.append({"title": x.get("title"), "reason": "日期复核：日期已过期",
                                  "source": x.get("source_name"), "url": x.get("url")})
        events = [e for e in events if id(e) not in _exp_ids]
        util.log(f"日期复核：移除 {len(_expired)} 条复核后已过期的活动")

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
    infos, _info_dropped, _info_cat = clean_infos(infos, util.now_minsk())
    if _info_dropped:
        util.log(f"法规清理：隐藏 {len(_info_dropped)} 条新闻/个案误收")
    if _info_cat:
        util.log(f"法规分类：{_info_cat} 条重新归类")
    # P9/P2：人工复核“保留”的条目不能因滑出 list_infos limit 或自动规则（如 road >10 天）而丢失；
    # 复核 valid_until 是人工给出的有效期，优先级高于自动清理，按 URL 补回后再交 build_site 复核。
    try:
        _info_review = util.load_json(util.CONFIG_DIR / "info_review.json", {}) or {}
        _review_keep_urls = [u for u, v in (_info_review.get("items") or {}).items() if v.get("keep")]
        _have_info_urls = {it.get("url") for it in infos}
        _missing_review = [u for u in _review_keep_urls if u not in _have_info_urls]
        if _missing_review:
            infos = list(infos) + st.infos_by_urls(_missing_review)
            util.log(f"法规复核补回：{len(_missing_review)} 条已复核但被自动规则/limit 漏掉的条目")
    except Exception:  # noqa: BLE001
        pass
    # P52/P53：人工补充近期区域漏采活动（src/extra_events.json；来源帖和字段已人工核对）
    try:
        from .event_overrides import EXTRA_EVENTS
        # P53：补充条目在日期过滤之后追加，过期条目不能继续绕过“未来活动”过滤；
        # 否则构建在跨日午夜后会多留 1 条昨日条目（首屏总数 701 vs 列表 700）。
        _active_extras = [e for e in EXTRA_EVENTS
                          if (e.get("end_date") or e.get("date") or "") >= today_iso]
        _expired_extras = len(EXTRA_EVENTS) - len(_active_extras)
        if _expired_extras:
            util.log(f"人工补充漏采活动：跳过 {_expired_extras} 条已过期（P53）")
        # P53：同一帖可能同时被修正后的提取器识别（例如圣诞礼拜/官邸帖）；
        # 人工条目字段更完整，同帖的自动条目在合并前移除，避免同日重复展示。
        _extra_urls = {(e.get("url") or "").split("#")[0].rstrip("/")
                       for e in _active_extras if e.get("url")}
        if _extra_urls:
            _before_extra_urls = len(events)
            events = [e for e in events
                      if (e.get("url") or "").split("#")[0].rstrip("/") not in _extra_urls]
            _dup_auto = _before_extra_urls - len(events)
            if _dup_auto:
                util.log(f"人工补充条目的同帖自动活动已替换：{_dup_auto} 条（P53）")
        # 人工条目按 id 去重：同帖可拆成多场（如不同教堂）而同一天同一时段，
        # 不能再按 (url, date, time) 吞掉另一场；同帖自动活动上面已整体替换。
        _seen_ids = {e.get("id") for e in events if e.get("id")}
        _extra_added = []
        for _e in _active_extras:
            _eid = _e.get("id")
            if _eid and _eid in _seen_ids:
                continue
            if _eid:
                _seen_ids.add(_eid)
            _extra_added.append(dict(_e))
        if _extra_added:
            events.extend(_extra_added)
            util.log(f"人工补充漏采活动（P52）：{len(_extra_added)} 条")
    except Exception as _e:  # noqa: BLE001
        util.log(f"补充漏采活动跳过：{_e}")
    # P22：全量审核/人工核实覆盖在最终展示前再应用一次（不受日期复核、标题优化等中间步骤影响）
    try:
        from .event_overrides import apply_overrides as _apply_final
        _n_ov = _apply_final(events)
        if _n_ov:
            util.log(f"展示覆盖（P21/P22 核实字段）：{_n_ov} 条活动")
        _hidden = [e for e in events if e.get("_hidden")]
        if _hidden:
            events = [e for e in events if not e.get("_hidden")]
            util.log(f"人工审核移出活动：{len(_hidden)} 条（P27；保留原始记录，可恢复）")
    except Exception as _e:  # noqa: BLE001
        util.log(f"展示覆盖跳过：{_e}")
    # P45：条件收费审核（免费时段/局部收费）——规则每次必跑 + DeepSeek 复核（缓存/预算闸）
    try:
        from .price_audit import run as _price_audit_run
        _price_audit_run(events)
    except Exception as _e:  # noqa: BLE001
        util.log(f"条件价格审核跳过：{_e}")
    out = build_site.render(cfg, events, st.sources_meta(), infos,
                         rule_rejected + price_fixes)
    try:
        from .price_audit import sync_displayed as _price_audit_sync
        _price_audit_sync(out)
    except Exception:  # noqa: BLE001
        pass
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
    if args.command == "all" and not args.source:
        # P15（标准档 P0）：场馆详情补票价/时间（只补空值；Ticketpro 场馆页 + tska 详情页；失败不影响构建）
        try:
            from .venue_enrich import enrich_events
            _st = enrich_events()
            util.log(f"详情补全（P0）：补票价 {_st.get('price_filled', 0)} 条 · 补时间 {_st.get('time_filled', 0)} 条")
        except Exception as _e:  # noqa: BLE001
            util.log(f"详情补全跳过：{_e}")
        # P17（标准档 P1）：Telegram 类缺字段条目 → DeepSeek Flash 二次抽取/校验（严格证据 + 预算闸门）
        try:
            from .llm_extract import run_extraction
            _ls = run_extraction()
            util.log(f"LLM 抽取（P1）：候选 {_ls.get('candidates', 0)} · 调用 {_ls.get('calls', 0)} · 补时 {_ls.get('applied_time', 0)} · 补价 {_ls.get('applied_price', 0)} · 免费标 {_ls.get('applied_free', 0)} · 场馆 {_ls.get('applied_venue', 0)} · 地址 {_ls.get('applied_address', 0)} · 取消/改期 {_ls.get('watch', 0)}")
        except Exception as _e:  # noqa: BLE001
            util.log(f"LLM 抽取跳过：{_e}")
    if args.command in ("build", "all"):
        build(cfg)
    if args.command == "stats":
        cmd_stats(cfg)


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""场馆/主办方网站采集器。

支持三种模式（config 里每个来源指定 parser.mode）：
  jsonld    —— 页面里嵌了 schema.org Event 结构化数据（最准，优先用）
  xpath     —— 用 XPath 定位列表项，再按字段 XPath 抽取值
  auto      —— 先试 jsonld，失败再试 xpath

字段 XPath 约定：
  ".//*[contains(@class,'poster-title')]"    → 取文本
  ".//a[contains(@class,'poster-button')]/@href" → 取属性
  相对路径以 . 开头时自动补成 ".//"

每个来源可选配置 request 对象（不配置时保持 util.http_get 的默认行为）：
  request: {
    "timeout": 60,          # 单次读超时秒数，默认 25
    "retries": 3,           # 失败重试次数，默认 2
    "headers": {"Referer": "https://example.by/"},  # 追加请求头
    "retry_on_403": true    # 遇到 403 时换浏览器头重试（反爬/WAF）
  }
"""
import html as _html
import json
import re
import time
from urllib.parse import urlsplit

from lxml import html as LH

from . import util

EVENT_TYPES = {
    "Event", "MusicEvent", "TheaterEvent", "ExhibitionEvent", "Festival",
    "ComedyEvent", "DanceEvent", "EducationEvent", "ChildrensEvent",
    "ScreeningEvent", "SocialEvent", "SportsEvent", "LiteraryEvent",
    "VisualArtsEvent", "PublicationEvent", "BusinessEvent", "CourseInstance",
}


# ----------------------------------------------------------------- 工具

def _ld_blocks(doc):
    out = []
    for s in doc.xpath('//script[@type="application/ld+json"]/text()'):
        s = (s or "").strip()
        if not s:
            continue
        try:
            out.append(json.loads(s))
        except json.JSONDecodeError:
            # 有些站会把多余逗号写进 JSON，尽量补救
            try:
                fixed = re.sub(r",\s*([}\]])", r"\1", s)
                out.append(json.loads(fixed))
            except json.JSONDecodeError:
                continue
    return out


def _walk_objects(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk_objects(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_objects(v)


def _types(obj):
    t = obj.get("@type")
    if isinstance(t, str):
        return {t}
    if isinstance(t, list):
        return {x for x in t if isinstance(x, str)}
    return set()


def _org_defaults(doc):
    """从 Organization JSON-LD 里取站点默认名称/地址/城市。"""
    info = {}
    for block in _ld_blocks(doc):
        for obj in _walk_objects(block):
            if _types(obj) & {"Organization", "MusicVenue", "PerformingArtsTheater",
                               "Place", "LocalBusiness", "GovernmentOrganization"}:
                if not info.get("name") and isinstance(obj.get("name"), str):
                    info["name"] = util.one_line(obj["name"], 120)
                addr = obj.get("address")
                if isinstance(addr, dict) and not info.get("address"):
                    street = addr.get("streetAddress")
                    if street:
                        info["address"] = util.one_line(str(street), 120)
                    city = addr.get("addressLocality")
                    if city:
                        info["city"] = util.one_line(str(city), 40)
                elif isinstance(addr, str) and not info.get("address"):
                    info["address"] = util.one_line(addr, 120)
    return info


def _iso_dt(v):
    """'2026-12-02T19:00:00+03:00' -> ('2026-12-02','19:00')"""
    if not v:
        return None, None
    s = str(v).strip()
    m = re.match(r"(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2}))?", s)
    if not m:
        return None, None
    return m.group(1), m.group(2)


def _txt(v):
    if isinstance(v, str):
        return util.one_line(v, 400)
    if isinstance(v, dict):
        return _txt(v.get("name") or v.get("text") or "")
    return ""


def _xpath_one(node, expr):
    """执行字段 XPath，返回字符串或 None。"""
    expr = expr.strip()
    if not expr:
        return None
    if not (expr.startswith((".", "/")) or "::" in expr):
        expr = ".//" + expr
    try:
        res = node.xpath(expr)
    except Exception:
        return None
    if not res:
        return None
    first = res[0]
    if isinstance(first, str):          # 属性
        return util.one_line(first, 300) or None
    if hasattr(first, "text_content"):
        if hasattr(first, "itertext"):
            parts = [util.norm_space(x) for x in first.itertext() if util.norm_space(x)]
            t = util.one_line(" ".join(parts), 300)
        else:
            t = util.one_line(first.text_content(), 300)
        return t or None
    return str(first)


# ----------------------------------------------------------------- 请求

_FALLBACK_UAS = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0",
)


def _origin(url):
    p = urlsplit(url or "")
    if not p.scheme or not p.netloc:
        return ""
    return f"{p.scheme}://{p.netloc}"


def _fetch_backend(source):
    """P64：来源级可选抓取后端；未配置即 legacy（util.http_get）。"""
    return str(source.get("fetcher") or "").strip().lower()


def _scrapling_fetch(url, source):
    """P64：经 Scrapling 适配器抓取；约定与 util.http_get 一致。"""
    from .collector import scrapling_fetch
    req = source.get("request") or {}
    timeout = float(req.get("timeout") or 25)
    headers = dict(req.get("headers") or {})
    return scrapling_fetch.fetch_text(
        url,
        backend=_fetch_backend(source),
        timeout=timeout,
        headers=headers or None,
        wait_selector=req.get("wait_selector") or source.get("wait_selector"),
    )


def _fetch_html(source):
    """按来源 request 配置抓取页面；未配置时沿用 util.http_get 默认行为。

    403 通常是反爬/WAF 误杀：配置 retry_on_403 后，重试时补上 Referer、
    Accept-Language 并轮换浏览器 UA，避免一次 403 就判定来源失败。
    """
    url = source["url"]
    if _fetch_backend(source) in ("scrapling-http", "scrapling-browser"):
        return _scrapling_fetch(url, source)
    req = source.get("request") or {}
    if not req:
        return util.http_get(url)
    timeout = float(req.get("timeout") or 25)
    retries = int(req.get("retries") if req.get("retries") is not None else 2)
    base_headers = dict(req.get("headers") or {})
    retry_403 = bool(req.get("retry_on_403"))
    last_err = None
    for attempt in range(retries + 1):
        headers = dict(base_headers)
        if attempt and last_err is not None and str(last_err).startswith("HTTP 403 "):
            origin = _origin(url)
            if origin:
                headers.setdefault("Referer", origin + "/")
            headers.setdefault("Accept-Language", "ru-RU,ru;q=0.9,en;q=0.8")
            headers["User-Agent"] = _FALLBACK_UAS[(attempt - 1) % len(_FALLBACK_UAS)]
        try:
            return util.http_get(url, timeout=timeout, retries=0,
                                 extra_headers=headers or None)
        except RuntimeError as e:
            last_err = e
            msg = str(e)
            # 4xx 不重试；只有配置了 retry_on_403 才重试 403
            if msg.startswith("HTTP 4") and not (msg.startswith("HTTP 403 ") and retry_403):
                raise
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise last_err


# ----------------------------------------------------------------- JSON-LD

def _jsonld_events(doc, base_url, city_hint=None):
    events = []
    for block in _ld_blocks(doc):
        for obj in _walk_objects(block):
            if not (_types(obj) & EVENT_TYPES):
                continue
            title = _txt(obj.get("name"))
            date, time = _iso_dt(obj.get("startDate"))
            if not title or not date:
                continue
            end_date, _ = _iso_dt(obj.get("endDate"))
            loc = obj.get("location")
            venue, address, city = None, None, city_hint
            if isinstance(loc, list) and loc:
                loc = loc[0]
            if isinstance(loc, dict):
                venue = _txt(loc.get("name")) or None
                addr = loc.get("address")
                if isinstance(addr, dict):
                    street = addr.get("streetAddress")
                    if street:
                        address = util.one_line(str(street), 120)
                    if addr.get("addressLocality"):
                        city = util.one_line(str(addr["addressLocality"]), 40)
                elif isinstance(addr, str):
                    address = util.one_line(addr, 120)
            elif isinstance(loc, str):
                venue = util.one_line(loc, 90)
            price = ""
            offers = obj.get("offers")
            if isinstance(offers, list) and offers:
                offers = offers[0]
            if isinstance(offers, dict):
                p = offers.get("price") or offers.get("lowPrice")
                cur = offers.get("priceCurrency") or "BYN"
                if p not in (None, ""):
                    price = f"{p} {cur}"
            url = obj.get("url") or obj.get("@id") or ""
            events.append({
                "title": title,
                "description": _txt(obj.get("description")),
                "date": date,
                "time": time,
                "end_date": end_date,
                "venue": venue,
                "address": address,
                "city": city,
                "price": price or None,
                "url": util.rel_url(base_url, url) if url else base_url,
            })
    return events


# ----------------------------------------------------------------- XPath

def _wpjson_items(source):
    """从 WordPress REST API 拉取事件列表（mdrama 等站点）。"""
    parser = source.get("parser") or {}
    api_url = parser.get("api_url") or source.get("url")
    if _fetch_backend(source) in ("scrapling-http", "scrapling-browser"):
        text, _, final = _scrapling_fetch(api_url, source)
    else:
        text, _, final = util.http_get(api_url)
    try:
        data = json.loads(text)
    except Exception:
        return []
    if isinstance(data, dict):
        data = data.get("items") or data.get("data") or []
    if not isinstance(data, list):
        return []

    fields = parser.get("fields") or {}

    def pick(obj, path, default=None):
        cur = obj
        for part in (path or "").split("."):
            if not part:
                continue
            if isinstance(cur, dict):
                cur = cur.get(part)
            else:
                return default
        return cur if cur is not None else default

    def strip_html(s):
        if not isinstance(s, str):
            return ""
        s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
        s = re.sub(r"<[^>]+>", " ", s)
        s = re.sub(r"\[/?[a-zA-Z][^\]]{0,120}\]", " ", s)   # 去掉 [vc_row] 等短代码
        return util.norm_space(_html.unescape(s))

    items = []
    for idx, obj in enumerate(data):
        if not isinstance(obj, dict):
            continue
        title = strip_html(pick(obj, fields.get("title", "title.rendered"), ""))
        content = strip_html(pick(obj, fields.get("content", "content.rendered"), ""))
        url = pick(obj, fields.get("url", "link"), "") or ""
        if not title:
            continue
        items.append({
            "external_id": "wp%s-%s" % (idx, util.sha1(title, content[:80])[:10]),
            "title": title,
            "text": content,
            "date_text": content,
            "url": util.rel_url(parser.get("base_url") or "", url) if url else None,
        })
    return items


def _xpath_items(doc, parser):
    item_xpath = parser.get("item")
    if not item_xpath:
        return []
    if not item_xpath.startswith((".", "/")):
        item_xpath = "//" + item_xpath
    try:
        nodes = doc.xpath(item_xpath)
    except Exception:
        return []
    fields = parser.get("fields") or {}
    items = []
    for idx, node in enumerate(nodes):
        title = _xpath_one(node, fields.get("title", ".//*[1]"))
        date_text = _xpath_one(node, fields.get("date_text", ""))
        time_text = _xpath_one(node, fields.get("time_text", ""))
        venue = _xpath_one(node, fields.get("venue", ""))
        address = _xpath_one(node, fields.get("address", ""))
        price = _xpath_one(node, fields.get("price", ""))
        city = _xpath_one(node, fields.get("city", ""))
        url = _xpath_one(node, fields.get("url", ""))
        desc = _xpath_one(node, fields.get("description", ""))
        if not (title or date_text):
            continue
        items.append({
            "external_id": f"x{idx}-{util.sha1(title or '', date_text or '')[:10]}",
            "title": title,
            "date_text": date_text,
            "time_text": time_text,
            "venue": venue,
            "address": address,
            "city": city,
            "price": price,
            "description": desc,
            "url": util.rel_url(parser.get("base_url") or "", url) if url else None,
        })
    return items


# ---------------------------------------------------------------- 详情页核价
_DETAIL_MONEY_RE = re.compile(r"(\d{1,5}(?:[.,]\d{1,2})?)\s*(?:руб\w*|byn|р\.|br\.?)", re.I)
_FREE_CLAIM_RE = re.compile(r"бесплат|free", re.I)


def _detail_price_note(detail_html):
    """读取详情页门票说明：识别“开幕日免费、其余日收费”并把活动改为收费价。

    背景：gck.by 列表页只写“Вход бесплатный”，但也可能是“В день открытия — бесплатно;
    в остальные дни: детский 3 руб., взрослый 5 руб.”。只信列表页会把整场展览误标免费。
    返回 (price, note)；无法判断时返回 None。
    """
    try:
        doc = LH.fromstring(detail_html)
        for bad in doc.xpath("//script|//style|//noscript"):
            bad.drop_tree()
        # lxml.text_content() 不保留块级换行；先按标签拆行，才能识别“В остальные дни:”
        raw_html = LH.tostring(doc, encoding="unicode")
        text = re.sub(r"<[^>]+>", "\n", raw_html)
        text = _html.unescape(text)
    except Exception:  # noqa: BLE001
        return None
    lines = [re.sub(r"\s+", " ", x).strip() for x in text.splitlines()]
    lines = [x for x in lines if x]
    blob = "\n".join(lines)
    low = blob.lower()
    if not re.search(r"в\s+остальные\s+дни|в\s+день\s+открыти", low):
        return None
    idx = next((i for i, x in enumerate(lines) if re.search(r"в\s+остальные\s+дни", x, re.I)), -1)
    tail = lines[idx + 1: idx + 10] if idx >= 0 else []
    kids = next((x for x in tail if "детск" in x.lower() and _DETAIL_MONEY_RE.search(x) and len(x) <= 120), "")
    adult = next((x for x in tail if "взросл" in x.lower() and _DETAIL_MONEY_RE.search(x) and len(x) <= 120), "")
    money_lines = [x for x in ([kids, adult] if (kids or adult) else tail) if x and _DETAIL_MONEY_RE.search(x)]
    amounts = []
    for x in money_lines:
        for m in _DETAIL_MONEY_RE.finditer(x):
            try:
                v = float(m.group(1).replace(",", "."))
            except (TypeError, ValueError):
                continue
            if 0 < v <= 1000 and v not in amounts:
                amounts.append(v)
    if not amounts:
        return None
    amounts.sort()
    price = (f"{amounts[0]:.2f}–{amounts[-1]:.2f} BYN" if len(amounts) >= 2
             else f"{amounts[0]:.2f} BYN")
    opening = next((x for x in lines if re.search(r"в\s+день\s+открыти", x, re.I) and len(x) <= 220), "")
    note_parts = []
    if opening:
        s = re.sub(r"\s*[–—-]\s*", " — ", opening).strip()
        if not s.endswith((".", "!", "?")):
            s += "."
        note_parts.append(s)
    extra = [re.sub(r"\s*[–—-]\s*", " — ", x).strip(" ;") for x in (kids, adult) if x]
    extra = [x if x.endswith(".") else x + "." for x in extra]
    if extra:
        note_parts.append("В остальные дни: " + "; ".join(extra) + ".")
    return price, (" ".join(note_parts).replace("..", ".") if note_parts else None)


def _verify_free_detail(items, source, parser):
    """列表价写“免费”的条目，抓详情页复核；返回影响条目数。"""
    fixed = 0
    req = source.get("request") or {}
    for it in items:
        if not it.get("url") or not _FREE_CLAIM_RE.search(it.get("price") or ""):
            continue
        try:
            d_html, _, _ = _fetch_html({"url": it["url"], "request": req,
                                         "fetcher": source.get("fetcher")})
            res = _detail_price_note(d_html)
        except Exception:  # noqa: BLE001
            res = None
        if res:
            price, note = res
            it["price"] = price
            it["price_verified"] = True
            # 卡片上不再出现“免费”字样（含详情说明）；只保留收费价与正确的展览分类。
            # 说明文字仅用于识别题材，不落库，避免中文卡片出现俄文“вход бесплатный”。
            if "выставк" in (note or "").lower():
                it["category_hint"] = "exhibition"
            fixed += 1
            util.log(f"    详情页核价：列表写免费 → {price}（{it.get('title') or ''}）")
    return fixed


# ----------------------------------------------------------------- 入口

def fetch_site(source):
    """返回 (raw_items, meta)。raw_items 里 kind='event' 或 kind='raw'。"""
    html_text, _, final_url = _fetch_html(source)
    doc = LH.fromstring(html_text)
    parser = source.get("parser") or {}
    mode = (parser.get("mode") or "auto").lower()
    city_hint = source.get("city")
    meta = {"org": _org_defaults(doc), "final_url": final_url, "mode": mode}

    def _pack(events):
        out = []
        for e in events:
            e["city"] = e.get("city") or city_hint
            e["venue"] = e.get("venue") or source.get("venue")
            e["address"] = e.get("address") or source.get("address")
            out.append({
                "external_id": util.sha1(e.get("title", ""), e.get("date", ""), e.get("time", ""))[:16],
                "title": e.get("title"),
                "description": e.get("description"),
                "date": e.get("date"),
                "time": e.get("time"),
                "end_date": e.get("end_date"),
                "venue": e.get("venue"),
                "address": e.get("address"),
                "city": e.get("city"),
                "price": e.get("price"),
                "url": e.get("url"),
                "kind": "event",
            })
        return out

    if mode in ("jsonld", "auto"):
        events = _jsonld_events(doc, final_url, city_hint)
        if events:
            # 补默认场馆/地址
            for e in events:
                if not e.get("venue"):
                    e["venue"] = meta["org"].get("name")
                if not e.get("address"):
                    e["address"] = meta["org"].get("address")
                if not e.get("city"):
                    e["city"] = meta["org"].get("city") or city_hint
            return _pack(events), meta

    if mode == "wpjson":
        wp_items = _wpjson_items(source)
        packed = []
        for it in wp_items:
            it["kind"] = "raw"
            it["venue"] = source.get("venue") or meta["org"].get("name")
            it["address"] = source.get("address") or meta["org"].get("address")
            it["city"] = source.get("city") or meta["org"].get("city") or city_hint
            it["url"] = it.get("url") or final_url
            packed.append(it)
        return packed, meta

    if mode in ("xpath", "auto") and parser.get("item"):
        parser = dict(parser)
        parser["base_url"] = final_url
        parser_items = _xpath_items(doc, parser)
        if parser.get("verify_free_detail") or source.get("verify_free_detail"):
            _verify_free_detail(parser_items, source, parser)
        packed = []
        for it in parser_items:
            it["kind"] = "raw"
            # 用页面自带的 Organization 信息补全
            it["venue"] = it.get("venue") or source.get("venue") or meta["org"].get("name")
            it["address"] = it.get("address") or source.get("address") or meta["org"].get("address")
            it["city"] = it.get("city") or meta["org"].get("city") or city_hint
            it["url"] = it.get("url") or final_url
            packed.append(it)
        return packed, meta

    return [], meta

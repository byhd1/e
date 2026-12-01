# -*- coding: utf-8 -*-
"""来源嗅探器：给一个网址，自动判断怎么抓，并生成可粘贴的配置。

用法：
    python run.py inspect https://example.com/afisha

依次尝试：
  1. 页面内嵌的 schema.org Event 结构化数据（最省事，直接用）
  2. 找出页面上"重复出现的活动卡片"，猜字段 XPath
最后打印一段 JSON，粘贴到 config/config.json 的 sources 数组里即可。
"""
import json
import re
from collections import defaultdict

from lxml import html as LH

from . import site, util

DATE_HINT = re.compile(
    r"(январ|феврал|март|апрел|ма[йя]|июн|июл|август|сентябр|октябр|ноябр|"
    r"декабр|\b\d{1,2}\s*[./\-]\s*\d{1,2}\b|\b\d{1,2}\s+(?:янв|фев|мар|апр|май|мая|июн|июл|авг|сен|окт|ноя|дек))",
    re.I)
TIME_HINT = re.compile(r"\b(?:[01]?\d|2[0-3])\s*[:.．]\s*[0-5]\d\b")

FIELD_HINTS = [
    ("title", re.compile(r"title|name|heading|name|заголов|анонс", re.I)),
    ("date_text", re.compile(r"date|data|когда|^{}$|short", re.I)),
    ("time_text", re.compile(r"time|час|время|start", re.I)),
    ("venue", re.compile(r"venue|place|location|hall|зал|площадк|место", re.I)),
    ("price", re.compile(r"price|cost|стоим|цена|ticket", re.I)),
    ("address", re.compile(r"address|addr|адрес|street|ул", re.I)),
    ("url", re.compile(r"button|btn|more|link|подроб|купить|ticket|buy", re.I)),
]


def _cls_key(el):
    cls = el.get("class")
    if not cls:
        return None
    parts = sorted(set(cls.split()))
    return el.tag + "." + ".".join(parts)


def _text_len(el):
    return len(util.one_line(el.text_content(), 2000))


def _score_group(nodes):
    n = len(nodes)
    if n < 3 or n > 500:
        return 0.0
    sample = nodes[:60]
    date_frac = sum(1 for x in sample if DATE_HINT.search(x.text_content()[:800])) / len(sample)
    time_frac = sum(1 for x in sample if TIME_HINT.search(x.text_content()[:800])) / len(sample)
    link_frac = sum(1 for x in sample if x.xpath(".//a[@href]")) / len(sample)
    lens = [_text_len(x) for x in sample]
    lens.sort()
    median = lens[len(lens) // 2]
    if median < 25:
        return 0.0
    return date_frac * 5 + time_frac * 2 + link_frac * 1.2 + min(n, 40) * 0.04


def find_candidates(doc):
    groups = defaultdict(list)
    for el in doc.iter():
        if not isinstance(el.tag, str):
            continue
        key = _cls_key(el)
        if key:
            groups[key].append(el)
    scored = []
    for key, nodes in groups.items():
        s = _score_group(nodes)
        if s > 0.5:
            scored.append((s, key, nodes))
    scored.sort(key=lambda x: -x[0])

    # 去掉高度重叠的候选（父子关系）
    picked = []
    for s, key, nodes in scored:
        node_set = set(nodes[:80])
        overlap = False
        for _, _, other in picked:
            other_set = set(other[:80])
            if node_set and other_set:
                inter = len(node_set & other_set)
                if inter / max(1, min(len(node_set), len(other_set))) > 0.6:
                    overlap = True
                    break
        if not overlap:
            picked.append((s, key, nodes))
        if len(picked) >= 6:
            break
    return picked


def _xpath_for(el):
    """给元素生成一个可用的 XPath（优先用 class）。"""
    cls = el.get("class")
    if cls:
        c = cls.split()[0]
        return f".//*[contains(@class,'{c}')]"
    return f".//{el.tag}"


def guess_fields(nodes):
    """在候选卡片内部猜各字段的 XPath。"""
    fields = {}
    attrs = defaultdict(int)
    for el in nodes[:15]:
        for sub in el.iter():
            if not isinstance(sub.tag, str) or sub is el:
                continue
            cls = sub.get("class") or ""
            txt = util.one_line(sub.text_content(), 300)
            if not txt and sub.tag != "a":
                continue
            for field, pat in FIELD_HINTS:
                if pat.search(cls):
                    attrs[field] += 1
                    break
    for el in nodes[:5]:
        for sub in el.iter():
            if not isinstance(sub.tag, str) or sub is el:
                continue
            cls = (sub.get("class") or "") + " " + (sub.get("id") or "")
            if not cls.strip():
                continue
            txt = util.one_line(sub.text_content(), 300)
            is_link = sub.tag == "a" and sub.get("href")
            if not txt and not is_link:
                continue
            for field, pat in FIELD_HINTS:
                if field in fields:
                    continue
                if not pat.search(cls):
                    continue
                if field == "url":
                    if is_link:
                        fields[field] = _xpath_for(sub) + "/@href"
                        break
                    continue
                if field == "time_text" and not TIME_HINT.search(txt):
                    continue
                if field == "date_text" and not DATE_HINT.search(txt):
                    continue
                fields[field] = _xpath_for(sub)
                break
    return fields


def _try_xpath(doc, item_xpath, fields):
    try:
        nodes = doc.xpath("//" + item_xpath.lstrip("./") if item_xpath.lstrip("./") == item_xpath else item_xpath)
    except Exception:
        return []
    rows = []
    for node in nodes[:8]:
        row = {}
        for f, expr in fields.items():
            try:
                row[f] = site._xpath_one(node, expr)
            except Exception:
                row[f] = None
        rows.append(row)
    return rows


def inspect(url, city=None):
    print(f"\n=== 嗅探来源: {url} ===\n")
    try:
        html, _, final_url = util.http_get(url)
    except Exception as e:  # noqa: BLE001
        print(f"✗ 抓取失败：{e}")
        return
    doc = LH.fromstring(html)
    title = doc.find(".//title")
    print(f"页面标题: {util.one_line(title.text_content(), 120) if title is not None else '?'}")
    print(f"最终地址: {final_url}   HTML 大小: {len(html)}")

    # ---- 1. JSON-LD Event
    events = site._jsonld_events(doc, final_url, city)
    if events:
        print(f"\n✅ 发现 schema.org 结构化活动数据：{len(events)} 条！这是最省事的来源。")
        for e in events[:5]:
            print(f"   · {e['date']} {e.get('time') or '--:--'} | {e['title'][:60]} | {e.get('venue') or ''}")
        cfg = {
            "id": "<取个好记的英文 id>",
            "name": "<显示名称>",
            "type": "site",
            "url": url,
            "city": city or "<城市>",
            "enabled": True,
            "parser": {"mode": "jsonld"},
        }
        print("\n把下面这段加进 config/config.json 的 sources 里即可：\n")
        print(json.dumps(cfg, ensure_ascii=False, indent=2))
        return

    # ---- 2. 重复卡片嗅探
    print("\n没有找到 schema.org 结构化数据，尝试识别列表卡片…")
    cands = find_candidates(doc)
    if not cands:
        print("✗ 没能自动识别出列表结构。")
        print("  可能原因：活动列表在单独的子页面（找找页面上的“Афиша / События / Мероприятия”链接），")
        print("  或者页面是 JS 动态渲染的。把列表页 URL 再跑一次 inspect。")
        _print_links(doc, final_url)
        return

    print(f"找到 {len(cands)} 组候选卡片：\n")
    for i, (score, key, nodes) in enumerate(cands[:4], 1):
        print(f"[候选 {i}] class={key}  数量={len(nodes)}  得分={score:.2f}")

    best = None
    for score, key, nodes in cands[:4]:
        fields = guess_fields(nodes)
        if "title" not in fields:
            continue
        item_xpath = _xpath_for(nodes[0])
        rows = []
        for node in nodes[:5]:
            row = {}
            for f, expr in fields.items():
                row[f] = site._xpath_one(node, expr)
            rows.append(row)
        cfg = {
            "id": "<取个好记的英文 id>",
            "name": "<显示名称>",
            "type": "site",
            "url": url,
            "city": city or "<城市>",
            "enabled": True,
            "parser": {"mode": "xpath", "item": item_xpath, "fields": fields},
        }
        # 打分：能抽出日期的推进
        ok = sum(1 for r in rows if r.get("date_text"))
        print(f"  抽取测试：5 条中 {ok} 条拿到日期")
        if ok and (best is None or ok > best[0]):
            best = (ok, cfg, rows)
        if best and best[0] >= 3:
            break

    if best:
        _, cfg, rows = best
        print("\n推测试抽结果：")
        for r in rows:
            print("   ", {k: (v[:40] if isinstance(v, str) else v) for k, v in r.items()})
        print("\n把下面这段加进 config/config.json 的 sources 里：\n")
        print(json.dumps(cfg, ensure_ascii=False, indent=2))
        print("\n提示：如果 date_text 里没有年份，程序会自动按“下一个该日期”推断，一般没问题。")
    else:
        print("\n✗ 猜不出字段，需要手动配置。先看看页面上有没有更规整的列表页。")
        _print_links(doc, final_url)


def _print_links(doc, base):
    print("\n页面里看起来像“活动列表/演出”的链接：")
    seen = set()
    for a in doc.xpath("//a[@href]"):
        href = util.rel_url(base, a.get("href"))
        text = util.one_line(a.text_content(), 60)
        if not text or href in seen:
            continue
        if re.search(r"afish|event|meropriyat|sobyt|spectakl|koncert|contr|billboar|kass|ticket", href, re.I):
            seen.add(href)
            print(f"   {text}  ->  {href}")
        if len(seen) >= 12:
            break

# -*- coding: utf-8 -*-
"""P15（标准档 P0）场馆详情补全：用已公开的票价/时间来源填补缺失字段。

首版（保守、可回退、只填空不覆盖）：
1. Ticketpro 场馆页（Next.js 卡片：标题 + «от X» 价格）→ 按标准化标题匹配该场馆官网来源的活动，补 price；
   当前覆盖：Белорусский государственный молодежный театр、Белорусский государственный театр кукол。
2. Театр-студия киноактёра（tska.by）活动详情页 «Стоимость: от 40.00 руб. до 45.00 руб.» → 补 price（区间）。
仅处理 active/upcoming 且字段为空的活动；不改已有值；不编造；查询/解析失败静默跳过；记录日志。
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "events.db"
TZ = timezone(timedelta(hours=3))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"

# source_name（含匹配关键字） → Ticketpro 场馆页
TICKETPRO_VENUES = [
    ("Белорусский государственный молодежный театр", "https://ticketpro.by/ru/venues/belorusskij-gosudarstvennyj-molodezhnyj-teatr"),
    ("Белорусский государственный театр кукол", "https://ticketpro.by/ru/venues/belorusskij-gosudarstvennyj-teatr-kukol"),
]
DETAIL_PRICE_SOURCES = [
    ("киноактёра", re.compile(r"Стоимость\s*:\s*от\s*([\d]+(?:[.,]\d+)?)\s*руб\.?\s*до\s*([\d]+(?:[.,]\d+)?)\s*руб", re.I)),
    ("киноактёра", re.compile(r"Стоимость\s*:\s*от\s*([\d]+(?:[.,]\d+)?)\s*руб", re.I)),
]
# 布列斯特戏剧院：购票页 megavenue.by/widget/event.php 内含 «XX.XX BYN» 价格（可能多个档位）
MEGAVENUE_SOURCES = ["Брестский академический театр драмы"]


def _now_minsk() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d")


def _get(url: str, timeout: float = 25.0) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def _norm_title(s: str) -> str:
    s = (s or "").lower().replace("ё", "е").replace("Ё", "е")
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", s)  # 去掉 (ЦДО) 等括注
    s = re.sub(r"[^a-zа-я0-9]+", " ", s).strip()
    return re.sub(r"\s+", " ", s)


def _titles_match(a: str, b: str) -> bool:
    na, nb = _norm_title(a), _norm_title(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    # 允许 «Шинель. Гоголь.» vs «Шинель» 这类：去掉副标题/标点后的包含关系（至少 5 字符）
    if min(len(na), len(nb)) >= 5 and (na.startswith(nb + " ") or nb.startswith(na + " ") or na.endswith(" " + nb) or nb.endswith(" " + na)):
        return True
    if min(len(na), len(nb)) >= 8 and (na in nb or nb in na):
        return True
    # 同前缀（前 12 字符）+ 长度相近
    if len(na) >= 12 and len(nb) >= 12 and na[:12] == nb[:12] and abs(len(na) - len(nb)) <= 8:
        return True
    return False


def _parse_ticketpro_venue(html: str) -> list[dict]:
    """从 Ticketpro 场馆页卡片解析 [{title, price, url}]（价格形如 «от 39,50»）。"""
    out = []
    # 卡片 <a class="... group/eventCard" href="/ru/event/...">…</a>
    for m in re.finditer(r'<a[^>]*group/eventCard[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html, re.S):
        href, blk = m.group(1), m.group(2)
        tm = re.search(r'line-clamp-2[^>]*>\s*([^<]+?)\s*<', blk) or re.search(r'alt="([^"]+)"', blk)
        title = re.sub(r"\s+", " ", tm.group(1)).strip() if tm else ""
        pm = re.search(r"от\s*(?:<[^>]+>\s*)*([\d]+[.,]\d{2})", blk) or re.search(r"от\s*([\d]+[.,]\d{2})", blk)
        if title and pm:
            price = "от " + pm.group(1).replace(".", ",")
            out.append({"title": title, "price": price, "url": "https://ticketpro.by" + href})
    return out


def _norm_range_price(a: str, b: str) -> str:
    def f(x):
        try:
            return f"{float(x.replace(',', '.')):.2f}"
        except Exception:  # noqa: BLE001
            return x.replace(",", ".")
    return f"{f(a)}–{f(b)} BYN"


def enrich_events(db_path: str | Path | None = None, verbose: bool = True) -> dict:
    dbp = Path(db_path or DB)
    today = _now_minsk()
    stats = {"price_filled": 0, "time_filled": 0, "by_source": {}, "sources": {}, "errors": []}
    if not dbp.exists():
        return stats
    con = sqlite3.connect(str(dbp)); con.row_factory = sqlite3.Row
    try:
        def _counts():
            q = ("select source_name, sum(case when price is not null and price<>'' then 1 else 0 end) as p, "
                 "sum(case when time is not null and time<>'' then 1 else 0 end) as t, count(*) as n from events "
                 "where ((end_date is not null and end_date>=?) or date>=?) group by source_name")
            return {r["source_name"]: {"p": r["p"] or 0, "t": r["t"] or 0} for r in con.execute(q, (today, today))}
        before = _counts()
        rows = [dict(r) for r in con.execute(
            "select id,title,source_name,url,date,end_date,price,time from events "
            "where ((end_date is not null and end_date>=?) or date>=?)", (today, today))]
        # 1) Ticketpro 场馆页 → 标题匹配补 price
        for key, url in TICKETPRO_VENUES:
            cand = [r for r in rows if key.lower() in (r.get("source_name") or "").lower() and not (r.get("price") or "").strip()]
            if not cand:
                continue
            try:
                cards = _parse_ticketpro_venue(_get(url))
            except Exception as e:  # noqa: BLE001
                stats["errors"].append(f"ticketpro {key}: {e}"); continue
            n = 0
            for r in cand:
                for c in cards:
                    if _titles_match(r["title"], c["title"]):
                        cur = con.execute("update events set price=? where id=? and (price is null or price='')", (c["price"], r["id"]))
                        if cur.rowcount > 0:
                            n += 1
                        break
            stats["sources"][key] = {"candidates": len(cand), "cards": len(cards), "matched_updates": n}
        # 2) 详情页 «Стоимость: …»（tska）
        for key, rx in DETAIL_PRICE_SOURCES:
            cand = [r for r in rows if key.lower() in (r.get("source_name") or "").lower() and not (r.get("price") or "").strip() and r.get("url")]
            urls = {}
            for r in cand:
                urls.setdefault(r["url"].split("#")[0], []).append(r)
            n = 0
            for u, rs in urls.items():
                try:
                    h = _get(u)
                    # 详情页常把 «Стоимость:» 包在 <strong>/<span> 里；先剥标签再匹配，避免漏
                    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))
                    m = rx.search(h) or rx.search(txt)
                    if not m:
                        continue
                    price = _norm_range_price(m.group(1), m.group(2)) if (rx.groups >= 2 and m.lastindex and m.lastindex >= 2) else ("от " + m.group(1).replace(".", ","))
                    for r in rs:
                        cur = con.execute("update events set price=? where id=? and (price is null or price='')", (price, r["id"]))
                        if cur.rowcount > 0:
                            n += 1
                except Exception as e:  # noqa: BLE001
                    stats["errors"].append(f"detail {u[:60]}: {str(e)[:80]}")
                time.sleep(0.15)
            stats["sources"][key + " detail"] = {"urls": len(urls), "matched_updates": n}
        # 3) megavenue 购票页：Брестский академический театр драмы（页面里 «20.00 BYN» / «50.00 BYN» 等档位）
        for key in MEGAVENUE_SOURCES:
            cand = [r for r in rows if key.lower() in (r.get("source_name") or "").lower()
                    and not (r.get("price") or "").strip() and "megavenue.by" in (r.get("url") or "")]
            urls = {}
            for r in cand:
                urls.setdefault(r["url"].split("#")[0], []).append(r)
            n = 0
            for u, rs in urls.items():
                try:
                    h = _get(u)
                    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))
                    vals = []
                    for m in re.finditer(r"(\d{1,4}(?:[.,]\d{1,2})?)\s*BYN", txt):
                        try:
                            vals.append(float(m.group(1).replace(",", ".")))
                        except Exception:  # noqa: BLE001
                            pass
                    vals = sorted(set(v for v in vals if 0 < v < 100000))
                    if not vals:
                        continue
                    price = (f"{vals[0]:.2f} BYN" if len(vals) == 1 else f"{vals[0]:.2f}–{vals[-1]:.2f} BYN")
                    for r in rs:
                        cur = con.execute("update events set price=? where id=? and (price is null or price='')", (price, r["id"]))
                        if cur.rowcount > 0:
                            n += 1
                except Exception as e:  # noqa: BLE001
                    stats["errors"].append(f"megavenue {u[:60]}: {str(e)[:80]}")
                time.sleep(0.15)
            stats["sources"][key + " megavenue"] = {"urls": len(urls), "matched_updates": n}
        con.commit()
        after = _counts()
        stats["price_filled"] = sum(after[s]["p"] - before.get(s, {}).get("p", 0) for s in after)
        stats["time_filled"] = sum(after[s]["t"] - before.get(s, {}).get("t", 0) for s in after)
        stats["by_source"] = {s: after[s]["p"] - before.get(s, {}).get("p", 0) for s in after if after[s]["p"] - before.get(s, {}).get("p", 0) > 0}
    finally:
        con.close()
    if verbose:
        print(f"[enrich] 补票价 {stats['price_filled']} 条 · 补时间 {stats['time_filled']} 条 · 明细 {json.dumps(stats['sources'], ensure_ascii=False)[:300]}")
    return stats


if __name__ == "__main__":
    enrich_events()

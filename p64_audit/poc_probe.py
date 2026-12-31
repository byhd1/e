# -*- coding: utf-8 -*-
"""P64 Scrapling PoC: 对代表 URL 测 Fetcher / Stealth 和现有 urllib 的可用性与耗时。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

URLS = [
    ("gck-by", "https://gck.by/"),
    ("stadium-dinamo", "https://ticketpro.by/ru/venues/nacionalnyj-olimpijskij-stadion-dinamo"),
    ("ticketpro-root", "https://ticketpro.by/ru/venues"),
    ("tg-vitebsk", "https://t.me/s/vitebsk"),
    ("mdrama-by", "https://mdrama.by/wp-json/wp/v2/class?per_page=100&orderby=date&order=desc"),
    ("mdrama-www", "https://www.mdrama.by/wp-json/wp/v2/class?per_page=100&orderby=date&order=desc"),
    ("puppet", "https://puppet-minsk.by/bilety/afisha"),
    ("artmuseum", "https://artmuseum.by/"),
]


def legacy(url):
    from src import util
    t = time.time()
    try:
        text, _, final = util.http_get(url, timeout=30, retries=0)
        return {"ok": True, "status": "?", "bytes": len(text.encode("utf-8")), "sec": round(time.time() - t, 2), "final": final}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:200]}", "sec": round(time.time() - t, 2)}


def scrapling(url):
    from scrapling.fetchers import Fetcher
    t = time.time()
    try:
        r = Fetcher.get(url, timeout=30)
        body = r.body if isinstance(r.body, bytes) else str(r.body).encode()
        return {"ok": True, "status": getattr(r, "status", None), "bytes": len(body), "sec": round(time.time() - t, 2), "url": str(r.url)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:200]}", "sec": round(time.time() - t, 2)}


def main():
    out = {}
    for sid, url in URLS:
        print(f"== {sid} {url}", flush=True)
        a = legacy(url)
        b = scrapling(url)
        out[sid] = {"url": url, "legacy": a, "scrapling": b}
        print("  legacy   ", json.dumps(a, ensure_ascii=False), flush=True)
        print("  scrapling", json.dumps(b, ensure_ascii=False), flush=True)
    (ROOT / "p64_audit" / "poc_probe.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

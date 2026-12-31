# -*- coding: utf-8 -*-
"""P64 Scrapling PoC: 对比 legacy urllib 与 Scrapling Fetcher 在现有解析器下的产出。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import pipeline, util  # noqa: E402
from src.collector import fetchers  # noqa: E402

PILOT = ["gck-by", "stadium-dinamo", "ticketpro", "artmuseum-by", "mdrama-by", "tg-vitebsk", "puppet-minsk"]


def sig(items):
    out = []
    for it in items or []:
        out.append((
            (it.get("title") or "").strip(),
            it.get("date") or it.get("date_text") or "",
            it.get("time") or it.get("time_text") or "",
            it.get("url") or "",
        ))
    return out


def run_one(src, settings, all_sources):
    t = time.time()
    try:
        items, meta = pipeline._dispatch_fetch_primary(src, settings)
        return {"ok": True, "n": len(items), "sec": round(time.time() - t, 2), "items": items,
                "meta": {k: meta.get(k) for k in ("mode", "final_url", "pages", "urls") if isinstance(meta, dict)}}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:300]}", "sec": round(time.time() - t, 2)}


def sc_http_get(url, timeout=25, retries=2, extra_headers=None):
    from scrapling.fetchers import Fetcher
    r = Fetcher.get(url, timeout=float(timeout) if timeout else 30,
                    headers=extra_headers or None, retries=0)
    raw = r.body if isinstance(r.body, bytes) else str(r.body).encode("utf-8", "replace")
    status = int(getattr(r, "status", 0) or 0)
    if status >= 400:
        raise RuntimeError(f"HTTP {status} {url}")
    text = util._decode(raw, getattr(r, "encoding", None))
    return text, status, str(getattr(r, "url", None) or url)


def main():
    cfg = pipeline.load_config()
    settings = cfg.get("settings") or {}
    sources = [s for s in cfg["sources"] if s.get("id") in PILOT]
    byid = {s["id"]: s for s in cfg["sources"]}
    out = {}
    orig_http = util.http_get
    for src in sources:
        sid = src["id"]
        print(f"== {sid}", flush=True)

        legacy = run_one(src, settings, cfg["sources"])
        # clear out transient meta side effects by reloading? store not touched here.
        util.http_get = sc_http_get
        try:
            scr = run_one(src, settings, cfg["sources"])
        finally:
            util.http_get = orig_http

        rec = {"legacy": {k: v for k, v in legacy.items() if k != "items"},
               "scrapling": {k: v for k, v in scr.items() if k != "items"}}
        if legacy.get("ok") and scr.get("ok"):
            a, b = sig(legacy["items"]), sig(scr["items"])
            same = a == b
            rec["same"] = same
            rec["same_count"] = len(a) == len(b)
            if not same:
                rec["only_legacy"] = [list(x) for x in a if x not in set(b)][:5]
                rec["only_scrapling"] = [list(x) for x in b if x not in set(a)][:5]
            rec["legacy_titles"] = [x[0] for x in a[:3]]
            rec["scrapling_titles"] = [x[0] for x in b[:3]]
        out[sid] = rec
        print("  legacy  :", json.dumps(rec["legacy"], ensure_ascii=False), flush=True)
        print("  scrapling:", json.dumps(rec["scrapling"], ensure_ascii=False), flush=True)
        print("  same    :", rec.get("same"), flush=True)
        if rec.get("only_legacy") or rec.get("only_scrapling"):
            print("  only_legacy:", rec.get("only_legacy"), flush=True)
            print("  only_scrapling:", rec.get("only_scrapling"), flush=True)
    (ROOT / "p64_audit" / "poc_parity.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

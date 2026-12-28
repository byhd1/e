# -*- coding: utf-8 -*-
"""P61: fill missing event-title translations for all 75 target languages."""
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import ops_cost, translate, util  # noqa: E402

BATCH = 36
WORKERS = 8


def main():
    cfg = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
    tcfg = cfg["settings"]["translation"]
    html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    ev = json.loads(re.search(r'<script[^>]*id="events-data"[^>]*>(.*?)</script>', html, re.S).group(1))
    langs = tcfg["langs"]
    shorts = ["zh" if x.lower().startswith("zh") else x.lower().split("-")[0] for x in langs]
    missing = {}
    for e in ev:
        tl = e.get("tl") or {}
        t = e.get("t") or ""
        for sh in shorts:
            if not tl.get(sh):
                missing.setdefault(sh, set()).add(t)
    tr = translate.Translator(cfg["settings"]["translation"])
    use = translate.get_usage_totals()
    util.log(f"P61 prewarm: {len(missing)} langs / {sum(len(v) for v in missing.values())} title pairs")
    tasks = []
    for lang, titles in missing.items():
        ts = sorted(titles)
        for i in range(0, len(ts), BATCH):
            tasks.append((lang, ts[i:i + BATCH]))

    def one(lang, chunk):
        got = None
        for attempt in range(4):
            try:
                got = tr._ds_translate_batch(chunk, lang)
                if isinstance(got, list) and len(got) == len(chunk):
                    break
                got = None
            except Exception as e:  # noqa: BLE001
                util.log(f"  retry {lang} ({attempt}): {type(e).__name__}: {str(e)[:120]}")
            time.sleep(1.2 * (attempt + 1))
        if got is None and len(chunk) > 1:
            mid = len(chunk) // 2
            a = one(lang, chunk[:mid])
            b = one(lang, chunk[mid:])
            if a is None or b is None:
                return lang, []
            return lang, list(zip(chunk, a + b))
        if got is None:
            return lang, []
        return lang, list(zip(chunk, got))

    done = 0
    new_cache = {}
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(one, lang, chunk) for lang, chunk in tasks]
        for fut in as_completed(futs):
            lang, pairs = fut.result()
            for text, tr_text in pairs:
                if tr_text:
                    new_cache[(lang, text)] = tr_text
            done += 1
            if done % 12 == 0 or done == len(tasks):
                util.log(f"P61 prewarm batches {done}/{len(tasks)}, pairs {len(new_cache)}")
    for (lang, text), tr_text in new_cache.items():
        tr.cache[tr._key(text, lang)] = tr_text
    tr.save()
    after = translate.get_usage_totals()
    u = {k: int(after.get(k, 0)) - int(use.get(k, 0)) for k in after}
    try:
        cost = ops_cost.price_usage(u).get("cost_cny", 0.0)
        usage_rec = {"at": util.iso_now(), "tasks": len(tasks), "batches_ok": done,
                     "pairs_total": sum(len(v) for v in missing.values()), "pairs_added": len(new_cache),
                     "usage": u, "cost_cny": cost}
        (ROOT / "p61_audit" / "prewarm_usage.json").write_text(
            json.dumps(usage_rec, ensure_ascii=False, indent=1), encoding="utf-8")
        util.log(f"P61 prewarm done: pairs {len(new_cache)}, calls {u.get('calls')}, tokens {u.get('total_tokens')}, ¥{cost:.4f}")
    except Exception as e:  # noqa: BLE001
        util.log(f"P61 prewarm usage warn: {e}")
    if done < len(tasks) or len(new_cache) < sum(len(v) for v in missing.values()):
        util.log("WARN: not all missing pairs were filled")


if __name__ == "__main__":
    main()

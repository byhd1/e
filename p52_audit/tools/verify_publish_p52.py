# -*- coding: utf-8 -*-
"""P52 final verification: commit scope / raw parity / live Pages / 687 events + regional extras."""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "byhd1/e"
LIVE = "https://byhd1.github.io/e/"
TOKEN = os.environ.get("GITHUB_TOKEN") or ""
LOG = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "p52_audit/verify_final.log")
LINES = []


def log(s):
    print(s)
    LINES.append(s)


def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "dsh-p52-verify",
        "Authorization": "Bearer " + TOKEN})
    return json.load(urllib.request.urlopen(req, timeout=90))


def web(url, tries=30, wait=5, expect=None, max_bytes=None):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 dsh-p52-verify",
                                                       "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
                if (expect is None or data == expect) and (max_bytes is None or len(data) <= max_bytes):
                    return r.status, data, i
                last = (r.status, data, i)
        except urllib.error.HTTPError as e:
            last = (e.code, b"", i)
        except Exception as e:  # noqa: BLE001
            last = (0, str(e).encode(), i)
        time.sleep(wait)
    return last or (0, b"", tries)


def raw(path):
    return "https://raw.githubusercontent.com/byhd1/e/main/" + urllib.parse.quote(path)


def main():
    code = json.loads((ROOT / "p52_audit" / "publish_receipt_code.json").read_text(encoding="utf-8"))
    allrec = json.loads((ROOT / "p52_audit" / "publish_receipt.json").read_text(encoding="utf-8"))
    assert allrec.get("followup") and allrec["commit"] != code["commit"], "docs follow-up not published yet"
    main_sha = api(f"/repos/{REPO}/git/ref/heads/main")["object"]["sha"]
    log(f"remote main: {main_sha}")
    assert main_sha == allrec["commit"], (main_sha, allrec["commit"])
    rollback = code["rollback"]
    log(f"code commit: {code['commit']} parent: {code['parent']}")
    log(f"docs commit: {allrec['commit']} parent: {allrec['parent']}")
    assert code["parent"] == rollback, (code["parent"], rollback)
    assert allrec["parent"] == code["commit"], (allrec["parent"], code["commit"])
    log(f"rollback/parent main: {rollback}")

    def tree(sha):
        return {x["path"]: x["sha"] for x in api(f"/repos/{REPO}/git/trees/{sha}?recursive=1")["tree"] if x["type"] == "blob"}
    a, b = tree(rollback), tree(main_sha)
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    expect = set(code["paths"]) | set(allrec["paths"])
    extra = sorted(set(diff) - expect)
    listed_same = sorted(expect - set(diff))
    log(f"changed paths since pre-P52 main: {len(diff)}; listed: {len(expect)}; unexpected: {extra}; listed-but-identical: {len(listed_same)}")
    assert not extra, extra
    assert set(diff) <= expect

    keep = ["src/build_site.py", "src/translate.py", "src/price_audit.py", "src/price_conditions.py",
            "src/pageviews_archive.py", "src/ops_cost.py", "src/quality_report.py", "src/audit_all.py",
            "config/config.json", "config/languages.json", "data/events.db",
            "docs/owner-b159195d.html", "docs/manifest.webmanifest",
            "tests/test_price.py", "tests/test_schedule.py"]
    changed_keep = [k for k in keep if a.get(k) != b.get(k)]
    log(f"protected files checked: {len(keep)}; changed (info only): {changed_keep}")

    mism = []
    for p in diff:
        if p == "docs/.last-updated":
            local = (ROOT / "docs" / ".last-updated").read_bytes()
        else:
            lp = ROOT / p
            if not lp.is_file():
                mism.append((p, "local missing")); continue
            local = lp.read_bytes()
        st, got, tries = web(raw(p), tries=18, wait=3, expect=local)
        if got != local:
            mism.append((p, st, len(got), len(local)))
    log(f"changed files raw byte parity: {len(diff) - len(mism)}/{len(diff)}; mismatches: {mism}")
    assert not mism, mism

    docs_idx = (ROOT / "docs" / "index.html").read_bytes()
    st, got, tries = web(LIVE + "?_=" + str(int(time.time())), tries=45, wait=5, expect=docs_idx)
    log(f"LIVE index: status={st} len={len(got)} expected={len(docs_idx)} match={got == docs_idx} tries={tries}")
    assert got == docs_idx, (st, len(got), len(docs_idx))

    for rel in ["data.json", "events.csv", "quality.json", "pageviews-history.json", "ops-costs.json", "price-audit.json", "audit-review.json"]:
        local = (ROOT / "docs" / rel).read_bytes()
        st, got, tries = web(LIVE + rel + "?_=" + str(int(time.time())), tries=35, wait=4, expect=local)
        log(f"LIVE {rel}: status={st} len={len(got)} match={got == local} tries={tries}")
        assert got == local, (rel, st, len(got), len(local))

    data = json.loads((ROOT / "docs" / "data.json").read_text(encoding="utf-8"))
    events = data if isinstance(data, list) else data.get("events", [])
    f1 = sum(1 for e in events if str(e.get("f")) == "1")
    f0 = sum(1 for e in events if str(e.get("f")) == "0")
    fn = sum(1 for e in events if str(e.get("f")) not in ("0", "1"))
    ids = {e.get("id"): e for e in events}
    gomel = [i for i in ids if i.startswith("5147884a")]
    vitebsk = ids.get("452196969b3e03e25257")
    log(f"LIVE data: events={len(events)} free={f1} paid={f0} none={fn}")
    log(f"  gomel-5147884a: {bool(gomel)}; vitebsk-452196: {vitebsk is not None}")
    assert len(events) == 687 and (f1, f0, fn) == (30, 621, 36), (len(events), f1, f0, fn)
    assert gomel and vitebsk is not None
    if gomel:
        e = ids[gomel[0]]
        log(f"  GOMEL: title={e.get('t')!r} tl_zh={e.get('tl', {}).get('zh')!r} tm={e.get('tm')!r} f={e.get('f')!r}")
    log(f"VERIFIED {main_sha} (code {code['commit']}, rollback {rollback})")
    LOG.write_text("\n".join(LINES) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        LINES.append("VERIFY FAILED: " + repr(e)[:1500])
        try:
            LOG.write_text("\n".join(LINES) + "\n", encoding="utf-8")
        except Exception:
            pass
        raise

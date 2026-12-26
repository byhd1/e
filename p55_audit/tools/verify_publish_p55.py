# -*- coding: utf-8 -*-
"""P55 final verification: commit scope / raw parity / live Pages / 709 events + calendar picker."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "byhd1/e"
LIVE = "https://byhd1.github.io/e/"
TOKEN = os.environ.get("GITHUB_TOKEN") or ""
LOG = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "p55_audit/verify_final.log")
LINES = []


def log(s):
    print(s); LINES.append(s)


def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "dsh-p55-verify",
        "Authorization": "Bearer " + TOKEN})
    return json.load(urllib.request.urlopen(req, timeout=90))


def web(url, tries=30, wait=5, expect=None):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 dsh-p55-verify",
                                                       "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
                if expect is None or data == expect:
                    return r.status, data, i
                last = (r.status, data, i)
        except urllib.error.HTTPError as e:
            last = (e.code, b"", i)
        except Exception as e:
            last = (0, str(e).encode(), i)
        time.sleep(wait)
    return last or (0, b"", tries)


def raw(path):
    return "https://raw.githubusercontent.com/byhd1/e/main/" + urllib.parse.quote(path)


def main():
    code = json.loads((ROOT / "p55_audit" / "publish_receipt_code.json").read_text(encoding="utf-8"))
    allrec = json.loads((ROOT / "p55_audit" / "publish_receipt.json").read_text(encoding="utf-8"))
    assert allrec.get("followup") and allrec["commit"] != code["commit"], "docs follow-up not published yet"
    main_sha = api(f"/repos/{REPO}/git/ref/heads/main")["object"]["sha"]
    log(f"remote main: {main_sha}")
    assert main_sha == allrec["commit"], (main_sha, allrec["commit"])
    rollback = code["rollback"]
    log(f"code commit: {code['commit']} parent: {code['parent']}")
    log(f"docs commit: {allrec['commit']} parent: {allrec['parent']}")
    assert code["parent"] == rollback
    fp = allrec.get("first_publish") or {}
    assert fp.get("commit") == code["commit"], (fp.get("commit"), code["commit"])
    log(f"docs chain: {allrec['commit']} (parent {allrec['parent']}) -> code {code['commit']} -> rollback {rollback}")

    def tree(sha):
        return {x["path"]: x["sha"] for x in api(f"/repos/{REPO}/git/trees/{sha}?recursive=1")["tree"] if x["type"] == "blob"}

    a, b = tree(rollback), tree(main_sha)
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    expect = set(code["paths"]) | set(allrec["paths"])
    extra = sorted(set(diff) - expect)
    listed_same = sorted(expect - set(diff))
    log(f"changed paths since pre-P55 main: {len(diff)}; listed: {len(expect)}; unexpected: {extra}; listed-but-identical: {len(listed_same)}")
    assert not extra, extra
    assert set(diff) <= expect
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
    for rel in ["data.json", "events.csv", "quality.json", "ops-costs.json", "price-audit.json", "audit-review.json", "audit-overrides.json", "owner-b159195d.html"]:
        local = (ROOT / "docs" / rel).read_bytes()
        st, got, tries = web(LIVE + rel + "?_=" + str(int(time.time())), tries=35, wait=4, expect=local)
        log(f"LIVE {rel}: status={st} len={len(got)} match={got == local} tries={tries}")
        assert got == local, (rel, st, len(got), len(local))

    data = json.loads((ROOT / "docs" / "data.json").read_text(encoding="utf-8"))
    events = data if isinstance(data, list) else data.get("events", [])
    f1 = sum(1 for e in events if str(e.get("f")) == "1")
    f0 = sum(1 for e in events if str(e.get("f")) == "0")
    fn = sum(1 for e in events if str(e.get("f")) not in ("0", "1"))
    ids = {e.get("id") for e in events}
    log(f"LIVE data: events={len(events)} free={f1} paid={f0} none={fn}")
    assert len(events) == 709 and (f1, f0, fn) == (26, 610, 73), (len(events), f1, f0, fn)
    def _live(e):
        return str(e.get("d") or "") >= "2026-12-26" or str(e.get("e") or "") >= "2026-12-27"
    assert all(ids) and all(_live(e) for e in events)
    dec26 = sum(1 for e in events if str(e.get("d") or "") == "2026-12-26")
    multi = sum(1 for e in events if str(e.get("d") or "") < "2026-12-26" and str(e.get("e") or "") >= "2026-12-27")
    log(f"709 events (free 26 / paid 610 / none 73); 12-26 build-day rows {dec26}; ongoing multi-day rows {multi}; no expired rows")

    s = docs_idx.decode("utf-8", "replace")
    for m in ["p55DateBtn", "p55RangeVal", "p55Overlay", "p55MonthName", "P55_UI", "P55_YMD", "P55_MDY", "data-p55-iso", "data-p55-preset"]:
        assert m in s, m
    for old in ["id=\"dateFrom\"", "id=\"dateTo\"", "id=\"applyRange\""]:
        assert old not in s, old
    assert "if (y === 2026" not in s and "p55ShortMonth**" not in s
    log("P55 markup present; old date inputs removed")
    q = json.loads((ROOT / "docs" / "quality.json").read_text(encoding="utf-8"))
    assert q.get("events") == 709 and q["coverage"]["time"]["n"] == 478 and q["coverage"]["price"]["n"] == 396 and q["coverage"]["venue"]["n"] == 658 and q["coverage"]["address"]["n"] == 629, q.get("events")
    ar = json.loads((ROOT / "docs" / "audit-review.json").read_text(encoding="utf-8"))["summary"]
    assert ar["events_now"] == 709 and ar["pending"] == 0 and ar["resolved"] == 39 and ar["hidden_events"] == 7, ar
    pa = json.loads((ROOT / "docs" / "price-audit.json").read_text(encoding="utf-8"))
    pc = pa.get("counts") or {}
    assert pc.get("events") == 709 and pc.get("candidates") == 25 and pc.get("llm_findings") == 0, pc
    log(f"quality 709: time 478 / price 396 / venue 658 / address 629; audit-review events 709 pending 0; price-audit candidates 25")
    lcb = (ROOT / "p55_audit" / "live_check.log").read_bytes()
    lct = lcb.decode("utf-8", "ignore") + "\n" + lcb.decode("utf-16", "ignore")
    assert "P55 LIVE: 13/13 pass" in lct
    log("live_check: P55 LIVE 13/13 pass")
    for rel in ["p55_audit/P55报告.md", "p55_audit/tools/live_check_p55.mjs", "p55_audit/live_check.log", "p55_audit/publish_receipt_code.json"]:
        assert (ROOT / rel).exists(), rel
    log(f"VERIFIED {main_sha} (code {code['commit']}, rollback {rollback})")
    LOG.write_text("\n".join(LINES) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        LINES.append("VERIFY FAILED: " + repr(e)[:1500])
        try:
            LOG.write_text("\n".join(LINES) + "\n", encoding="utf-8")
        except Exception:
            pass
        raise

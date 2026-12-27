# -*- coding: utf-8 -*-
"""P59 final verification: commit scope / raw parity / live Pages / 758 events + recurring occurrences."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "byhd1/e"
LIVE = "https://byhd1.github.io/e/"
TOKEN = os.environ.get("GITHUB_TOKEN") or ""
LOG = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "p59_audit/verify_final.log")
LINES = []


def log(s):
    print(s); LINES.append(s)


def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "dsh-p59-verify",
        "Authorization": "Bearer " + TOKEN})
    return json.load(urllib.request.urlopen(req, timeout=90))


def web(url, tries=35, wait=5, expect=None):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 dsh-p59-verify",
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
    code = json.loads((ROOT / "p59_audit" / "publish_receipt_code.json").read_text(encoding="utf-8"))
    allrec = json.loads((ROOT / "p59_audit" / "publish_receipt.json").read_text(encoding="utf-8"))
    assert allrec.get("followup") and allrec["commit"] != code["commit"], "docs follow-up not published yet"
    main_sha = api(f"/repos/{REPO}/git/ref/heads/main")["object"]["sha"]
    log(f"remote main: {main_sha}")
    assert main_sha == allrec["commit"], (main_sha, allrec["commit"])
    rollback = code["rollback"]
    log(f"code commit: {code['commit']} parent: {code['parent']} rollback: {rollback}")
    log(f"docs commit: {allrec['commit']} parent: {allrec['parent']}")
    assert code["parent"] == rollback
    fp = allrec.get("first_publish") or {}
    assert fp.get("commit") == code["commit"], (fp.get("commit"), code["commit"])
    log(f"docs chain: {allrec['commit']} -> code {code['commit']} -> rollback {rollback}")

    def tree(sha):
        return {x["path"]: x["sha"] for x in api(f"/repos/{REPO}/git/trees/{sha}?recursive=1")["tree"] if x["type"] == "blob"}

    a, b = tree(rollback), tree(main_sha)
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    expect = set(code["paths"]) | set(allrec["paths"])
    extra = sorted(set(diff) - expect)
    listed_same = sorted(expect - set(diff))
    log(f"changed paths since P58: {len(diff)}; listed: {len(expect)}; unexpected: {extra}; listed-but-identical: {len(listed_same)}")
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
        st, got, tries = web(raw(p), tries=20, wait=3, expect=local)
        if got != local:
            mism.append((p, st, len(got), len(local)))
    log(f"changed files raw byte parity: {len(diff) - len(mism)}/{len(diff)}; mismatches: {mism}")
    assert not mism, mism

    docs_idx = (ROOT / "docs" / "index.html").read_bytes()
    st, got, tries = web(LIVE + "?_=" + str(int(time.time())), tries=50, wait=5, expect=docs_idx)
    log(f"LIVE index: status={st} len={len(got)} expected={len(docs_idx)} match={got == docs_idx} tries={tries}")
    assert got == docs_idx, (st, len(got), len(docs_idx))
    for rel in ["data.json", "events.csv", "quality.json", "ops-costs.json", "price-audit.json",
                "audit-review.json", "audit-overrides.json", "pageviews-history.json"]:
        local = (ROOT / "docs" / rel).read_bytes()
        st, got, tries = web(LIVE + rel + "?_=" + str(int(time.time())), tries=35, wait=4, expect=local)
        log(f"LIVE {rel}: status={st} len={len(got)} match={got == local} tries={tries}")
        assert got == local, (rel, st, len(got), len(local))

    data = json.loads((ROOT / "docs" / "data.json").read_text(encoding="utf-8"))
    events = data if isinstance(data, list) else data.get("events", [])
    f1 = sum(1 for e in events if str(e.get("f")) == "1")
    f0 = sum(1 for e in events if str(e.get("f")) == "0")
    fn = sum(1 for e in events if str(e.get("f")) not in ("0", "1"))
    log(f"LIVE data: events={len(events)} free={f1} paid={f0} none={fn}")
    assert len(events) == 758 and (f1, f0, fn) == (52, 584, 122), (len(events), f1, f0, fn)

    def by_base(u):
        return [e for e in events if str(e.get("u") or "").split("#")[0].rstrip("/") == u]
    snow = sorted(by_base("https://t.me/minsk_gl/21688"), key=lambda e: e["d"])
    exp = ["2026-12-27", "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31",
           "2027-01-01", "2027-01-02", "2027-01-03", "2027-01-04", "2027-01-05", "2027-01-06", "2027-01-07"]
    assert [e["d"] for e in snow] == exp and all(e.get("tm") == "19:00" for e in snow), [(e["d"], e.get("tm")) for e in snow]
    man = by_base("https://t.me/minsk_gl/21493")
    assert len(man) == 1 and man[0].get("sd") == "2026-12-19" and man[0].get("d") == "2027-01-17" and not man[0].get("tm")
    res = sorted(by_base("https://t.me/gomel/18146"), key=lambda e: e["d"])
    assert len(res) == 10 and res[0]["d"] == "2026-12-27" and res[-1]["d"] == "2027-01-13"
    dyn = sorted(by_base("https://t.me/minsk_gl/21411"), key=lambda e: e["d"])
    assert len(dyn) == 12 and dyn[0]["d"] == "2026-12-27" and dyn[-1]["d"] == "2027-01-07"
    log("LIVE recurring: snow=12 (12-27..01-07 19:00), manifest=1 range 12-19..01-17, residence=10, dynamo=12")

    q = json.loads((ROOT / "docs" / "quality.json").read_text(encoding="utf-8"))
    assert q["events"] == 758 and (q["coverage"]["time"]["n"], q["coverage"]["price"]["n"],
                                   q["coverage"]["venue"]["n"], q["coverage"]["address"]["n"]) == (496, 381, 667, 612), q["coverage"]
    ar = json.loads((ROOT / "docs" / "audit-review.json").read_text(encoding="utf-8"))
    assert ar["summary"]["events_now"] == 758 and ar["summary"]["pending"] == 0 and ar["summary"]["hidden_events"] == 7
    pa = json.loads((ROOT / "docs" / "price-audit.json").read_text(encoding="utf-8"))
    assert pa["counts"]["events"] == 758 and pa["counts"]["audited_pre_filter"] == 764 and pa["counts"]["candidates"] == 51, pa["counts"]
    log("LIVE quality 758 / time496 price381 venue667 address612; audit 758 pending0 hidden7; price-audit 758/764/51")

    s = docs_idx.decode("utf-8", "replace")
    for m in ["be_p57_range_v1", "p55RangeVal", "P55_UI"]:
        assert m in s, m
    lc_raw = (ROOT / "p59_audit" / "live_check.log").read_bytes()
    lc = lc_raw.decode("utf-16") if lc_raw[:2] in (b"\xff\xfe", b"\xfe\xff") else lc_raw.decode("utf-8", "replace")
    assert "checks: 14/14" in lc, lc[-400:]
    log("index markers OK; live_check 14/14 log present")
    log(f"VERIFIED {allrec['commit']}")
    LOG.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    print("log ->", LOG.relative_to(ROOT))


if __name__ == "__main__":
    main()

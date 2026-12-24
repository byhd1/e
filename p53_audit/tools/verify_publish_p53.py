# -*- coding: utf-8 -*-
"""P53 final verification: commit scope / raw parity / live Pages / 702 events + Christmas extras."""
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
LOG = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "p53_audit/verify_final.log")
LINES = []


def log(s):
    print(s)
    LINES.append(s)


def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "dsh-p53-verify",
        "Authorization": "Bearer " + TOKEN})
    return json.load(urllib.request.urlopen(req, timeout=90))


def web(url, tries=30, wait=5, expect=None, max_bytes=None):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 dsh-p53-verify",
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
    code = json.loads((ROOT / "p53_audit" / "publish_receipt_code.json").read_text(encoding="utf-8"))
    allrec = json.loads((ROOT / "p53_audit" / "publish_receipt.json").read_text(encoding="utf-8"))
    assert allrec.get("followup") and allrec["commit"] != code["commit"], "docs follow-up not published yet"
    main_sha = api(f"/repos/{REPO}/git/ref/heads/main")["object"]["sha"]
    log(f"remote main: {main_sha}")
    assert main_sha == allrec["commit"], (main_sha, allrec["commit"])
    rollback = code["rollback"]
    log(f"code commit: {code['commit']} parent: {code['parent']}")
    log(f"docs commit: {allrec['commit']} parent: {allrec['parent']}")
    assert code["parent"] == rollback, (code["parent"], rollback)
    # Docs may take more than one commit (e.g. README/report follow-up, verification script fix).
    docs_chain = allrec.get("docs_commits") or [{"commit": allrec["commit"], "parent": allrec["parent"]}]
    expect_parent = code["commit"]
    for dc in docs_chain:
        assert dc["parent"] == expect_parent, (dc.get("commit"), dc.get("parent"), expect_parent)
        expect_parent = dc["commit"]
    assert docs_chain[-1]["commit"] == allrec["commit"], (docs_chain[-1]["commit"], allrec["commit"])
    assert allrec["parent"] == docs_chain[-1]["parent"], (allrec["parent"], docs_chain[-1]["parent"])
    if len(docs_chain) > 1:
        log("docs chain: " + " -> ".join(d["commit"] for d in docs_chain))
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
    ids = {e.get("id"): e for e in events}
    log(f"LIVE data: events={len(events)} free={f1} paid={f0} none={fn}")
    assert len(events) == 702 and (f1, f0, fn) == (38, 630, 34), (len(events), f1, f0, fn)
    p53_ids = ["6b1cfd5f2ac35f69f352", "d4a071b18cea0d478841", "5703e535d01754fe7305",
               "9a2b95ae0dc77dbb442e", "3b6a5e51333d5004a5bc", "12105bece31f5c8ad2c7",
               "819aa1bfa0bae3f8832e", "24927674506f4f3c865b", "d7348e2ace2216edfa3c",
               "c6e952e3e64a68b21f90"]
    missing_new = [i for i in p53_ids if i not in ids]
    log(f"P53 new ids: {sum(1 for i in p53_ids if i in ids)}/{len(p53_ids)}; missing={missing_new}")
    assert not missing_new, missing_new
    for gone in ["5ed752a3ebd219f094ee", "18f283", "f9e505a2a56e261a04ab"]:
        assert not any(k.startswith(gone) for k in ids), gone
    same_url = [e for e in events if any(t in (e.get("u") or e.get("url") or e.get("src") or "") for t in ["minsk_gl/21788", "minsk_gl/21792"])]
    log(f"same-post auto replacements (expect 8): {len(same_url)}")
    assert len(same_url) == 8, len(same_url)
    for i in ["6b1cfd5f2ac35f69f352", "24927674506f4f3c865b"]:
        e = ids[i]
        log(f"  {i}: t={e.get('t')!r} tl_zh={e.get('tl', {}).get('zh')!r} tm={e.get('tm')!r} f={e.get('f')!r} cap={e.get('cap')!r} addr={e.get('a')!r}")
    assert any("Слуцк" in str(e.get("c", "")) for e in events), "Slutsk city missing"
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

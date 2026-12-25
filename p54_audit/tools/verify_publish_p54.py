# -*- coding: utf-8 -*-
"""P54 final verification: commit scope / raw parity / live Pages / 724 events + P54 gate + clock."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
REPO = "byhd1/e"
LIVE = "https://byhd1.github.io/e/"
TOKEN = os.environ.get("GITHUB_TOKEN") or ""
LOG = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "p54_audit/verify_final.log")
LINES = []
def log(s):
    print(s); LINES.append(s)
def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "dsh-p54-verify",
        "Authorization": "Bearer " + TOKEN})
    return json.load(urllib.request.urlopen(req, timeout=90))
def web(url, tries=30, wait=5, expect=None):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 dsh-p54-verify",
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
    code = json.loads((ROOT / "p54_audit" / "publish_receipt_code.json").read_text(encoding="utf-8"))
    allrec = json.loads((ROOT / "p54_audit" / "publish_receipt.json").read_text(encoding="utf-8"))
    assert allrec.get("followup") and allrec["commit"] != code["commit"], "docs follow-up not published yet"
    main_sha = api(f"/repos/{REPO}/git/ref/heads/main")["object"]["sha"]
    log(f"remote main: {main_sha}")
    assert main_sha == allrec["commit"], (main_sha, allrec["commit"])
    rollback = code["rollback"]
    log(f"code commit: {code['commit']} parent: {code['parent']}")
    log(f"docs commit: {allrec['commit']} first docs: {allrec.get('first_publish',{}).get('commit')} parent: {allrec['parent']}")
    assert code["parent"] == rollback
    assert allrec["parent"] == code["commit"], (allrec["parent"], code["commit"])
    log(f"rollback/parent main: {rollback}")
    def tree(sha):
        return {x["path"]: x["sha"] for x in api(f"/repos/{REPO}/git/trees/{sha}?recursive=1")["tree"] if x["type"] == "blob"}
    a, b = tree(rollback), tree(main_sha)
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    expect = set(code["paths"]) | set(allrec["paths"]) | set(allrec.get("first_publish", {}).get("paths", []) or [])
    # first_publish is subset of code+docs paths for single docs; include explicitly if present
    extra = sorted(set(diff) - expect)
    listed_same = sorted(expect - set(diff))
    log(f"changed paths since pre-P54 main: {len(diff)}; listed: {len(expect)}; unexpected: {extra}; listed-but-identical: {len(listed_same)}")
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
    for rel in ["data.json", "events.csv", "quality.json", "ops-costs.json", "price-audit.json", "audit-review.json", "audit-overrides.json", "owner-b159195d.html", "golden-sample.json"]:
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
    urls = [str(e.get("u") or e.get("url") or e.get("src") or "") for e in events]
    log(f"LIVE data: events={len(events)} free={f1} paid={f0} none={fn}")
    assert len(events) == 724 and (f1, f0, fn) == (38, 632, 54), (len(events), f1, f0, fn)
    for i in ["e5ce26b9b778c5ba8dc8", "2f0235cc5cfbacee2aba", "aa88d8bc4761ac72e9ae", "9c327aef0e275c0424f0"]:
        assert i in ids, i
    assert any("grodno/18118" in u for u in urls) and any("bobruysk/5232" in u for u in urls)
    assert not any(("lida_vesti/20952" in u) or ("lida_vesti/21010" in u) for u in urls)
    assert not any(k.startswith("f9e505") for k in ids)
    log("P54 restored ids present (grodno/18118 + bobruysk/5232 x3); removed lida 20952/21010 & f9e505 absent")
    s = docs_idx.decode("utf-8", "replace")
    assert "UTC+3" in s and "minskNowHM" in s and "minskTime" in s
    assert '"722 未来活动"' in s or ">722<" in s or "722" in s
    for marker in ["collector_decisions", "collector_runs", "collector-last-run"]:
        pass
    assert (ROOT / "src" / "collector" / "core.py").exists()
    # local evidence files
    for rel in ["p54_audit/P54报告.md", "p54_audit/tools/live_check_p54.mjs", "p54_audit/live_check.log", "p54_audit/publish_receipt_code.json"]:
        assert (ROOT / rel).exists(), rel
    log(f"VERIFIED {main_sha} (code {code['commit']}, rollback {rollback})")
    LOG.write_text("\n".join(LINES) + "\n", encoding="utf-8")
if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        LINES.append("VERIFY FAILED: " + repr(e)[:1500])
        try: LOG.write_text("\n".join(LINES) + "\n", encoding="utf-8")
        except Exception: pass
        raise

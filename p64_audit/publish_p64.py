# -*- coding: utf-8 -*-
"""Publish P64: Scrapling optional fetch pilot + CI fixes + 725-event build / 2027-01-01.

Usage: python p64_audit/publish_p64.py code|docs
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "byhd1/e"
API = "https://api.github.com"
TOKEN = (os.environ.get("GITHUB_TOKEN") or "").strip()
assert TOKEN, "GITHUB_TOKEN missing"
MODE = (sys.argv[1] if len(sys.argv) > 1 else "code").strip()
ROLLBACK = "9ecec41c3dcb6dc4c09458c8a4c15f04f3a59425"
MESSAGE = (
    "feat(P64): Scrapling optional fetch pilot for 3 site sources + fix CI bad-info/deadline (725 events)"
    if MODE == "code"
    else "docs(P64): record live verification, CI parity and rollback"
)

SRC_FILES = [
    "README.md",
    "requirements.txt",
    "config/config.json",
    "src/site.py",
    "src/extract.py",
    "src/collector/fetchers.py",
    "src/collector/scrapling_fetch.py",
    "tests/test_p64.py",
    "tests/test_classify.py",
    "tools/github_setup.py",
]

# All tests whose expectations moved with the P64 snapshot (725 events / new quality / cross-midnight).
TEST_FILES = [
    "tests/test_p20.py", "tests/test_p21.py", "tests/test_p22.py", "tests/test_p23.py",
    "tests/test_p24.py", "tests/test_p27.py", "tests/test_p36.py", "tests/test_p38.py",
    "tests/test_p39.py", "tests/test_p40.py", "tests/test_p41.py", "tests/test_p45.py",
    "tests/test_p52.py", "tests/test_p53.py", "tests/test_p54.py", "tests/test_p55.py",
    "tests/test_p56.py", "tests/test_p57.py", "tests/test_p58.py", "tests/test_p60.py",
    "tests/test_p62.py", "tests/test_p63.py",
    "tests/_cdp_p1b_test.js", "tests/_cdp_p3_test.js", "tests/_cdp_p9_test.js",
    "tests/_cdp_p17_test.js", "tests/_cdp_p22_test.js", "tests/_cdp_p24_test.js",
    "tests/_cdp_p26_test.js", "tests/_cdp_p27_test.js", "tests/_cdp_p36_test.js",
    "tests/_cdp_p48_test.js", "tests/_cdp_p53_test.js", "tests/_cdp_p55_test.js",
    "tests/_cdp_p56_test.js", "tests/_cdp_p58_test.js", "tests/_cdp_p59_test.js",
    "tests/_cdp_p60_test.js", "tests/_cdp_p61_test.js", "tests/_cdp_p63_test.js",
]

DATA_FILES = [
    "data/events.db",
    "data/translations.json",
    "data/rejected.json",
    "data/collector-last-run.json",
]

P64_CODE = [
    "p64_audit/P64报告.md",
    "p64_audit/publish_p64.py",
    "p64_audit/run_cdp_all.py",
    "p64_audit/tools/live_check_p64.mjs",
    "p64_audit/tools/verify_publish_p64.py",
    "p64_audit/build_p64_1.log",
    "p64_audit/build_p64_1_usage.json",
    "p64_audit/quality_p64.log",
    "p64_audit/audit_review_p64.log",
    "p64_audit/audit_review_p64_2.log",
    "p64_audit/ci_fail_433.log",
    "p64_audit/poc_probe.py",
    "p64_audit/poc_probe.json",
    "p64_audit/poc_probe.log",
    "p64_audit/poc_parity.py",
    "p64_audit/poc_parity.json",
    "p64_audit/poc_parity.log",
    "p64_audit/poc_mdrama_reliability.json",
    "p64_audit/poc_mdrama_reliability.log",
    "p64_audit/pip_install.log",
    "p64_audit/pip_install2.log",
    "p64_audit/unit_all_final.log",
    "p64_audit/unit_p64_1.log",
    "p64_audit/unit_p64_10.log",
    "p64_audit/unit_p64_11.log",
    "p64_audit/cdp_all_results.json",
    "p64_audit/cdp_all_results_full.json",
    "p64_audit/cdp_final_console.log",
    "p64_audit/cdp_final_console_full.log",
    "p64_audit/cdp_final_summary.log",
    "p64_audit/cdp_rerun_console.log",
    "p64_audit/cdp_p33_rerun.log",
    "p64_audit/cdp_p40_rerun.log",
]


def docs_paths():
    out = []
    for p in sorted((ROOT / "docs").iterdir()):
        if p.is_file() and p.name != ".last-updated":
            out.append("docs/" + p.name)
    return out


def code_pairs():
    paths = SRC_FILES + TEST_FILES + DATA_FILES + docs_paths() + P64_CODE
    out, seen = [], set()
    for p in paths:
        if p not in seen:
            seen.add(p)
            out.append((p, p))
    return out


def docs_pairs():
    base = [
        "README.md",
        "p64_audit/P64报告.md",
        "p64_audit/publish_p64.py",
        "p64_audit/tools/live_check_p64.mjs",
        "p64_audit/tools/verify_publish_p64.py",
        "p64_audit/publish_receipt_code.json",
        "p64_audit/live_check.log",
        "p64_audit/live_check.json",
        "p64_audit/verify_final.log",
        "p64_audit/publish_code.log",
        "p64_audit/ci_verify.json",
        "p64_audit/ci_result.json",
        "p64_audit/ci_wait.log",
        "docs/audit-review.json",
    ]
    out, seen = [], set()
    for p in base:
        if (ROOT / p).is_file() and p not in seen:
            seen.add(p)
            out.append((p, p))
    for p in sorted((ROOT / "p12_audit" / "shots_live").glob("p64_live_*.png")):
        rel = "p12_audit/shots_live/" + p.name
        if rel not in seen:
            seen.add(rel)
            out.append((rel, rel))
    return out


PAIRS = code_pairs() if MODE == "code" else docs_pairs()


def call(method, path, data=None, timeout=180):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(API + path, data=body, method=method, headers={
        "Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "dsh-p64-publish",
        "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path} -> {e.code}: {e.read().decode('utf-8','replace')[:500]}")


def main():
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (ROOT / "docs" / ".last-updated").write_text(now + "\n", encoding="utf-8")
    files, seen = [], set()
    for dst, rel in PAIRS:
        if dst in seen:
            continue
        seen.add(dst)
        p = ROOT / rel
        assert p.is_file(), rel
        files.append((dst, p.read_bytes()))
    files.append(("docs/.last-updated", (ROOT / "docs" / ".last-updated").read_bytes()))
    total = sum(len(b) for _, b in files)
    print(f"mode={MODE} local files={len(files)} total bytes={total:,}")
    receipt_path = ROOT / "p64_audit" / ("publish_receipt_code.json" if MODE == "code" else "publish_receipt.json")
    prev = {}
    if MODE == "docs":
        cp = ROOT / "p64_audit" / "publish_receipt_code.json"
        if cp.exists():
            try:
                prev = json.loads(cp.read_text(encoding="utf-8"))
            except Exception:
                prev = {}
    for attempt in range(4):
        try:
            ref = call("GET", f"/repos/{REPO}/git/ref/heads/main")
            cur = ref["object"]["sha"]
            com = call("GET", f"/repos/{REPO}/git/commits/{cur}")
            base_tree = com["tree"]["sha"]
            print(f"attempt {attempt}: parent {cur} base_tree {base_tree[:10]}")
            blobs = []
            for i, (dst, b) in enumerate(files, 1):
                bl = call("POST", f"/repos/{REPO}/git/blobs", {"content": base64.b64encode(b).decode("ascii"), "encoding": "base64"})
                blobs.append({"path": dst, "mode": "100644", "type": "blob", "sha": bl["sha"]})
                if i % 20 == 0 or i == len(files):
                    print(f"  blob {i}/{len(files)}", flush=True)
            tree = call("POST", f"/repos/{REPO}/git/trees", {"base_tree": base_tree, "tree": blobs})
            commit = call("POST", f"/repos/{REPO}/git/commits", {"message": MESSAGE, "tree": tree["sha"], "parents": [cur]})
            call("PATCH", f"/repos/{REPO}/git/refs/heads/main", {"sha": commit["sha"], "force": False})
            rec = {"published_at": now, "commit": commit["sha"], "parent": cur, "files": len(files), "total_bytes": total,
                   "paths": [dst for dst, _ in files], "live_site": "https://byhd1.github.io/e/", "rollback": ROLLBACK}
            if MODE == "docs" and prev.get("commit"):
                rec["first_publish"] = prev.get("first_publish") or {"commit": prev.get("commit"), "parent": prev.get("parent"),
                    "published_at": prev.get("published_at"), "files": prev.get("files"), "total_bytes": prev.get("total_bytes")}
                rec["followup"] = {"commit": commit["sha"], "parent": cur, "published_at": now, "files": len(files), "total_bytes": total}
            else:
                rec["first_publish"] = {"commit": commit["sha"], "parent": cur, "published_at": now, "files": len(files), "total_bytes": total}
            receipt_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print("published", commit["sha"], "parent", cur)
            print("receipt ->", receipt_path.relative_to(ROOT))
            return
        except Exception as e:
            print(f"retry {attempt}: {str(e)[:500]}", flush=True)
            time.sleep(5)
    sys.exit("publish failed after retries")


if __name__ == "__main__":
    main()

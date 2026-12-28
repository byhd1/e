# -*- coding: utf-8 -*-
"""Publish P61: LLM-gated full collector rewrite (722 events; multi-event, recurrence, info audit) / 2026-12-28

Usage: python p61_audit/publish_p60.py code|docs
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
ROLLBACK = "04d6158c4ab5ff16fa356d915eb5c1c29abba607"
MESSAGE = (
    "feat(P61): rewrite collector with LLM structured extraction (722 events, 118 new, 51 replaced, 7 removed)"
    if MODE == "code"
    else "docs(P61): record verification, live checks and rollback"
)

CODE_PAIRS = [
    ("src/dates.py", "src/dates.py"),
    ("src/extract.py", "src/extract.py"),
    ("src/pipeline.py", "src/pipeline.py"),
    ("src/template.html", "src/template.html"),
    ("data/events.db", "data/events.db"),
    ("data/rejected.json", "data/rejected.json"),
    ("data/translations.json", "data/translations.json"),
    ("docs/index.html", "site/index.html"),
    ("docs/data.json", "site/data.json"),
    ("docs/events.csv", "site/events.csv"),
    ("docs/quality.json", "site/quality.json"),
    ("docs/price-audit.json", "site/price-audit.json"),
    ("docs/audit-review.json", "site/audit-review.json"),
    ("docs/audit-overrides.json", "site/audit-overrides.json"),
    ("docs/ops-costs.json", "site/ops-costs.json"),
    ("docs/pageviews-history.json", "site/pageviews-history.json"),
    ("docs/llm-audit.json", "site/llm-audit.json"),
    ("docs/llm-extractions.json", "site/llm-extractions.json"),
    ("docs/golden-sample.json", "site/golden-sample.json"),
    ("docs/owner-b159195d.html", "site/owner-b159195d.html"),
    ("README.md", "README.md"),
    ("tools/github_setup.py", "tools/github_setup.py"),
]
for _p in sorted((ROOT / "tests").glob("test_*.py")):
    CODE_PAIRS.append(("tests/" + _p.name, "tests/" + _p.name))
for _p in sorted((ROOT / "tests").glob("_cdp_p*_test.js")):
    CODE_PAIRS.append(("tests/" + _p.name, "tests/" + _p.name))
_SKIP_DIRS = {"chrome_profile", "chrome9333", "backup_tests", "backup", "before_remote", "__pycache__"}
for _p in sorted((ROOT / "p61_audit").rglob("*")):
    if not _p.is_file():
        continue
    if any(_part in _SKIP_DIRS for _part in _p.relative_to(ROOT / "p61_audit").parts[:-1]):
        continue
    if _p.name not in ("before_build_docs_index.html", "before_build_index.html", "events_before_migrate.db",
                       "probe.log", "publish_receipt.json", "publish_receipt_code.json", "live_check.log") and _p.stat().st_size < 1_200_000:
        _rel = _p.relative_to(ROOT).as_posix()
        CODE_PAIRS.append((_rel, _rel))
for _p in sorted((ROOT / "p12_audit" / "shots").glob("p61_*.png")):
    CODE_PAIRS.append(("p12_audit/shots/" + _p.name, "p12_audit/shots/" + _p.name))
# P60 report + audit docs (dedup handled below)
CODE_PAIRS += [("p61_audit/P61报告.md", "p61_audit/P61报告.md"), ("p61_audit/tools/run_cdp_61b.ps1", "p61_audit/tools/run_cdp_61b.ps1")]
DOCS_PAIRS = [
    ("p61_audit/P61报告.md", "p61_audit/P61报告.md"),
    ("README.md", "README.md"),
    ("p61_audit/tools/live_check_p61.mjs", "p61_audit/tools/live_check_p61.mjs"),
    ("p61_audit/tools/verify_publish_p61.py", "p61_audit/tools/verify_publish_p61.py"),
    ("p61_audit/live_check.log", "p61_audit/live_check.log"),
    ("p61_audit/publish_receipt_code.json", "p61_audit/publish_receipt_code.json"),
    ("p61_audit/cdp_final2_summary.log", "p61_audit/cdp_final2_summary.log"),
    ("p61_audit/publish_p61.py", "p61_audit/publish_p61.py"),
    ("p61_audit/publish_code.log", "p61_audit/publish_code.log"),
]
PAIRS = CODE_PAIRS if MODE == "code" else DOCS_PAIRS


def call(method, path, data=None, timeout=180):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(API + path, data=body, method=method, headers={
        "Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "dsh-p61-publish",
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
    receipt_path = ROOT / "p61_audit" / ("publish_receipt_code.json" if MODE == "code" else "publish_receipt.json")
    prev = {}
    if MODE == "docs":
        cp = ROOT / "p61_audit" / "publish_receipt_code.json"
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
                    print(f"  blob {i}/{len(files)}")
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
            print(f"retry {attempt}: {str(e)[:500]}")
            time.sleep(5)
    sys.exit("publish failed after retries")


if __name__ == "__main__":
    main()

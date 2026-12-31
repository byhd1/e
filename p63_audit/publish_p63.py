# -*- coding: utf-8 -*-
"""Publish P63: homepage information architecture redesign + explicit multi-day date capsules (694 events) / 2026-12-31.

Usage: python p63_audit/publish_p63.py code|docs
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
ROLLBACK = "8122373ac4e3489c7417b0cf0ce3b873ab8e92f6"
MESSAGE = (
    "feat(P63): declutter homepage IA + explicit multi-day date capsules (694 events, 76-lang guide)"
    if MODE == "code"
    else "docs(P63): record verification, live checks and rollback"
)

# Files changed against remote main 8122373 (P61 auto state 686). diff_p63.txt is the
# pre-publish diff captured at 2026-12-31 15:22 local; it excludes secrets/scratch.
DIFF_FILE = ROOT / "p63_audit" / "diff_p63.txt"


def changed_paths():
    b = DIFF_FILE.read_bytes()
    txt = b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8")
    out = []
    for line in txt.splitlines():
        if line.startswith("C "):
            parts = line.split(" ", 2)
            if len(parts) == 3:
                out.append(parts[2].strip())
    assert len(out) >= 70, len(out)
    return out


CODE_PAIRS = [(p, p) for p in changed_paths()]
CODE_ADD = [
    "data/p63_ui_i18n.json",
    "tests/test_p62.py",
    "tests/test_p63.py",
    "tests/_cdp_p63_test.js",
    "p63_audit/P63报告.md",
    "p63_audit/publish_p63.py",
    "p63_audit/prewarm_ui.py",
    "p63_audit/patch_template_p63.py",
    "p63_audit/run_cdp_all.py",
    "p63_audit/tools/live_check_p63.mjs",
    "p63_audit/tools/verify_publish_p63.py",
    "p63_audit/cdp_all_results.json",
    "p63_audit/cdp_all_console3.log",
    "p63_audit/cdp_final_summary.log",
    "p63_audit/cdp_p63_report.json",
    "p63_audit/cdp_p63_3.log",
    "p63_audit/p63_ui_usage.json",
    "p63_audit/p63_ui_prewarm.log",
    "p63_audit/build3_p63.log",
    "p63_audit/measure_before.log",
    "p63_audit/diff_p63.txt",
    "p63_audit/shots_before/home_1280.png",
    "p63_audit/shots_before/home_390.png",
]
for _p in sorted((ROOT / "p63_audit" / "shots").glob("p63_*.png")):
    CODE_ADD.append("p63_audit/shots/" + _p.name)
CODE_PAIRS += [(p, p) for p in CODE_ADD]

DOCS_PAIRS = [
    ("README.md", "README.md"),
    ("p63_audit/P63报告.md", "p63_audit/P63报告.md"),
    ("p63_audit/tools/live_check_p63.mjs", "p63_audit/tools/live_check_p63.mjs"),
    ("p63_audit/tools/verify_publish_p63.py", "p63_audit/tools/verify_publish_p63.py"),
    ("p63_audit/live_check.log", "p63_audit/live_check.log"),
    ("p63_audit/live_check.json", "p63_audit/live_check.json"),
    ("p63_audit/publish_receipt_code.json", "p63_audit/publish_receipt_code.json"),
    ("p63_audit/cdp_final_summary.log", "p63_audit/cdp_final_summary.log"),
    ("p63_audit/cdp_all_results.json", "p63_audit/cdp_all_results.json"),
    ("p63_audit/cdp_all_console3.log", "p63_audit/cdp_all_console3.log"),
    ("p63_audit/cdp_all_values.json", "p63_audit/cdp_all_values.json"),
    ("p63_audit/publish_p63.py", "p63_audit/publish_p63.py"),
    ("p63_audit/publish_code.log", "p63_audit/publish_code.log"),
    ("p63_audit/publish_code2.log", "p63_audit/publish_code2.log"),
    ("p63_audit/publish_docs.log", "p63_audit/publish_docs.log"),
]
for _p in sorted((ROOT / "p12_audit" / "shots_live").glob("p63_live_*.png")):
    DOCS_PAIRS.append(("p12_audit/shots_live/" + _p.name, "p12_audit/shots_live/" + _p.name))
PAIRS = CODE_PAIRS if MODE == "code" else DOCS_PAIRS


def call(method, path, data=None, timeout=180):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(API + path, data=body, method=method, headers={
        "Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "dsh-p63-publish",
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
    receipt_path = ROOT / "p63_audit" / ("publish_receipt_code.json" if MODE == "code" else "publish_receipt.json")
    prev = {}
    if MODE == "docs":
        cp = ROOT / "p63_audit" / "publish_receipt_code.json"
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

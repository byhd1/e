# -*- coding: utf-8 -*-
"""P53 docs follow-up 2: make verify_publish handle the intermediate docs commit cleanly.

Chain: code 59b6403 -> docs1 35f686d -> docs2 db0383c (final regression logs) -> docs3 (this script).
The final receipt keeps every docs commit (paths/files) so verification can check the complete
changed-path set since the rollback point without hiding the intermediate commit.
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "byhd1/e"
API = "https://api.github.com"
TOKEN = (os.environ.get("GITHUB_TOKEN") or "").strip()
assert TOKEN, "GITHUB_TOKEN missing"
MESSAGE = "docs(P53): make verification script handle multi-commit docs follow-up"
FILES = [
    "p53_audit/tools/verify_publish_p53.py",
    "p53_audit/tools/publish_docs2_p53.py",
]
EXPECT_MAIN = "db0383c2e447278ce07a9f1daa756d6a971683dd"


def call(method, path, data=None, timeout=180):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(
        API + path, data=body, method=method,
        headers={
            "Authorization": "Bearer " + TOKEN,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "dsh-p53-publish-docs2",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path} -> {e.code}: {e.read().decode('utf-8','replace')[:500]}")


def main():
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    receipt_path = ROOT / "p53_audit" / "publish_receipt.json"
    prev = json.loads(receipt_path.read_text(encoding="utf-8"))
    code = json.loads((ROOT / "p53_audit" / "publish_receipt_code.json").read_text(encoding="utf-8"))
    ref = call("GET", f"/repos/{REPO}/git/ref/heads/main")
    cur = ref["object"]["sha"]
    assert cur == EXPECT_MAIN, ("main moved; expected docs2 parent", cur, EXPECT_MAIN)
    com = call("GET", f"/repos/{REPO}/git/commits/{cur}")
    base_tree = com["tree"]["sha"]

    files = []
    for rel in FILES:
        p = ROOT / rel
        assert p.is_file(), rel
        files.append((rel, p.read_bytes()))
    total = sum(len(b) for _, b in files)
    print(f"parent {cur}; local files={len(files)} total bytes={total:,}")

    docs1 = call("GET", f"/repos/{REPO}/commits/{prev['parent']}")
    docs1_paths = sorted(f["filename"] for f in docs1["files"])
    docs1_parent = docs1["parents"][0]["sha"]
    assert docs1_parent == code["commit"], (docs1_parent, code["commit"])
    print(f"docs1 {prev['parent']} parent {docs1_parent} files {len(docs1_paths)}")

    # sanity: every path changed since rollback must be covered by code + all docs commits
    def tree(sha):
        return {x["path"]: x["sha"] for x in call("GET", f"/repos/{REPO}/git/trees/{sha}?recursive=1")["tree"] if x["type"] == "blob"}
    a, b = tree(code["rollback"]), tree(cur)
    changed = {k for k in set(a) | set(b) if a.get(k) != b.get(k)}
    prospective = set(code["paths"]) | set(docs1_paths) | set(prev["paths"]) | set(FILES)
    extra = sorted(changed - prospective)
    print(f"changed since rollback so far={len(changed)}; prospective={len(prospective)}; extra={extra}")
    assert not extra, extra

    blob_entries = []
    for i, (rel, data) in enumerate(files, 1):
        bl = call("POST", f"/repos/{REPO}/git/blobs",
                  {"content": base64.b64encode(data).decode("ascii"), "encoding": "base64"})
        blob_entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": bl["sha"]})
        print(f"  blob {i}/{len(files)}: {rel} ({len(data):,} B)")
    tree_obj = call("POST", f"/repos/{REPO}/git/trees", {"base_tree": base_tree, "tree": blob_entries})
    commit = call("POST", f"/repos/{REPO}/git/commits",
                  {"message": MESSAGE, "tree": tree_obj["sha"], "parents": [cur]})
    call("PATCH", f"/repos/{REPO}/git/refs/heads/main", {"sha": commit["sha"], "force": False})
    sha = commit["sha"]

    chain = [
        {"commit": prev["parent"], "parent": docs1_parent,
         "published_at": docs1["commit"]["author"]["date"], "files": len(docs1_paths),
         "paths": docs1_paths},
        {"commit": prev["commit"], "parent": prev["parent"], "published_at": prev["published_at"],
         "files": prev["files"], "total_bytes": prev["total_bytes"], "paths": prev["paths"]},
        {"commit": sha, "parent": cur, "published_at": now, "files": len(files),
         "total_bytes": total, "paths": FILES},
    ]
    all_paths = sorted(set().union(*(set(c["paths"]) for c in chain)))
    rec = {
        "published_at": now,
        "commit": sha,
        "parent": cur,
        "files": len(files),
        "total_bytes": total,
        "paths": all_paths,
        "live_site": prev.get("live_site"),
        "rollback": code["rollback"],
        "first_publish": prev.get("first_publish"),
        "followup": {"commit": sha, "parent": cur, "published_at": now,
                     "files": len(files), "total_bytes": total},
        "docs_commits": chain,
        "code_commit": code["commit"],
    }
    receipt_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("published", sha, "parent", cur)
    print("receipt ->", receipt_path.relative_to(ROOT))


if __name__ == "__main__":
    main()

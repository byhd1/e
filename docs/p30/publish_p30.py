# -*- coding: utf-8 -*-
"""Publish the P30 modern-minimal redesign preview (ONLY docs/p30/ + README.md).

Production files (docs/index.html, docs/data.json, docs/events.csv, src/, site/,
config/, docs/.last-updated) are intentionally NOT touched by this script.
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
PREVIEW = ROOT / "p30_design"
REPO = "byhd1/e"
API = "https://api.github.com"
TOKEN = (os.environ.get("GITHUB_TOKEN") or "").strip()
assert TOKEN, "GITHUB_TOKEN missing"


def call(method, path, data=None, timeout=120):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(
        API + path,
        data=body,
        method=method,
        headers={
            "Authorization": "Bearer " + TOKEN,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "dsh-p30-preview-publish",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError(
            f"{method} {path} -> {e.code}: {e.read().decode('utf-8', 'replace')[:400]}"
        )


def collect_files():
    """Return [(remote_dst, local_path, bytes)] for docs/p30/ + README."""
    files = []
    report_local = PREVIEW / "P30-重做说明.md"
    assert report_local.is_file()
    for p in sorted(PREVIEW.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(PREVIEW).as_posix()
        if rel in ("P30-重做说明.md", "publish_receipt.json"):
            continue
        if rel.startswith("shots/_") or "/_crop_" in "/" + rel:
            continue
        if "/__pycache__/" in "/" + rel or rel.startswith("__pycache__/"):
            continue
        files.append((f"docs/p30/{rel}", p, p.read_bytes()))
    # Serve the report as docs/p30/README.md (ASCII URL) as well as keeping it
    # at its original repo path p30_design/P30-重做说明.md.
    files.append(("docs/p30/README.md", report_local, report_local.read_bytes()))
    files.append(("README.md", ROOT / "README.md", (ROOT / "README.md").read_bytes()))
    return files


def main():
    files = collect_files()
    total = sum(len(b) for _, _, b in files)
    print(f"local files: {len(files)}, total bytes: {total:,}")
    for dst, _, b in files:
        if len(b) > 90 * 1024 * 1024:
            raise SystemExit(f"file too large for GitHub blob: {dst} ({len(b):,} B)")

    message = (
        "feat(P30): redo visual direction as modern-minimal product site — "
        "new /p30/ preview (hero product mockup + white workspace + 3 real event cards); "
        "P29 archived as rejected; docs/p30 preview + README only, production untouched"
    )

    for attempt in range(4):
        try:
            ref = call("GET", f"/repos/{REPO}/git/ref/heads/main")
            cur = ref["object"]["sha"]
            com = call("GET", f"/repos/{REPO}/git/commits/{cur}")
            base_tree = com["tree"]["sha"]
            print(f"attempt {attempt}: parent {cur} base_tree {base_tree[:10]}")

            blob_entries = []
            for i, (dst, _, b) in enumerate(files, 1):
                bl = call(
                    "POST",
                    f"/repos/{REPO}/git/blobs",
                    {"content": base64.b64encode(b).decode("ascii"), "encoding": "base64"},
                )
                blob_entries.append(
                    {"path": dst, "mode": "100644", "type": "blob", "sha": bl["sha"]}
                )
                if i % 10 == 0 or i == len(files):
                    print(f"  blob {i}/{len(files)}: {dst} ({len(b):,} B)")

            tree = call(
                "POST",
                f"/repos/{REPO}/git/trees",
                {"base_tree": base_tree, "tree": blob_entries},
            )
            commit = call(
                "POST",
                f"/repos/{REPO}/git/commits",
                {"message": message, "tree": tree["sha"], "parents": [cur]},
            )
            call(
                "PATCH",
                f"/repos/{REPO}/git/refs/heads/main",
                {"sha": commit["sha"], "force": False},
            )
            receipt = {
                "published_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "commit": commit["sha"],
                "parent": cur,
                "files": len(files),
                "total_bytes": total,
                "remote_root": "docs/p30/ + README.md",
                "preview_url": "https://byhd1.github.io/e/p30/",
                "paths": [dst for dst, _, _ in files],
            }
            (PREVIEW / "publish_receipt.json").write_text(
                json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            print("published", commit["sha"], "parent", cur)
            print("receipt -> p30_design/publish_receipt.json")
            return
        except Exception as e:  # network / API errors: retry from fresh main
            print(f"retry {attempt}: {str(e)[:300]}")
            time.sleep(5)
    sys.exit("publish failed after retries")


if __name__ == "__main__":
    main()

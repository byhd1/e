# -*- coding: utf-8 -*-
"""P64 上线终验：远端 main == 发布回执；关键文件 raw 与本地一致；线上数据/页面/报告快照正确。"""
import json
import os
import re
import sys
import time
import urllib.request
from urllib.parse import quote
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "p64_audit/verify_final.log")
OUT = []


def log(s=""):
    OUT.append(s)
    print(s)


def get(url, tries=6, timeout=60):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "dsh-p64-verify", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(2 + i * 2)
    raise RuntimeError(f"GET {url}: {last}")


def api(path, token, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request("https://api.github.com/repos/byhd1/e" + path, headers={
                "Authorization": "Bearer " + token, "User-Agent": "dsh-p64-verify", "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:
            last = e
            time.sleep(2 + i * 2)
    raise RuntimeError(f"API {path}: {last}")


def main():
    token = (os.environ.get("GITHUB_TOKEN") or "").strip()
    assert token, "GITHUB_TOKEN missing"
    rc = json.loads((ROOT / "p64_audit/publish_receipt.json").read_text(encoding="utf-8"))
    cc = json.loads((ROOT / "p64_audit/publish_receipt_code.json").read_text(encoding="utf-8"))
    main_sha = api("/git/ref/heads/main", token)["object"]["sha"]
    log(f"remote main: {main_sha} receipt: {rc['commit']}")
    assert main_sha == rc["commit"], "remote main != docs receipt commit"
    assert cc["parent"] == "9ecec41c3dcb6dc4c09458c8a4c15f04f3a59425", cc["parent"]
    assert rc["first_publish"]["commit"] == cc["commit"], "docs receipt first_publish != code commit"
    log(f"publish chain: {cc['parent'][:12]} -> code {cc['commit'][:12]} -> docs {rc['commit'][:12]}")

    # code commit diff must not contain anything outside its receipt paths
    cmp_code = api(f"/compare/{cc['parent']}...{cc['commit']}", token)
    changed_code = {f["filename"] for f in cmp_code.get("files", [])}
    allowed_code = set(cc["paths"])
    extra_code = sorted(changed_code - allowed_code)
    assert not extra_code, f"unexpected files in code commit: {extra_code[:20]}"
    for must in ["src/collector/scrapling_fetch.py", "src/site.py", "src/extract.py", "config/config.json",
                 "requirements.txt", "tests/test_p64.py", "docs/index.html"]:
        assert must in changed_code, f"code commit missing {must}"
    log(f"code commit changed {len(changed_code)} files, all within receipt manifest")

    base = f"https://raw.githubusercontent.com/byhd1/e/{main_sha}/"
    checks = [
        ("docs/index.html", "docs/index.html"),
        ("docs/data.json", "docs/data.json"),
        ("docs/events.csv", "site/events.csv"),
        ("docs/quality.json", "docs/quality.json"),
        ("docs/price-audit.json", "docs/price-audit.json"),
        ("docs/audit-review.json", "docs/audit-review.json"),
        ("docs/ops-costs.json", "docs/ops-costs.json"),
        ("README.md", "README.md"),
        ("p64_audit/P64报告.md", "p64_audit/P64报告.md"),
        ("src/site.py", "src/site.py"),
        ("src/extract.py", "src/extract.py"),
        ("src/collector/fetchers.py", "src/collector/fetchers.py"),
        ("src/collector/scrapling_fetch.py", "src/collector/scrapling_fetch.py"),
        ("config/config.json", "config/config.json"),
        ("requirements.txt", "requirements.txt"),
        ("data/events.db", "data/events.db"),
        ("data/translations.json", "data/translations.json"),
        ("tests/test_p64.py", "tests/test_p64.py"),
        ("p64_audit/tools/live_check_p64.mjs", "p64_audit/tools/live_check_p64.mjs"),
        ("p64_audit/tools/verify_publish_p64.py", "p64_audit/tools/verify_publish_p64.py"),
        ("p64_audit/publish_receipt_code.json", "p64_audit/publish_receipt_code.json"),
        ("p64_audit/ci_result.json", "p64_audit/ci_result.json"),
        ("p64_audit/ci_wait.log", "p64_audit/ci_wait.log"),
    ]
    for dst, rel in checks:
        raw = get(base + quote(dst))
        loc = (ROOT / rel).read_bytes()
        assert raw == loc, f"raw mismatch {dst}: remote {len(raw)} local {len(loc)}"
    log(f"raw parity: {len(checks)}/{len(checks)} files identical to local")

    live = "https://byhd1.github.io/e/"
    idx = None
    for i in range(8):
        idx = get(f"{live}index.html?v={int(time.time())}-{i}", tries=2)
        if idx == (ROOT / "docs/index.html").read_bytes():
            break
        time.sleep(6 + i * 2)
    assert idx == (ROOT / "docs/index.html").read_bytes(), "live index != docs index"
    for m in [b"p63Guide", b"P63_UI_START", b"p63-when", b"svcToggle", b"evOverlay", b"be_p57_range_v1"]:
        assert m in idx, f"marker missing {m}"
    data = json.loads(get(live + "data.json", tries=6).decode("utf-8"))
    assert len(data) == 717, len(data)
    free = sum(1 for e in data if str(e.get("f")) == "1")
    paid = sum(1 for e in data if str(e.get("f")) == "0")
    none = sum(1 for e in data if e.get("f") in (None, ""))
    assert (free, paid, none) == (39, 575, 103), (free, paid, none)
    assert all(len(e.get("tl", {})) == 75 for e in data), "not all events have 75 translations"
    snow = [e for e in data if e.get("id") == "f9c78674206a71e2ac5d"]
    old = [e for e in data if e.get("id") == "24927674506f4f3c865b"]
    assert len(snow) == 1 and snow[0]["sd"] == "2026-12-26" and snow[0]["d"] == "2027-01-07", snow
    assert len(old) == 1 and old[0].get("sd") == "" and old[0]["d"] == "2026-12-25" and old[0]["e"] == "2027-01-03" and old[0]["tm"] == "10:00–17:00", old
    vex = [e for e in data if e.get("u", "").split("#")[0] == "https://t.me/vitebsk/18436"]
    assert len(vex) == 7 and all(e["d"] == "2027-01-01" and str(e.get("f")) == "1" for e in vex), len(vex)
    q = json.loads(get(live + "quality.json", tries=5).decode("utf-8"))
    cov = q["coverage"]
    got = (cov["time"]["n"], cov["price"]["n"], cov["venue"]["n"], cov["address"]["n"])
    assert got == (458, 381, 704, 612), got
    a = json.loads(get(live + "audit-review.json", tries=5).decode("utf-8"))
    s = a["summary"]
    assert s["events_now"] == 717 and s["pending"] == 0 and s["resolved"] == 39 and len(a["resolved"]) == 39, s
    log(f"live data: events={len(data)} free={free} paid={paid} none={none}; snow range 12-26..01-07; old stalin range; vitebsk 18436=7 free; quality {got}; audit 717/0/39; generated={q.get('updated_at')}")

    lc_raw = (ROOT / "p64_audit/live_check.log").read_bytes()
    lc = lc_raw.decode("utf-16") if lc_raw[:2] in (b"\xff\xfe", b"\xfe\xff") else lc_raw.decode("utf-8", "replace")
    m = re.search(r"checks: (\d+)/(\d+)", lc)
    assert m and m.group(1) == m.group(2) and int(m.group(1)) >= 13, lc[-400:]
    lj = json.loads((ROOT / "p64_audit/live_check.json").read_text(encoding="utf-8"))
    assert lj["passed"] == lj["total"] and lj["total"] >= 13 and not lj.get("errors"), lj.get("errors")
    rep = (ROOT / "p64_audit/P64报告.md").read_text(encoding="utf-8")
    assert "P64" in rep and "Scrapling" in rep and cc["commit"] in rep, "report missing P64/code hash"
    assert "53042807043" in rep and "5604cb63" in rep, "report missing CI run / auto commit"
    ci = json.loads((ROOT / "p64_audit/ci_result.json").read_text(encoding="utf-8"))
    assert ci["conclusion"] == "success" and ci["main_after"] == "5604cb63cb3ced03f6dfbed1e85de0279c9d1870" and ci["main_moved"], ci
    log(f"live_check {m.group(1)}/{m.group(2)} log present; report has code hash; all good")
    log(f"VERIFIED {main_sha}")
    LOG.write_text("\n".join(OUT) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

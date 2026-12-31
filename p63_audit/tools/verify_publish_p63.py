# -*- coding: utf-8 -*-
"""P63 上线终验：远端 main == 发布回执；关键文件 raw 与本地一致；线上数据/页面/报告快照正确。"""
import json
import os
import re
import sys
import time
import urllib.request
from urllib.parse import quote
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "p63_audit/verify_final.log")
OUT = []


def log(s=""):
    OUT.append(s)
    print(s)


def get(url, tries=6, timeout=40):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "dsh-p63-verify", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(2 + i * 2)
    raise RuntimeError(f"GET {url}: {last}")


def main():
    token = (os.environ.get("GITHUB_TOKEN") or "").strip()
    assert token, "GITHUB_TOKEN missing"
    rc = json.loads((ROOT / "p63_audit/publish_receipt.json").read_text(encoding="utf-8"))
    cc = json.loads((ROOT / "p63_audit/publish_receipt_code.json").read_text(encoding="utf-8"))
    api = "https://api.github.com/repos/byhd1/e"
    req = urllib.request.Request(api + "/git/ref/heads/main", headers={"Authorization": "Bearer " + token, "User-Agent": "dsh-p63-verify"})
    main_sha = json.loads(urllib.request.urlopen(req, timeout=40).read())["object"]["sha"]
    log(f"remote main: {main_sha} receipt: {rc['commit']}")
    assert main_sha == rc["commit"], "remote main != docs receipt commit"
    assert cc["parent"] == "8122373ac4e3489c7417b0cf0ce3b873ab8e92f6", cc["parent"]
    assert rc["parent"] == cc["commit"], (rc.get("parent"), cc["commit"])
    assert rc["first_publish"]["commit"] == cc["commit"], "docs receipt first_publish != code commit"
    log(f"publish chain: {cc['parent'][:12]} -> code {cc['commit'][:12]} -> docs {rc['commit'][:12]}")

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
        ("p63_audit/P63报告.md", "p63_audit/P63报告.md"),
        ("src/template.html", "src/template.html"),
        ("src/pipeline.py", "src/pipeline.py"),
        ("src/site.py", "src/site.py"),
        ("src/store.py", "src/store.py"),
        ("src/event_overrides.py", "src/event_overrides.py"),
        ("config/info_review.json", "config/info_review.json"),
        ("data/p63_ui_i18n.json", "data/p63_ui_i18n.json"),
        ("tests/test_p63.py", "tests/test_p63.py"),
        ("tests/_cdp_p63_test.js", "tests/_cdp_p63_test.js"),
        ("p63_audit/tools/live_check_p63.mjs", "p63_audit/tools/live_check_p63.mjs"),
        ("p63_audit/publish_receipt_code.json", "p63_audit/publish_receipt_code.json"),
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
    for m in [b"p63Guide", b"p63-ui", b"p63-when", b"p63MultiNote", b"svcToggle", b"evOverlay", b"be_p57_range_v1"]:
        assert m in idx, f"marker missing {m}"
    data = json.loads(get(live + "data.json", tries=6).decode("utf-8"))
    assert len(data) == 694, len(data)
    free = sum(1 for e in data if str(e.get("f")) == "1")
    paid = sum(1 for e in data if str(e.get("f")) == "0")
    none = sum(1 for e in data if e.get("f") in (None, ""))
    assert (free, paid, none) == (40, 562, 92), (free, paid, none)
    snow = [e for e in data if e.get("id") == "f9c78674206a71e2ac5d"]
    old = [e for e in data if e.get("id") == "24927674506f4f3c865b"]
    assert len(snow) == 1 and snow[0]["sd"] == "2026-12-26" and snow[0]["d"] == "2027-01-07", snow
    assert len(old) == 1 and old[0].get("sd") == "" and old[0]["d"] == "2026-12-25" and old[0]["e"] == "2027-01-03" and old[0]["tm"] == "10:00–17:00", old
    vex = [e for e in data if e.get("u", "").split("#")[0] == "https://t.me/vitebsk/18436"]
    assert len(vex) == 7, len(vex)
    q = json.loads(get(live + "quality.json", tries=5).decode("utf-8"))
    cov = q["coverage"]
    got = (cov["time"]["n"], cov["price"]["n"], cov["venue"]["n"], cov["address"]["n"])
    assert got == (459, 372, 668, 586), got
    a = json.loads(get(live + "audit-review.json", tries=5).decode("utf-8"))
    assert a["summary"]["events_now"] == 694 and a["summary"]["pending"] == 0 and len(a["resolved"]) == 39, a["summary"]
    log(f"live data: events={len(data)} free={free} paid={paid} none={none}; snow 1 range; old stalin 1 d..e; vitebsk 18436=7; quality {got}; audit 694/0/39; generated={q.get('updated_at')}")

    lc_raw = (ROOT / "p63_audit/live_check.log").read_bytes()
    lc = lc_raw.decode("utf-16") if lc_raw[:2] in (b"\xff\xfe", b"\xfe\xff") else lc_raw.decode("utf-8", "replace")
    m = re.search(r"checks: (\d+)/(\d+)", lc)
    assert m and m.group(1) == m.group(2) and int(m.group(1)) >= 14, lc[-400:]
    lj = json.loads((ROOT / "p63_audit/live_check.json").read_text(encoding="utf-8"))
    assert lj["passed"] == lj["total"] and lj["total"] >= 14 and not lj.get("errors"), lj.get("errors")
    rep = (ROOT / "p63_audit/P63报告.md").read_text(encoding="utf-8")
    assert "P63" in rep and ("p63-when" in rep)
    assert "P63_UI" in rep
    log(f"live_check {m.group(1)}/{m.group(2)} log present; report present; all good")
    log(f"VERIFIED {main_sha}")
    LOG.write_text("\n".join(OUT) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

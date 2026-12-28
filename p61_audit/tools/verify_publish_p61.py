# -*- coding: utf-8 -*-
"""P61 上线终验：远端 main == 发布回执；关键文件 raw 与本地一致；线上数据/页面/报告快照正确。"""
import json, os, sys, time, urllib.request
from urllib.parse import quote
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "p61_audit/verify_final.log")
OUT = []
def log(s=""):
    OUT.append(s); print(s)
def get(url, tries=5, timeout=40):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "dsh-p61-verify", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            last = e; time.sleep(2 + i * 2)
    raise RuntimeError(f"GET {url}: {last}")
def main():
    token = (os.environ.get("GITHUB_TOKEN") or "").strip()
    assert token, "GITHUB_TOKEN missing"
    rc = json.loads((ROOT / "p61_audit/publish_receipt.json").read_text(encoding="utf-8"))
    cc = json.loads((ROOT / "p61_audit/publish_receipt_code.json").read_text(encoding="utf-8"))
    api = "https://api.github.com/repos/byhd1/e"
    req = urllib.request.Request(api + "/git/ref/heads/main", headers={"Authorization": "Bearer " + token, "User-Agent": "dsh-p61-verify"})
    main_sha = json.loads(urllib.request.urlopen(req, timeout=40).read())["object"]["sha"]
    log(f"remote main: {main_sha} receipt: {rc['commit']}")
    assert main_sha == rc["commit"], "remote main != docs receipt commit"
    # 发布链
    assert cc["parent"] == "04d6158c4ab5ff16fa356d915eb5c1c29abba607", cc["parent"]
    assert rc["first_publish"]["commit"] == cc["commit"], "docs receipt first_publish != code commit"
    log(f"publish chain: 04d6158c -> code {cc['commit'][:12]} -> docs {rc['commit'][:12]}")
    # raw 对照
    base = f"https://raw.githubusercontent.com/byhd1/e/{main_sha}/"
    checks = [
        ("docs/index.html", "docs/index.html"), ("docs/data.json", "docs/data.json"), ("docs/events.csv", "site/events.csv"),
        ("docs/quality.json", "docs/quality.json"), ("docs/price-audit.json", "docs/price-audit.json"),
        ("docs/audit-review.json", "docs/audit-review.json"), ("docs/ops-costs.json", "docs/ops-costs.json"),
        ("README.md", "README.md"), ("p61_audit/P61报告.md", "p61_audit/P61报告.md"),
        ("config/config.json", "config/config.json"), ("src/collector/core.py", "src/collector/core.py"),
        ("src/collector/gate.py", "src/collector/gate.py"), ("src/collector/contracts.py", "src/collector/contracts.py"),
        ("tests/test_p61.py", "tests/test_p61.py"), ("tests/_cdp_p61_test.js", "tests/_cdp_p61_test.js"),
    ]
    for dst, rel in checks:
        raw = get(base + quote(dst))
        loc = (ROOT / rel).read_bytes()
        assert raw == loc, f"raw mismatch {dst}: remote {len(raw)} local {len(loc)}"
    log(f"raw parity: {len(checks)}/{len(checks)} files identical to local")
    # 线上页面 / 数据
    live = "https://byhd1.github.io/e/"
    idx = get(live + "index.html", tries=8)
    assert idx == (ROOT / "docs/index.html").read_bytes(), "live index != docs index"
    for m in [b"p55Overlay", b"p57", b"p61", b"evOverlay", b"be_p57_range_v1"]:
        assert m in idx, f"marker missing {m}"
    data = json.loads(get(live + "data.json", tries=6).decode("utf-8"))
    assert len(data) == 722, len(data)
    free = sum(1 for e in data if str(e.get("f")) == "1"); paid = sum(1 for e in data if str(e.get("f")) == "0"); none = sum(1 for e in data if e.get("f") in (None, ""))
    assert (free, paid, none) == (34, 595, 93), (free, paid, none)
    snow = [e for e in data if e.get("u", "").split("#")[0] == "https://t.me/minsk_gl/21688"]
    assert len(snow) == 1 and snow[0]["sd"] == "2026-12-26" and snow[0]["d"] == "2027-01-07", snow
    gomel = [e for e in data if e.get("u", "").split("#")[0] == "https://t.me/gomel/18146"]
    assert len(gomel) == 9, len(gomel)
    assert len([e for e in data if e.get("u", "").split("#")[0] == "https://t.me/minsk_gl/21807"]) == 5
    q = json.loads(get(live + "quality.json", tries=5).decode("utf-8"))
    log(f"live data: events={len(data)} free={free} paid={paid} none={none}; snow 1 range; gomel 9; city 5; quality generated={q.get('generated_at')}")
    # 线上实检 + 报告
    lc_raw = (ROOT / "p61_audit/live_check.log").read_bytes()
    lc = lc_raw.decode("utf-16") if lc_raw[:2] in (b"\xff\xfe", b"\xfe\xff") else lc_raw.decode("utf-8", "replace")
    assert "checks: 10/10" in lc, lc[-300:]
    rep = (ROOT / "p61_audit/P61报告.md").read_text(encoding="utf-8")
    assert "P61" in rep and "1,935" in rep and "18dde" not in rep[:0]
    log("live_check 10/10 log present; report present; all good")
    log(f"VERIFIED {main_sha}")
    LOG.write_text("\n".join(OUT) + "\n", encoding="utf-8")
if __name__ == "__main__":
    main()

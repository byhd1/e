# -*- coding: utf-8 -*-
"""P45 live check: 发布后的真实线上站/数据/账本/代码文档核对（HTTP，无浏览器依赖）。"""
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIVE = "https://byhd1.github.io/e/"
RAW = "https://raw.githubusercontent.com/byhd1/e/main/"
OUT = ROOT / "p45_audit"
LOCAL = ROOT / "docs" / "index.html"
lines = []
results = []


def log(s):
    print(s)
    lines.append(s)


def check(name, cond, detail=None):
    results.append({"name": name, "ok": bool(cond), "detail": detail})
    log(("PASS " if cond else "FAIL ") + name + ("" if detail is None else " | " + str(detail)[:300]))


def get(url, tries=1, wait=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 dsh-p45-live-check",
                "Cache-Control": "no-cache, no-store", "Pragma": "no-cache"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            last = (e.code, b"")
        except Exception as e:  # noqa: BLE001
            last = (0, str(e).encode())
        time.sleep(wait)
    return last or (0, b"")


def main():
    local = LOCAL.read_bytes()
    log(f"local docs/index.html {len(local):,} B sha256 {hashlib.sha256(local).hexdigest()[:16]}")
    st, live = 0, b""
    attempts = 0
    for attempts in range(1, 37):
        st, live = get(LIVE + "?p45live=" + str(int(time.time())))
        if st == 200 and live == local:
            break
        time.sleep(5)  # Pages 传播
    check("live index 200 & 字节一致", st == 200 and live == local,
          {"status": st, "len": len(live), "attempts": attempts, "match": live == local})

    html = live.decode("utf-8", "replace") if live else local.decode("utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', html, re.S)
    ev = json.loads(m.group(1)) if m else []
    free = sum(1 for e in ev if e.get("f") == 1)
    paid = sum(1 for e in ev if e.get("f") == 0)
    none = sum(1 for e in ev if e.get("f") is None)
    pn = [(e.get("id"), e.get("pn"), len(e.get("pni") or {})) for e in ev if e.get("pn")]
    check("线上 588 活动 / free19 / paid556 / none13", len(ev) == 588 and free == 19 and paid == 556 and none == 13,
          {"events": len(ev), "free": free, "paid": paid, "none": none})
    check("线上 pn 唯一为 974a45 且 pni 76 语", pn == [("974a45fde275b29cf64f",
                                                     "22 декабря — день открытия: вход бесплатный; в остальные дни 3–5 BYN", 76)], pn)
    e974 = next((e for e in ev if e.get("id") == "974a45fde275b29cf64f"), {})
    check("974a45 仍为免费(f=1)且含 76 语条件说明", e974.get("f") == 1 and len(e974.get("pni") or {}) == 76,
          {"f": e974.get("f"), "zh": (e974.get("pni") or {}).get("zh")})

    for name, localpath in (("price-audit.json", "docs/price-audit.json"), ("ops-costs.json", "docs/ops-costs.json")):
        st, b = get(LIVE + name + "?t=" + str(int(time.time())), tries=12, wait=4)
        lb = (ROOT / localpath).read_bytes()
        check("live " + name + " 200 & 字节一致", st == 200 and b == lb, {"status": st, "len": len(b), "match": b == lb})
        if name == "price-audit.json" and b:
            a = json.loads(b)
            check("线上 price-audit 账本 counts/manual/cache",
                  a.get("counts") == {"events": 588, "audited_pre_filter": 592, "candidates": 19,
                                      "rule_hits": 0, "manual": 1, "llm_findings": 0}
                  and a.get("manual", [{}])[0].get("id") == "974a45fde275b29cf64f"
                  and isinstance(a.get("cache"), dict) and len(a["cache"]) >= 33
                  and a.get("updated_at") == "2026-12-22T10:47:38Z",
                  {"counts": a.get("counts"), "cache": len(a.get("cache") or {}), "updated": a.get("updated_at")})
        if name == "ops-costs.json" and b:
            o = json.loads(b)
            bs = o.get("budget_status") or {}
            check("线上 ops-cost 今日 0.9349 / 累计 5.1341", abs(float(bs.get("spent_today_cny") or 0) - 0.9349) < 1e-6
                  and abs(float(bs.get("spent_month_cny") or 0) - 5.1341) < 1e-6,
                  {"today": bs.get("spent_today_cny"), "month": bs.get("spent_month_cny")})

    for name, localpath, enc in [
        ("src/price_conditions.py", "src/price_conditions.py", False),
        ("src/price_audit.py", "src/price_audit.py", False),
        ("src/pipeline.py", "src/pipeline.py", False),
        ("tests/test_p45.py", "tests/test_p45.py", False),
        ("README.md", "README.md", False),
        ("p45_audit/P45报告.md", "p45_audit/P45报告.md", True),
        ("p45_audit/price_cost_probe.json", "p45_audit/price_cost_probe.json", False),
        ("p45_audit/price_cost_build.json", "p45_audit/price_cost_build.json", False),
        ("p45_audit/tools/scan_candidates.py", "p45_audit/tools/scan_candidates.py", False),
    ]:
        url = RAW + (urllib.parse.quote(name) if enc else name) + "?t=" + str(int(time.time()))
        st, b = get(url, tries=6, wait=2)
        lb = (ROOT / localpath).read_bytes()
        check("raw " + name + " 200 & 字节一致", st == 200 and b == lb, {"status": st, "len": len(b), "match": b == lb})

    # 受保护数据/代码（本轮回退点之后应保持字节一致）
    for name, localpath in [("docs/llm-audit.json", "docs/llm-audit.json"),
                            ("docs/audit-review.json", "docs/audit-review.json"),
                            ("docs/quality.json", "docs/quality.json"),
                            ("docs/owner-b159195d.html", "docs/owner-b159195d.html"),
                            ("data/price_notes_i18n.json", "data/price_notes_i18n.json"),
                            ("src/build_site.py", "src/build_site.py"),
                            ("src/template.html", "src/template.html")]:
        url = RAW + urllib.parse.quote(name) + "?t=" + str(int(time.time()))
        st, b = get(url, tries=3, wait=2)
        lb = (ROOT / localpath).read_bytes()
        # 仅记录；是否未被改由 verify_publish_p45.py 与回退树对比判定
        check("raw " + name + " 200 & 本地一致", st == 200 and b == lb, {"status": st, "len": len(b), "match": b == lb})

    ok = all(r["ok"] for r in results) and bool(results)
    log(f"checks: {sum(1 for r in results if r['ok'])}/{len(results)}")
    (OUT / "live_check_p45.json").write_text(json.dumps({"ok": ok, "results": results}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "live_check_p45.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

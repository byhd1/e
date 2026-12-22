# -*- coding: utf-8 -*-
"""P48 发布终验：commit 范围 / 字节一致 / 线上 Pages / owner 新块 / 受保护文件。"""
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "byhd1/e"
LIVE = "https://byhd1.github.io/e/"
TOKEN = os.environ.get("GITHUB_TOKEN") or ""
LOG = ROOT / "p48_audit" / "verify_final.log"
ROLLBACK = "28ac04650d0dd6c55b7ae5537c4542539fc799b2"  # P47 final main
lines = []


def log(s):
    print(s)
    lines.append(s)


def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "dsh-p48-verify",
        "Authorization": "Bearer " + TOKEN})
    return json.load(urllib.request.urlopen(req, timeout=60))


def web(url, tries=36, wait=5, expect=None):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 dsh-p48-verify", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read()
                if expect is None or b == expect:
                    return r.status, b, i
                last = (r.status, b, i)
        except urllib.error.HTTPError as e:
            last = (e.code, b"", i)
        except Exception as e:  # noqa: BLE001
            last = (0, str(e).encode(), i)
        time.sleep(wait)
    return last or (0, b"", tries)


def raw(path):
    return "https://raw.githubusercontent.com/byhd1/e/main/" + urllib.parse.quote(path)


def main():
    code = json.loads((ROOT / "p48_audit" / "publish_receipt_code.json").read_text(encoding="utf-8"))
    allrec = json.loads((ROOT / "p48_audit" / "publish_receipt.json").read_text(encoding="utf-8"))
    has_docs = bool(allrec.get("followup")) and allrec["commit"] != code["commit"]
    assert has_docs, "docs follow-up not published yet"
    main_sha = api(f"/repos/{REPO}/git/ref/heads/main")["object"]["sha"]
    log(f"remote main: {main_sha}")
    assert main_sha == allrec["commit"], (main_sha, allrec["commit"])
    log(f"code commit: {code['commit']} parent: {code['parent']}")
    log(f"docs commit: {allrec['commit']} parent: {allrec['parent']}")
    assert code["parent"] == code["rollback"] == ROLLBACK

    def tree(sha):
        return {x["path"]: x["sha"] for x in api(f"/repos/{REPO}/git/trees/{sha}?recursive=1")["tree"] if x["type"] == "blob"}
    a, b = tree(code["parent"]), tree(main_sha)
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    expect = set(code["paths"]) | set(allrec["paths"])
    extra = sorted(set(diff) - expect)
    unchanged = sorted(expect - set(diff))
    log(f"changed paths since P47 main: {len(diff)}; in scope: {len(expect)}; unexpected: {extra}; listed-but-identical: {unchanged}")
    assert not extra, extra
    assert set(diff) <= expect
    keep = ["docs/llm-audit.json", "docs/audit-review.json", "docs/quality.json",
            "docs/pageviews-history.json", "docs/rejected.json", "docs/manifest.webmanifest",
            "docs/price-audit.json", "docs/ops-costs.json", "docs/data.json", "docs/events.csv",
            "docs/index.html", "src/template.html", "src/build_site.py", "src/event_overrides.py",
            "src/geo_catalog.py", "src/price_conditions.py", "src/price_audit.py", "src/pipeline.py",
            "data/price_notes_i18n.json", "data/p37_ui_i18n.json", "data/p39_ui_i18n.json",
            "data/p40_ui_i18n.json", "data/p43_ui_i18n.json", "data/p44_ui_i18n.json",
            "data/p45_ui_i18n.json", "data/translations.json", "data/opening_hours_i18n.json",
            ".github/workflows/update.yml"]
    changed = [k for k in keep if a.get(k) != b.get(k)]
    log(f"protected files checked: {len(keep)}; changed: {changed}")
    assert not changed, changed

    mism = []
    for p in sorted(diff):
        local = ROOT / p
        if not local.is_file():
            mism.append((p, "local missing"))
            continue
        st, bts = 0, b""
        for i in range(6):
            st, bts, _ = web(raw(p) + "?t=" + str(int(time.time())), tries=1, wait=2)
            if st == 200 and bts == local.read_bytes():
                break
            time.sleep(2)
        if not (st == 200 and bts == local.read_bytes()):
            mism.append((p, st, len(bts), len(local.read_bytes())))
    log(f"changed files raw byte parity: {len(diff) - len(mism)}/{len(diff)}; mismatches: {mism}")
    assert not mism, mism

    local_index = (ROOT / "docs" / "index.html").read_bytes()
    st, live, tries = web(LIVE + "?p48verify=" + str(int(time.time())), tries=24, wait=5, expect=local_index)
    log(f"LIVE index: status={st} len={len(live)} expected={len(local_index)} match={live == local_index} tries={tries}")
    assert st == 200 and live == local_index
    html = live.decode("utf-8")
    assert '<div class="svc-box svc-collapsed" id="svcBox"' in html
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', html, re.S)
    ev = json.loads(m.group(1))
    free = sum(1 for e in ev if e.get("f") == 1)
    paid = sum(1 for e in ev if e.get("f") == 0)
    none = sum(1 for e in ev if e.get("f") is None)
    log(f"LIVE data: events={len(ev)} free={free} paid={paid} none={none}")
    assert (len(ev), free, paid, none) == (588, 19, 556, 13)
    for name, lpath in (("price-audit.json", "docs/price-audit.json"), ("ops-costs.json", "docs/ops-costs.json")):
        st, bts, tries = web(LIVE + name + "?t=" + str(int(time.time())), tries=24, wait=5,
                              expect=(ROOT / lpath).read_bytes())
        log(f"LIVE {name}: status={st} len={len(bts)} match={bts == (ROOT / lpath).read_bytes()} tries={tries}")
        assert st == 200 and bts == (ROOT / lpath).read_bytes()
    local_owner = (ROOT / "docs" / "owner-b159195d.html").read_bytes()
    st, live_owner, tries = web(LIVE + "owner-b159195d.html?p48verify=" + str(int(time.time())),
                                tries=24, wait=5, expect=local_owner)
    log(f"LIVE owner: status={st} len={len(live_owner)} expected={len(local_owner)} match={live_owner == local_owner} tries={tries}")
    assert st == 200 and live_owner == local_owner
    oh = live_owner.decode("utf-8")
    for mark in ('id="costYear"', 'id="costYearMonth"', 'id="costYearCsvBtn"', "function renderCostYear()", "function costYearCsv()", "ystats"):
        assert mark in oh, mark
    log("LIVE owner: P48 markers present")

    log("VERIFIED " + allrec["commit"] + " (code " + code["commit"] + ", rollback " + ROLLBACK + ")")
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as e:
        log("VERIFY FAILED: " + repr(e))
        LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
        raise

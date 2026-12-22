# -*- coding: utf-8 -*-
"""P12.1 浏览量长期归档（至少 1 年、可追溯）。

每小时自动更新 workflow 在 `run.py all` 末尾调用本模块：
- 从 Abacus（unlisted namespace byhd1-e-calendar）读取「浏览量/访客」计数；
- 把**全部历史**写入 docs/pageviews-history.json（并复制到 site/）；
- 每天补齐缺失日期（0 浏览也记一天）；每次运行追加一条带 UTC 时间戳的快照；
- **不自动删除、不截断**：保留从 2026-12-19 起的全部历史（≥1 年；Git 历史同时保留每次归档版本）。
看板只读该 JSON（1 年/全部趋势、月度汇总、CSV 导出），仅在当日实时数字上读 4 个 Abacus 计数。

本地手动归档：python run.py archive
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from .geo_catalog import REGIONS, CITIES, city_info, OTHER_CITY, REGION_BY_ID
except Exception:  # pragma: no cover - direct script execution fallback
    from geo_catalog import REGIONS, CITIES, city_info, OTHER_CITY, REGION_BY_ID

ROOT = Path(__file__).resolve().parent.parent
NS = "byhd1-e-calendar"
API = "https://abacus.jasoncameron.dev/get/" + NS + "/"
START = "2026-12-19"
TZ = timezone(timedelta(hours=3))  # 明斯克 UTC+3（无夏令时）
SCHEMA = 1
VIEWS_START = "2026-12-21"  # P33：页面打开（新口径 v2-pv-YYYY-MM-DD）从该日起采集
REFRESH_DAYS = 7  # P49：近 7 天每次都重新读取（Abacus 日计数在跨日后仍可能继续累计，如 12-21 的访客/页面打开）
METRICS_VERSION = 2
RETENTION = "indefinite; no automatic pruning; >= 1 year (full history kept in Git too)"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime | None = None) -> str:
    return (dt or _now()).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _today() -> str:
    return _now().astimezone(TZ).strftime("%Y-%m-%d")


def _date_range(start: str, end: str) -> list[str]:
    d = datetime.strptime(start, "%Y-%m-%d").date()
    e = datetime.strptime(end, "%Y-%m-%d").date()
    out = []
    while d <= e:
        out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _get(key: str, retries: int = 4, timeout: float = 14.0):
    """Read one Abacus counter. 404 → 0. Failure after retries → None. Never increments."""
    last = None
    for i in range(retries):
        try:
            url = API + urllib.parse.quote(key) + "?t=" + str(int(time.time() * 1000)) + "-" + str(i)
            req = urllib.request.Request(url, headers={"User-Agent": "byevents-archive/1.0", "Origin": "https://byhd1.github.io", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                j = json.loads(r.read().decode("utf-8", "replace"))
                return int(j.get("value", 0) or 0)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 0
            last = e
        except Exception as e:  # noqa: BLE001
            last = e
        time.sleep(1.2 + i * 1.0)
    if os.environ.get("P12_ARCHIVE_DEBUG"):
        print(f"[archive] get {key} failed: {last}", file=sys.stderr)
    return None


def _archive_paths(root: Path | None = None):
    root = Path(root or ROOT)
    return root / "docs" / "pageviews-history.json", root / "site" / "pageviews-history.json"


def load_archive(root: Path | None = None) -> dict:
    docs_p, site_p = _archive_paths(root)
    for p in (docs_p, site_p):
        try:
            a = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(a, dict) and a.get("schema") == SCHEMA:
                return a
        except Exception:  # noqa: BLE001
            pass
    return {"schema": SCHEMA, "started": START, "timezone": "Europe/Minsk (UTC+3)", "retention": RETENTION,
            "updated_at": None, "totals": {"pv": 0, "uv": 0}, "days": [], "snapshots": []}


def _write_archive(a: dict, root: Path | None = None) -> None:
    docs_p, site_p = _archive_paths(root)
    payload = json.dumps(a, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    for p in (docs_p, site_p):
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".json.tmp")
        tmp.write_bytes(payload)
        tmp.replace(p)


def _candidate_cities(root: Path) -> list[str]:
    """Cities worth polling for geo counters: current built events' cities + previous archive's cities + other."""
    ids: set[str] = {"other"}
    for p in (root / "site" / "index.html", root / "docs" / "index.html"):
        try:
            h = p.read_text(encoding="utf-8")
            m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
            if m:
                for e in json.loads(m.group(1)):
                    ids.add(city_info((e.get("c") or "").strip())["id"])
        except Exception:  # noqa: BLE001
            pass
    a = load_archive(root)
    for c in (a.get("geo") or {}).get("cities", []):
        if c.get("id"):
            ids.add(c["id"])
    return sorted(ids)


def _merge_geo(a: dict, city_tot: dict[str, int | None], region_tot: dict[str, int | None], day: str, now_iso: str,
               city_free: dict[str, int | None] | None = None, city_paid: dict[str, int | None] | None = None,
               region_free: dict[str, int | None] | None = None, region_paid: dict[str, int | None] | None = None) -> bool:
    """Add a geo snapshot (cumulative city/region totals + P19 free/paid split), rebuild daily increments; never prune old days/snapshots.

    P19: free/paid counters start 2026-12-20; historical days have no split fields (dashboard counts them as unsplit).
    Old callers passing only totals keep working (no split fields -> unsplit)."""
    old = a.get("geo") if isinstance(a.get("geo"), dict) else {}
    snaps = old.get("snapshots") if isinstance(old.get("snapshots"), list) else []
    got = {k: v for k, v in city_tot.items() if v is not None}
    got_r = {k: v for k, v in region_tot.items() if v is not None}
    if not got and not got_r:
        return False
    got_cf = {k: int(v) for k, v in (city_free or {}).items() if v is not None}
    got_cp = {k: int(v) for k, v in (city_paid or {}).items() if v is not None}
    got_rf = {k: int(v) for k, v in (region_free or {}).items() if v is not None}
    got_rp = {k: int(v) for k, v in (region_paid or {}).items() if v is not None}
    split_keys = ("cities_free", "cities_paid", "regions_free", "regions_paid")
    # merge: latest fetched overrides only keys fetched; keep previous known values for missed keys
    prev_last = snaps[-1] if snaps else {"cities": {}, "regions": {}}
    cur_c = dict(prev_last.get("cities") or {})
    cur_r = dict(prev_last.get("regions") or {})
    cur_c.update({k: int(v) for k, v in got.items()})
    cur_r.update({k: int(v) for k, v in got_r.items()})
    snap = {"ts": now_iso, "day": day, "cities": cur_c, "regions": cur_r}
    # P19：免费/收费累计（从 2026-12-20 开始；只对 total>0 的 geo 抓取，未抓到则沿用上次）
    prev_has_split = any(k in prev_last for k in split_keys) or bool(snaps and any(any(k in s for k in split_keys) for s in snaps))
    cur_cf = dict(prev_last.get("cities_free") or {}); cur_cp = dict(prev_last.get("cities_paid") or {})
    cur_rf = dict(prev_last.get("regions_free") or {}); cur_rp = dict(prev_last.get("regions_paid") or {})
    cur_cf.update(got_cf); cur_cp.update(got_cp); cur_rf.update(got_rf); cur_rp.update(got_rp)
    has_split_now = prev_has_split or bool(got_cf or got_cp or got_rf or got_rp)
    if has_split_now:
        snap["cities_free"] = cur_cf; snap["cities_paid"] = cur_cp
        snap["regions_free"] = cur_rf; snap["regions_paid"] = cur_rp
    # avoid duplicate same-timestamp snapshots
    if not snaps or snaps[-1].get("ts") != now_iso:
        snaps.append(snap)
    # rebuild daily increments from snapshots (last snapshot of each day vs previous day's last)
    first_day = a.get("started") or START
    all_dates = _date_range(first_day, day)
    by_day = {}
    for s in snaps:
        d = s.get("day") or (s.get("ts") or "")[:10]
        if d:
            by_day[d] = s
    days = []
    prev_c: dict[str, int] = {}
    prev_r: dict[str, int] = {}
    prev_cf: dict[str, int] = {}; prev_cp: dict[str, int] = {}
    prev_rf: dict[str, int] = {}; prev_rp: dict[str, int] = {}
    split_from = None
    for d in all_dates:
        s = by_day.get(d)
        if not s:
            days.append({"date": d, "cities": {}, "regions": {}})
            continue
        c_tot = s.get("cities") or {}
        r_tot = s.get("regions") or {}
        dc = {k: max(0, int(v) - int(prev_c.get(k, 0))) for k, v in c_tot.items() if int(v) > int(prev_c.get(k, 0))}
        dr = {k: max(0, int(v) - int(prev_r.get(k, 0))) for k, v in r_tot.items() if int(v) > int(prev_r.get(k, 0))}
        day_rec = {"date": d, "cities": dc, "regions": dr}
        if any(k in s for k in split_keys):
            scf = s.get("cities_free") or {}; scp = s.get("cities_paid") or {}
            srf = s.get("regions_free") or {}; srp = s.get("regions_paid") or {}
            dcf = {k: max(0, int(v) - int(prev_cf.get(k, 0))) for k, v in scf.items() if int(v) > int(prev_cf.get(k, 0))}
            dcp = {k: max(0, int(v) - int(prev_cp.get(k, 0))) for k, v in scp.items() if int(v) > int(prev_cp.get(k, 0))}
            drf = {k: max(0, int(v) - int(prev_rf.get(k, 0))) for k, v in srf.items() if int(v) > int(prev_rf.get(k, 0))}
            drp = {k: max(0, int(v) - int(prev_rp.get(k, 0))) for k, v in srp.items() if int(v) > int(prev_rp.get(k, 0))}
            day_rec.update({"split": True, "cities_free": dcf, "cities_paid": dcp, "regions_free": drf, "regions_paid": drp})
            prev_cf = {k: int(v) for k, v in scf.items()}; prev_cp = {k: int(v) for k, v in scp.items()}
            prev_rf = {k: int(v) for k, v in srf.items()}; prev_rp = {k: int(v) for k, v in srp.items()}
            if split_from is None:
                split_from = d
        days.append(day_rec)
        prev_c = {k: int(v) for k, v in c_tot.items()}
        prev_r = {k: int(v) for k, v in r_tot.items()}
    # metadata for known/active cities (keep all ever-active so historical lookup resolves)
    meta_map = {}
    for c in (old.get("cities") or []):
        if c.get("id"):
            meta_map[c["id"]] = dict(c)
    for name, rec in CITIES.items():
        if rec["id"] not in meta_map:
            meta_map[rec["id"]] = {"id": rec["id"], "zh": rec["zh"], "ru": rec["ru"], "region": rec["region"]}
    if "other" not in meta_map:
        meta_map["other"] = {"id": "other", "zh": OTHER_CITY["zh"], "ru": OTHER_CITY["ru"], "region": "other"}
    cities_meta = []
    for cid, tot in sorted(cur_c.items(), key=lambda kv: (-kv[1], kv[0])):
        mm = meta_map.get(cid, {"id": cid, "zh": cid, "ru": cid, "region": "other"})
        cm = {**mm, "pv": int(tot)}
        if has_split_now:
            f = int(cur_cf.get(cid, 0)); p = int(cur_cp.get(cid, 0))
            cm.update({"free": f, "paid": p, "unsplit": max(0, int(tot) - f - p)})
        cities_meta.append(cm)
    regions_meta = []
    for r in REGIONS:
        if r["id"] in cur_r or r["id"] in ("minsk-city", "minsk", "other"):
            rm = {"id": r["id"], "zh": r["zh"], "ru": r["ru"], "en": r["en"], "pv": int(cur_r.get(r["id"], 0))}
            if has_split_now:
                f = int(cur_rf.get(r["id"], 0)); p = int(cur_rp.get(r["id"], 0))
                rm.update({"free": f, "paid": p, "unsplit": max(0, int(cur_r.get(r["id"], 0)) - f - p)})
            regions_meta.append(rm)
    # any extra region ids not in catalog
    for rid, tot in cur_r.items():
        if not any(x["id"] == rid for x in regions_meta):
            regions_meta.append({"id": rid, "zh": rid, "ru": rid, "en": rid, "pv": int(tot)})
    a["geo"] = {"updated_at": now_iso, "snapshots": snaps, "days": days, "cities": cities_meta, "regions": regions_meta,
                "split_from": split_from if has_split_now else (old.get("split_from") if old.get("split_from") else None),
                "split_note": "free/paid counters start 2026-12-20; earlier views are unsplit; unknown is_free also counts only total"}
    return True


def build_archive(root: Path | None = None, fetch=None, now: datetime | None = None,
                  max_fetch_days: int = 60, sleep_s: float = 0.34, fetch_geo: bool = True) -> tuple[dict, bool]:
    """Fetch counters & update archive. Returns (archive, ok). Never raises for network failures.

    - 保留所有旧 days / snapshots（无裁剪）。
    - 每次补齐缺失日期（最多 max_fetch_days 天/次；未来运行继续补）。
    - 最近 REFRESH_DAYS 天（含今天/昨天）每次都重新读取，捕获跨日后才稳定的最终值；
      更早的已存在日期不改（P49：此前只刷新 today/yesterday，导致 12-21 停在旧值）。
    - 每次成功运行追加一条快照（UTC 时间戳 + 累计/今日计数）。
    """
    get = fetch or _get
    now = now or _now()
    today = now.astimezone(TZ).strftime("%Y-%m-%d")
    a = load_archive(root)
    started = a.get("started") or START
    # 如果起始日晚于今天（理论上不会），以今天为准
    if started > today:
        started = today
    a["schema"] = SCHEMA
    a["started"] = started
    a["timezone"] = "Europe/Minsk (UTC+3)"
    a["retention"] = RETENTION
    old_days = {d.get("date"): d for d in a.get("days", []) if isinstance(d, dict) and d.get("date")}
    all_dates = _date_range(started, today)
    yesterday = (datetime.strptime(today, "%Y-%m-%d").date() - timedelta(days=1)).isoformat()
    recent_from = (datetime.strptime(today, "%Y-%m-%d").date() - timedelta(days=max(1, REFRESH_DAYS) - 1)).isoformat()
    need = [d for d in all_dates if d not in old_days or d in (today, yesterday) or d >= recent_from]
    need = need[-max_fetch_days:]
    vals: dict[str, dict] = {}
    ok_any = False
    views_since = a.get("views_since") or VIEWS_START
    a["views_since"] = views_since
    for d in need:
        pv = get("pv-" + d)
        uv = get("uv-" + d)
        rec = dict(old_days.get(d) or {"date": d, "pv": 0, "uv": 0})
        got = False
        if pv is not None:
            rec["pv"] = int(pv); got = True
        if uv is not None:
            rec["uv"] = int(uv); got = True
        # P33：页面打开（每次加载计 1 次，不做会话去重），独立 key v2-pv-YYYY-MM-DD。
        # 2026-12-21 之前的历史没有该口径；不伪造、不回填。
        if d >= views_since:
            v2 = get("v2-pv-" + d)
            if v2 is not None:
                rec["views"] = int(v2); got = True
        if got:
            rec["updated_at"] = _iso(now)
            vals[d] = rec
            ok_any = True
        if sleep_s:
            time.sleep(sleep_s)
    # 读累计值（失败时回退：PV=日合计；UV=max(日合计, 已存)）
    pv_total = get("pv-total")
    uv_total = get("uv-total")
    if sleep_s:
        time.sleep(sleep_s)
    pv_today = get("pv-" + today) if (today not in vals or "pv" not in vals[today]) else vals[today]["pv"]
    uv_today = get("uv-" + today) if (today not in vals or "uv" not in vals[today]) else vals[today]["uv"]
    if pv_total is None and not ok_any and not old_days:
        return a, False  # 没取到任何数据，且没有旧档案
    # 全部读取失败（网络/服务不可用）→ 保持旧档案原样，不追加快照、不动 updated_at
    if not ok_any and pv_total is None and uv_total is None and pv_today is None and uv_today is None:
        return a, False
    # P13 地理：读取各州/城市累计浏览计数（仅候选城市 + 全部州 + other；不读不存在的键→0）
    geo_city: dict[str, int | None] = {}
    geo_region: dict[str, int | None] = {}
    geo_city_free: dict[str, int | None] = {}; geo_city_paid: dict[str, int | None] = {}
    geo_region_free: dict[str, int | None] = {}; geo_region_paid: dict[str, int | None] = {}
    if fetch_geo:
        try:
            cands = _candidate_cities(Path(root or ROOT))
        except Exception:  # noqa: BLE001
            cands = ["other"]
        for cid in cands:
            _cv = get("g-c-" + cid)
            geo_city[cid] = _cv
            if sleep_s:
                time.sleep(sleep_s)
            # P19：只对累计>0 的城市读免费/收费；0 则天然为 0（不发多余请求）
            if _cv is not None and _cv > 0:
                geo_city_free[cid] = get("g-cf-" + cid)
                if sleep_s:
                    time.sleep(sleep_s)
                geo_city_paid[cid] = get("g-cp-" + cid)
                if sleep_s:
                    time.sleep(sleep_s)
        for r in REGIONS:
            _rv = get("g-r-" + r["id"])
            geo_region[r["id"]] = _rv
            if sleep_s:
                time.sleep(sleep_s)
            if _rv is not None and _rv > 0:
                geo_region_free[r["id"]] = get("g-rf-" + r["id"])
                if sleep_s:
                    time.sleep(sleep_s)
                geo_region_paid[r["id"]] = get("g-rp-" + r["id"])
                if sleep_s:
                    time.sleep(sleep_s)
        # other region may be included already; ensure key
        if "other" not in geo_region:
            geo_region["other"] = get("g-r-other")
            if sleep_s:
                time.sleep(sleep_s)
            if geo_region["other"] is not None and geo_region["other"] > 0:
                geo_region_free["other"] = get("g-rf-other")
                if sleep_s:
                    time.sleep(sleep_s)
                geo_region_paid["other"] = get("g-rp-other")
                if sleep_s:
                    time.sleep(sleep_s)
    # merge: 旧日期全部保留；新取到的覆盖同日期（近 REFRESH_DAYS 天 + 缺失日期刷新）
    for d, rec in vals.items():
        old_days[d] = rec
    days = [old_days[d] for d in sorted(old_days) if d]
    # 合计
    sum_pv = sum(int(x.get("pv", 0) or 0) for x in days)
    # P33：原始 pv-total 与逐日会话合计会漂移；不再直接信任它做累计浏览。
    # 主口径改为「逐日值相加」；原始值保留在 metrics.integrity 供自检。
    prev_totals = a.get("totals") or {}
    raw_pv_total = pv_total
    raw_uv_total = uv_total
    pv_total = sum_pv
    max_uv_day = max([int(x.get("uv", 0) or 0) for x in days] + [0])
    uv_candidates = [int(v) for v in (raw_uv_total, prev_totals.get("uv"), max_uv_day) if v is not None]
    uv_total = max(uv_candidates or [0])
    if pv_today is None:
        pv_today = next((int(x.get("pv", 0) or 0) for x in days if x.get("date") == today), 0)
    if uv_today is None:
        uv_today = next((int(x.get("uv", 0) or 0) for x in days if x.get("date") == today), 0)
    views_days = [x for x in days if x.get("date", "") >= views_since and isinstance(x.get("views"), (int, float))]
    sum_views = sum(int(x.get("views", 0) or 0) for x in views_days)
    tday = next((x for x in days if x.get("date") == today), None)
    views_today = int(tday.get("views")) if tday is not None and isinstance(tday.get("views"), (int, float)) else None
    a["days"] = days
    a["totals"] = {"pv": int(pv_total), "uv": int(uv_total), "pv_today": int(pv_today), "uv_today": int(uv_today),
                   "views": int(sum_views), "views_today": views_today, "views_since": views_since,
                   "raw_pv_total": (int(raw_pv_total) if raw_pv_total is not None else None),
                   "raw_uv_total": (int(raw_uv_total) if raw_uv_total is not None else None)}
    a["metrics"] = {
        "version": METRICS_VERSION,
        "views_since": views_since,
        "views_key": "v2-pv-YYYY-MM-DD",
        "definitions": {
            "pv": "legacy session views: one per tab per Minsk day; retained for history only",
            "views": "page opens: one per successful visible page load (v2-pv-YYYY-MM-DD); since views_since",
            "uv": "approx unique browsers per day (localStorage day key)",
        },
        "integrity": {
            "pv_days_sum": int(sum_pv),
            "pv_total_raw": (int(raw_pv_total) if raw_pv_total is not None else None),
            "pv_gap": (int(sum_pv - raw_pv_total) if raw_pv_total is not None else None),
            "uv_max_day": int(max_uv_day),
            "uv_total_raw": (int(raw_uv_total) if raw_uv_total is not None else None),
            "uv_total_used": int(uv_total),
            "views_days_sum": int(sum_views),
            "views_known_days": len(views_days),
        },
    }
    a["updated_at"] = _iso(now)
    a["coverage"] = {"first": days[0]["date"] if days else started, "last": days[-1]["date"] if days else today,
                     "days": len(days), "span_days": (datetime.strptime(today, "%Y-%m-%d").date() - datetime.strptime(started, "%Y-%m-%d").date()).days + 1}
    # 追加快照（不裁剪；>=1 年可追溯；每小时一条）
    snaps = a.get("snapshots")
    if not isinstance(snaps, list):
        snaps = []
    snaps.append({"ts": _iso(now), "pv_total": int(pv_total), "uv_total": int(uv_total),
                  "pv_today": int(pv_today), "uv_today": int(uv_today),
                  "views_total": int(sum_views), "views_today": views_today})
    a["snapshots"] = snaps
    if fetch_geo:
        try:
            _merge_geo(a, geo_city, geo_region, today, _iso(now),
                       city_free=geo_city_free, city_paid=geo_city_paid,
                       region_free=geo_region_free, region_paid=geo_region_paid)
        except Exception as e:  # noqa: BLE001
            if os.environ.get("P12_ARCHIVE_DEBUG"):
                print(f"[archive] geo merge failed: {e}", file=sys.stderr)
    _write_archive(a, root)
    return a, True


def update_archive(root: Path | None = None, verbose: bool = True) -> bool:
    try:
        a, ok = build_archive(root)
    except Exception as e:  # noqa: BLE001
        print(f"[archive] WARN 归档更新失败（不影响活动构建）: {e}")
        return False
    if verbose:
        tot = a.get("totals") or {}
        cov = a.get("coverage") or {}
        print(f"[archive] {'OK' if ok else 'FAIL'} 历史 {cov.get('days', 0)} 天（{cov.get('first', '?')} → {cov.get('last', '?')}）· 累计 PV {tot.get('pv', 0)} / UV {tot.get('uv', 0)} · 快照 {len(a.get('snapshots', []))} 条")
    return ok


if __name__ == "__main__":
    sys.exit(0 if update_archive() else 1)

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
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NS = "byhd1-e-calendar"
API = "https://abacus.jasoncameron.dev/get/" + NS + "/"
START = "2026-12-19"
TZ = timezone(timedelta(hours=3))  # 明斯克 UTC+3（无夏令时）
SCHEMA = 1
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


def build_archive(root: Path | None = None, fetch=None, now: datetime | None = None,
                  max_fetch_days: int = 60, sleep_s: float = 0.12) -> tuple[dict, bool]:
    """Fetch counters & update archive. Returns (archive, ok). Never raises for network failures.

    - 保留所有旧 days / snapshots（无裁剪）。
    - 每次补齐缺失日期（最多 max_fetch_days 天/次；未来运行继续补）。
    - 今天/昨天总是刷新（捕获今天最终值）；其它已存在日期不改。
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
    need = [d for d in all_dates if d not in old_days or d in (today, yesterday)]
    need = need[-max_fetch_days:]
    vals: dict[str, dict] = {}
    ok_any = False
    for d in need:
        pv = get("pv-" + d)
        uv = get("uv-" + d)
        if pv is not None and uv is not None:
            vals[d] = {"date": d, "pv": int(pv), "uv": int(uv), "updated_at": _iso(now)}
            ok_any = True
        if sleep_s:
            time.sleep(sleep_s)
    # 读累计值（失败时回退：PV=日合计；UV=max(日合计, 已存)）
    pv_total = get("pv-total")
    uv_total = get("uv-total")
    if sleep_s:
        time.sleep(sleep_s)
    pv_today = get("pv-" + today) if today not in vals else vals[today]["pv"]
    uv_today = get("uv-" + today) if today not in vals else vals[today]["uv"]
    if pv_total is None and not ok_any and not old_days:
        return a, False  # 没取到任何数据，且没有旧档案
    # 全部读取失败（网络/服务不可用）→ 保持旧档案原样，不追加快照、不动 updated_at
    if not ok_any and pv_total is None and uv_total is None and pv_today is None and uv_today is None:
        return a, False
    # merge: 旧日期全部保留；新取到的覆盖同日期（仅 today/yesterday 刷新）
    for d, rec in vals.items():
        old_days[d] = rec
    days = [old_days[d] for d in sorted(old_days) if d]
    # 合计
    sum_pv = sum(int(x.get("pv", 0) or 0) for x in days)
    if pv_total is None:
        pv_total = sum_pv
    if uv_total is None:
        uv_total = int((a.get("totals") or {}).get("uv", 0) or 0)
    if pv_today is None:
        pv_today = next((int(x.get("pv", 0) or 0) for x in days if x.get("date") == today), 0)
    if uv_today is None:
        uv_today = next((int(x.get("uv", 0) or 0) for x in days if x.get("date") == today), 0)
    a["days"] = days
    a["totals"] = {"pv": int(pv_total), "uv": int(uv_total), "pv_today": int(pv_today), "uv_today": int(uv_today)}
    a["updated_at"] = _iso(now)
    a["coverage"] = {"first": days[0]["date"] if days else started, "last": days[-1]["date"] if days else today,
                     "days": len(days), "span_days": (datetime.strptime(today, "%Y-%m-%d").date() - datetime.strptime(started, "%Y-%m-%d").date()).days + 1}
    # 追加快照（不裁剪；>=1 年可追溯；每小时一条）
    snaps = a.get("snapshots")
    if not isinstance(snaps, list):
        snaps = []
    snaps.append({"ts": _iso(now), "pv_total": int(pv_total), "uv_total": int(uv_total),
                  "pv_today": int(pv_today), "uv_today": int(uv_today)})
    a["snapshots"] = snaps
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

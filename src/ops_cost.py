# -*- coding: utf-8 -*-
"""P14 运营成本账本（活动网站每日维护成本）。

写入 `docs/ops-costs.json`（并复制到 site/）；由 `run.py all`（每小时自动更新）在末尾调用：
- DeepSeek 翻译：读取 `src.translate.USAGE`（本次运行真实 token 用量），按官方 Flash 峰/谷单价折算 USD → CNY；
- GitHub Actions：从公开 API 取 hourly 更新 workflow 的运行次数/分钟（public 仓库免费，成本 ¥0；分钟数仅作资源用量统计）；
- GitHub Pages、Abacus 计数、域名：均 ¥0（免费档）；
- 保留全部每日记录，不自动删除（与浏览量归档一样 ≥1 年、Git 历史可追溯）；
- 2026-12-19 的翻译成本当时未记录 usage，用翻译缓存增量（1,949 条）估算并明确标注 estimated；2026-12-20 起为真实 token 用量。
不含：AI 改版/对话等一次性开发费用、人工维护时间（页面上注明）。
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = 1
LEDGER_START = "2026-12-19"
ACTUAL_START = "2026-12-20"
TZ = timezone(timedelta(hours=3))
FX_USD_CNY = 7.2
DAILY_BUDGET_CNY = float(os.environ.get("OPS_DAILY_BUDGET_CNY", "10"))
MONTHLY_BUDGET_CNY = float(os.environ.get("OPS_MONTHLY_BUDGET_CNY", "300"))
WARN_RATIO = 0.8
REPO = "byhd1/e"
WORKFLOW_NAME = "更新白俄罗斯活动日历"
# DeepSeek 官方现价（2026-12 官方页；Flash：cache hit / cache miss / output，USD / 1M tokens，off-peak）
PRICES_USD_PER_MTOK = {"cache_hit": 0.003, "cache_miss": 0.15, "output": 0.60}
PEAK_MULTIPLIER = 2.0
# 官方峰时：UTC 周一至周五 01:00–04:00、06:00–10:00（中国节假日除外；这里不处理节假日）
PEAK_WINDOWS_UTC = ((1, 4), (6, 10))
ESTIMATE_DEC19 = {
    "cache_new_entries": 1949, "avg_chars": 46.8,
    "assumed_output_tokens": 32576, "assumed_input_tokens": 42000,
    "cost_usd": 0.035, "cost_cny": 0.25,
    "note": "2026-12-19 未记录 usage：按当天翻译缓存新增 1,949 条 × 平均 46.8 字折算；实际以 DeepSeek 平台账单为准",
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime | None = None) -> str:
    return (dt or _now()).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _minsk(dt: datetime) -> datetime:
    return dt.astimezone(TZ)


def _today(now: datetime | None = None) -> str:
    return _minsk(now or _now()).strftime("%Y-%m-%d")


def _date_range(start: str, end: str) -> list[str]:
    d = datetime.strptime(start, "%Y-%m-%d").date(); e = datetime.strptime(end, "%Y-%m-%d").date()
    out = []
    while d <= e:
        out.append(d.isoformat()); d += timedelta(days=1)
    return out


def is_peak(dt: datetime) -> bool:
    u = dt.astimezone(timezone.utc)
    if u.weekday() >= 5:  # Sat/Sun 全谷时
        return False
    for a, b in PEAK_WINDOWS_UTC:
        if a <= u.hour < b:
            return True
    return False


def price_usage(usage: dict, at: datetime | None = None) -> dict:
    """按官方 Flash 价折算一次/一段用量的 USD & CNY（峰时 ×2）。"""
    u = usage or {}
    hit = int(u.get("prompt_cache_hit_tokens") or 0)
    miss = int(u.get("prompt_cache_miss_tokens") or 0)
    prompt = int(u.get("prompt_tokens") or 0)
    if hit + miss <= 0 and prompt > 0:
        miss = prompt  # 无 cache 细分时按未命中计（偏保守）
    out = int(u.get("completion_tokens") or 0)
    mult = PEAK_MULTIPLIER if is_peak(at or _now()) else 1.0
    usd = (hit * PRICES_USD_PER_MTOK["cache_hit"] + miss * PRICES_USD_PER_MTOK["cache_miss"] + out * PRICES_USD_PER_MTOK["output"]) / 1_000_000.0 * mult
    return {"cost_usd": round(usd, 6), "cost_cny": round(usd * FX_USD_CNY, 4), "multiplier": mult}


def _paths(root: Path | None = None):
    root = Path(root or ROOT)
    return root / "docs" / "ops-costs.json", root / "site" / "ops-costs.json"


def load_ledger(root: Path | None = None) -> dict:
    docs_p, site_p = _paths(root)
    for p in (docs_p, site_p):
        try:
            a = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(a, dict) and a.get("schema") == SCHEMA:
                return a
        except Exception:  # noqa: BLE001
            pass
    return {"schema": SCHEMA, "created_at": _iso(), "started": LEDGER_START, "unit": "CNY",
            "fx_usd_cny": FX_USD_CNY, "prices_usd_per_mtok": dict(PRICES_USD_PER_MTOK),
            "peak_multiplier": PEAK_MULTIPLIER, "days": [], "snapshots": []}


def _write_ledger(a: dict, root: Path | None = None) -> None:
    docs_p, site_p = _paths(root)
    raw = json.dumps(a, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    for p in (docs_p, site_p):
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".json.tmp"); tmp.write_bytes(raw); tmp.replace(p)


def _blank_day(date: str, estimated: bool = False) -> dict:
    return {
        "date": date, "estimated": estimated,
        "deepseek": {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
                     "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 0, "total_tokens": 0,
                     "cost_usd": 0.0, "cost_cny": 0.0, "basis": "estimate_cache_growth" if estimated else "actual_usage"},
        "actions": {"runs": 0, "minutes": 0.0, "success": 0, "failed": 0, "cancelled": 0, "cost_cny": 0.0, "plan": "public-free"},
        "hosting": {"github_pages_cny": 0.0, "abacus_cny": 0.0, "domain_cny": 0.0},
        "total_cny": 0.0,
    }


def budget_status(ledger: dict | None = None, now: datetime | None = None) -> dict:
    """标准档预算状态：默认 ¥10/天、¥300/月；到 80% 提醒，到 100% 停可选 LLM/OCR。"""
    now = now or _now()
    a = ledger if ledger is not None else load_ledger()
    b = a.get("budget") or {}
    daily = float(b.get("daily_cny", DAILY_BUDGET_CNY)); monthly = float(b.get("monthly_cny", MONTHLY_BUDGET_CNY)); warn = float(b.get("warn_ratio", WARN_RATIO))
    today = _today(now); month = today[:7]
    days = a.get("days") or []
    spent_today = round(sum(float(d.get("total_cny") or 0) for d in days if d.get("date") == today), 4)
    spent_month = round(sum(float(d.get("total_cny") or 0) for d in days if str(d.get("date", "")).startswith(month)), 4)
    left_today = round(max(0.0, daily - spent_today), 4); left_month = round(max(0.0, monthly - spent_month), 4)
    pct_today = round(spent_today / daily * 100, 1) if daily else 0.0
    return {"daily_budget_cny": daily, "monthly_budget_cny": monthly, "warn_ratio": warn,
            "today": today, "spent_today_cny": spent_today, "left_today_cny": left_today, "pct_today": pct_today,
            "spent_month_cny": spent_month, "left_month_cny": left_month, "pct_month": round(spent_month / monthly * 100, 1) if monthly else 0.0,
            "warn": spent_today >= daily * warn or spent_month >= monthly * warn,
            "over_cap": spent_today >= daily or spent_month >= monthly,
            "optional_llm_allowed": spent_today < daily and spent_month < monthly,
            "core_allowed": True}


def _recalc(day: dict) -> None:
    ds = float((day.get("deepseek") or {}).get("cost_cny") or 0.0)
    ac = float((day.get("actions") or {}).get("cost_cny") or 0.0)
    hs = day.get("hosting") or {}
    ht = float(hs.get("github_pages_cny") or 0) + float(hs.get("abacus_cny") or 0) + float(hs.get("domain_cny") or 0)
    day["total_cny"] = round(ds + ac + ht, 4)


def fetch_actions_by_day(now: datetime | None = None, timeout: float = 20.0) -> dict:
    """公开 GitHub API 取 hourly 更新 workflow 的运行次数/分钟（public 仓库，成本 ¥0）。失败返回 {}。"""
    now = now or _now()
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/actions/runs?per_page=100",
                                     headers={"User-Agent": "byevents-cost-ledger/1.0", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            runs = (json.loads(r.read().decode("utf-8", "replace")).get("workflow_runs") or [])
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    for run in runs:
        if (run.get("name") or "") != WORKFLOW_NAME:
            continue
        try:
            c = datetime.strptime(run["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            u = datetime.strptime(run.get("updated_at") or run["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except Exception:  # noqa: BLE001
            continue
        if run.get("status") in ("in_progress", "queued"):
            u = max(u, now)
        mins = max(0.0, (u - c).total_seconds() / 60.0)
        d = _minsk(c).strftime("%Y-%m-%d")
        rec = out.setdefault(d, {"runs": 0, "minutes": 0.0, "success": 0, "failed": 0, "cancelled": 0})
        rec["runs"] += 1; rec["minutes"] += mins
        con = run.get("conclusion")
        if con == "success": rec["success"] += 1
        elif con == "cancelled": rec["cancelled"] += 1
        elif con in ("failure", "timed_out"): rec["failed"] += 1
    return out


def update_costs(root: Path | None = None, usage: dict | None = None, now: datetime | None = None,
                 fetch_actions: bool = True, verbose: bool = True) -> dict:
    """合并本次 DeepSeek usage 与 Actions 用量到账本；保留全部历史（不裁剪），追加时间快照。"""
    now = now or _now()
    today = _today(now)
    a = load_ledger(root)
    if not isinstance(a.get("budget"), dict):
        a["budget"] = {"daily_cny": DAILY_BUDGET_CNY, "monthly_cny": MONTHLY_BUDGET_CNY, "warn_ratio": WARN_RATIO,
                       "currency": "CNY", "note": "标准档：¥10/天、¥300/月上限；80% 提醒；100% 停可选 LLM/OCR，核心抓取/翻译/归档不停"}
    days = {d["date"]: d for d in (a.get("days") or []) if isinstance(d, dict) and d.get("date")}
    # ensure all dates from 2026-12-19 to today exist（旧日期不删除）
    for d in _date_range(LEDGER_START, today):
        if d not in days:
            est = d == "2026-12-19"
            days[d] = _blank_day(d, estimated=est)
            if est:
                ds = days[d]["deepseek"]; ds.update({"cost_usd": ESTIMATE_DEC19["cost_usd"], "cost_cny": ESTIMATE_DEC19["cost_cny"],
                                                      "basis": "estimate_cache_growth_1949", "estimate": ESTIMATE_DEC19})
    # DeepSeek usage（真实用量；修正 tr.used 不统计 DeepSeek 的问题）
    u = usage or {}
    if u and int(u.get("calls") or 0) > 0 and today >= ACTUAL_START:
        pr = price_usage(u, now)
        ds = days[today]["deepseek"]
        ds["calls"] = int(ds.get("calls") or 0) + int(u.get("calls") or 0)
        for k in ("prompt_tokens", "completion_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "total_tokens"):
            ds[k] = int(ds.get(k) or 0) + int(u.get(k) or 0)
        ds["cost_usd"] = round(float(ds.get("cost_usd") or 0.0) + pr["cost_usd"], 6)
        ds["cost_cny"] = round(float(ds.get("cost_cny") or 0.0) + pr["cost_cny"], 4)
        ds["basis"] = "actual_usage"
    # Actions 用量（只覆盖 API 返回的日期；失败则保持旧值）
    if fetch_actions:
        acts = fetch_actions_by_day(now)
        for d, rec in acts.items():
            if d not in days:
                if d < LEDGER_START:
                    continue
                days[d] = _blank_day(d, estimated=(d == "2026-12-19"))
                if d == "2026-12-19":
                    ds = days[d]["deepseek"]; ds.update({"cost_usd": ESTIMATE_DEC19["cost_usd"], "cost_cny": ESTIMATE_DEC19["cost_cny"], "basis": "estimate_cache_growth_1949", "estimate": ESTIMATE_DEC19})
            days[d]["actions"] = {"runs": rec["runs"], "minutes": round(rec["minutes"], 1), "success": rec["success"], "failed": rec["failed"], "cancelled": rec["cancelled"], "cost_cny": 0.0, "plan": "public-free"}
    for d, day in days.items():
        if d == "2026-12-19" and day["deepseek"].get("cost_cny", 0) > 0 and day["deepseek"].get("basis") == "actual_usage":
            day["estimated"] = False
        _recalc(day)
    a["days"] = [days[d] for d in sorted(days)]
    a["started"] = min(LEDGER_START, a.get("started") or LEDGER_START)
    a["updated_at"] = _iso(now)
    a["unit"] = "CNY"; a["fx_usd_cny"] = FX_USD_CNY
    a["prices_usd_per_mtok"] = dict(PRICES_USD_PER_MTOK); a["peak_multiplier"] = PEAK_MULTIPLIER
    a["assumptions"] = {
        "deepseek": "模型 deepseek-chat（沿用配置；按官方 Flash 现价估算）；峰时 UTC 周一至周五 01–04、06–10 翻倍；汇率为 $1=¥7.2；实际以 DeepSeek 平台账单为准",
        "github": "公开仓库 GitHub Pages + 标准 Actions runner 免费；private 才会产生费用（当前不适用）",
        "abacus": "免费 unlisted 计数，无 SLA", "domain": "使用 byhd1.github.io 子路径，无域名费",
        "excluded": "不含 AI 改版/对话等一次性开发费用与人工维护时间；不含自定义域名（未购买）",
        "actual_start": ACTUAL_START, "estimate_dec19": ESTIMATE_DEC19,
    }
    snaps = a.get("snapshots") if isinstance(a.get("snapshots"), list) else []
    t = days.get(today) or {}
    snap = {"ts": _iso(now), "date": today, "deepseek_cny": round(float((t.get("deepseek") or {}).get("cost_cny") or 0.0), 4),
            "actions_minutes": round(float((t.get("actions") or {}).get("minutes") or 0.0), 1),
            "total_cny": round(float(t.get("total_cny") or 0.0), 4)}
    if not snaps or snaps[-1].get("ts") != snap["ts"]:
        snaps.append(snap)
    a["snapshots"] = snaps
    tot = round(sum(float(d.get("total_cny") or 0.0) for d in a["days"]), 4)
    a["totals"] = {"days": len(a["days"]), "total_cny": tot, "avg_per_day_cny": round(tot / max(1, len(a["days"])), 4),
                   "deepseek_cny": round(sum(float((d.get("deepseek") or {}).get("cost_cny") or 0.0) for d in a["days"]), 4),
                   "actions_minutes": round(sum(float((d.get("actions") or {}).get("minutes") or 0.0) for d in a["days"]), 1)}
    a["budget_status"] = budget_status(a, now)
    _write_ledger(a, root)
    if verbose:
        print(f"[costs] 账本 {a['totals']['days']} 天 · 累计 ¥{a['totals']['total_cny']} · 今日 ¥{snap['total_cny']} · 今日 DeepSeek ¥{snap['deepseek_cny']} · Actions {snap['actions_minutes']} 分钟 · 快照 {len(a['snapshots'])}")
    return a


if __name__ == "__main__":
    update_costs()

# -*- coding: utf-8 -*-
"""P54 collector 的审计表（与 events/infos 主表分开，可整体重建）。

- collector_decisions: 每条 Telegram 帖子的最近一次 LLM/规则决议（按 source_id+external_id 缓存）；
- collector_runs: 每次采集运行一行，记录来源、候选、LLM 用量、新增/移除等，便于追溯与回归。
"""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS collector_decisions (
    source_id TEXT NOT NULL,
    external_id TEXT NOT NULL,
    url TEXT,
    content_hash TEXT,
    prompt_version TEXT DEFAULT '',
    rule_ok INTEGER DEFAULT 0,
    rule_category TEXT DEFAULT '',
    dates_json TEXT DEFAULT '[]',
    is_event INTEGER,
    category TEXT DEFAULT '',
    title TEXT DEFAULT '',
    date TEXT DEFAULT '',
    time TEXT DEFAULT '',
    city TEXT DEFAULT '',
    confidence REAL DEFAULT 0,
    reason TEXT DEFAULT '',
    model TEXT DEFAULT '',
    llm_used INTEGER DEFAULT 0,
    manual_protect INTEGER DEFAULT 0,
    decided_at TEXT DEFAULT '',
    last_seen TEXT DEFAULT '',
    PRIMARY KEY (source_id, external_id)
);
CREATE INDEX IF NOT EXISTS idx_cd_url ON collector_decisions(url);
CREATE TABLE IF NOT EXISTS collector_runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT,
    finished_at TEXT,
    ok INTEGER DEFAULT 1,
    dry_run INTEGER DEFAULT 0,
    sources INTEGER DEFAULT 0,
    sources_ok INTEGER DEFAULT 0,
    fetched INTEGER DEFAULT 0,
    candidates INTEGER DEFAULT 0,
    cache_hits INTEGER DEFAULT 0,
    llm_items INTEGER DEFAULT 0,
    llm_calls INTEGER DEFAULT 0,
    prompt_tokens INTEGER DEFAULT 0,
    completion_tokens INTEGER DEFAULT 0,
    total_tokens INTEGER DEFAULT 0,
    cost_cny REAL DEFAULT 0,
    accepted INTEGER DEFAULT 0,
    rejected INTEGER DEFAULT 0,
    manual_protected INTEGER DEFAULT 0,
    new_events INTEGER DEFAULT 0,
    removed_events INTEGER DEFAULT 0,
    info_new INTEGER DEFAULT 0,
    errors TEXT DEFAULT ''
);
"""


def ensure_schema(conn: sqlite3.Connection) -> None:
    """建表；兼容旧库（只新增，不动已有表）。"""
    conn.executescript(SCHEMA)


def usage_price(usage: dict, at=None) -> float:
    """把 gate 的 usage 折成人民币；复用 ops_cost 的峰谷定价。"""
    from .. import ops_cost
    if not usage or not int(usage.get("calls") or 0):
        return 0.0
    return float(ops_cost.price_usage(usage, at).get("cost_cny") or 0.0)

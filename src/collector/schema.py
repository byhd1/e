# -*- coding: utf-8 -*-
"""P61 collector v2 审计/缓存表。

保留 P54 的 `collector_decisions` / `collector_runs`（构建期和既有工具/测试仍读取），
新增三张 v2 表：
  - collector_posts      每次抓取到的原始帖（可追溯“为什么没抓到/抓错了”）；
  - collector_extractions 结构化抽取缓存（一条帖子 -> 0..N 个活动，含完整日程规格）；
  - collector_run_items  每次运行、每个来源的细项统计。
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
CREATE TABLE IF NOT EXISTS collector_posts (
    source_id TEXT NOT NULL,
    external_id TEXT NOT NULL,
    url TEXT DEFAULT '',
    posted_at TEXT DEFAULT '',
    content_hash TEXT DEFAULT '',
    text TEXT DEFAULT '',
    first_seen TEXT DEFAULT '',
    last_seen TEXT DEFAULT '',
    PRIMARY KEY (source_id, external_id)
);
CREATE INDEX IF NOT EXISTS idx_cp_posted ON collector_posts(posted_at);
CREATE TABLE IF NOT EXISTS collector_extractions (
    source_id TEXT NOT NULL,
    external_id TEXT NOT NULL,
    content_hash TEXT DEFAULT '',
    prompt_version TEXT DEFAULT '',
    model TEXT DEFAULT '',
    payload_json TEXT DEFAULT '{}',
    events_count INTEGER DEFAULT 0,
    decided_at TEXT DEFAULT '',
    last_seen TEXT DEFAULT '',
    PRIMARY KEY (source_id, external_id)
);
CREATE TABLE IF NOT EXISTS collector_run_items (
    run_id INTEGER,
    source_id TEXT,
    ok INTEGER DEFAULT 0,
    fetched INTEGER DEFAULT 0,
    candidates INTEGER DEFAULT 0,
    cache_hits INTEGER DEFAULT 0,
    llm_items INTEGER DEFAULT 0,
    llm_calls INTEGER DEFAULT 0,
    cost_cny REAL DEFAULT 0,
    events_found INTEGER DEFAULT 0,
    events_new INTEGER DEFAULT 0,
    events_removed INTEGER DEFAULT 0,
    events_uncovered_kept INTEGER DEFAULT 0,
    info_new INTEGER DEFAULT 0,
    error TEXT DEFAULT '',
    PRIMARY KEY (run_id, source_id)
);
"""
# `collector_runs` 老库没有的 v2 追加列（NULL/0 默认，不影响旧查询）。
_EXTRA_RUN_COLS = [
    ("raw_posts", "INTEGER DEFAULT 0"),
    ("events_found", "INTEGER DEFAULT 0"),
    ("events_updated", "INTEGER DEFAULT 0"),
    ("events_replaced", "INTEGER DEFAULT 0"),
    ("events_uncovered_kept", "INTEGER DEFAULT 0"),
    ("fallback_posts", "INTEGER DEFAULT 0"),
    ("warnings", "INTEGER DEFAULT 0"),
]
_EXTRA_DEC_COLS = [
    ("result_json", "TEXT DEFAULT ''"),
    ("events_count", "INTEGER DEFAULT 0"),
    ("warnings_json", "TEXT DEFAULT '[]'"),
]


def ensure_schema(conn: sqlite3.Connection) -> None:
    """建表；兼容旧库（只新增，不动已有表）。"""
    conn.executescript(SCHEMA)
    have = {r[1] for r in conn.execute("PRAGMA table_info(collector_runs)").fetchall()}
    for name, ddl in _EXTRA_RUN_COLS:
        if name not in have:
            try:
                conn.execute(f"ALTER TABLE collector_runs ADD COLUMN {name} {ddl}")
            except sqlite3.OperationalError:
                pass
    have_d = {r[1] for r in conn.execute("PRAGMA table_info(collector_decisions)").fetchall()}
    for name, ddl in _EXTRA_DEC_COLS:
        if name not in have_d:
            try:
                conn.execute(f"ALTER TABLE collector_decisions ADD COLUMN {name} {ddl}")
            except sqlite3.OperationalError:
                pass


def usage_price(usage: dict, at=None) -> float:
    """把 usage 折成人民币；复用 ops_cost 的峰谷定价。"""
    from .. import ops_cost
    if not usage or not int(usage.get("calls") or 0):
        return 0.0
    return float(ops_cost.price_usage(usage, at).get("cost_cny") or 0.0)

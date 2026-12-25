# -*- coding: utf-8 -*-
"""SQLite 存储 + 跨来源去重。"""
import json
import sqlite3
from contextlib import contextmanager

from . import util

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id           TEXT PRIMARY KEY,
    title        TEXT NOT NULL,
    description  TEXT,
    category     TEXT,
    city         TEXT,
    venue        TEXT,
    address      TEXT,
    date         TEXT NOT NULL,
    start_date   TEXT,
    end_date     TEXT,
    time         TEXT,
    price        TEXT,
    is_free      INTEGER,       -- 1=免费 0=收费 NULL=未标注
    url          TEXT,
    sources      TEXT,          -- 提供该活动的来源 id，逗号分隔
    source_name  TEXT,
    posted_at    TEXT,
    first_seen   TEXT,
    last_seen    TEXT
);
CREATE INDEX IF NOT EXISTS idx_events_date ON events(date);
CREATE INDEX IF NOT EXISTS idx_events_city ON events(city);

CREATE TABLE IF NOT EXISTS raw_items (
    source_id   TEXT,
    external_id TEXT,
    url         TEXT,
    posted_at   TEXT,
    fetched_at  TEXT,
    PRIMARY KEY (source_id, external_id)
);

CREATE TABLE IF NOT EXISTS infos (
    id          TEXT PRIMARY KEY,
    title       TEXT NOT NULL,
    description TEXT,
    category    TEXT,
    city        TEXT,
    source_id   TEXT,
    source_name TEXT,
    url         TEXT,
    posted_at   TEXT,
    first_seen  TEXT,
    last_seen   TEXT
);
CREATE INDEX IF NOT EXISTS idx_infos_posted ON infos(posted_at);

CREATE TABLE IF NOT EXISTS sources_meta (
    source_id  TEXT PRIMARY KEY,
    name       TEXT,
    type       TEXT,
    url        TEXT,
    last_run   TEXT,
    last_ok    INTEGER,
    last_error TEXT,
    fetched    INTEGER DEFAULT 0,
    kept       INTEGER DEFAULT 0,
    total      INTEGER DEFAULT 0
);
"""


class Store:
    def __init__(self, path=None):
        util.ensure_dirs()
        self.path = str(path or (util.DATA_DIR / "events.db"))
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        try:
            self.conn.execute("ALTER TABLE events ADD COLUMN start_date TEXT")
        except sqlite3.OperationalError:
            pass
        # 老库补字段（第一次升级时执行）
        try:
            self.conn.execute("ALTER TABLE events ADD COLUMN is_free INTEGER")
        except sqlite3.OperationalError:
            pass
        self.conn.commit()

    @contextmanager
    def tx(self):
        try:
            yield self.conn
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    # -------------------------------------------------------- 原始条目

    def raw_seen(self, source_id, external_id):
        cur = self.conn.execute(
            "SELECT 1 FROM raw_items WHERE source_id=? AND external_id=? LIMIT 1",
            (source_id, external_id))
        return cur.fetchone() is not None

    def mark_raw(self, source_id, external_id, url=None, posted_at=None):
        self.conn.execute(
            "INSERT OR IGNORE INTO raw_items(source_id, external_id, url, posted_at, fetched_at)"
            " VALUES (?,?,?,?,?)",
            (source_id, external_id, url, posted_at, util.iso_now()))

    # -------------------------------------------------------- 事件

    def event_id(self, ev):
        return util.sha1(
            util.norm_key(ev.get("title", ""))[:70],
            ev.get("date", ""),
            ev.get("time") or "",
            util.norm_key(ev.get("city") or ev.get("venue") or "")[:40],
        )[:20]

    def _find_near_dup(self, ev):
        """同一天、标题相同、但一方缺少时间的事件，视为同一活动。"""
        rows = self.conn.execute(
            "SELECT id,title,time FROM events WHERE date=? AND IFNULL(city,'')=?",
            (ev.get("date"), ev.get("city") or "")).fetchall()
        want = util.norm_key(ev.get("title", ""))[:70]
        if not want:
            return None
        for r in rows:
            if util.norm_key(r["title"])[:70] != want:
                continue
            if r["time"] == (ev.get("time") or "") or not r["time"] or not ev.get("time"):
                return r["id"]
        return None

    def _find_url_dup(self, ev):
        """同一 Telegram/来源帖子（URL 去掉 #场次后缀）在同一天、同一时间的事件。

        新采集器用 LLM 改写标题/分类后，同一帖旧事件在库里的标题可能与新标题
        完全不同，按标题的近重复检测抓不到，必须优先按来源 URL 归并，否则每条
        被重新判定的帖子都会多出一份重复活动。
        """
        base = (ev.get("url") or "").split("#")[0].rstrip("/")
        if not base:
            return None
        rows = self.conn.execute(
            "SELECT id,url,date,time FROM events WHERE url LIKE ?", (base + "%",)).fetchall()
        for r in rows:
            if (r["url"] or "").split("#")[0].rstrip("/") != base:
                continue
            if r["date"] != ev.get("date"):
                continue
            t1 = r["time"] or ""
            t2 = ev.get("time") or ""
            if t1 == t2 or not t1 or not t2:
                return r["id"]
        return None

    def _merge_into(self, eid, ev, source, replace=False):
        now = util.iso_now()
        cur = self.conn.execute("SELECT sources FROM events WHERE id=?", (eid,))
        row = cur.fetchone()
        old_sources = [s for s in ((row["sources"] or "").split(",") if row else []) if s]
        if source["id"] not in old_sources:
            old_sources.append(source["id"])
        merged = ",".join(old_sources)
        if replace:
            self.conn.execute(
                "UPDATE events SET last_seen=?, sources=?, title=?, category=COALESCE(NULLIF(?,''), category),"
                " description=COALESCE(NULLIF(description,''), ?),"
                " venue=COALESCE(NULLIF(venue,''), ?),"
                " address=COALESCE(NULLIF(address,''), ?),"
                " date=?, start_date=COALESCE(?, start_date), end_date=COALESCE(?, end_date),"
                " time=COALESCE(NULLIF(?,''), time),"
                " price=COALESCE(NULLIF(price,''), ?),"
                " is_free=COALESCE(is_free, ?),"
                " url=COALESCE(NULLIF(url,''), ?),"
                " city=COALESCE(NULLIF(city,''), ?)"
                " WHERE id=?",
                (now, merged, ev.get("title"), ev.get("category"), ev.get("description"),
                 ev.get("venue"), ev.get("address"), ev.get("date"), ev.get("start_date"),
                 ev.get("end_date"), ev.get("time"), ev.get("price"), ev.get("is_free"),
                 ev.get("url"), ev.get("city"), eid))
        else:
            self.conn.execute(
                "UPDATE events SET last_seen=?, sources=?,"
                " description=COALESCE(NULLIF(description,''), ?),"
                " venue=COALESCE(NULLIF(venue,''), ?),"
                " address=COALESCE(NULLIF(address,''), ?),"
                " start_date=COALESCE(start_date, ?),"
                " time=COALESCE(NULLIF(time,''), ?),"
                " price=COALESCE(NULLIF(price,''), ?),"
                " is_free=COALESCE(is_free, ?),"
                " url=COALESCE(NULLIF(url,''), ?),"
                " city=COALESCE(NULLIF(city,''), ?)"
                " WHERE id=?",
                (now, merged, ev.get("description"), ev.get("venue"),
                 ev.get("address"), ev.get("start_date"), ev.get("time"), ev.get("price"),
                 ev.get("is_free"),
                 ev.get("url"), ev.get("city"), eid))

    def upsert_event(self, ev, source):
        eid = self.event_id(ev)
        now = util.iso_now()
        row = self.conn.execute("SELECT id FROM events WHERE id=?", (eid,)).fetchone()
        if row:
            self._merge_into(eid, ev, source)
            return eid, False
        near = self._find_url_dup(ev)
        if near:
            self._merge_into(near, ev, source, replace=bool(ev.get("_llm_gate")))
            return near, False
        near = self._find_near_dup(ev)
        if near:
            self._merge_into(near, ev, source)
            return near, False
        self.conn.execute(
            "INSERT INTO events(id,title,description,category,city,venue,address,date,"
            "start_date,end_date,time,price,is_free,url,sources,source_name,posted_at,first_seen,last_seen)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (eid, ev["title"], ev.get("description"), ev.get("category"),
             ev.get("city"), ev.get("venue"), ev.get("address"), ev["date"],
             ev.get("start_date"), ev.get("end_date"), ev.get("time"), ev.get("price"),
             ev.get("is_free"), ev.get("url"),
             source["id"], source.get("name"), ev.get("posted_at"), now, now))
        return eid, True

    def apply_verified_details(self, eid, ev):
        """P10：详情页已核实的票价/说明/分类，覆盖旧值（列表页曾把条件免费误写成免费）。"""
        self.conn.execute(
            "UPDATE events SET last_seen=?, description=?,"
            " price=COALESCE(NULLIF(?,''), price), is_free=?,"
            " category=COALESCE(NULLIF(?,''), category) WHERE id=?",
            (util.iso_now(), ev.get("description") or "", ev.get("price"), ev.get("is_free"),
             ev.get("category"), eid))

    def list_events(self, from_date=None, to_date=None, limit=5000):
        q = "SELECT * FROM events WHERE 1=1"
        args = []
        if from_date:
            q += " AND (COALESCE(end_date, date) >= ?)"
            args.append(from_date)
        if to_date:
            q += " AND date <= ?"
            args.append(to_date)
        q += " ORDER BY date ASC, time ASC LIMIT ?"
        args.append(limit)
        return [dict(r) for r in self.conn.execute(q, args).fetchall()]

    def prune(self, past_days=90):
        """删除很久以前的旧活动，避免库无限增长。"""
        from datetime import timedelta
        cutoff = (util.now_minsk().date() - timedelta(days=past_days)).isoformat()
        cur = self.conn.execute(
            "DELETE FROM events WHERE COALESCE(end_date, date) < ?", (cutoff,))
        self.conn.execute(
            "DELETE FROM raw_items WHERE fetched_at < ?",
            ((util.now_minsk().date() - timedelta(days=max(30, past_days))).isoformat(),))
        info_cutoff = util.now_minsk().replace(hour=0, minute=0, second=0,
                                               microsecond=0).isoformat()
        self.conn.execute(
            "DELETE FROM infos WHERE posted_at < ? AND posted_at <> ''",
            ((util.now_minsk() - timedelta(days=730)).isoformat(),))
        return cur.rowcount

    # -------------------------------------------------------- 重要信息（法规/交规/封路/检查）
    def upsert_info(self, info, source):
        iid = util.sha1(util.norm_key(info.get("title", ""))[:70],
                        util.norm_key(info.get("description", ""))[:80])[:20]
        now = util.iso_now()
        row = self.conn.execute("SELECT id FROM infos WHERE id=?", (iid,)).fetchone()
        if row:
            self.conn.execute(
                "UPDATE infos SET last_seen=?, url=COALESCE(NULLIF(url,''), ?),"
                " posted_at=COALESCE(NULLIF(posted_at,''), ?) WHERE id=?",
                (now, info.get("url"), info.get("posted_at"), iid))
            return iid, False
        self.conn.execute(
            "INSERT INTO infos(id,title,description,category,city,source_id,"
            "source_name,url,posted_at,first_seen,last_seen)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (iid, info["title"], info.get("description"), info.get("category"),
             info.get("city"), source["id"], source.get("name"),
             info.get("url"), info.get("posted_at"), now, now))
        return iid, True

    def list_infos(self, limit=120):
        rows = self.conn.execute(
            "SELECT * FROM infos ORDER BY posted_at DESC, last_seen DESC LIMIT ?",
            (limit,)).fetchall()
        return [dict(r) for r in rows]

    def infos_by_urls(self, urls):
        """P9/P2：人工复核保留条目即使滑出最新 limit，也必须进入构建（按 URL 精确补回）。"""
        urls = [u for u in (urls or []) if u]
        if not urls:
            return []
        q = "SELECT * FROM infos WHERE url IN (%s)" % ",".join("?" * len(urls))
        return [dict(r) for r in self.conn.execute(q, urls).fetchall()]

    # -------------------------------------------------------- 来源状态

    def save_source_meta(self, source, ok, error=None, fetched=0, kept=0):
        total = self.conn.execute(
            "SELECT COUNT(*) c FROM events WHERE sources LIKE ?",
            (f"%{source['id']}%",)).fetchone()["c"]
        self.conn.execute(
            "INSERT INTO sources_meta(source_id,name,type,url,last_run,last_ok,last_error,"
            "fetched,kept,total) VALUES (?,?,?,?,?,?,?,?,?,?)"
            " ON CONFLICT(source_id) DO UPDATE SET"
            " name=excluded.name, type=excluded.type, url=excluded.url,"
            " last_run=excluded.last_run, last_ok=excluded.last_ok,"
            " last_error=excluded.last_error, fetched=excluded.fetched,"
            " kept=excluded.kept, total=excluded.total",
            (source["id"], source.get("name"), source.get("type"), source.get("url"),
             util.iso_now(), 1 if ok else 0, error, fetched, kept, total))

    def sources_meta(self):
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM sources_meta ORDER BY name").fetchall()]

    def stats(self):
        total = self.conn.execute("SELECT COUNT(*) c FROM events").fetchone()["c"]
        today = util.now_minsk().date().isoformat()
        upcoming = self.conn.execute(
            "SELECT COUNT(*) c FROM events WHERE COALESCE(end_date,date) >= ?",
            (today,)).fetchone()["c"]
        return {"total": total, "upcoming": upcoming}

    def close(self):
        self.conn.close()

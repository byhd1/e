# -*- coding: utf-8 -*-
"""把库里的活动渲染成一个可直接双击打开的可搜索静态网站。"""
import csv
import json
from datetime import datetime, timedelta

from . import util

CAT_LABELS = {
    "concert": "音乐会", "theater": "戏剧", "exhibition": "展览",
    "festival": "节庆", "fair": "集市", "cinema": "电影",
    "excursion": "导览", "masterclass": "课程/讲座", "kids": "亲子",
    "sport": "体育", "party": "派对", "standup": "脱口秀",
    "quiz": "问答", "show": "演出/秀", "meeting": "见面会", "other": "其他",
}
CAT_ORDER = ["concert", "theater", "exhibition", "festival", "fair", "cinema",
             "show", "standup", "party", "kids", "masterclass", "excursion",
             "sport", "quiz", "meeting", "other"]

WEEKDAY_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def _weekday_cn(date_str):
    try:
        d = datetime.strptime(date_str[:10], "%Y-%m-%d")
        return WEEKDAY_CN[d.weekday()]
    except ValueError:
        return ""


def _apply_filters(events, settings):
    """人工审核机制：按配置里的关键词/标题/来源黑名单过滤活动。"""
    filt = settings.get("filters") or {}
    block_kw = [str(k).lower() for k in (filt.get("block_keywords") or []) if k]
    block_titles = [str(k).lower() for k in (filt.get("block_titles") or []) if k]
    block_sources = {str(s) for s in (filt.get("block_sources") or [])}
    kept, blocked = [], []
    for e in events:
        blob = ((e.get("title") or "") + " " + (e.get("description") or "")).lower()
        src_ids = {s for s in (e.get("sources") or "").split(",") if s}
        reason = None
        if block_sources & src_ids:
            reason = "来源黑名单"
        elif any(k in blob for k in block_kw):
            reason = "关键词黑名单"
        elif any(t in blob for t in block_titles):
            reason = "标题黑名单"
        if reason:
            blocked.append({"title": e.get("title"), "reason": reason,
                            "source": e.get("source_name")})
            continue
        kept.append(e)
    if blocked:
        util.log(f"审核过滤：已隐藏 {len(blocked)} 条不符合的活动")
        try:
            util.save_json(util.DATA_DIR / "rejected.json", blocked[:300])
        except Exception:
            pass
    return kept


def render(cfg, events, sources_meta, infos=None):
    settings = cfg.get("settings", {})
    util.ensure_dirs()
    events = _apply_filters(events, settings)
    infos = infos or []

    # ---- 翻译活动标题（结果带缓存，不会重复请求） ----
    tr_cfg = settings.get("translation") or {}
    lang_map = {"zh": ("zh-CN", "z"), "en": ("en", "e"), "hi": ("hi", "hi"),
                "si": ("si", "si")}
    translated = {}
    try:
        from .translate import Translator
        tr = Translator(settings)
        titles = [e.get("title") or "" for e in events]
        titles += [i.get("title") or "" for i in infos]
        titles = [t for t in titles if t]
        if tr.enabled and titles:
            all_tr = tr.translate_all(titles, [v[0] for v in lang_map.values()])
            for short, (full, _suffix) in lang_map.items():
                translated[short] = all_tr.get(full) or {}
            tr.save()
            util.log(f"翻译：本次处理 {tr.used} 字符，缓存 "
                     f"{len(tr.cache)} 条")
    except Exception as e:  # noqa: BLE001
        util.log(f"翻译跳过：{e}")

    # ---- 特色来源（例如自己的学校频道），前端会显示成独立筛选选项 ----
    featured = []
    for s in cfg.get("sources", []):
        if s.get("featured"):
            featured.append({"id": s["id"], "name": s.get("name") or s["id"]})

    rows = []
    for e in events:
        cat = e.get("category") or "other"
        if cat not in CAT_LABELS:
            cat = "other"
        title = e.get("title", "")
        row = {
            "id": e.get("id", ""),
            "t": title,
            "d": e.get("date", "")[:10],
            "e": (e.get("end_date") or "")[:10],
            "tm": e.get("time") or "",
            "v": e.get("venue") or "",
            "a": e.get("address") or "",
            "c": e.get("city") or "",
            "cat": cat,
            "p": e.get("price") or "",
            "f": e.get("is_free"),
            "u": e.get("url") or "",
            "s": e.get("source_name") or "",
            "sid": e.get("sources") or "",
            "ds": (e.get("description") or "")[:700],
            "wd": _weekday_cn(e.get("date", "")),
        }
        for short, (_full, suffix) in lang_map.items():
            v = (translated.get(short) or {}).get(title)
            if v:
                row["t" + suffix] = v
        rows.append(row)

    # ---- 重要信息（法规/交规/封路/检查） ----
    info_rows = []
    seen_info = set()
    for it in infos:
        title = it.get("title") or ""
        key = util.norm_key(title)[:32]
        if key in seen_info:
            continue
        seen_info.add(key)
        row = {
            "id": it.get("id", ""),
            "t": title,
            "cat": it.get("category") or "law",
            "c": it.get("city") or "",
            "d": (it.get("posted_at") or "")[:10],
            "u": it.get("url") or "",
            "s": it.get("source_name") or "",
        }
        for short, (_full, suffix) in lang_map.items():
            v = (translated.get(short) or {}).get(title)
            if v:
                row["t" + suffix] = v
        info_rows.append(row)

    src_rows = []
    for m in sources_meta:
        src_rows.append({
            "name": m.get("name") or m.get("source_id"),
            "type": m.get("type") or "",
            "ok": m.get("last_ok"),
            "last_run": (m.get("last_run") or "")[:16].replace("T", " "),
            "fetched": m.get("fetched") or 0,
            "kept": m.get("kept") or 0,
            "total": m.get("total") or 0,
            "error": (m.get("last_error") or "")[:160],
        })

    title = settings.get("site_title", "白俄罗斯活动日历")
    subtitle = settings.get("site_subtitle", "自动汇总场馆官网与 Telegram 频道")
    gen_time = util.now_minsk().strftime("%Y-%m-%d %H:%M")
    today = util.now_minsk().date().isoformat()
    upcoming = sum(1 for r in rows if (r["e"] or r["d"]) >= today)

    tpl_path = util.ROOT / "src" / "template.html"
    tpl = tpl_path.read_text(encoding="utf-8")
    html = (tpl
            .replace("__SITE_TITLE__", _esc_html(title))
            .replace("__SITE_SUBTITLE__", _esc_html(subtitle))
            .replace("__GEN_TIME__", gen_time)
            .replace("__TOTAL__", str(len(rows)))
            .replace("__UPCOMING__", str(upcoming))
            .replace("__SRC_COUNT__", str(len(src_rows)))
            .replace("__EVENTS_JSON__", _json_for_script(rows))
            .replace("__INFOS_JSON__", _json_for_script(info_rows))
            .replace("__FEATURED_JSON__", _json_for_script(featured))
            .replace("__SOURCES_JSON__", _json_for_script(src_rows)))

    index_path = util.SITE_DIR / "index.html"
    index_path.write_text(html, encoding="utf-8")

    util.save_json(util.SITE_DIR / "data.json", rows)
    _write_csv(util.SITE_DIR / "events.csv", rows)
    return index_path


def _esc_html(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _json_for_script(obj):
    """安全嵌入 <script> 的 JSON（转义 </script 与 <!--）。"""
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("</", "<\\/").replace("<!--", "<\\!--")


def _write_csv(path, rows):
    hdr = ["日期", "星期", "时间", "结束日期", "城市", "场馆", "地址",
           "类别", "活动", "票价", "免费/收费", "来源", "链接", "简介"]
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        for r in rows:
            w.writerow([
                r["d"], r["wd"], r["tm"], r["e"], r["c"], r["v"], r["a"],
                CAT_LABELS.get(r["cat"], r["cat"]), r["t"], r["p"],
                {1: "免费", 0: "收费"}.get(r.get("f"), "未标注"),
                r["s"], r["u"], r["ds"],
            ])

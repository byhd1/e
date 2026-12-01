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


def render(cfg, events, sources_meta):
    settings = cfg.get("settings", {})
    util.ensure_dirs()

    rows = []
    for e in events:
        cat = e.get("category") or "other"
        if cat not in CAT_LABELS:
            cat = "other"
        rows.append({
            "id": e.get("id", ""),
            "t": e.get("title", ""),
            "d": e.get("date", "")[:10],
            "e": (e.get("end_date") or "")[:10],
            "tm": e.get("time") or "",
            "v": e.get("venue") or "",
            "a": e.get("address") or "",
            "c": e.get("city") or "",
            "cat": cat,
            "p": e.get("price") or "",
            "u": e.get("url") or "",
            "s": e.get("source_name") or "",
            "ds": (e.get("description") or "")[:700],
            "wd": _weekday_cn(e.get("date", "")),
        })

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
    headers = ["日期", "星期", "时间", "结束日期", "城市", "场馆", "地址",
               "类别", "活动", "票价", "来源", "链接", "简介"]
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        for r in rows:
            w.writerow([
                r["d"], r["wd"], r["tm"], r["e"], r["c"], r["v"], r["a"],
                CAT_LABELS.get(r["cat"], r["cat"]), r["t"], r["p"], r["s"],
                r["u"], r["ds"],
            ])

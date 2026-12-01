# -*- coding: utf-8 -*-
"""主流程：抓取 -> 判定/抽取 -> 入库 -> 生成网站。

用法（在项目根目录）：
    python run.py update                 只抓取入库
    python run.py update --source gck-by 只更新某一个来源
    python run.py build                  只重新生成网站
    python run.py all                    抓取 + 生成（默认）
    python run.py stats                  看各来源状态
    python run.py inspect <url>          分析一个新来源，自动推荐解析配置
"""
import argparse
import sys
from datetime import timedelta

from . import dates, extract, site, store, telegram, util


def load_config():
    cfg = util.load_json(util.CONFIG_DIR / "config.json")
    if not cfg:
        raise SystemExit("找不到 config/config.json，请检查项目目录")
    cfg.setdefault("settings", {})
    cfg.setdefault("sources", [])
    return cfg


def _dispatch_fetch(src, settings):
    """返回 (items, meta)。"""
    stype = (src.get("type") or "").lower()
    if stype == "telegram":
        channel = src.get("channel") or telegram.channel_from_url(src["url"])
        if not channel:
            raise RuntimeError(f"无法从 URL 解析频道名: {src['url']}")
        pages = src.get("pages") or settings.get("tg_pages", 2)
        items = telegram.fetch_channel(channel, pages=pages)
        for it in items:
            it["kind"] = "raw"
            it["text"] = it.get("text")
            it["posted_at"] = telegram.posted_local(it).isoformat(timespec="seconds")
        return items, {"channel": channel}
    if stype == "site":
        urls = src.get("urls") or [src["url"]]
        if len(urls) == 1:
            return site.fetch_site(src)
        items, metas = [], []
        seen = set()
        for u in urls:
            sub = dict(src)
            sub["url"] = u
            try:
                part, meta = site.fetch_site(sub)
            except Exception as e:  # noqa: BLE001
                util.log(f"    ! 子页面失败 {u}: {e}")
                continue
            for it in part:
                key = it.get("url") or it.get("external_id")
                if key in seen:
                    continue
                seen.add(key)
                items.append(it)
            metas.append(meta)
        return items, {"urls": len(urls), "sub_metas": len(metas)}
    raise RuntimeError(f"未知来源类型: {stype}")


def update(cfg, only=None, quiet=False):
    settings = cfg["settings"]
    st = store.Store()
    sources = [s for s in cfg["sources"] if s.get("enabled", True)]
    if only:
        sources = [s for s in sources if s["id"] == only]
        if not sources:
            raise SystemExit(f"没有 id={only} 的来源")
    if not sources:
        raise SystemExit("没有启用的来源，请在 config/config.json 的 sources 里添加")

    total_new = total_kept = 0
    for idx, src in enumerate(sources, 1):
        name = src.get("name") or src["id"]
        util.log(f"[{idx}/{len(sources)}] {name} <{src.get('type')}>")
        try:
            items, meta = _dispatch_fetch(src, settings)
        except Exception as e:  # noqa: BLE001
            util.log(f"    ✗ 抓取失败: {e}")
            st.save_source_meta(src, False, error=str(e)[:500])
            continue

        ref_dt = util.now_minsk()
        kept = new = 0
        for raw in items:
            try:
                if raw.get("posted_at"):
                    try:
                        from datetime import datetime
                        ref_dt = datetime.fromisoformat(raw["posted_at"])
                    except ValueError:
                        ref_dt = util.now_minsk()
                ev = extract.build_event(raw, src, ref_dt)
            except Exception as e:  # noqa: BLE001
                util.log(f"    ! 解析异常: {e}")
                continue
            if not ev:
                continue
            kept += 1
            try:
                _, created = st.upsert_event(ev, src)
                if created:
                    new += 1
            except Exception as e:  # noqa: BLE001
                util.log(f"    ! 入库异常: {e}")
        st.save_source_meta(src, True, fetched=len(items), kept=kept)
        st.conn.commit()

        total_new += new
        total_kept += kept
        util.log(f"    抓取 {len(items)} 条 -> 识别活动 {kept} 条，新增 {new} 条")

    pruned = st.prune(int(settings.get("purge_past_days", 90)))
    if pruned:
        util.log(f"清理过期活动 {pruned} 条")
    st2 = st.stats()
    util.log(f"完成：库内共 {st2['total']} 个活动，未来 {st2['upcoming']} 个；本次新增 {total_new}")
    st.close()
    return total_new


def build(cfg):
    from . import build_site
    settings = cfg["settings"]
    st = store.Store()
    today = util.now_minsk().date()
    days_ahead = int(settings.get("days_ahead", 180))
    events = st.list_events(
        from_date=(today - timedelta(days=1)).isoformat(),
        to_date=(today + timedelta(days=days_ahead)).isoformat(),
    )
    out = build_site.render(cfg, events, st.sources_meta())
    st.close()
    util.log(f"网站已生成：{out}")
    return out


def cmd_stats(cfg):
    st = store.Store()
    metas = st.sources_meta()
    s = st.stats()
    print(f"\n库内活动：{s['total']} 个（未来 {s['upcoming']} 个）\n")
    print(f"{'来源':<28}{'类型':<10}{'抓取':>6}{'识别':>6}{'入库':>6}  状态")
    print("-" * 76)
    for m in metas:
        flag = "OK" if m["last_ok"] else ("ERR" if m["last_ok"] == 0 else "-")
        err = (m["last_error"] or "")[:30]
        print(f"{(m['name'] or m['source_id'])[:26]:<28}{(m['type'] or ''):<10}"
              f"{m['fetched'] or 0:>6}{m['kept'] or 0:>6}{m['total'] or 0:>6}  {flag} {err}")
    if not metas:
        print("（还没有任何来源运行过）")
    st.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description="白俄罗斯活动汇总工具")
    ap.add_argument("command", nargs="?", default="all",
                    choices=["update", "build", "all", "stats", "inspect", "share"])
    ap.add_argument("url", nargs="?", help="inspect 模式下的 URL")
    ap.add_argument("--source", help="只更新指定来源 id")
    args = ap.parse_args(argv)

    if args.command == "share":
        from . import share
        share.serve()
        return

    cfg = load_config()
    if args.command == "inspect":
        from . import inspecter
        if not args.url:
            raise SystemExit("用法: python run.py inspect <url>")
        inspecter.inspect(args.url)
        return
    if args.command in ("update", "all"):
        update(cfg, only=args.source)
    if args.command in ("build", "all"):
        build(cfg)
    if args.command == "stats":
        cmd_stats(cfg)


if __name__ == "__main__":
    main()

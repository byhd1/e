# -*- coding: utf-8 -*-
"""P54 抓取层：Telegram 分页重试 + 站点源沿用既有 fetch（含 fallback）。

P64：站点源可选 `fetcher: "scrapling-http"|"scrapling-browser"` 走 Scrapling；
失败或 0 条时**自动回退**到原有抓取（含 fallback 链），默认行为不变。
"""
import re
import time

from .. import telegram, util


def _log(log, msg):
    (log or util.log)(msg)


def fetch_telegram(src, settings, log=None):
    """比旧 telegram.fetch_channel 更稳：失败页重试 3 次，首页失败直接抛错（让来源显示失败）。"""
    channel = src.get("channel") or telegram.channel_from_url(src.get("url") or "")
    if not channel:
        raise RuntimeError(f"无法从 URL 解析频道名: {src.get('url')}")
    pages = int(src.get("pages") or settings.get("tg_pages", 5) or 5)
    items = []
    seen = set()
    url = f"https://t.me/s/{channel}"
    pages_ok = 0
    last_err = ""
    for page in range(max(1, pages)):
        html_text = None
        for attempt in range(3):
            try:
                html_text, _, _ = util.http_get(url, timeout=25, retries=0)
                break
            except Exception as e:  # noqa: BLE001
                last_err = str(e)
                if attempt < 2:
                    time.sleep(1.0 * (attempt + 1))
        if html_text is None:
            if page == 0:
                raise RuntimeError(f"@{channel} 第 1 页抓取失败: {last_err[:160]}")
            _log(log, f"    ! @{channel} 第 {page + 1} 页失败（已保留前 {pages_ok} 页）: {last_err[:100]}")
            break
        try:
            page_items = telegram._parse_page(telegram.LH.fromstring(html_text), channel)
        except Exception as e:  # noqa: BLE001
            if page == 0:
                raise RuntimeError(f"@{channel} 页面解析失败: {e}")
            _log(log, f"    ! @{channel} 第 {page + 1} 页解析失败: {e}")
            break
        pages_ok += 1
        new = [it for it in page_items if it["external_id"] not in seen]
        for it in new:
            seen.add(it["external_id"])
            items.append(it)
        if not page_items:
            break
        ids = []
        for it in page_items:
            m = re.search(r"/(\d+)$", it["external_id"])
            if m:
                ids.append(int(m.group(1)))
        if not ids:
            break
        url = f"https://t.me/s/{channel}?before={min(ids)}"
    items.sort(key=lambda x: x.get("posted_at_utc") or "")
    for it in items:
        it["kind"] = "raw"
        it["text"] = it.get("text")
        it["posted_at"] = telegram.posted_local(it).isoformat(timespec="seconds")
    return items, {"channel": channel, "pages": pages_ok}


def _fetch_site_scrapling(src, settings, all_sources, log):
    """P64：Scrapling 试点路径；先走 Scrapling，失败/空自动回退 legacy（带 fallback 链）。"""
    from .. import pipeline  # 延迟导入，避免循环
    backend = (src.get("fetcher") or "").strip().lower()
    t0 = time.time()
    try:
        items, meta = pipeline._dispatch_fetch_primary(src, settings)
        if not items:
            raise RuntimeError("Scrapling 后端未返回条目")
        dt = round(time.time() - t0, 2)
        meta = dict(meta or {})
        meta["fetch_backend"] = backend
        meta["fetch_seconds"] = dt
        _log(log, f"    Scrapling {backend}：{len(items)} 条，{dt}s")
        return items, meta
    except Exception as e:  # noqa: BLE001
        err = str(e)
        _log(log, f"    ! Scrapling {backend} 失败：{err[:180]}；自动回退现有抓取")
        legacy_src = dict(src)
        legacy_src.pop("fetcher", None)
        try:
            items, meta = pipeline._dispatch_fetch(legacy_src, settings, all_sources)
        except Exception as e2:  # noqa: BLE001
            raise RuntimeError(
                f"Scrapling {backend} 失败（{err[:120]}），旧抓取也失败（{str(e2)[:120]}）"
            ) from e2
        meta = dict(meta or {})
        meta["fetch_backend"] = "legacy-fallback"
        meta["fetch_backend_requested"] = backend
        meta["fetch_fallback_reason"] = err[:240]
        _log(log, f"    ↳ 已回退旧抓取：{len(items)} 条")
        return items, meta


def fetch_source(src, settings, all_sources=None, log=None):
    """返回 (items, meta)。Telegram 走新重试；站点默认旧 site/fallback 链。

    站点若配置 `fetcher`（scrapling-http / scrapling-browser），先走 Scrapling 试点，
    失败或为空自动回退旧链；没有 `fetcher` 的来源完全不变。
    """
    stype = (src.get("type") or "").lower()
    if stype == "telegram":
        return fetch_telegram(src, settings, log=log)
    if stype == "site":
        from .. import pipeline  # 延迟导入，避免与 pipeline.update 循环
        backend = (src.get("fetcher") or "").strip().lower()
        if backend in ("scrapling-http", "scrapling-browser"):
            return _fetch_site_scrapling(src, settings, all_sources, log)
        return pipeline._dispatch_fetch(src, settings, all_sources)
    raise RuntimeError(f"未知来源类型: {stype}")

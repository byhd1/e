# -*- coding: utf-8 -*-
"""P54 抓取层：Telegram 分页重试 + 站点源沿用既有 fetch（含 fallback）。"""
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


def fetch_source(src, settings, all_sources=None, log=None):
    """返回 (items, meta)。Telegram 走新重试；站点沿用旧 site/fallback 链。"""
    stype = (src.get("type") or "").lower()
    if stype == "telegram":
        return fetch_telegram(src, settings, log=log)
    if stype == "site":
        from .. import pipeline  # 延迟导入，避免与 pipeline.update 循环
        return pipeline._dispatch_fetch(src, settings, all_sources)
    raise RuntimeError(f"未知来源类型: {stype}")

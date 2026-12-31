# -*- coding: utf-8 -*-
"""Telegram 公共频道采集器。

原理：Telegram 为公开频道提供网页预览 https://t.me/s/<channel>，
无需 api_id / 手机号 / 登录态，也没有封号风险。
分页用 ?before=<最小消息ID> 往回翻。

注意：只支持"公开频道"（且频道主未关闭网页预览）。
"""
import html as html_lib
import re
from datetime import datetime, timezone

from lxml import etree
from lxml import html as LH

from . import util

POST_XPATH = '//div[@data-post]'


def channel_from_url(url):
    m = re.search(r"t(?:elegram)?\.me/(?:s/)?([A-Za-z0-9_]+)", url or "")
    return m.group(1) if m else None


def _inner_text(el):
    """把节点内部 HTML 转成保留换行的纯文本。"""
    raw = etree.tostring(el, encoding="unicode", method="xml")
    raw = re.sub(r"<br\s*/?>", "\n", raw, flags=re.I)
    raw = re.sub(r"</p>", "\n", raw, flags=re.I)
    raw = re.sub(r"<[^>]+>", "", raw)
    raw = html_lib.unescape(raw)
    return util.norm_space(raw)


def _parse_page(doc, channel):
    out = []
    for post in doc.xpath(POST_XPATH):
        dp = post.get("data-post") or ""
        if not dp:
            continue
        # 一条消息可能包含多个文本块（例如"引用转发 + 正文"），全部合并
        text_els = post.xpath('.//div[contains(@class,"tgme_widget_message_text")]')
        parts = [_inner_text(el) for el in text_els]
        text = "\n\n".join(p for p in parts if p and p.strip())
        if not text.strip():
            continue  # 纯图片/视频贴，无法文本抽取
        time_el = post.xpath('.//time/@datetime')
        dt = time_el[0] if time_el else None
        out.append({
            "external_id": dp,
            "url": f"https://t.me/{dp}",
            "posted_at_utc": dt,
            "text": text,
        })
    return out


def fetch_channel(channel, pages=3, log=util.log):
    """抓取频道最近 pages 页（每页约 20 条）。返回 items 列表。"""
    items = []
    seen = set()
    url = f"https://t.me/s/{channel}"
    for page in range(max(1, pages)):
        try:
            html_text, _, _ = util.http_get(url)
        except RuntimeError as e:
            log(f"    ! 频道 @{channel} 第 {page + 1} 页失败: {e}")
            break
        doc = LH.fromstring(html_text)
        page_items = _parse_page(doc, channel)
        new = [it for it in page_items if it["external_id"] not in seen]
        for it in new:
            seen.add(it["external_id"])
            items.append(it)
        if not page_items:
            break
        # 取本页最小消息 id 继续往回翻
        ids = []
        for it in page_items:
            m = re.search(r"/(\d+)$", it["external_id"])
            if m:
                ids.append(int(m.group(1)))
        if not ids:
            break
        url = f"https://t.me/s/{channel}?before={min(ids)}"
    items.sort(key=lambda x: x["posted_at_utc"] or "")
    return items


def posted_local(item):
    """UTC ISO -> Europe/Minsk datetime。"""
    raw = item.get("posted_at_utc")
    if not raw:
        return util.now_minsk()
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(util.MINSK_TZ)
    except ValueError:
        return util.now_minsk()

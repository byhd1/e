# -*- coding: utf-8 -*-
"""P64：Scrapling 可选抓取后端（默认不启用，按来源 `fetcher` 选择）。

只负责「URL -> 文本」这一层；解析、去重、LLM 判定、入库全部沿用现有 collector。

  scrapling-http      curl_cffi 的浏览器 TLS 指纹（Fetcher.get）
  scrapling-browser   StealthyFetcher（需另装浏览器二进制；CI 暂不安装）

与 util.http_get 保持同一契约：返回 (text, status, final_url)，HTTP >= 400 主动抛
RuntimeError("HTTP <status> <url>") —— Scrapling 自身不会因 4xx/5xx 抛异常。
超时 / headers 沿用来源 request 配置；失败时由 fetchers.fetch_source 自动回退旧抓取。
"""
import logging

from .. import util

BACKENDS = ("scrapling-http", "scrapling-browser")


def _quiet():
    # Scrapling 默认用 INFO 级日志逐条打印请求；批量抓取时太吵，统一压到 ERROR。
    logging.getLogger("scrapling").setLevel(logging.ERROR)


def _result(resp, url):
    if resp is None:
        raise RuntimeError(f"Scrapling 无响应: {url}")
    status = int(getattr(resp, "status", 0) or 0)
    final = str(getattr(resp, "url", "") or url)
    if status >= 400 or status < 200:
        raise RuntimeError(f"HTTP {status} {url}")
    body = getattr(resp, "body", b"") or b""
    if isinstance(body, str):
        text = body
    else:
        text = util._decode(body, getattr(resp, "encoding", None)) or ""
    if not text:
        html = getattr(resp, "html_content", None)
        if html is not None:
            text = str(html)
    if not text:
        raise RuntimeError(f"Scrapling 返回空内容: {url}")
    return text, status, final


def _http_get(url, timeout=30, headers=None):
    _quiet()
    from scrapling.fetchers import Fetcher
    return Fetcher.get(url, timeout=timeout, headers=headers or None)


def _browser_get(url, timeout=30, headers=None, wait_selector=None):
    _quiet()
    from scrapling.fetchers import StealthyFetcher
    kwargs = {"timeout": int(float(timeout or 30) * 1000), "headless": True}
    if headers:
        kwargs["extra_headers"] = headers
    if wait_selector:
        kwargs["wait_selector"] = wait_selector
    return StealthyFetcher.fetch(url, **kwargs)


def fetch_text(url, backend="scrapling-http", timeout=30, headers=None, wait_selector=None):
    """用 Scrapling 抓取 URL，返回 (text, status, final_url)；失败抛 RuntimeError。"""
    backend = (backend or "").strip().lower()
    try:
        if backend == "scrapling-browser":
            resp = _browser_get(url, timeout=timeout, headers=headers, wait_selector=wait_selector)
        elif backend == "scrapling-http":
            resp = _http_get(url, timeout=timeout, headers=headers)
        else:
            raise RuntimeError(f"未知 Scrapling 后端: {backend}")
    except ImportError as e:
        raise RuntimeError(f"Scrapling 未安装或不完整（{e}）；请先 pip install -r requirements.txt") from e
    except RuntimeError:
        raise
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"Scrapling {backend} 请求失败: {type(e).__name__}: {str(e)[:180]}") from e
    return _result(resp, url)

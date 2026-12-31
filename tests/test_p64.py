"""P64：Scrapling 可选抓取后端 + CI 两条阻塞修复（缺译 / 旧闻混入）。

只测接口契约与静态配置，不联网；真实 PoC 结果在 p64_audit/。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _cfg():
    return json.loads((ROOT / "config/config.json").read_text(encoding="utf-8"))


def test_pilot_sources_config():
    cfg = _cfg()
    sources = cfg["sources"]
    with_f = {s["id"]: s.get("fetcher") for s in sources if s.get("fetcher")}
    assert with_f == {
        "mdrama-by": "scrapling-http",
        "ticketpro": "scrapling-http",
        "gck-by": "scrapling-http",
    }, with_f
    assert len([s for s in sources if s["id"] == "ticketpro"][0].get("urls") or []) == 12
    # 默认行为不变：其它来源不写 fetcher，仍走 legacy
    assert all("fetcher" not in s for s in sources if s["id"] not in with_f)
    assert cfg["settings"]["translation"]["max_seconds_per_run"] >= 1800
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "scrapling[fetchers]==0.5.4" in req


def test_scrapling_adapter_result_contract():
    from src.collector import scrapling_fetch

    class Resp:
        status = 200
        url = "https://example.test/final"
        encoding = "utf-8"
        body = "Привет, мир".encode("utf-8")

    text, status, final = scrapling_fetch._result(Resp(), "https://example.test/start")
    assert (text, status, final) == ("Привет, мир", 200, "https://example.test/final")

    class Bad(Resp):
        status = 403

    try:
        scrapling_fetch._result(Bad(), "https://example.test/blocked")
        raise AssertionError("403 必须抛 RuntimeError")
    except RuntimeError as e:
        assert "HTTP 403" in str(e)

    class Empty(Resp):
        body = b""
        html_content = None

    try:
        scrapling_fetch._result(Empty(), "https://example.test/empty")
        raise AssertionError("空响应必须抛 RuntimeError")
    except RuntimeError as e:
        assert "空内容" in str(e)


def test_fetch_text_backends_and_argument_passing():
    from src.collector import scrapling_fetch

    class Resp:
        status = 200
        url = "https://example.test/u"
        encoding = "utf-8"
        body = "<html>ok</html>".encode("utf-8")

    seen = {}

    def fake_http(url, timeout=30, headers=None):
        seen.update(url=url, timeout=timeout, headers=headers, backend="http")
        return Resp()

    def fake_browser(url, timeout=30, headers=None, wait_selector=None):
        seen.update(url=url, timeout=timeout, headers=headers,
                    wait_selector=wait_selector, backend="browser")
        return Resp()

    with mock.patch.object(scrapling_fetch, "_http_get", fake_http):
        txt, st, _ = scrapling_fetch.fetch_text(
            "https://example.test/a", backend="scrapling-http",
            timeout=12, headers={"User-Agent": "x"})
    assert st == 200 and "ok" in txt
    assert seen == {"url": "https://example.test/a", "timeout": 12,
                    "headers": {"User-Agent": "x"}, "backend": "http"}

    with mock.patch.object(scrapling_fetch, "_browser_get", fake_browser):
        scrapling_fetch.fetch_text(
            "https://example.test/b", backend="scrapling-browser", timeout=7,
            wait_selector="#ready")
    assert seen["backend"] == "browser" and seen["timeout"] == 7
    assert seen["wait_selector"] == "#ready"

    try:
        scrapling_fetch.fetch_text("https://example.test/c", backend="nope")
        raise AssertionError("未知后端必须抛 RuntimeError")
    except RuntimeError as e:
        assert "未知 Scrapling 后端" in str(e)


def test_site_fetch_html_routes_through_scrapling_when_configured():
    from src import site

    called = {}

    def fake_sc(url, source):
        called["sc"] = (url, source.get("fetcher"))
        return "<html>scrapling</html>", 200, url

    def fake_http(*a, **k):
        raise AssertionError("配置 scrapling 时不应走 util.http_get")

    src = {"url": "https://example.test/list", "fetcher": "scrapling-http"}
    with mock.patch.object(site, "_scrapling_fetch", fake_sc), \
            mock.patch.object(site.util, "http_get", fake_http):
        html, _, _ = site._fetch_html(src)
    assert "scrapling" in html and called["sc"] == ("https://example.test/list", "scrapling-http")

    # 未配置 fetcher 的来源完全走旧路径
    with mock.patch.object(site.util, "http_get", lambda u: ("<html>legacy</html>", 200, u)):
        html, _, _ = site._fetch_html({"url": "https://example.test/legacy"})
    assert "legacy" in html


def test_fetcher_falls_back_to_legacy_when_scrapling_fails():
    from src.collector import fetchers

    legacy_src = {}

    def boom_primary(src, settings):
        raise RuntimeError("scrapling down")

    def fake_dispatch(src, settings, all_sources=None):
        legacy_src.update(src)
        return [{"url": "https://example.test/ev", "title": "T"}], {"n": 1}

    src = {"id": "x", "type": "site", "url": "https://example.test", "fetcher": "scrapling-http"}
    with mock.patch("src.pipeline._dispatch_fetch_primary", boom_primary), \
            mock.patch("src.pipeline._dispatch_fetch", fake_dispatch):
        items, meta = fetchers._fetch_site_scrapling(src, {}, [], None)
    assert items and len(items) == 1
    assert "fetcher" not in legacy_src, "回退旧链时不能继续带 fetcher"
    assert src.get("fetcher") == "scrapling-http", "不得改写原配置"
    assert meta["fetch_backend"] == "legacy-fallback"
    assert meta["fetch_backend_requested"] == "scrapling-http"
    assert "scrapling down" in meta["fetch_fallback_reason"]


def test_fetcher_uses_scrapling_when_success():
    from src.collector import fetchers

    def fake_primary(src, settings):
        return [{"url": "https://example.test/ev"}], {"raw": 1}

    src = {"id": "x", "type": "site", "url": "https://example.test", "fetcher": "scrapling-http"}
    with mock.patch("src.pipeline._dispatch_fetch_primary", fake_primary):
        items, meta = fetchers._fetch_site_scrapling(src, {}, [], None)
    assert len(items) == 1 and meta["fetch_backend"] == "scrapling-http"
    assert "fetch_seconds" in meta and meta["raw"] == 1


def test_info_bad_blocks_news_about_pow_and_pedestrian_hit():
    from src import extract

    assert extract.INFO_BAD.search("Обмен военнопленными у пункта пропуска «Новая Гута»")
    assert extract.INFO_BAD.search("Наезд на пешехода в центре Минска")
    assert not extract.INFO_BAD.search("Новогодний концерт во Дворце Республики")
    # 道路/交通类正常内容不被误伤
    assert not extract.INFO_BAD.search("Изменение схемы движения транспорта 1 января")


def test_build_helpers_accept_new_sources():
    """站点源读取：mdrama 的 WP JSON 端点与 ticketpro 的 12 个场馆 URL。"""
    cfg = _cfg()
    by = {s["id"]: s for s in cfg["sources"]}
    assert by["mdrama-by"]["parser"]["mode"] == "wpjson"
    assert by["ticketpro"]["urls"] and len(by["ticketpro"]["urls"]) == 12
    assert by["gck-by"]["url"] == "https://gck.by/"


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("P64 PASS", t.__name__)
    print(f"P64 PASS {len(tests)}/{len(tests)}")


if __name__ == "__main__":
    main()

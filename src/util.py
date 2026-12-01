# -*- coding: utf-8 -*-
"""基础工具：HTTP 请求、文本规范化、哈希、时间。"""
import hashlib
import json
import os
import re
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

# 白俄罗斯全境使用 UTC+3，无夏令时
MINSK_TZ = timezone(timedelta(hours=3))

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"
SITE_DIR = ROOT / "site"
CACHE_DIR = DATA_DIR / "cache"


def ensure_dirs():
    for d in (CONFIG_DIR, DATA_DIR, SITE_DIR, CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)


def now_minsk():
    return datetime.now(MINSK_TZ)


def iso_now():
    return now_minsk().isoformat(timespec="seconds")


def http_get(url, timeout=25, retries=2, extra_headers=None):
    """GET 一个 URL，返回 (text, status, final_url)。失败抛 RuntimeError。"""
    headers = {
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ru,en;q=0.8,be;q=0.7",
    }
    if extra_headers:
        headers.update(extra_headers)
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = Request(url, headers=headers)
            with urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                final_url = resp.geturl()
                charset = resp.headers.get_content_charset()
            return _decode(raw, charset), 200, final_url
        except HTTPError as e:
            last_err = RuntimeError(f"HTTP {e.code} {url}")
            # 4xx 不重试
            if 400 <= e.code < 500:
                raise last_err
        except (URLError, TimeoutError, OSError) as e:
            last_err = RuntimeError(f"{type(e).__name__}: {e} ({url})")
        time.sleep(1.2 * (attempt + 1))
    raise last_err


def _decode(raw, charset):
    if charset:
        try:
            return raw.decode(charset, errors="replace")
        except (LookupError, UnicodeError):
            pass
    for enc in ("utf-8", "cp1251"):
        try:
            return raw.decode(enc)
        except UnicodeError:
            continue
    m = re.search(rb'charset=["\']?([a-zA-Z0-9_\-]+)', raw[:4000], re.I)
    if m:
        try:
            return raw.decode(m.group(1).decode("ascii", "ignore"), errors="replace")
        except Exception:
            pass
    return raw.decode("utf-8", errors="replace")


def norm_space(s):
    if not s:
        return ""
    s = s.replace("\u00a0", " ").replace("\u200b", "").replace("\u202f", " ")
    s = re.sub(r"[\t\r\f\v]+", " ", s)
    s = re.sub(r" *\n *", "\n", s)
    s = re.sub(r"[ ]{2,}", " ", s)
    return s.strip()


def one_line(s, limit=None):
    s = norm_space(s).replace("\n", " ")
    s = re.sub(r"\s{2,}", " ", s).strip()
    if limit and len(s) > limit:
        s = s[:limit].rstrip() + "…"
    return s


def strip_emoji(s):
    """去掉表情符号与零宽字符，保留西里尔/拉丁/数字/标点。"""
    out = []
    for ch in s:
        cat = unicodedata.category(ch)
        if cat in ("So", "Sk", "Cs", "Cn"):
            continue
        out.append(ch)
    return "".join(out)


def norm_key(s):
    """用于去重的归一化键：小写、去标点、压缩空格。"""
    if not s:
        return ""
    s = s.lower().replace("ё", "е")
    s = re.sub(r"[^\w\s]", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def sha1(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(str(p).encode("utf-8", "replace"))
        h.update(b"\x1f")
    return h.hexdigest()


def rel_url(base, href):
    from urllib.parse import urljoin
    if not href:
        return ""
    return urljoin(base, href.strip())


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    with open(p, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def save_json(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def log(msg):
    ts = now_minsk().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def chunk(items, n):
    for i in range(0, len(items), n):
        yield items[i:i + n]

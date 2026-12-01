# -*- coding: utf-8 -*-
"""活动内容翻译：MyMemory 免费接口 + 本地缓存（data/translations.json）。

- 默认把俄语标题翻译成中文/英语/印地语/僧伽罗语
- 结果按 文本+语言 缓存，之后不再重复请求
- 每次运行有字符预算（默认 5000，匿名接口每日限额），翻译不完的
  会在下一次运行继续补（缓存文件会被提交到 GitHub，所以能跨天累积）
- 可用 settings.translation.provider 切换；填 error email 可提高配额
"""
import time
import urllib.parse
import urllib.request

from . import util

API = "https://api.mymemory.translated.net/get"


class Translator:
    def __init__(self, settings=None):
        cfg = (settings or {}).get("translation") or {}
        self.enabled = bool(cfg.get("enabled", True))
        self.provider = (cfg.get("provider") or "mymemory").lower()
        self.email = cfg.get("email") or ""
        self.src = cfg.get("source") or "ru"
        self.langs = cfg.get("langs") or ["zh-CN", "en", "hi", "si"]
        self.max_chars = int(cfg.get("max_chars_per_run", 20000))
        self.cache_path = util.DATA_DIR / "translations.json"
        self.cache = {}
        self.used = 0
        self._load()

    # ------------------------------------------------------------ 缓存
    def _load(self):
        data = util.load_json(self.cache_path, {}) or {}
        self.cache = data if isinstance(data, dict) else {}

    def save(self):
        util.save_json(self.cache_path, self.cache)

    def _key(self, text, lang):
        return util.sha1(text)[:16] + "|" + lang

    def cached(self, text, lang):
        return self.cache.get(self._key(text, lang))

    # ------------------------------------------------------------ 请求
    def _request(self, text, lang):
        if self.provider != "mymemory":
            return None
        params = {
            "q": text,
            "langpair": f"{self.src}|{lang}",
        }
        if self.email:
            params["de"] = self.email
        url = API + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={
            "User-Agent": util.UA,
            "Accept": "application/json",
        })
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                import json
                data = json.loads(r.read().decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            return None
        status = data.get("responseStatus")
        if str(status) not in ("200", "200.0"):
            return None
        out = (data.get("responseData") or {}).get("translatedText") or ""
        out = util.one_line(out, 500)
        if not out or out == text:
            return None
        # MyMemory 偶尔把限额提示当译文返回
        if "MYMEMORY WARNING" in out.upper() or "QUOTA" in out.upper():
            return None
        return out

    # ------------------------------------------------------------ 批处理
    def translate(self, texts, lang):
        """返回 {原文: 译文}，只包含本次可得的结果。"""
        if not self.enabled or not texts:
            return {}
        if lang == self.src:
            return {}
        out = {}
        pending = []
        for t in dict.fromkeys(texts):
            if not t:
                continue
            hit = self.cached(t, lang)
            if hit:
                out[t] = hit
            else:
                pending.append(t)
        fails = 0
        for t in pending:
            if self.used + len(t) > self.max_chars:
                break
            tr = self._request(t, lang)
            if tr:
                self.cache[self._key(t, lang)] = tr
                out[t] = tr
                self.used += len(t)
                fails = 0
            else:
                fails += 1
                if fails >= 4:
                    # 接口限流/不可用时不要干耗，下次运行继续
                    break
            time.sleep(0.5)
        return out

    def translate_all(self, texts, langs=None):
        """返回 {lang: {原文: 译文}}"""
        langs = langs or self.langs
        result = {}
        for lang in langs:
            result[lang] = self.translate(texts, lang)
        return result

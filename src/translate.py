# -*- coding: utf-8 -*-
"""活动内容翻译：支持 DeepSeek（付费、高质量、批量）与 MyMemory（免费兜底）。

- DeepSeek：一次请求批量翻译几十条，19 种语言几分钟翻完
- MyMemory：无 Key 时的免费兜底，每日额度有限
- 结果按 文本+语言 缓存到 data/translations.json，永不重复计费
"""
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request

from . import util

MYMEMORY_API = "https://api.mymemory.translated.net/get"

# P28：预热/未来并行翻译时保护 USAGE 计数（避免 += 竞态导致成本少记）
_USAGE_LOCK = threading.Lock()

# P14：按次累计 DeepSeek API 返回的 token usage（供运营成本账本使用；进程内累计，run.py 结束时读取）
USAGE = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
         "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 0, "total_tokens": 0}


def get_usage_totals():
    return dict(USAGE)


def reset_usage():
    for _k in USAGE:
        USAGE[_k] = 0
LANG_NAMES = {
    "ru": "Russian",
    "be": "Belarusian",
    "en": "English",
    "hi": "Hindi",
    "zh-CN": "Simplified Chinese",
    "zh": "Simplified Chinese",
    "si": "Sinhala",
    "ta": "Tamil",
    "bn": "Bengali",
    "ar": "Arabic",
    "fr": "French",
    "he": "Hebrew",
    "fa": "Persian (Farsi)",
    "kk": "Kazakh",
    "ko": "Korean",
    "lt": "Lithuanian",
    "dv": "Dhivehi",
    "mn": "Mongolian",
    "ur": "Urdu",
    "tk": "Turkmen",
    "tr": "Turkish",
    "uz": "Uzbek",
    "uk": "Ukrainian",
    "sq": "Albanian",
    "hy": "Armenian",
    "az": "Azerbaijani",
    "bs": "Bosnian",
    "bg": "Bulgarian",
    "ca": "Catalan",
    "hr": "Croatian",
    "cs": "Czech",
    "da": "Danish",
    "nl": "Dutch",
    "et": "Estonian",
    "fo": "Faroese",
    "fi": "Finnish",
    "gl": "Galician",
    "ka": "Georgian",
    "de": "German",
    "el": "Greek",
    "kl": "Greenlandic",
    "hu": "Hungarian",
    "is": "Icelandic",
    "ga": "Irish",
    "it": "Italian",
    "lv": "Latvian",
    "lb": "Luxembourgish",
    "mk": "Macedonian",
    "mt": "Maltese",
    "cnr": "Montenegrin",
    "se": "Northern Sami",
    "no": "Norwegian",
    "pl": "Polish",
    "pt": "Portuguese",
    "ro": "Romanian",
    "rm": "Romansh",
    "gd": "Scottish Gaelic",
    "sr": "Serbian",
    "sk": "Slovak",
    "sl": "Slovenian",
    "es": "Spanish",
    "sv": "Swedish",
    "cy": "Welsh",
    "eu": "Basque",
    "ky": "Kyrgyz",
    "tg": "Tajik",
    "kaa": "Karakalpak",
    "ms": "Malay",
    "id": "Indonesian",
    "th": "Thai",
    "vi": "Vietnamese",
    "km": "Khmer",
    "lo": "Lao",
    "my": "Burmese",
    "fil": "Filipino",
    "tet": "Tetum",
    "ja": "Japanese",
}


class Translator:
    def __init__(self, settings=None):
        cfg = (settings or {}).get("translation") or {}
        self.enabled = bool(cfg.get("enabled", True))
        self.provider = (cfg.get("provider") or "mymemory").lower()
        self.email = cfg.get("email") or ""
        self.src = cfg.get("source") or "ru"
        self.langs = cfg.get("langs") or ["zh-CN", "en", "hi", "si"]
        self.max_chars = int(cfg.get("max_chars_per_run", 5000))
        self.cache_path = util.DATA_DIR / "translations.json"
        self.cache = {}
        self.used = 0
        # DeepSeek 配置
        self.ds_base = (cfg.get("deepseek_base_url") or "https://api.deepseek.com").rstrip("/")
        self.ds_model = cfg.get("deepseek_model") or "deepseek-chat"
        self.ds_key = self._find_key(cfg)
        self.ds_batch = int(cfg.get("deepseek_batch", 40))
        self.deadline = time.time() + int(cfg.get("max_seconds_per_run", 240))
        self.ds_calls = 0
        self._load()

    def _find_key(self, cfg):
        key = (cfg.get("deepseek_api_key") or "").strip()
        if key:
            return key
        key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        if key:
            return key
        for name in ("deepseek_key.txt", ".deepseek_key"):
            p = util.CONFIG_DIR / name
            if p.is_file():
                v = p.read_text(encoding="utf-8-sig", errors="ignore").strip()
                if v:
                    return v
        return ""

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

    def available(self):
        if self.provider == "deepseek":
            return bool(self.ds_key)
        return True

    def describe(self):
        if self.provider == "deepseek":
            return "DeepSeek" + ("（已配置 Key）" if self.ds_key else "（缺少 Key）")
        return "MyMemory（免费）"

    # ------------------------------------------------------------ DeepSeek
    def _ds_chat(self, payload, timeout=45):
        url = self.ds_base + "/chat/completions"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=body, method="POST", headers={
            "Authorization": f"Bearer {self.ds_key}",
            "Content-Type": "application/json",
            "User-Agent": "belarus-events/1.0",
        })
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        try:
            _u = data.get("usage") or {}
            with _USAGE_LOCK:
                USAGE["calls"] += 1
                for _k in ("prompt_tokens", "completion_tokens", "prompt_cache_hit_tokens",
                           "prompt_cache_miss_tokens", "total_tokens"):
                    USAGE[_k] += int(_u.get(_k) or 0)
        except Exception:  # noqa: BLE001
            pass
        return data["choices"][0]["message"]["content"]

    def _ds_translate_batch(self, texts, lang):
        lang_name = LANG_NAMES.get(lang, lang)
        system = (
            f"You are a professional translator. Translate each text (English or Russian) into {lang_name}. "
            "Use the target language's standard native script, spelling and natural grammar; "
            "translate UI labels and ordinary words. Do not leave source-language text untranslated, "
            "except proper names, numbers, dates and prices. Keep event/venue names, numbers, dates and prices accurate. "
            "Return ONLY a JSON object of the form "
            '{"translations": ["...", "..."]} with exactly the same number of items '
            "and the same order as the input. No explanations."
        )
        user = json.dumps(texts, ensure_ascii=False)
        payload = {
            "model": self.ds_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "max_tokens": 8000,
        }
        content = self._ds_chat(payload)
        try:
            obj = json.loads(content)
            arr = obj.get("translations")
            if not isinstance(arr, list):
                raise ValueError("no translations list")
        except Exception:  # noqa: BLE001
            m = re.search(r"\[.*\]", content, re.S)
            if not m:
                return []
            arr = json.loads(m.group(0))
        return arr

    def _translate_deepseek(self, pending, lang):
        out = {}

        def try_batch(batch):
            """返回 (outcomes, ok)。ok=False 表示长度不匹配/调用失败，需要拆小重试。"""
            for attempt in (0, 1):
                try:
                    arr = self._ds_translate_batch(batch, lang)
                    if isinstance(arr, list) and len(arr) == len(batch):
                        got = {}
                        for src_text, dst in zip(batch, arr):
                            dst = util.one_line(str(dst or ""), 500)
                            if dst:
                                got[src_text] = dst
                        return got, True
                except Exception:  # noqa: BLE001
                    if attempt == 0:
                        time.sleep(1)
            return {}, False

        def process(batch):
            """P2：批次长度不匹配时递归拆分（旧逻辑只重试前 10 条并丢掉其余）；
            这是 be/kk/mn/uk 翻译缺口一直补不齐的主要原因之一。"""
            if not batch:
                return
            got, ok = try_batch(batch)
            if ok:
                out.update(got)
                self.ds_calls += 1
                time.sleep(0.3)
                return
            if len(batch) == 1:
                return
            mid = max(1, len(batch) // 2)
            process(batch[:mid])
            process(batch[mid:])

        for i in range(0, len(pending), self.ds_batch):
            process(pending[i:i + self.ds_batch])
        return out

    # ------------------------------------------------------------ MyMemory
    def _mm_request(self, text, lang):
        params = {"q": text, "langpair": f"{self.src}|{lang}"}
        if self.email:
            params["de"] = self.email
        url = MYMEMORY_API + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": util.UA,
                                                   "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            return None
        if str(data.get("responseStatus")) not in ("200", "200.0"):
            return None
        out = (data.get("responseData") or {}).get("translatedText") or ""
        out = util.one_line(out, 500)
        if not out or out == text:
            return None
        if "MYMEMORY WARNING" in out.upper() or "QUOTA" in out.upper():
            return None
        return out

    def _translate_mymemory(self, pending, lang):
        out = {}
        fails = 0
        for t in pending:
            if self.used + len(t) > self.max_chars:
                break
            tr = self._mm_request(t, lang)
            if tr:
                out[t] = tr
                self.used += len(t)
                fails = 0
            else:
                fails += 1
                if fails >= 2:
                    break
            time.sleep(0.5)
        return out

    # ------------------------------------------------------------ 批处理
    def translate(self, texts, lang):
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
        if not pending:
            return out
        if time.time() > self.deadline:
            return out
        provider = self.provider
        if provider == "deepseek" and not self.ds_key:
            # 无 Key：保留已缓存的译文，未翻译的条目留空（不回退以免长时间等待）
            return out
        if provider == "deepseek":
            got = self._translate_deepseek(pending, lang)
        else:
            got = self._translate_mymemory(pending, lang)
        for src_text, dst in got.items():
            self.cache[self._key(src_text, lang)] = dst
            out[src_text] = dst
        return out

    def translate_all(self, texts, langs=None):
        langs = langs or self.langs
        result = {}
        for lang in langs:
            result[lang] = self.translate(texts, lang)
        return result

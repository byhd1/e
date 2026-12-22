#!/usr/bin/env python3
"""P44: translate the mobile shortcut / floating expense card UI into all 76 site languages.
English source text -> DeepSeek; curated zh/ru/en kept verbatim.
Writes p44_audit/ui_raw.json (resumable) and data/p44_ui_i18n.json.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import re
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src import translate as trmod  # noqa: E402

OUT = ROOT / "p44_audit"
RAW = OUT / "ui_raw.json"
MAP = ROOT / "data" / "p44_ui_i18n.json"
USAGE = OUT / "translate_usage.json"
LOG = OUT / "translate_log.jsonl"
lock = threading.Lock()

# key -> (zh, ru); English source is EN below.
KEYS = [
    ("p44EntryTitle", "手机快捷入口", "Быстрый доступ с телефона"),
    ("p44EntryDesc", "悬浮记账卡片 · 主屏直达", "Плавающая карточка расходов · Ярлык на главном экране"),
    ("p44EntryBtn", "设置", "Настроить"),
    ("p44Lead", "把花销记账放到手边：开启站内悬浮卡片，或添加到手机主屏，打开就能记一笔。", "Держите учёт расходов под рукой: включите плавающую карточку на сайте или добавьте ярлык на главный экран, чтобы записывать траты в одно касание."),
    ("p44ScopeNote", "说明：这里提供的是网页内的悬浮卡片与主屏快捷方式，不会出现在系统通知栏或桌面小组件中。", "Примечание: это плавающая карточка на сайте и ярлык на главном экране; уведомления в системной шторке и виджеты рабочего стола не добавляются."),
    ("p44FloatTitle", "悬浮记账卡片", "Плавающая карточка расходов"),
    ("p44FloatDesc", "开启后，网站打开时屏幕底部会常驻显示支出、预算和「记一笔」按钮；仅在站内显示。", "Когда включено, внизу экрана на сайте всегда видны расходы, бюджет и кнопка «Записать расход». Только внутри сайта."),
    ("p44FloatOff", "开启卡片", "Включить карточку"),
    ("p44FloatOn", "已开启 · 撤销", "Включено · Убрать"),
    ("p44HomeTitle", "主屏快捷入口", "Ярлык на главном экране"),
    ("p44HomeDesc", "添加到手机主屏后，可从桌面快速打开「花销记账」。是否可用取决于浏览器。", "Добавьте ярлык на главный экран, чтобы открывать «Бюджет и расходы» с телефона. Доступность зависит от браузера."),
    ("p44HomeBtn", "添加到主屏", "На главный экран"),
    ("p44HomeDone", "我已完成添加", "Готово, я добавил(а)"),
    ("p44HomeAdded", "已添加", "Добавлено"),
    ("p44HomeGuideTitle", "手动添加到主屏", "Добавить на главный экран вручную"),
    ("p44HomeGuide", "已将当前页设为「花销记账」直达入口。请在浏览器菜单中选择「添加到主屏幕」：iPhone Safari → 分享 → 添加到主屏幕；Android Chrome → ⋮ → 安装应用 / 添加到主屏幕；其他浏览器 → 菜单 → 添加到主屏幕。", "Эта страница теперь открывает «Бюджет и расходы». Добавьте её через меню браузера: iPhone Safari → «Поделиться» → «На экран „Домой“»; Android Chrome → ⋮ → «Установить приложение» / «Добавить на главный экран»; другие браузеры → меню → «Добавить на главный экран»."),
    ("p44Undo", "撤销添加", "Убрать ярлык"),
    ("p44UndoTitle", "是否确定撤销添加？", "Точно убрать этот ярлык?"),
    ("p44UndoText", "撤销后，站内悬浮记账卡片会立即移除；已记录的花销不会被删除。", "Плавающая карточка расходов сразу исчезнет. Записанные расходы не удалятся."),
    ("p44UndoPwaText", "站内悬浮卡片会被移除，并清除本机的主屏入口记录；手机主屏上的图标请在桌面长按手动移除。", "Плавающая карточка исчезнет, а локальная запись о ярлыке будет очищена. Значок на главном экране телефона удалите вручную (долгое нажатие)."),
    ("p44Keep", "保留", "Оставить"),
    ("p44UndoYes", "确定撤销", "Убрать"),
    ("p44FloatOnToast", "已开启悬浮记账卡片", "Плавающая карточка расходов включена"),
    ("p44FloatOffToast", "已撤销悬浮记账卡片", "Плавающая карточка расходов убрана"),
    ("p44HomeAddedToast", "已添加主屏快捷入口", "Ярлык на главном экране добавлен"),
    ("p44UndoPwaToast", "已撤销快捷入口（主屏图标请长按手动移除）", "Ярлык убран (значок на главном экране удалите вручную долгим нажатием)"),
    ("p44CopyLink", "复制直达链接", "Копировать прямую ссылку"),
    ("p44LinkCopied", "已复制直达链接", "Прямая ссылка скопирована"),
    ("p44FloatKicker", "旅行花销", "Расходы поездки"),
    ("p44FloatOpen", "记一笔", "Записать расход"),
    ("p44FloatRemove", "撤销悬浮卡片", "Убрать плавающую карточку"),
    ("p44Close", "关闭", "Закрыть"),
]

KEYS_ORDER = [k for k, _, _ in KEYS]
EN = {
    "p44EntryTitle": "Phone shortcuts",
    "p44EntryDesc": "Floating expense card · Home screen shortcut",
    "p44EntryBtn": "Set up",
    "p44Lead": "Keep expense tracking close at hand: turn on the in-site floating card or add a home screen shortcut, and log a spend in one tap.",
    "p44ScopeNote": "Note: this offers an in-site floating card and a home screen shortcut. It does not add a system notification or a home screen widget.",
    "p44FloatTitle": "Floating expense card",
    "p44FloatDesc": "When on, spending, budget and a “Log expense” button stay at the bottom of the screen while the site is open. Shown in-site only.",
    "p44FloatOff": "Turn on card",
    "p44FloatOn": "On · Remove",
    "p44HomeTitle": "Home screen shortcut",
    "p44HomeDesc": "Add a shortcut to your home screen to open Budget & expenses from your phone. Availability depends on the browser.",
    "p44HomeBtn": "Add to home screen",
    "p44HomeDone": "I've added it",
    "p44HomeAdded": "Added",
    "p44HomeGuideTitle": "Add to home screen manually",
    "p44HomeGuide": "This page is now set to open Budget & expenses. Use your browser menu to add it: iPhone Safari → Share → Add to Home Screen; Android Chrome → ⋮ → Install app / Add to Home screen; other browsers → Menu → Add to Home screen.",
    "p44Undo": "Remove shortcut",
    "p44UndoTitle": "Remove this shortcut?",
    "p44UndoText": "The floating expense card will be removed right away. Your recorded expenses will not be deleted.",
    "p44UndoPwaText": "The floating card will be removed and the local shortcut record cleared. Remove the icon from your phone’s home screen manually (press and hold).",
    "p44Keep": "Keep",
    "p44UndoYes": "Remove",
    "p44FloatOnToast": "Floating expense card turned on",
    "p44FloatOffToast": "Floating expense card removed",
    "p44HomeAddedToast": "Home screen shortcut added",
    "p44UndoPwaToast": "Shortcut removed (delete the home screen icon by pressing and holding it)",
    "p44CopyLink": "Copy direct link",
    "p44LinkCopied": "Direct link copied",
    "p44FloatKicker": "Trip spending",
    "p44FloatOpen": "Log expense",
    "p44FloatRemove": "Remove floating card",
    "p44Close": "Close",
}
CURATED = {"en": EN}
for k, zh, ru in KEYS:
    CURATED.setdefault("zh", {})[k] = zh
    CURATED.setdefault("ru", {})[k] = ru
LANG_ORDER = [x["code"] for x in json.loads((ROOT / "config" / "languages.json").read_text(encoding="utf-8"))["languages"]]
SRC_TEXT = [EN[k] for k in KEYS_ORDER]


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def append_log(obj):
    with lock:
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def load_json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(p, obj, indent=2):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8")
    tmp.replace(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    cfg = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))["settings"]
    tr = trmod.Translator(cfg)
    trmod.reset_usage()
    raw = load_json(RAW, {})
    languages = [c for c in LANG_ORDER if c != "ru" and c not in CURATED]
    todo = [l for l in languages if not (isinstance(raw.get(l), list) and len(raw.get(l)) == len(KEYS_ORDER))]
    print(f"languages={len(LANG_ORDER)} targets={len(languages)} curated={sorted(CURATED)} pending={len(todo)}", flush=True)

    def one(lang):
        last = None
        for attempt in range(4):
            try:
                out = tr._ds_translate_batch(SRC_TEXT, lang)
                if isinstance(out, list) and len(out) == len(SRC_TEXT) and all(isinstance(x, str) and x.strip() for x in out):
                    return lang, [x.strip().replace("\n", " ") for x in out]
                last = f"bad_shape:{type(out).__name__}:{len(out) if isinstance(out, list) else '?'}"
            except Exception as exc:  # noqa: BLE001
                last = f"{type(exc).__name__}:{str(exc)[:180]}"
            time.sleep(1.0 + attempt * 1.5)
        raise RuntimeError(f"{lang}: {last}")

    errors = []
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(one, l): l for l in todo}
        for fut in cf.as_completed(futs):
            lang = futs[fut]
            try:
                lg, out = fut.result()
            except Exception as exc:  # noqa: BLE001
                errors.append({"lang": lang, "error": str(exc)})
                append_log({"at": now(), "lang": lang, "error": str(exc)})
                continue
            with lock:
                raw[lg] = out
                save_json(RAW, raw)
            append_log({"at": now(), "lang": lg})
    if errors:
        print("ERRORS", json.dumps(errors, ensure_ascii=False), flush=True)
        sys.exit(2)

    strings = {}
    for lang in LANG_ORDER:
        if lang == "ru" and "ru" in CURATED:
            d = CURATED["ru"]
        elif lang in CURATED:
            d = CURATED[lang]
        else:
            out = raw.get(lang)
            if not isinstance(out, list) or len(out) != len(KEYS_ORDER):
                raise SystemExit(f"missing {lang}")
            d = dict(zip(KEYS_ORDER, out))
        clean = {}
        for k in KEYS_ORDER:
            v = d.get(k)
            if not isinstance(v, str) or not v.strip():
                raise SystemExit(f"empty {lang}.{k}")
            clean[k] = v.strip().replace("\n", " ")
        strings[lang] = clean

    cjk = re.compile(r"[\u3400-\u9fff]")
    cyr = re.compile(r"[\u0400-\u04FF]")
    cyr_langs = {"ru", "be", "uk", "bg", "sr", "mk", "kk", "ky", "tg", "mn"}
    problems = []
    for lang, d in strings.items():
        for k, v in d.items():
            if lang not in ("zh", "ja") and cjk.search(v):
                problems.append(f"{lang}.{k}: CJK in non-CJK language: {v!r}")
            if lang not in cyr_langs and cyr.search(v):
                problems.append(f"{lang}.{k}: Cyrillic in non-Cyrillic language: {v!r}")
        if lang not in ("en", "zh", "ru") and d["p44Keep"] == "Keep" and d["p44UndoYes"] == "Remove":
            problems.append(f"{lang}: looks untranslated")
        if len(d["p44EntryTitle"]) > 38:
            problems.append(f"{lang}.p44EntryTitle too long ({len(d['p44EntryTitle'])}): {d['p44EntryTitle']!r}")
        if len(d["p44HomeBtn"]) > 34:
            problems.append(f"{lang}.p44HomeBtn too long ({len(d['p44HomeBtn'])}): {d['p44HomeBtn']!r}")
    print("validation problems:", len(problems))
    for p in problems[:40]:
        print(" -", p)

    meta = {
        "generated_at": now(),
        "model": cfg.get("deepseek_model", "deepseek-chat"),
        "source": "en",
        "manual": sorted(CURATED),
        "languages": len(strings),
        "keys": KEYS_ORDER,
        "note": "P44 mobile shortcut & floating expense card UI; en source + curated zh/ru, other languages via DeepSeek.",
    }
    save_json(MAP, {"_meta": meta, "strings": strings})
    usage = trmod.get_usage_totals()
    save_json(USAGE, {"at": now(), "usage": usage, "errors": errors, "elapsed_s": round(time.time() - t0, 1)})
    print("usage", json.dumps(usage, ensure_ascii=False), "elapsed", round(time.time() - t0, 1), flush=True)
    print("saved", MAP.relative_to(ROOT), "keys", len(KEYS_ORDER), "langs", len(strings), "problems", len(problems), flush=True)
    sys.exit(0 if not problems else 3)


if __name__ == "__main__":
    main()

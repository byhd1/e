# -*- coding: utf-8 -*-
"""等待 DeepSeek Key → 自动批量翻译 → 重新生成 → 推送上线 → 验证。

用法（由后台任务运行）：
    python tools/wait_and_translate.py
检测位置：
    E:\\Deepseek工作区\\deepseek_key.txt   （推荐）
    或  项目根目录/config/deepseek_key.txt
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTER_KEY = Path(r"E:\Deepseek工作区\deepseek_key.txt")
INNER_KEY = ROOT / "config" / "deepseek_key.txt"
LIVE_URL = "https://byhd1.github.io/e/"
LANGS = ["zh-CN", "en", "hi", "si", "bn", "ar", "fr", "he", "fa", "kk",
         "ko", "lt", "dv", "mn", "ur", "tk", "tr", "uz", "uk"]


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def find_key():
    for p in (OUTER_KEY, INNER_KEY):
        try:
            if p.is_file():
                v = p.read_text(encoding="utf-8-sig", errors="ignore").strip()
                if v:
                    return v, p
        except OSError:
            pass
    return "", None


def validate(key):
    payload = json.dumps({
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": "Say OK"}],
        "max_tokens": 5,
        "temperature": 0,
    }).encode()
    req = urllib.request.Request(
        "https://api.deepseek.com/chat/completions", data=payload,
        method="POST", headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "belarus-events/1.0",
        })
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        return bool(data.get("choices")), data
    except Exception as e:  # noqa: BLE001
        return False, str(e)[:300]


def run(cmd, env, timeout=None):
    log("执行: " + " ".join(str(c) for c in cmd[:3]) + " …")
    p = subprocess.run(cmd, cwd=str(ROOT), env=env, timeout=timeout,
                       capture_output=True, text=True, errors="replace")
    tail = (p.stdout or "")[-4000:]
    if tail:
        print(tail, flush=True)
    if p.returncode != 0:
        log(f"命令失败 exit={p.returncode}")
        err = (p.stderr or "")[-2000:]
        if err:
            print(err, flush=True)
    return p.returncode


def live_coverage():
    try:
        url = LIVE_URL + "?v=" + str(int(time.time()))
        req = urllib.request.Request(url, headers={"User-Agent": "check"})
        with urllib.request.urlopen(req, timeout=30) as r:
            html = r.read().decode("utf-8", "replace")
        import re
        m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>',
                      html, re.S)
        ev = json.loads(m.group(1))
        counts = {lg: 0 for lg in LANGS}
        shorts = ["zh", "en", "hi", "si", "bn", "ar", "fr", "he", "fa", "kk",
                  "ko", "lt", "dv", "mn", "ur", "tk", "tr", "uz", "uk"]
        for e in ev:
            tl = e.get("tl") or {}
            for s in shorts:
                if tl.get(s):
                    counts[s] += 1
        return len(ev), counts
    except Exception as e:  # noqa: BLE001
        log(f"读取线上失败: {e}")
        return 0, {}


def main():
    log("后台翻译任务已启动，等待 deepseek_key.txt …")
    deadline = time.time() + 3600
    key = ""
    while time.time() < deadline:
        key, path = find_key()
        if key:
            log(f"检测到 Key（来自 {path}）")
            break
        time.sleep(10)
    if not key:
        log("等待 60 分钟超时，任务结束。你保存 Key 后可以再运行一次。")
        return

    log("验证 Key …")
    ok, info = validate(key)
    if not ok:
        log(f"Key 验证失败: {info}")
        log("请检查 Key 是否正确、是否已充值。")
        return
    log("Key 有效，开始翻译（约 10-25 分钟）…")

    # 保存到项目内（已被 gitignore / 上传排除）
    INNER_KEY.parent.mkdir(parents=True, exist_ok=True)
    INNER_KEY.write_text(key + "\n", encoding="utf-8")
    try:
        INNER_KEY.chmod(0o600)
    except OSError:
        pass

    env = dict(os.environ)
    env["DEEPSEEK_API_KEY"] = key
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    t0 = time.time()
    code = run([sys.executable, str(ROOT / "run.py"), "build"], env)
    log(f"生成完成（{int(time.time() - t0)} 秒），退出码 {code}")
    if code != 0:
        log("构建失败，停止。")
        return

    # 推送上线（会自动触发 GitHub Actions 并等待部署完成）
    log("推送上线 …")
    run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(ROOT / "tools" / "push_update.ps1")], env)

    log("等待线上更新 …")
    time.sleep(45)
    total, counts = live_coverage()
    log(f"线上活动 {total} 条，各语言已翻译条数：")
    for s, n in counts.items():
        log(f"    {s}: {n}/{total}")
    log("全部完成。")
    print("RESULT " + json.dumps({"total": total, "counts": counts},
                                 ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

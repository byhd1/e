# -*- coding: utf-8 -*-
"""临时诊断：在 GitHub Actions 里测试翻译接口可用性。用完即删。"""
import base64
import io
import json
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

API = "https://api.github.com"
OWNER = "leimo724-glitch"
REPO = "belarus-events"
F = Path(r"E:\Deepseek工作区\belarus-events\config\.token.secure")
_ps = Path(r"E:\Deepseek工作区\belarus-events\tests\_tok.txt")
# 用 PowerShell 解密，结果写临时文件后读入再删除
import subprocess
ps = (
    "$f='%s'; $raw=(Get-Content $f -Raw).Trim(); "
    "$sec=ConvertTo-SecureString $raw; "
    "$b=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec); "
    "[Runtime.InteropServices.Marshal]::PtrToStringBSTR($b)"
) % str(F)
tok = subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps],
                     capture_output=True, text=True).stdout.strip()
if not tok:
    raise SystemExit("token 解密失败")

H = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
     "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "dsh-diag",
     "Content-Type": "application/json"}

WF = """name: diagnose-translate
on: workflow_dispatch
jobs:
  d:
    runs-on: ubuntu-latest
    steps:
      - name: test
        run: |
          echo "=== Google translate (ru->zh) ==="
          curl -sS -m 20 -A "Mozilla/5.0" "https://translate.googleapis.com/translate_a/single?client=gtx&sl=ru&tl=zh-CN&dt=t&q=%D0%9A%D0%BE%D0%BD%D1%86%D0%B5%D1%80%D1%82%20%D0%B2%20%D1%84%D0%B8%D0%BB%D0%B0%D1%80%D0%BC%D0%BE%D0%BD%D0%B8%D0%B8" | head -c 400; echo
          echo "=== Google translate (ru->si) ==="
          curl -sS -m 20 -A "Mozilla/5.0" "https://translate.googleapis.com/translate_a/single?client=gtx&sl=ru&tl=si&dt=t&q=%D0%9A%D0%BE%D0%BD%D1%86%D0%B5%D1%80%D1%82" | head -c 400; echo
          echo "=== Google translate (ru->hi) ==="
          curl -sS -m 20 -A "Mozilla/5.0" "https://translate.googleapis.com/translate_a/single?client=gtx&sl=ru&tl=hi&dt=t&q=%D0%9A%D0%BE%D0%BD%D1%86%D0%B5%D1%80%D1%82" | head -c 400; echo
          echo "=== MyMemory ==="
          curl -sS -m 20 "https://api.mymemory.translated.net/get?q=Hello%20world&langpair=en|ru" | head -c 400; echo
          echo "=== LibreTranslate ==="
          curl -sS -m 20 -X POST "https://libretranslate.com/translate" -H "Content-Type: application/json" -d '{"q":"Hello","source":"en","target":"ru","format":"text"}' | head -c 400; echo
"""


def call(method, path, data=None, ok=(200, 201, 204, 404)):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(API + path, data=body, method=method, headers=H)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        if e.code in ok:
            return e.code, {"_err": txt}
        raise RuntimeError(f"{method} {path} -> {e.code}: {txt[:300]}")


def main():
    path = f"/repos/{OWNER}/{REPO}/contents/.github/workflows/diagnose-tr.yml"
    st, info = call("GET", path)
    payload = {"message": "chore: temp diag translate",
               "content": base64.b64encode(WF.encode()).decode(), "branch": "main"}
    if st == 200:
        payload["sha"] = info["sha"]
    call("PUT", path, payload)
    time.sleep(3)
    call("POST", f"/repos/{OWNER}/{REPO}/actions/workflows/diagnose-tr.yml/dispatches",
         {"ref": "main"})
    print("已触发诊断，等待…")
    run_id = None
    for _ in range(40):
        time.sleep(6)
        st, data = call("GET", f"/repos/{OWNER}/{REPO}/actions/workflows/diagnose-tr.yml/runs")
        runs = data.get("workflow_runs", [])
        if runs:
            r = runs[0]
            if r.get("status") == "completed":
                run_id = r["id"]
                break
    if not run_id:
        print("未完成")
        return
    req = urllib.request.Request(
        f"{API}/repos/{OWNER}/{REPO}/actions/runs/{run_id}/logs", headers=H)
    with urllib.request.urlopen(req, timeout=60) as r:
        blob = r.read()
    zf = zipfile.ZipFile(io.BytesIO(blob))
    for name in zf.namelist():
        if "test" in name and name.endswith(".txt"):
            print(zf.read(name).decode("utf-8", "replace")[:5000])
    zf.close()
    st, info = call("GET", path)
    if st == 200:
        call("DELETE", path, {"message": "chore: del diag", "sha": info["sha"],
                              "branch": "main"})
        print("已删除诊断工作流")


if __name__ == "__main__":
    main()

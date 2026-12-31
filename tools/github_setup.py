# -*- coding: utf-8 -*-
"""一次性部署脚本：把项目推上 GitHub、开启 Pages、触发首次自动更新。

用法（三种任选）：
    python tools/github_setup.py --token-file ..\\github_token.txt
    python tools/github_setup.py --token ghp_xxxx
    set GITHUB_TOKEN=ghp_xxxx && python tools/github_setup.py

它会：
 1. 用 token 找到你的 GitHub 账号
 2. 创建公开仓库（默认 belarus-events；已存在则复用）
 3. 把项目代码提交上去（不含 data/、site/ 等生成物）
 4. 开启 GitHub Pages（发布 main 分支的 /docs 目录）
 5. 触发 "更新白俄罗斯活动日历" 工作流，等它跑完
 6. 验证 Pages 网址能打开，并打印访问地址
"""
import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.github.com"
ROOT = Path(__file__).resolve().parent.parent

INCLUDE_DIRS = ["src", "config", ".github", "tools"]
INCLUDE_FILES = [
    "README.md", ".gitignore", "requirements.txt", "run.py",
    "run.bat", "share.bat", "_python.bat", "发布到公网.md", "GitHub自动更新.md",
    "data/translations.json",
    "data/opening_hours_i18n.json",
    "data/events.db",
    "tests/test_price.py",
    "tests/test_classify.py",
    "tests/test_schedule.py",
    "tests/test_dedupe.py",
    "tests/_cdp_r4_discovery_modal_test.js",
    "tests/test_p1.py",
    "tests/_cdp_p1_test.js",
    "tests/test_p1b.py",
    "tests/_cdp_p1b_test.js",
    "tests/test_p2.py",
    "tests/_cdp_p2_test.js",
    "tests/test_p3.py",
    "tests/_cdp_p3_test.js",
    "tests/test_p5.py",
    "tests/_cdp_p5_test.js",
    "tests/test_p6.py",
    "tests/_cdp_p6_test.js",
    "tests/test_p7.py",
    "tests/_cdp_p7_test.js",
    "tests/test_p8.py",
    "tests/_cdp_p8_test.js",
    "tests/test_p9.py",
    "tests/_cdp_p9_test.js",
    "tests/test_p10.py",
    "tests/_cdp_p10_test.js",
    "tests/test_p11.py",
    "tests/_cdp_p11_test.js",
    "tests/test_p12.py",
    "tests/_cdp_p12_test.js",
    "tests/test_p13.py",
    "tests/_cdp_p13_test.js",
    "tests/test_p14.py",
    "tests/_cdp_p14_test.js",
    "tests/test_p15.py",
    "tests/test_p16.py",
    "tests/test_p17.py",
    "tests/_cdp_p17_test.js",
    "tests/test_p18.py",
    "tests/_cdp_p18_test.js",
    "tests/test_p19.py",
    "tests/_cdp_p19_test.js",
    "tests/test_p20.py",
    "tests/_cdp_p20_test.js",
    "tests/test_p21.py",
    "tests/_cdp_p21_test.js",
    "tests/test_p22.py",
    "tests/_cdp_p22_test.js",
    "tests/test_p23.py",
    "tests/_cdp_p23_test.js",
    "tests/test_p24.py",
    "tests/_cdp_p24_test.js",
    "tests/test_p25.py",
    "tests/_cdp_p25_test.js",
    "tests/test_p26.py",
    "tests/_cdp_p26_test.js",
    "tests/test_p27.py",
    "tests/_cdp_p27_test.js",
    "tests/test_p28.py",
    "tests/_cdp_p28_test.js",
    "tests/test_p31.py",
    "tests/_cdp_p31_test.js",
    "tests/test_p32.py",
    "tests/_cdp_p32_test.js",
    "tests/test_p33.py",
    "tests/_cdp_p33_test.js",
"tests/test_p35.py",
"tests/_cdp_p35_test.js",
"tests/test_p36.py",
"tests/_cdp_p36_test.js",
    "tests/test_p37.py",
    "tests/_cdp_p37_test.js",
    "tests/test_p38.py",
    "tests/_cdp_p38_test.js",
"tests/test_p39.py",
"tests/_cdp_p39_test.js",
  "tests/test_p40.py",
  "tests/_cdp_p40_test.js",
  "tests/test_p41.py",
  "tests/_cdp_p41_test.js",
"tests/test_p42.py",
"tests/_cdp_p42_test.js",
"tests/test_p43.py",
"tests/_cdp_p43_test.js",
    "tests/test_p44.py",
    "tests/_cdp_p44_test.js",
    "tests/test_p45.py",
    "tests/test_p46.py",
    "tests/_cdp_p46_test.js",
    "tests/test_p47.py",
    "tests/_cdp_p47_test.js",
    "tests/test_p48.py",
    "tests/_cdp_p48_test.js",
    "tests/test_p49.py",
    "tests/test_p52.py",
    "tests/test_p53.py",
    "tests/_cdp_p53_test.js",
    "tests/test_p54.py",
    "tests/_cdp_p54_test.js",
    "tests/test_p55.py",
    "tests/_cdp_p55_test.js",
        "tests/test_p56.py",
        "tests/_cdp_p56_test.js",
        "tests/test_p57.py",
        "tests/_cdp_p57_test.js",
        "tests/test_p58.py",
        "tests/_cdp_p58_test.js",
        "tests/test_p59.py",
        "tests/test_p60.py",
        "tests/_cdp_p59_test.js",
    "tests/_cdp_p60_test.js",
    "tests/test_p61.py",
    "tests/_cdp_p61_test.js",
    "tests/test_p62.py",
    "tests/test_p63.py",
    "tests/_cdp_p63_test.js",
    "tests/test_p64.py",
]
BINARY_SUFFIX = {".db", ".sqlite", ".sqlite3", ".png"}
REQUIRED_FILES = ["requirements.txt", "run.py", "config/config.json",
                  ".github/workflows/update.yml"]
SKIP_PARTS = {"__pycache__", "data", "site", "tests"}
# 绝不上传到 GitHub 的本地文件
SKIP_NAMES = {".token.secure", "github_token.txt", ".github_token.txt",
              "deepseek_key.txt", ".deepseek_key"}


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def read_text(path):
    return path.read_text(encoding="utf-8-sig", errors="replace")


def collect_files():
    missing = [f for f in REQUIRED_FILES if not (ROOT / f).is_file()]
    if missing:
        raise SystemExit("缺少必需文件：" + "、".join(missing))
    files = []
    for d in INCLUDE_DIRS:
        base = ROOT / d
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            if SKIP_PARTS & set(p.parts):
                continue
            if p.suffix in (".pyc", ".zip", ".db"):
                continue
            if p.suffix == ".png" and "assets" not in p.parts:
                continue
            if p.name in SKIP_NAMES:
                continue
            files.append(p)
    for name in INCLUDE_FILES:
        p = ROOT / name
        if p.is_file():
            files.append(p)
    out = []
    for p in sorted(set(files)):
        rel = p.relative_to(ROOT).as_posix()
        if p.suffix in BINARY_SUFFIX:
            out.append((rel, base64.b64encode(p.read_bytes()).decode(), True))
        else:
            out.append((rel, read_text(p), False))
    return out


def call(method, path, token, data=None, ok=(200, 201, 204)):
    url = API + path
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, method=method, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "belarus-events-setup",
        "Content-Type": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", "replace")
        if e.code in ok:
            return e.code, {}
        raise RuntimeError(f"{method} {path} -> HTTP {e.code}: {body_text[:500]}")


def get_optional(method, path, token, ok=(200, 404)):
    try:
        return call(method, path, token, ok=ok)
    except RuntimeError:
        return 404, {}


def wait_run(token, repo_path, commit_sha, timeout=900):
    log("等待 GitHub Actions 运行…")
    started = time.time()
    run = None
    while time.time() - started < timeout:
        try:
            _, data = call("GET", f"{repo_path}/actions/runs?per_page=20", token)
        except RuntimeError as e:
            log(f"  查询失败（继续等）: {e}")
            time.sleep(10)
            continue
        runs = data.get("workflow_runs", [])
        # 只看我们自己的抓取工作流，别把 Pages 构建当成结果
        ours = [r for r in runs if (r.get("path") or "").endswith("update.yml")]
        run = next((r for r in ours if r.get("head_sha") == commit_sha), None)
        if run is None and ours:
            run = ours[0]
        if run:
            status, concl = run.get("status"), run.get("conclusion")
            log(f"  状态: {status}" + (f" / {concl}" if concl else ""))
            if status == "completed":
                return run
        time.sleep(12)
    return run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", help="GitHub 个人访问令牌（ghp_...）")
    ap.add_argument("--token-file", help="从文件读取 token")
    ap.add_argument("--repo", default="e", help="仓库名")
    ap.add_argument("--private", action="store_true", help="建私有仓库（私有仓库不能用免费 Pages）")
    ap.add_argument("--no-dispatch", action="store_true", help="只配置，不立刻触发构建")
    args = ap.parse_args()

    token = args.token or os.environ.get("GITHUB_TOKEN")
    if not token and args.token_file:
        token = read_text(Path(args.token_file)).strip()
    token = (token or "").strip()
    if not token:
        sys.exit("缺少 token：用 --token / --token-file / 环境变量 GITHUB_TOKEN")

    log("验证 token…")
    _, user = call("GET", "/user", token)
    login = user["login"]
    log(f"账号：{login}")

    repo_path = f"/repos/{login}/{args.repo}"
    log(f"检查仓库 {login}/{args.repo} …")
    status, _ = get_optional("GET", repo_path, token)
    if status == 404:
        log("仓库不存在，创建中…")
        call("POST", "/user/repos", token, {
            "name": args.repo,
            "description": "白俄罗斯活动日历：自动抓取场馆官网与 Telegram 频道，支持中/俄/英三语",
            "private": bool(args.private),
            "auto_init": True,
            "has_issues": False,
            "has_wiki": False,
        })
        time.sleep(3)
        _, repo = call("GET", repo_path, token)
    else:
        _, repo = call("GET", repo_path, token)
        log("仓库已存在，将更新文件")
    branch = repo.get("default_branch") or "main"
    log(f"默认分支：{branch}")

    files = collect_files()
    log(f"准备上传 {len(files)} 个文件：")
    for rel, _content, _b64 in files:
        log(f"   · {rel}")

    # 取基线 commit / tree
    status, ref = get_optional("GET", f"{repo_path}/git/ref/heads/{branch}", token)
    entries = []
    for rel, content, is_b64 in files:
        if is_b64:
            # 二进制文件（如 SQLite 数据库）必须先用 Blobs API 上传
            _, blob = call("POST", f"{repo_path}/git/blobs", token,
                           {"content": content, "encoding": "base64"})
            entries.append({"path": rel, "mode": "100644", "type": "blob",
                            "sha": blob["sha"]})
        else:
            entries.append({"path": rel, "mode": "100644", "type": "blob",
                            "content": content})
    need_docs = True
    base_sha = base_tree = None
    if status == 200:
        base_sha = ref["object"]["sha"]
        _, base_commit = call("GET", f"{repo_path}/git/commits/{base_sha}", token)
        base_tree = base_commit["tree"]["sha"]
        try:
            _, bt = call("GET", f"{repo_path}/git/trees/{base_tree}?recursive=1", token)
            need_docs = not any((e.get("path") or "").startswith("docs/")
                                for e in bt.get("tree", []))
        except RuntimeError:
            need_docs = True
    if need_docs:
        # 还没有 docs/ 目录时先放占位页，让 Pages 能立刻构建；
        # 第一次工作流跑完会被真正的网站覆盖。
        log("写入占位首页 docs/index.html（让 Pages 先能构建）")
        entries.append({
            "path": "docs/index.html", "mode": "100644", "type": "blob",
            "content": ("<!doctype html><html><head><meta charset=\"utf-8\">"
                        "<title>正在部署…</title><meta name=\"viewport\" "
                        "content=\"width=device-width,initial-scale=1\"></head>"
                        "<body style=\"font-family:sans-serif;text-align:center;"
                        "padding:60px 20px\"><h2>正在首次构建活动日历…</h2>"
                        "<p>GitHub Actions 正在抓取活动，几分钟后刷新本页即可。</p>"
                        "</body></html>"),
        })
        entries.append({"path": "docs/.nojekyll", "mode": "100644",
                        "type": "blob", "content": "\n"})
    if status == 200:
        base_sha = ref["object"]["sha"]
        _, base_commit = call("GET", f"{repo_path}/git/commits/{base_sha}", token)
        base_tree = base_commit["tree"]["sha"]
        _, tree = call("POST", f"{repo_path}/git/trees", token,
                       {"base_tree": base_tree, "tree": entries})
        _, commit = call("POST", f"{repo_path}/git/commits", token, {
            "message": "feat: 白俄罗斯活动日历（自动抓取 + GitHub Pages 自动发布）",
            "tree": tree["sha"],
            "parents": [base_sha],
        })
        call("PATCH", f"{repo_path}/git/refs/heads/{branch}", token,
             {"sha": commit["sha"], "force": False})
    else:
        _, tree = call("POST", f"{repo_path}/git/trees", token, {"tree": entries})
        _, commit = call("POST", f"{repo_path}/git/commits", token, {
            "message": "feat: 白俄罗斯活动日历（自动抓取 + GitHub Pages 自动发布）",
            "tree": tree["sha"],
            "parents": [],
        })
        call("POST", f"{repo_path}/git/refs", token,
             {"ref": f"refs/heads/{branch}", "sha": commit["sha"]})
    commit_sha = commit["sha"]
    log(f"已推送提交：{commit_sha[:10]}")

    # 开启 Pages（发布 /docs 目录，branch 模式）
    log("开启 GitHub Pages（发布 /docs 目录）…")
    pages_body = {"source": {"branch": branch, "path": "/docs"}}
    st, _ = call("POST", f"{repo_path}/pages", token, pages_body,
                 ok=(201, 409, 422))
    if st != 201:
        try:
            call("PUT", f"{repo_path}/pages", token, pages_body)
            log("  Pages 已存在，更新发布源为 /docs")
        except RuntimeError as e:
            log(f"  更新 Pages 设置失败（可能已正确配置）：{e}")

    # 触发工作流
    if not args.no_dispatch:
        log("触发首次自动构建…")
        try:
            call("POST", f"{repo_path}/actions/workflows/update.yml/dispatches",
                 token, {"ref": branch}, ok=(204,))
        except RuntimeError as e:
            log(f"  触发失败，改为等待下次定时运行：{e}")

        run = wait_run(token, repo_path, commit_sha)
        if run:
            log(f"运行结果：{run.get('status')} / {run.get('conclusion')}")
            log(f"运行详情：{run.get('html_url')}")
            if run.get("conclusion") != "success":
                log("运行未成功，尝试读取失败步骤…")
                try:
                    _, jobs = call("GET", f"{repo_path}/actions/runs/{run['id']}/jobs", token)
                    for job in jobs.get("jobs", []):
                        for step in job.get("steps", []):
                            if step.get("conclusion") == "failure":
                                log(f"  失败步骤：{step.get('name')}")
                except RuntimeError as e:
                    log(f"  读取失败：{e}")

    # 等 Pages 构建完成并验证
    log("等待 Pages 部署…")
    html_url = ""
    for _ in range(30):
        st, pages = get_optional("GET", f"{repo_path}/pages", token)
        if st == 200:
            html_url = pages.get("html_url") or ""
            pstatus = pages.get("status")
            log(f"  Pages 状态：{pstatus}  {html_url}")
            if pstatus in ("built", "enabled") and html_url:
                break
        time.sleep(10)

    if html_url:
        log("验证网站可访问性…")
        for _ in range(20):
            try:
                req = urllib.request.Request(html_url, headers={"User-Agent": "setup-check"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    text = resp.read().decode("utf-8", "replace")
                if resp.status == 200 and ("data-lang" in text or "events-data" in text):
                    log("✅ 网站已上线，内容正确")
                    break
            except Exception as e:  # noqa: BLE001
                log(f"  还不通（{type(e).__name__}），20 秒后重试…")
            time.sleep(20)

    print("\n" + "=" * 62)
    print("部署完成")
    print(f"  仓库：     https://github.com/{login}/{args.repo}")
    print(f"  自动更新： 每天 09:00–21:00（明斯克时间）每小时一次，也可在 Actions 页手动运行")
    print(f"  网站地址： {html_url or 'https://' + login + '.github.io/' + args.repo + '/'}")
    print("=" * 62)


if __name__ == "__main__":
    main()

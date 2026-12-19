# -*- coding: utf-8 -*-
"""程序入口。用法见 README.md 或直接双击 run.bat。"""
import sys
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

# Windows 控制台默认编码可能打不出俄语/中文，统一切到 UTF-8
try:
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from src import pipeline  # noqa: E402

if __name__ == "__main__":
    _cmd = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "all"
    if _cmd == "archive":
        # P12.1：手动归档浏览量（读 Abacus → docs/pageviews-history.json + site 副本；不写入计数）
        from src.pageviews_archive import update_archive
        raise SystemExit(0 if update_archive() else 1)
    pipeline.main()
    # P12.1：每次 all（含 GitHub Actions 每小时自动更新）结束后归档全部历史（≥1 年，不裁剪）
    # build/update/stats 等本地命令默认不访问计数服务，避免测试/构建产生额外请求。
    if _cmd == "all" or os.environ.get("GITHUB_ACTIONS") == "true":
        try:
            from src.pageviews_archive import update_archive
            update_archive()
        except Exception as _e:  # noqa: BLE001
            print(f"[archive] WARN: {_e}（不影响活动站点构建）")

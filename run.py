# -*- coding: utf-8 -*-
"""程序入口。用法见 README.md 或直接双击 run.bat。"""
import sys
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
    pipeline.main()

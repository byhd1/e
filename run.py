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
        ok = update_archive()
        try:
            from src.ops_cost import update_costs
            update_costs()
        except Exception as _e:  # noqa: BLE001
            print(f"[costs] WARN: {_e}")
        raise SystemExit(0 if ok else 1)
    if _cmd == "costs":
        # P14：手动刷新运营成本账本（Actions 公开统计 + 账本；不含本进程外 usage）
        from src.ops_cost import update_costs
        update_costs()
        raise SystemExit(0)
    if _cmd == "quality":
        # P17：手动刷新数据质量指标（覆盖率/来源健康/LLM/取消改期 7 天回查/黄金样本）
        from src.quality_report import update_quality
        update_quality()
        raise SystemExit(0)
    pipeline.main()
    # P12.1：每次 all（含 GitHub Actions 每小时自动更新）结束后归档全部历史（≥1 年，不裁剪）
    # build/update/stats 等本地命令默认不访问计数服务，避免测试/构建产生额外请求。
    if _cmd == "all" or os.environ.get("GITHUB_ACTIONS") == "true":
        try:
            from src.pageviews_archive import update_archive
            update_archive()
        except Exception as _e:  # noqa: BLE001
            print(f"[archive] WARN: {_e}（不影响活动站点构建）")
        # P14：写入运营成本账本（DeepSeek 真实 token usage + Actions 分钟 + 免费项；保留全部历史）
        try:
            from src import translate as _tr
            from src import llm_extract as _llm
            _t = _tr.get_usage_totals(); _l = _llm.usage_totals()
            _usage = {k: int(_t.get(k, 0)) + int(_l.get(k, 0)) for k in ("calls", "prompt_tokens", "completion_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "total_tokens")}
            from src.ops_cost import update_costs
            update_costs(usage=_usage)
        except Exception as _e:  # noqa: BLE001
            print(f"[costs] WARN: {_e}（不影响活动站点构建）")
        # P17：质量指标（覆盖率/来源健康/LLM 审计/取消改期回查/黄金样本）写 docs/quality.json
        try:
            from src.quality_report import update_quality
            update_quality()
        except Exception as _e:  # noqa: BLE001
            print(f"[quality] WARN: {_e}（不影响活动站点构建）")

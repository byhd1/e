# -*- coding: utf-8 -*-
"""P54 采集器包：fetchers → gate → core，对外仅暴露 collect 与 gate。"""
from .core import collect, protected_urls
from .gate import PROMPT_VERSION, evaluate_candidates, content_hash, normalize_decision
from .schema import ensure_schema

__all__ = ["collect", "protected_urls", "evaluate_candidates", "PROMPT_VERSION",
           "content_hash", "normalize_decision", "ensure_schema"]

# -*- coding: utf-8 -*-
"""
free_token_router.py — 免费 Token 池路由
优先级：本地 L1(免费) > 本地 ollama(免费) > L3 云端(付费，有额度才用)
接口：route_request(prompt) -> {channel, answer, cost}
"""
from __future__ import annotations
import os, time
from typing import Literal


def _l1(prompt: str) -> str:
    import subprocess
    cmd = os.environ.get("L1_CMD")
    if not cmd:
        return None
    try:
        r = subprocess.run(cmd, input=prompt, capture_output=True,
                          text=True, encoding="utf-8", timeout=5)
        return r.stdout.strip() or None
    except Exception:
        return None


def _ollama(prompt: str) -> str:
    try:
        import requests
        r = requests.post("http://127.0.0.1:11434/api/generate",
                        json={"model": "qwen:0.5b", "prompt": prompt, "stream": False},
                        timeout=5)
        return r.json().get("response") or None
    except Exception:
        return None


def _l3(prompt: str) -> str:
    if not os.environ.get("DEEPSEEK_AUTH"):
        return None
    try:
        import sys
        sys.path.insert(0, os.path.dirname(__file__))
        from cloud_gateway import cloud_chat
        return cloud_chat(prompt)
    except Exception:
        return None


# 月预算计数器（简单内存版）
_month_spend_calls = 0
MONTH_QUOTA = 500  # L3 每月最多 500 次


def route_request(prompt: str) -> dict:
    """按免费优先路由。"""
    global _month_spend_calls
    t0 = time.time()
    # Tier 1: 本地 L1
    ans = _l1(prompt)
    if ans:
        return {"channel": "L1_local", "cost": 0.0, "answer": ans,
                "elapsed": round(time.time() - t0, 2)}
    # Tier 2: ollama
    ans = _ollama(prompt)
    if ans:
        return {"channel": "ollama", "cost": 0.0, "answer": ans,
                "elapsed": round(time.time() - t0, 2)}
    # Tier 3: L3 云端（有额度才用）
    if _month_spend_calls < MONTH_QUOTA:
        ans = _l3(prompt)
        if ans:
            _month_spend_calls += 1
            return {"channel": "L3_cloud", "cost": 0.001, "answer": ans,
                    "elapsed": round(time.time() - t0, 2),
                    "month_quota_left": MONTH_QUOTA - _month_spend_calls}
    # Tier 4: 兜底
    return {"channel": "fallback", "cost": 0.0,
            "answer": "（本地和云端都暂时不可用，稍后再试）",
            "elapsed": round(time.time() - t0, 2)}


if __name__ == "__main__":
    import json
    print(json.dumps(route_request("测试"), ensure_ascii=False, indent=2))

"""P2-8：静默降级统一计数器。

系统里有多处「静默降级」——免费层切本地层、OCR 主轨切 WinOCR、桌宠启动失败
切空状态、LLM 网关沿链 fallback——以前用户完全感知不到。本模块把这些降级点
统一登记到一个进程内的线程安全 dict，供状态栏小字提示与排障使用。

仅依赖标准库。对外 API：
  - register_degrade(point, reason="")  累加 count，刷新 last_time / reason
  - get_snapshot() -> dict              当前所有降级点快照 {point: {count,last_time,reason}}
  - get_summary_text() -> str           "N项能力降级"，无降级返回 ""
  - clear()                            测试用，清空全部
"""

from __future__ import annotations

import threading
import time
from typing import Dict

_lock = threading.Lock()
_state: Dict[str, Dict] = {}


def register_degrade(point: str, reason: str = "") -> None:
    """登记一次降级事件。同一点位累加 count，并刷新最近时间与原因。"""
    if not point:
        return
    now = time.time()
    with _lock:
        entry = _state.get(point)
        if entry is None:
            _state[point] = {"count": 1, "last_time": now, "reason": reason or ""}
        else:
            entry["count"] = int(entry.get("count", 0)) + 1
            entry["last_time"] = now
            if reason:
                entry["reason"] = reason


def get_snapshot() -> dict:
    """返回当前所有降级点的深拷贝快照，供 UI 渲染。"""
    with _lock:
        return {
            k: {"count": int(v.get("count", 0)),
                "last_time": float(v.get("last_time", 0.0)),
                "reason": str(v.get("reason", ""))}
            for k, v in _state.items()
        }


def get_summary_text() -> str:
    """如 "3项能力降级"；无任何降级点返回 ""。"""
    with _lock:
        n = len(_state)
    if n <= 0:
        return ""
    return f"{n}项能力降级"


def clear() -> None:
    """清空全部降级计数（测试用）。"""
    with _lock:
        _state.clear()

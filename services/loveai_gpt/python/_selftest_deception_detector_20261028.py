# -*- coding: utf-8 -*-
"""_selftest_deception_detector_20261028.py — deception_detector CUSUM 接线正确性自测。

修复前 bug（analyze() 内 2.5 CUSUM 段）：
  1) baseline 真实键是 reply_lag.{mean_min,std_min}，代码却读
     response_time_mean/response_time_std（不存在→默认 0/1）；
  2) 把模块内已定义的 individual_zscore 误写成未定义的 _zscore。
  → baseline 可用(>=90天跨度) 且 近期>=3条消息时，analyze() 直接
    NameError: name '_zscore' is not defined，整个反伪装模块被 orchestrator
    的超时兜底吞成"模块失败"，生产环境静默失效。

跑法：.venv\\Scripts\\python.exe services\\loveai_gpt\\python\\_selftest_deception_detector_20261028.py
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.deception_detector import (  # noqa: E402
    DeceptionDetector,
    individual_zscore,
    cusum_update,
    cusum_alarm,
)

PASS = 0
FAIL = 0


def check(name: str, cond: bool) -> None:
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  PASS  {name}")
    else:
        FAIL += 1
        print(f"  FAIL  {name}")


def _build_messages():
    now = datetime(2026, 10, 28, 12, 0, 0)
    msgs = []
    # 基线 received 消息拉宽到 100..240 天（>MIN_BASELINE_DAYS=90）
    for i in range(8):
        t = now - timedelta(days=100 + i * 20)
        msgs.append({"direction": "sent", "content": "在干嘛呀",
                     "created_at": t.strftime("%Y-%m-%d %H:%M:%S")})
        msgs.append({"direction": "received", "content": "加班呢你呢",
                     "created_at": (t + timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S")})
    # 近期 >=3 条
    for i in range(4):
        t = now - timedelta(days=i + 1)
        d = "sent" if i % 2 == 0 else "received"
        msgs.append({"direction": d,
                     "content": "挺好的周末见面吧" if d == "received" else "好呀",
                     "created_at": t.strftime("%Y-%m-%d %H:%M:%S")})
    return msgs


def main() -> int:
    dc = DeceptionDetector()
    msgs = _build_messages()

    print("[A] analyze() 在 baseline 可用且近期>=3条时不再抛 NameError：")
    raised_nameerror = False
    result = None
    try:
        result = dc.analyze("p_selftest", msgs)
    except NameError as e:
        raised_nameerror = "_zscore" in str(e)
    check("analyze 正常返回（未再抛 NameError: _zscore）", not raised_nameerror and isinstance(result, dict))
    check("data_sufficient=True（真的走到了 CUSUM 段）", result is not None and result.get("data_sufficient") is True)

    print("[B] z-score 函数行为（individual_zscore）：")
    check("std<=0 时 z=0（无除零）", individual_zscore(10.0, 5.0, 0.0) == 0.0)
    check("z=(value-mean)/std 正确", abs(individual_zscore(7.0, 5.0, 2.0) - 1.0) < 1e-9)

    print("[C] CUSUM 双侧累加/报警数学正确：")
    s_hi = s_lo = 0.0
    for _ in range(10):
        s_hi, s_lo = cusum_update(s_hi, s_lo, 6.0, target=0.0, drift=0.5)
    check("持续正漂移触发 up 报警", cusum_alarm(s_hi, s_lo) == "up")

    print(f"\n==== SELFTEST RESULT: PASS={PASS} FAIL={FAIL} ====")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

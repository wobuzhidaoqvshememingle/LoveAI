# -*- coding: utf-8 -*-
"""bench_deception_cusum_20261030.py — CUSUM 变点检测优化前后对比。

合成特征流（1000 步）：
  * 0..599：正常段。基底 ~N(0,1)，叠加缓慢基线漂移（随机游走，步长 0.02，
    模拟作息/工作周期引起的正常基线漂移——专门压"固定 target"的旧实现）；
  * 600：注入欺骗变点，均值上移 +2.5σ。

对比两组：
  BEFORE: 固定 target=0、固定 drift=0.5(原始量纲)、固定报警阈值 ±5.0(原始量纲)、
          无预热（cusum_update / cusum_alarm 旧行为原样调用）。
  AFTER : AdaptiveBaseline(alpha=0.05, warmup=30) 在线 EWMA 均值/方差，
          逐点标准化 z=(x-mean)/std，drift=0.5(z 量纲)，报警阈值 5.0(z 量纲)，
          基线未建立(warmup 未满)前不报警。

指标（5 个随机种子，均值±总体标准差）：
  * 假阳率 FP：正常段(0..599)内的报警次数
  * 检出延迟：变点(600)到首次报警的步数；未检出记 1000 罚分

跑法：.venv\\Scripts\\python.exe scripts\\bench_deception_cusum_20261030.py
"""
from __future__ import annotations

import math
import os
import random
import statistics
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.deception_detector import (  # noqa: E402
    AdaptiveBaseline,
    cusum_alarm,
    cusum_update,
)

N = 1000
CHANGE = 600
SHIFT = 2.5
DRIFT_WANDER = 0.02
SEEDS = [7, 17, 27, 37, 47]


def make_stream(seed: int) -> list[float]:
    rng = random.Random(seed)
    drift = 0.0
    out = []
    for i in range(N):
        drift += rng.gauss(0, DRIFT_WANDER)
        drift = max(-1.0, min(1.0, drift))
        x = drift + rng.gauss(0, 1.0)
        if i >= CHANGE:
            x += SHIFT
        out.append(x)
    return out


def run_before(stream: list[float]) -> dict:
    """旧版：固定 target/drift/阈值，无预热。"""
    s_hi = s_lo = 0.0
    fp = 0
    alarm_step = None
    for i, x in enumerate(stream):
        s_hi, s_lo = cusum_update(s_hi, s_lo, x, 0.0, 0.5)
        a = cusum_alarm(s_hi, s_lo)
        if a:
            if i < CHANGE:
                fp += 1
            elif alarm_step is None:
                alarm_step = i
            s_hi, s_lo = 0.0, 0.0
    delay = (alarm_step - CHANGE) if alarm_step is not None else N
    return {"fp": fp, "delay": delay}


def run_after(stream: list[float]) -> dict:
    """新版：EWMA 自适应基线 + 标准化 CUSUM + 预热门槛。"""
    ab = AdaptiveBaseline(alpha=0.05, warmup=30)
    s_hi = s_lo = 0.0
    fp = 0
    alarm_step = None
    for i, x in enumerate(stream):
        st = ab.update(x)
        if not st["ready"]:
            continue  # 基线未建立前不报（防早期噪声误报）
        z = ab.standardized(x)
        s_hi, s_lo = cusum_update(s_hi, s_lo, z, 0.0, 0.5)
        a = cusum_alarm(s_hi, s_lo)
        if a:
            if i < CHANGE:
                fp += 1
            elif alarm_step is None:
                alarm_step = i
            s_hi, s_lo = 0.0, 0.0
    delay = (alarm_step - CHANGE) if alarm_step is not None else N
    return {"fp": fp, "delay": delay}


def agg(name: str, fn) -> dict:
    fps, delays = [], []
    for s in SEEDS:
        stream = make_stream(s)
        r = fn(stream)
        fps.append(r["fp"])
        delays.append(r["delay"])
    res = {
        "name": name,
        "fp_mean": statistics.mean(fps),
        "fp_std": statistics.pstdev(fps),
        "delay_mean": statistics.mean(delays),
        "delay_std": statistics.pstdev(delays),
    }
    print(f"[{name}] FP={res['fp_mean']:.2f}±{res['fp_std']:.2f}  "
          f"检出延迟={res['delay_mean']:.1f}±{res['delay_std']:.1f} 步")
    return res


def main() -> int:
    print(f"=== bench_deception_cusum  N={N} 变点@{CHANGE} 漂移+{SHIFT}σ ===")
    before = agg("BEFORE 固定target+固定阈值", run_before)
    after = agg("AFTER  EWMA自适应+标准化+预热", run_after)
    print("---- 汇总 ----")
    print(f"假阳次数: {before['fp_mean']:.2f} -> {after['fp_mean']:.2f}")
    print(f"检出延迟: {before['delay_mean']:.1f} -> {after['delay_mean']:.1f} 步")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""_selftest_direction_compass_20261028.py — direction_compass 算法层正确性自测。

验证点（对应 direction_compass.py 模块自身设计注释 R3.3-23）：
  内部闸门 aligned 判定必须用【未封顶】的 alignment_score_raw；
  封顶后的 alignment_score 只用于对外展示（永不回 1.0）。

修复前 bug：evaluate() 里 aligned 误用封顶后的 alignment_score。
当 snapshot 只给 3 个 metric（evidence_n=3<5 → cap_score 封顶到 0.30）时，
raw=0.5（三闸门全 pass、无漂移）也会因 0.30<0.45 被误判 aligned=False。

跑法： .venv\\Scripts\\python.exe services\\loveai_gpt\\python\\_selftest_direction_compass_20261028.py
"""
from __future__ import annotations

import os
import sys

# 定位工程根（本文件在 <root>/services/loveai_gpt/python/ 下）
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.direction_compass import DirectionCompass  # noqa: E402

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


def main() -> int:
    dc = DirectionCompass()

    # 场景 A：raw 对齐分 0.5（3 个 metric），三闸门全 pass、无漂移。
    # 设计口径：内部闸门用未封顶 0.5>=0.45 → aligned=True；
    # 对外展示分仍被 cap_score 压到 0.30（证据少）。
    snap_a = {
        "strategy_text": "推进关系，修复冲突，给她空间降温",
        "metrics": {"mutual": 0.5, "reciprocity": 0.5, "repair": 0.5},
    }
    r_a = dc.evaluate("p_selftest_a", snap_a)
    print("[A] 3 metric raw=0.5，闸门全 pass：")
    check("展示分被诚实封顶(<0.45，证据少)", r_a["alignment_score"] is not None and r_a["alignment_score"] < 0.45)
    check("内部闸门用未封顶值→aligned=True", r_a["aligned"] is True)

    # 场景 B：raw 对齐分 0.2（三闸门全 pass、无漂移），本来就不该对齐。
    # 确认修复没有把"真不对齐"也放过。
    snap_b = {
        "strategy_text": "推进关系，修复冲突，给她空间降温",
        "metrics": {"mutual": 0.2, "reciprocity": 0.2, "repair": 0.2},
    }
    r_b = dc.evaluate("p_selftest_b", snap_b)
    print("[B] 3 metric raw=0.2，闸门全 pass：")
    check("raw=0.2<0.45→aligned=False（真不对齐仍被拦）", r_b["aligned"] is False)

    # 场景 C：展示分永不回 1.0（数字诚实硬红线没被修复破坏）。
    snap_c = {
        "strategy_text": "推进关系，修复冲突，给她空间降温",
        "metrics": {k: 1.0 for k in (
            "mutual", "commitment_kept", "intimacy", "passion", "bonding",
            "repair", "reciprocity", "stability", "satisfaction")},
    }
    r_c = dc.evaluate("p_selftest_c", snap_c)
    print("[C] 9 metric 全 1.0：")
    check("展示分永不等于 1.0（HONEST_SCORE_CEILING=0.99）",
          r_c["alignment_score"] is not None and r_c["alignment_score"] < 1.0)

    print(f"\n==== SELFTEST RESULT: PASS={PASS} FAIL={FAIL} ====")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""Critic 打回重做闭环。

铁律：
  - 不通过不是「降级跳过」，而是「带具体批评打回重做」；
  - 达到 max_rounds 仍不通过，如实报未通过，不许包装成通过。

quality_fn(candidate) -> dict:
    {"passed": bool, "critique": str, "revised": <可选, 重写后的候选>}

重做候选的来源（按优先级）：
  1. quality_fn 返回里带 "revised"，直接采用；
  2. 调用方提供 revise_fn(candidate, critique) -> new_candidate；
  3. 都没有 -> 不假装能改，立即停在 no_redo_mechanism。
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

STOP_PASSED = "passed"
STOP_MAX_ROUNDS = "max_rounds_exhausted"
STOP_NO_REDO = "no_redo_mechanism"


class CriticLoop:
    """把候选交给 Critic 审，不通过就带批评打回重做，直到通过或到上限。"""

    def run(
        self,
        candidate: Any,
        quality_fn: Callable[[Any], Dict[str, Any]],
        max_rounds: int = 3,
        revise_fn: Optional[Callable[[Any, str], Any]] = None,
    ) -> Dict[str, Any]:
        if max_rounds < 1:
            raise ValueError("max_rounds 必须 >= 1")
        history: List[Dict[str, Any]] = []
        current = candidate
        final: Any = None
        stopped_reason = STOP_MAX_ROUNDS

        for rnd in range(1, max_rounds + 1):
            verdict = quality_fn(current)
            if not isinstance(verdict, dict):
                raise TypeError("quality_fn 必须返回 dict")
            passed = bool(verdict.get("passed", False))
            critique = str(verdict.get("critique", ""))
            history.append({"round": rnd, "passed": passed, "critique": critique})

            if passed:
                final = current
                stopped_reason = STOP_PASSED
                break

            # 未通过 -> 带具体批评打回，尝试拿到重写后的候选
            revised = verdict.get("revised")
            if revised is not None:
                current = revised
            elif callable(revise_fn):
                current = revise_fn(current, critique)
            else:
                # 没有重做机制：不能假装修过了，如实停
                final = current
                stopped_reason = STOP_NO_REDO
                break
        else:
            # 循环自然跑完（未 break）= 达到 max_rounds 仍未通过
            final = current
            stopped_reason = STOP_MAX_ROUNDS

        return {
            "final": final,
            "passed": stopped_reason == STOP_PASSED,
            "rounds": len(history),
            "history": history,
            "stopped_reason": stopped_reason,
        }

# -*- coding: utf-8 -*-
"""第一性原理总闸（动手前三问）。

在动手实现/回答前强制过三问：
  1. essence       本质是什么？
  2. premise       用户说的前提成立吗？
  3. root_solution 从最基本事实怎么重新推？

轻量任务（默认 heavy=False）：三问在心里过一遍即可，evaluate 默认放行；
重量任务 heavy=True：要求三问都写下明确答案，缺任何一问即 blocked。
若 premise 被回答为「不成立/假设错」之类，无论轻重都 blocked，
并给出「先别往下走」的提示。

纯标准库，import 无副作用。
"""
from __future__ import annotations

ESSENCE_Q = "本质是什么？"
PREMISE_Q = "用户说的前提成立吗？"
ROOT_SOLUTION_Q = "从最基本事实怎么重新推？"

QUESTION_KEYS = ("essence", "premise", "root_solution")

# premise 回答里出现这些措辞 = 前提被否 → 一律阻断
PREMISE_BLOCK_MARKERS = (
    "不成立",
    "前提错",
    "假设错",
    "假设不成立",
    "站不住",
    "不属实",
    "虚假前提",
    "前提有问题",
)

BLOCK_ADVICE = "前提不成立，先别往下走：回到用户那里核对前提，或改用成立的前提再推。"
MISSING_ADVICE = "重量任务需要把三问都写下来再过闸；缺哪问补哪问。"


class FirstPrinciplesGate:
    """第一性原理总闸。"""

    def ask(self, task: str) -> dict:
        """返回动手前三问（交给回答者/实现者作答）。"""
        return {
            "essence": ESSENCE_Q,
            "premise": PREMISE_Q,
            "root_solution": ROOT_SOLUTION_Q,
        }

    def evaluate(self, answers: dict, heavy: bool = False) -> dict:
        """检查三问回答。

        answers: {essence: str, premise: str, root_solution: str}
        heavy: 重量任务要求三问都写下答案；轻量（默认）只在前提被否时阻断。
        返回 {blocked, failed, results, advice, heavy}。
        """
        results = {}
        failed = []
        advice_parts = []
        premise_killed = False
        heavy_missing = False

        for key in QUESTION_KEYS:
            raw = "" if answers is None else answers.get(key, "")
            ans = str(raw or "").strip()
            missing = ans == ""
            contradiction = key == "premise" and any(
                marker in ans for marker in PREMISE_BLOCK_MARKERS
            )
            if contradiction:
                passed = False
                reason = "前提被回答为不成立"
                premise_killed = True
            elif missing:
                passed = not heavy  # 轻量缺答放行；重量缺答阻断
                reason = "未写下答案"
                if heavy:
                    heavy_missing = True
            else:
                passed = True
                reason = "已回答"
            results[key] = {"answer": ans, "passed": passed, "reason": reason}
            if not passed:
                failed.append(key)

        if premise_killed:
            advice_parts.append(BLOCK_ADVICE)
        if heavy_missing:
            advice_parts.append(MISSING_ADVICE)

        return {
            "blocked": bool(failed),
            "failed": failed,
            "results": results,
            "advice": " ".join(advice_parts),
            "heavy": heavy,
        }

# -*- coding: utf-8 -*-
"""记忆蒸馏触发器 —— 把反复出现的操作模式「提议」固化为技能。

观察到同一类操作在相似上下文里重复发生 ≥3 次时，说明这里有可复用的流程，
值得蒸馏成一条技能。本模块**只记录、只提议，绝不自动写入**——技能必须经人
确认后才固化。纯标准库、import 无副作用；进程重启前用 save_state/load_state
保住计数。
"""
from __future__ import annotations

import json
import re
from typing import Any

_TOKEN_RE = re.compile(r"[a-z0-9]+|[\u4e00-\u9fff]")


def _tokens(text: str) -> set:
    return set(_TOKEN_RE.findall((text or "").lower()))


def _jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class MemoryDistiller:
    """按 op_key 累积操作计数，满足频次+相似即产出蒸馏候选。"""

    MIN_COUNT = 3            # 同一 op_key 至少出现次数
    MIN_SIMILARITY = 0.3     # 上下文两两 Jaccard 均值阈值

    def __init__(self):
        # op_key -> [context, ...]
        self._ops: dict = {}

    # ------------------------------------------------------------------ API
    def record_operation(self, op_key: str, context: str = "") -> None:
        """记录一次操作及其上下文。"""
        if not op_key:
            return
        self._ops.setdefault(op_key, []).append(context or "")

    def check_trigger(self) -> list:
        """扫描全部 op_key，返回达到触发条件的蒸馏候选列表。

        候选结构：``{op_key, count, evidence_contexts, suggested_skill_name}``。
        """
        candidates = []
        for op_key, contexts in self._ops.items():
            if len(contexts) < self.MIN_COUNT:
                continue
            if self._mean_pairwise_similarity(contexts) < self.MIN_SIMILARITY:
                continue
            evidence = list(dict.fromkeys(c for c in contexts if c))  # 去重保序
            candidates.append({
                "op_key": op_key,
                "count": len(contexts),
                "evidence_contexts": evidence,
                "suggested_skill_name": self._skill_name(op_key),
            })
        return candidates

    def propose_skill(self, candidate: dict) -> dict:
        """把蒸馏候选展开成一份技能提议（含触发条件/步骤骨架/验证方法）。

        仅返回提议 dict，**不写盘、不改状态**，等人工确认后再固化。
        """
        op_key = candidate.get("op_key", "unknown")
        return {
            "skill_name": candidate.get("suggested_skill_name") or self._skill_name(op_key),
            "trigger_condition": (
                f"检测到操作 '{op_key}' 累计出现 {candidate.get('count', 0)} 次，"
                f"且上下文相似度均值 ≥ {self.MIN_SIMILARITY:.1f}"
            ),
            "steps": [
                f"收集 {candidate.get('count', 0)} 次 '{op_key}' 的相似上下文样本",
                "归纳样本中重复出现的操作步骤、前置条件与分支",
                "将步骤固化为可复用技能流程（含异常分支与兜底）",
            ],
            "verification": "回放历史相似上下文，对比新技能产出与人工预期，一致后方可启用",
            "requires_human_confirmation": True,
        }

    def save_state(self, path: str) -> None:
        """把计数状态序列化到 JSON 文件。"""
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"ops": self._ops}, fh, ensure_ascii=False, indent=2)

    def load_state(self, path: str) -> None:
        """从 JSON 文件恢复计数状态（覆盖当前内存状态）。"""
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self._ops = {k: list(v) for k, v in (data.get("ops") or {}).items()}

    # ------------------------------------------------------------- internal
    @classmethod
    def _mean_pairwise_similarity(cls, contexts: list) -> float:
        token_sets = [_tokens(c) for c in contexts]
        scores = []
        for i in range(len(token_sets)):
            for j in range(i + 1, len(token_sets)):
                scores.append(_jaccard(token_sets[i], token_sets[j]))
        return sum(scores) / len(scores) if scores else 0.0

    @staticmethod
    def _skill_name(op_key: str) -> str:
        cleaned = re.sub(r"[^a-z0-9_\u4e00-\u9fff]+", "_", op_key.lower()).strip("_")
        return f"skill_{cleaned or 'op'}"

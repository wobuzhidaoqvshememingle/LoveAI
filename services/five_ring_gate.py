# -*- coding: utf-8 -*-
"""五环检查（交付前必过）。

五环：
  main_hub      —— 主中枢命中
  data_source   —— 动态决策是否有数据源
  analysis      —— 有无清洗/建模/分析
  expression    —— 有无图表/文书/表达
  verification  —— 有无复算/溯源/可打开

缺环 = 没闭环。required_for() 告诉某类任务哪几环是必须的
（如 dynamic_decision 必须有 data_source + verification）。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

RING_MAIN_HUB = "main_hub"
RING_DATA_SOURCE = "data_source"
RING_ANALYSIS = "analysis"
RING_EXPRESSION = "expression"
RING_VERIFICATION = "verification"

ALL_RINGS = (
    RING_MAIN_HUB,
    RING_DATA_SOURCE,
    RING_ANALYSIS,
    RING_EXPRESSION,
    RING_VERIFICATION,
)

# 每类任务必须命中的环（main_hub 永远是必须的）
_REQUIRED_MATRIX: Dict[str, Set[str]] = {
    "default": {RING_MAIN_HUB},
    "dynamic_decision": {RING_MAIN_HUB, RING_DATA_SOURCE, RING_VERIFICATION},
    "analysis": {RING_MAIN_HUB, RING_ANALYSIS, RING_VERIFICATION},
    "creative": {RING_MAIN_HUB, RING_EXPRESSION},
    "deliverable": {RING_MAIN_HUB, RING_EXPRESSION, RING_VERIFICATION},
    "data_pipeline": {RING_MAIN_HUB, RING_DATA_SOURCE, RING_ANALYSIS},
}


class FiveRingGate:
    """交付前五环闭环检查器。"""

    def __init__(self) -> None:
        self._rings: Dict[str, Dict[str, Any]] = {}
        self._task_type: str = "default"

    @staticmethod
    def required_for(task_type: str) -> List[str]:
        """返回某类任务必须命中的环名列表（排序后）。"""
        req = _REQUIRED_MATRIX.get(task_type, _REQUIRED_MATRIX["default"])
        return sorted(req)

    def check(
        self, rings: Dict[str, Any], task_type: Optional[str] = None
    ) -> Dict[str, Dict[str, Any]]:
        """对五环逐一做 present/missing 判定。

        rings: {ring_name: 任意真值/假值/证据对象}。
               真值即视为 present；None / 空串 / 空列表 / False 视为 missing。
        返回每环的判定详情。
        """
        if task_type is not None:
            self._task_type = task_type
        result: Dict[str, Dict[str, Any]] = {}
        for ring in ALL_RINGS:
            evidence = rings.get(ring)
            result[ring] = {"present": bool(evidence), "evidence": evidence}
        self._rings = result
        return result

    def present_rings(self) -> List[str]:
        """返回所有判定为 present 的环名。"""
        return [r for r, v in self._rings.items() if v.get("present")]

    def missing_rings(self) -> List[str]:
        """返回当前任务类型下「必须有却缺失」的环。"""
        required = set(self.required_for(self._task_type))
        return [
            r
            for r in ALL_RINGS
            if r in required and not self._rings.get(r, {}).get("present", False)
        ]

    def all_reported_missing(self) -> List[str]:
        """返回所有上报为 missing 的环（不管是否必须）。"""
        return [
            r for r, v in self._rings.items() if not v.get("present", False)
        ]

    def is_closed(self) -> bool:
        """必须命中的环全部 present 才算闭环。"""
        return len(self.missing_rings()) == 0

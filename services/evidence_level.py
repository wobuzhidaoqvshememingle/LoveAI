# -*- coding: utf-8 -*-
"""证据等级与溯源台账。

审计发现：项目里“证据四级标签”此前只有 TODO，0 实现。本模块补一个最小可用的
纯标准库台账，把每条结论钉到原始证据上，并在出现冲突时按铁律降级。

四级标签：
  VERIFIED        —— 已被原始证据核验（必须有 source 才能标）
  INCONCLUSIVE    —— 证据不足 / 待补
  REFUTED         —— 被反证驳倒
  CONCEPT_VS_REAL —— 是概念/设想，不是现实事实
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

VERIFIED = "VERIFIED"
INCONCLUSIVE = "INCONCLUSIVE"
REFUTED = "REFUTED"
CONCEPT_VS_REAL = "CONCEPT_VS_REAL"

VALID_LEVELS = frozenset({VERIFIED, INCONCLUSIVE, REFUTED, CONCEPT_VS_REAL})
VALID_KINDS = frozenset({"file", "command", "url"})


class EvidenceLedger:
    """结论 -> 原始证据 的溯源台账。"""

    def __init__(self) -> None:
        self._conclusions: Dict[str, Dict[str, Any]] = {}
        self._conflicts: Dict[str, List[str]] = {}
        self._counter = 0

    # ---------- 写入 ----------
    def add_conclusion(
        self,
        text: str,
        level: str,
        sources: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """登记一条结论，返回结论 id。

        铁律：没有 source 的结论不允许标 VERIFIED，一律压成 INCONCLUSIVE。
        """
        if level not in VALID_LEVELS:
            raise ValueError(f"未知证据等级: {level!r}")
        sources = list(sources or [])

        # 铁律：无 source 不得标 VERIFIED
        if level == VERIFIED and not sources:
            level = INCONCLUSIVE

        # 校验 source 形状
        clean_sources: List[Dict[str, Any]] = []
        for s in sources:
            if not isinstance(s, dict):
                raise TypeError("source 必须是 dict")
            kind = s.get("kind")
            if kind not in VALID_KINDS:
                raise ValueError(
                    f"source.kind 必须是 {sorted(VALID_KINDS)} 之一，得到 {kind!r}"
                )
            ref = s.get("ref")
            if not ref:
                raise ValueError("source.ref 不能为空")
            clean_sources.append(
                {"kind": kind, "ref": ref, "line": s.get("line")}
            )

        self._counter += 1
        cid = f"C{self._counter:04d}"
        self._conclusions[cid] = {
            "id": cid,
            "text": text,
            "level": level,
            "sources": clean_sources,
            "downgraded_from": None,
            "notes": [],
        }
        return cid

    # ---------- 读取 ----------
    def get(self, conclusion_id: str) -> Dict[str, Any]:
        if conclusion_id not in self._conclusions:
            raise KeyError(f"未知结论: {conclusion_id!r}")
        return dict(self._conclusions[conclusion_id])

    def get_provenance(self, conclusion_id: str) -> List[Dict[str, Any]]:
        """反向溯源到原始证据（sources 列表的拷贝）。"""
        rec = self.get(conclusion_id)
        return [dict(s) for s in rec["sources"]]

    def level_of(self, conclusion_id: str) -> str:
        return self.get(conclusion_id)["level"]

    # ---------- 冲突降级 ----------
    def mark_conflict(self, conclusion_id: str, raw_evidence: str) -> None:
        """登记一条 L1 原始证据与该 L2 结论相冲突的事实。"""
        self.get(conclusion_id)  # ensure exists
        self._conflicts.setdefault(conclusion_id, []).append(str(raw_evidence))

    def downgrade_if_conflict(self, conclusion_id: str) -> str:
        """L2 结论与 L1 原始证据冲突时，降级为 INCONCLUSIVE。

        - 仅当当前等级是 VERIFIED（声称已被核验）且存在登记的冲突时才降级；
        - 已经是 REFUTED 的保持 REFUTED，不再往回降；
        - 降级动作留痕（downgraded_from / notes）。
        """
        rec = self.get(conclusion_id)
        conflicts = self._conflicts.get(conclusion_id, [])
        if not conflicts:
            return rec["level"]
        if rec["level"] == VERIFIED:
            stored = self._conclusions[conclusion_id]
            stored["downgraded_from"] = VERIFIED
            stored["level"] = INCONCLUSIVE
            stored["notes"].append(
                "因 L1 原始证据冲突降级: " + " | ".join(conflicts)
            )
        return self._conclusions[conclusion_id]["level"]

    def all_conclusions(self) -> List[Dict[str, Any]]:
        return [dict(v) for v in self._conclusions.values()]

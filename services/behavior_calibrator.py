# -*- coding: utf-8 -*-
"""
意义层校准器（Meaning Layer Calibrator）— G15-P2
语言层（affection_engine）打完分后，用行为数据做交叉验证。

核心逻辑：
- 语言层说"他说他想你了，好感度+5"
- 行为层说"但他最近30天只主动找你6次，行动信号只有9条"
- 意义层综合判断：他说的"想你"可信度打折

设计原则：
- 不改 affection_engine 本身，只做后处理校准
- 输出校准报告：可信度系数 + 矛盾点标注 + 证据链
- 给 UI 层或报告层用，不直接改分数
"""
from __future__ import annotations

import logging
from typing import Any

from .behavior_layer import BehaviorLayer

logger = logging.getLogger(__name__)


class BehaviorCalibrator:
    """行为校准器：用客观行为数据校准语言层的主观判断"""

    def __init__(self, db_path: str = "data/loveai.db"):
        self.bl = BehaviorLayer(db_path=db_path)

    def calibrate(
        self,
        person_id: str,
        affection_score: float,
        window_days: int = 30,
    ) -> dict[str, Any]:
        """
        交叉验证：语言层评分 vs 行为层数据

        参数：
            person_id: 人物ID
            affection_score: 语言层给的当前好感度（0-100）
            window_days: 行为数据窗口

        返回：
            {
                "verdict": "consistent" / "inconsistent" / "warning",
                "confidence_adjustment": float,  # 校准系数（0.5-1.5）
                "contradictions": list[str],     # 矛盾点列表
                "evidence": list[str],           # 证据链
            }
        """
        # 拿行为数据
        summary = self.bl.get_summary(person_id, days=window_days)
        trend = self.bl.get_trend(person_id, days=window_days * 2)

        if "error" in summary:
            return {
                "verdict": "no_data",
                "confidence_adjustment": 1.0,
                "contradictions": [],
                "evidence": ["无行为数据"],
            }

        contradictions = []
        evidence = []
        adjustment = 1.0  # 默认不调整

        # ========== 校验1：主动性 vs 好感度 ==========
        # 如果好感度很高（>60），但对方主动率很低（<20%）→ 矛盾
        init_rate = summary["person_initiated_rate"]
        if affection_score > 60 and init_rate < 0.2:
            contradictions.append(
                f"语言层好感度 {affection_score:.0f}，但对方主动开头率只有 {init_rate*100:.0f}%"
            )
            evidence.append(
                f"最近 {window_days} 天，对方只主动找你开了 {summary['person_initiated_days']} 天"
            )
            adjustment *= 0.8  # 打8折

        # ========== 校验2：行动信号 vs 甜言蜜语 ==========
        # 如果行动信号很少，但好感度很高 → 可能是嘴上甜
        action_per_day = summary["action_signals"] / summary["window_days"]
        if affection_score > 70 and action_per_day < 0.2:
            contradictions.append(
                f"语言层好感度 {affection_score:.0f}，但行动信号只有 {summary['action_signals']} 条/{summary['window_days']}天"
            )
            evidence.append(
                "行动信号少 = 他很少说'我去找你''晚安宝贝'这类带行动倾向的话"
            )
            adjustment *= 0.85

        # ========== 校验3：行为趋势 vs 好感度趋势 ==========
        # 如果行为在下降，但语言层好感度在上升 → 矛盾
        if "trends" in trend:
            trends = trend["trends"]
            if trends.get("person_msgs_per_day") == "down" and affection_score > 50:
                contradictions.append(
                    f"对方发消息量在下降（趋势 down），但语言层好感度仍有 {affection_score:.0f}"
                )
                evidence.append(
                    "消息量下降 = 对方投入在减少，语言层可能高估了"
                )
                adjustment *= 0.9

        # ========== 校验4：承诺信号太少 ==========
        # 如果承诺信号很少 → 他很少说"我下次一定"这类话
        if summary["promise_signals"] <= 2 and affection_score > 60:
            contradictions.append(
                f"承诺信号只有 {summary['promise_signals']} 条，但好感度有 {affection_score:.0f}"
            )
            evidence.append(
                "承诺信号少 = 他很少给你未来的承诺"
            )
            # 这个不算硬矛盾，只是提醒，不打折

        # ========== 判定 ==========
        if len(contradictions) >= 2:
            verdict = "inconsistent"
        elif len(contradictions) == 1:
            verdict = "warning"
        else:
            verdict = "consistent"

        # 校准系数夹在 0.5 - 1.2 之间
        adjustment = max(0.5, min(1.2, adjustment))

        # 补正向证据
        if init_rate > 0.5:
            evidence.insert(0, f"对方主动开头率 {init_rate*100:.0f}%（很高）—— 他确实主动找你")
        if action_per_day > 0.5:
            evidence.insert(0, f"行动信号 {summary['action_signals']} 条/{summary['window_days']}天（不少）—— 他有实际行动")

        return {
            "verdict": verdict,
            "confidence_adjustment": round(adjustment, 2),
            "adjusted_score": round(affection_score * adjustment, 1),
            "original_score": affection_score,
            "contradictions": contradictions,
            "evidence": evidence,
            "behavior_summary": {
                "person_initiated_rate": round(init_rate, 2),
                "action_signals": summary["action_signals"],
                "promise_signals": summary["promise_signals"],
            },
        }


if __name__ == "__main__":
    # 测试
    bc = BehaviorCalibrator(db_path=r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db")

    # 模拟一个好感度 70 的人
    result = bc.calibrate("0d3d74cd", affection_score=70)
    print("=== 交叉验证结果（模拟好感度70）===")
    print(f"判定：{result['verdict']}")
    print(f"原始分：{result['original_score']}")
    print(f"校准分：{result['adjusted_score']}")
    print(f"校准系数：{result['confidence_adjustment']}")
    print(f"\n矛盾点：")
    for c in result["contradictions"]:
        print(f"  - {c}")
    print(f"\n证据链：")
    for e in result["evidence"]:
        print(f"  - {e}")

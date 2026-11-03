# -*- coding: utf-8 -*-
"""services/cold_start.py — R7-G6a / 7.4 冷启动 5 关键问题 + 「训练中」标注。

背景：新对象刚接入、样本极少时，分身模型没有足够数据做判断。
本模块提供：
  1. COLD_START_QUESTIONS：冷启动必问的 5 个关键问题（决定人格/关系/目标路由）；
  2. cold_start_readiness(answered)：按已答数量给出状态——
       answered < 5  → "training"（训练中，UI 打「训练中」角标，准确率不对外承诺）
       answered >=5  → "ready"（已就绪，可进入完整推演）；
  3. next_cold_start_question(answered)：按顺序返回下一个待答问题（None 表示问完）。

纯标准库、不依赖 DB / LLM / PySide6，可离线单测。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class ColdStartQuestion:
    key: str
    question: str
    options: List[str]
    why_it_matters: str


# 冷启动 5 关键问题（决定人格路由 / 关系阶段 / 目标 / 风险基线）
COLD_START_QUESTIONS: List[ColdStartQuestion] = [
    ColdStartQuestion(
        key="stage",
        question="你们现在大概是什么关系阶段？",
        options=["刚认识/初识", "在暧昧", "在恋爱", "已婚/同居", "闹分手边缘"],
        why_it_matters="决定话术浓度与推进节奏（初识要轻，复合要稳）。",
    ),
    ColdStartQuestion(
        key="goal",
        question="你最想让我先帮你解决哪件事？",
        options=["怎么约出来", "吵架了怎么和好", "对方突然变冷", "想挽回/复合", "想推进确定关系"],
        why_it_matters="路由到对应预置技能（邀约/吵架修复/冷读/复合/约会策划）。",
    ),
    ColdStartQuestion(
        key="persona",
        question="对方的性格更偏哪一种？",
        options=["理性冷静型", "感性敏感型", "外向主动型", "内向慢热型", "说不好/再观察"],
        why_it_matters="决定人格透镜（讨好/逼问/歧义的裁剪规则）。",
    ),
    ColdStartQuestion(
        key="last_conflict",
        question="你们最近一次闹不愉快，大概是因为什么？",
        options=["我没及时回消息", "我说话太直/冲", "吃醋/第三方", "钱/现实问题", "最近没什么矛盾"],
        why_it_matters="建立风险基线，避免建议踩同一个雷。",
    ),
    ColdStartQuestion(
        key="reply_rhythm",
        question="对方回消息的节奏一般是？",
        options=["基本秒回", "几小时内回", "常隔天回", "经常已读不回", "忽冷忽热"],
        why_it_matters="校准回复时延建议与「不打扰」边界。",
    ),
]

REQUIRED_ANSWERS = len(COLD_START_QUESTIONS)  # = 5


def list_cold_start_questions() -> List[Dict[str, Any]]:
    """返回可序列化的冷启动问题列表（UI 直接渲染）。"""
    return [
        {
            "key": q.key,
            "question": q.question,
            "options": list(q.options),
            "why_it_matters": q.why_it_matters,
        }
        for q in COLD_START_QUESTIONS
    ]


def next_cold_start_question(answered: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """按顺序返回下一个待答问题；5 个都答完返回 None。

    Args:
        answered: {question_key: 答案}。
    """
    answered = answered or {}
    for i, q in enumerate(COLD_START_QUESTIONS):
        if not answered.get(q.key):
            return {
                "index": i,
                "total": REQUIRED_ANSWERS,
                "key": q.key,
                "question": q.question,
                "options": list(q.options),
                "why_it_matters": q.why_it_matters,
            }
    return None


def cold_start_readiness(answered: Dict[str, Any]) -> Dict[str, Any]:
    """冷启动就绪度：已答 <5 → 训练中；>=5 → 已就绪。

    Returns:
        {
          "answered": 已答数量,
          "required": 5,
          "status": "training" | "ready",
          "label": "训练中" | "已就绪",
          "remaining": 还差几题,
          "next": 下一个待答问题 或 None,
        }
    """
    answered = answered or {}
    n = sum(1 for q in COLD_START_QUESTIONS if answered.get(q.key))
    remaining = max(0, REQUIRED_ANSWERS - n)
    ready = n >= REQUIRED_ANSWERS
    return {
        "answered": n,
        "required": REQUIRED_ANSWERS,
        "status": "ready" if ready else "training",
        "label": "已就绪" if ready else "训练中",
        "remaining": remaining,
        "next": next_cold_start_question(answered),
    }


__all__ = [
    "COLD_START_QUESTIONS", "REQUIRED_ANSWERS",
    "list_cold_start_questions", "next_cold_start_question",
    "cold_start_readiness",
]

# -*- coding: utf-8 -*-
"""
interaction_rhythm.py — 波1 交互节奏三机制（#35/#38/#41）· C2 改造版

改造点（C2 2026-10-26 20:05）：
- RandomSurprise：不硬插前缀，改为 system prompt 引导模型生成更情绪化回复
- ScarcityDelay：删除 sleep（CPU 推理本身慢，不需要再卡）
- PulseRhythm：deep_topics 3 → 20 句

学科机制（事实）→ 映射（推演）→ LoveAI 落地
"""
import random
from dataclasses import dataclass, field
from typing import Optional


# ============================================================
# #35 斯金纳可变比率强化（行为心理学）
# 机制：最上瘾的奖励=不可预测地出现（赌博机原理）
# 映射：互动奖励随机化——大部分好+偶尔惊喜
# C2 改造：不硬插前缀，改为 system prompt 引导情绪强度
# 验收：惊喜触发后的回复率/长度 vs 匀速模式对比
# ============================================================
@dataclass
class RandomSurprise:
    surprise_prob: float = 0.12
    mood_prompts: list = field(default_factory=lambda: [
        "这次回复更热情一点，带点小兴奋",
        "这次回复更温柔一点，像在撒娇",
        "这次回复更幽默一点，开个小玩笑",
        "这次回复更深情一点，说句心里话",
    ])

    def maybe_surprise(self, user_msg: str) -> Optional[str]:
        """返回要加到 system prompt 的情绪引导语；None 表示不触发"""
        if random.random() < self.surprise_prob:
            return random.choice(self.mood_prompts)
        return None


# ============================================================
# #38 稀缺效应（经济学 · Cialdini）
# 机制：稀缺提升感知价值；秒回/随时可得会贬值
# 映射：不完全可得——适度"忙"（不是冷暴力）
# C2 改造：删除 sleep（CPU 推理本身慢，天然有延迟，不再额外卡）
# 验收：适度延迟 vs 秒回，用户主动发起率对比
# ============================================================
@dataclass
class ScarcityDelay:
    # 不再 sleep，仅返回"是否峰终"标志
    # CPU 推理本身 2-5s 延迟已满足稀缺感
    peak_keywords: list = field(default_factory=lambda: [
        "救命", "出事", "分手", "出轨", "难过", "哭", "死",
    ])

    def is_peak(self, user_msg: str) -> bool:
        """峰终时刻=情绪关键词命中，秒回（不加额外处理）"""
        return any(k in user_msg for k in self.peak_keywords)


# ============================================================
# #41 激素脉冲式分泌（内分泌学）
# 机制：激素是脉冲式分泌而非匀速（匀速导致受体下调）
# 映射：关系维护脉冲式——日常轻互动+定期深度节点
# C2 改造：deep_topics 3 → 20 句
# 验收：脉冲 vs 匀速，活跃度/满意度对比
# ============================================================
@dataclass
class PulseRhythm:
    light_per_day: int = 3
    deep_per_week: int = 2
    deep_topics: list = field(default_factory=lambda: [
        "我们认识多久了？",
        "你觉得我们以后会怎样？",
        "说个你从来没告诉别人的事",
        "你小时候是什么样子？",
        "你最想去的地方是哪？",
        "你最近一次大笑是因为什么？",
        "你觉得自己最大的优点是什么？",
        "如果能回到过去，你想改哪件事？",
        "你理想中的周末是什么样的？",
        "你有没有偷偷坚持很久的小习惯？",
        "你最近看了什么好看的东西？",
        "你觉得我最吸引你的地方是哪？",
        "你有什么一直想做但没做的事？",
        "你小时候的梦想是什么？",
        "你最近压力大吗？想聊聊吗？",
        "你觉得我们之间最默契的是什么？",
        "如果明天是世界末日，你想怎么过？",
        "你最想收到什么礼物？",
        "你最近学会了什么新东西？",
        "你觉得自己变了吗？",
    ])

    def should_deep_today(self, day_of_week: int) -> bool:
        return day_of_week in (2, 5)  # 周三/周六

    def get_deep_topic(self) -> str:
        return random.choice(self.deep_topics)


# ============================================================
# 组合调度器
# ============================================================
class InteractionRhythm:
    def __init__(self):
        self.surprise = RandomSurprise()
        self.delay = ScarcityDelay()
        self.pulse = PulseRhythm()

    def on_user_message(self, user_msg: str, day_of_week: int) -> dict:
        return {
            "system_prompt_hint": self.surprise.maybe_surprise(user_msg),
            "is_peak": self.delay.is_peak(user_msg),
            "deep_topic_today": self.pulse.should_deep_today(day_of_week),
        }


if __name__ == "__main__":
    r = InteractionRhythm()
    for msg in ["你好", "今天好累", "我被老板骂了救命"]:
        print(msg, "→", r.on_user_message(msg, 2))

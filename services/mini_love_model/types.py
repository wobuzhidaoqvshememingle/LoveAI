# -*- coding: utf-8 -*-
"""mini_love_model 公共数据契约。

本包所有模块共享以下数据结构。任何子模块不得自行另立 schema——
需要新字段时在这里加，并保持向后兼容（新增字段给默认值）。

诚实声明：
  - 本包是【纯 Python + numpy】实现的轻量统计/概率模型，不调用任何外部 LLM，
    不下载任何开源权重；所有"模型"都是 JSON 序列化的统计参数（先验/似然/Q表）。
  - 学术定位：情感分类走 Multinomial Naive Bayes + 中文 bigram；
    依恋画像走规则信号 + 行为统计；预测/推荐走决策树式规则 + 期望值；
    学习走 tabular Q-learning。全部 CPU 毫秒级。
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Literal, Optional
import time


# ============== 模块1：情感分析 ==============
# 6 类情感标签。顺序固定，索引会落到模型 JSON 里，不要重排。
EMOTION_LABELS = [
    "enthusiastic",  # 热情（哇！/太好了！/好想你）
    "happy",         # 开心（哈哈/嘿嘿/挺好的）
    "neutral",       # 中性（嗯/哦/知道了）
    "cold",         # 冷淡（哦。/嗯。/随便）
    "angry",         # 生气（烦/滚/不想理你）
    "anxious",      # 焦虑/不安（你在哪/怎么不回/是不是我做错了）
]

# 极性映射：给 UI/上层快速用
_POLARITY = {
    "enthusiastic": "pos", "happy": "pos",
    "neutral": "neu",
    "cold": "neg", "angry": "neg", "anxious": "neg",
}


@dataclass
class EmotionResult:
    """模块1 输出：一条消息的情感判定。"""
    label: str                       # EMOTION_LABELS 之一
    confidence: float                # 0-1，模型自己给的置信
    scores: dict = field(default_factory=dict)   # {label: prob}，完整分布
    polarity: str = "neu"            # pos / neu / neg
    intensity: float = 0.0           # 0-10，强度（词典命中次数/长度归一）
    is_question: bool = False

    def __post_init__(self):
        if self.label not in EMOTION_LABELS:
            raise ValueError(f"unknown emotion label: {self.label}")
        self.polarity = _POLARITY.get(self.label, "neu")

    def to_dict(self) -> dict:
        return asdict(self)


# ============== 消息格式 ==============
# 与 services/evidence_engine/raw_stream.py 对齐：direction=in 表示"她发的"，
# direction=out 表示"我发的"。created_at 用 epoch 秒（float），便于跨平台。
Direction = Literal["in", "out"]


@dataclass
class Message:
    direction: Direction
    content: str
    msg_type: str = "text"           # text / image / voice / sticker / call
    created_at: float = 0.0          # epoch seconds；0 表示未知时间
    emotion: Optional[EmotionResult] = None  # 模块1 标注后回填

    def to_dict(self) -> dict:
        d = asdict(self)
        return d

    @staticmethod
    def from_dict(d: dict) -> "Message":
        emo = d.get("emotion")
        if isinstance(emo, dict):
            emo = EmotionResult(**emo)
        return Message(
            direction=d["direction"],
            content=d.get("content", ""),
            msg_type=d.get("msg_type", "text"),
            created_at=float(d.get("created_at", 0.0)),
            emotion=emo,
        )


# ============== 模块2：人格/依恋画像 ==============
ATTACHMENT_TYPES = ["secure", "avoidant", "anxious", "fearful"]


@dataclass
class Persona:
    person_id: str
    attachment: str = "secure"          # ATTACHMENT_TYPES 之一
    attachment_conf: float = 0.3        # 0-1
    # 沟通风格三个维度 0-1
    directness: float = 0.5             # 0=绕弯子, 1=直球
    humor: float = 0.5                  # 0=严肃, 1=爱开玩笑
    formality: float = 0.5              # 0=随意, 1=客气疏离
    # 行为统计
    emotion_stability: float = 0.5      # 0=喜怒无常, 1=稳定
    avg_reply_delay_sec: float = 0.0    # 她回我消息的平均延迟
    reply_delay_std_sec: float = 0.0
    init_rate: float = 0.3              # 她主动开启话题的比例
    question_rate: float = 0.2         # 她消息里带问题的比例
    avg_len: float = 0.0                # 她平均消息字数
    # 原始特征（调试用）
    features: dict = field(default_factory=dict)
    n_messages: int = 0

    def __post_init__(self):
        if self.attachment not in ATTACHMENT_TYPES:
            raise ValueError(f"unknown attachment: {self.attachment}")

    def to_dict(self) -> dict:
        return asdict(self)


# ============== 模块3：回复预测 ==============
REPLY_TYPES = [
    "fast_warm",     # 秒回且热情
    "short",         # 短句敷衍（嗯/哦/好）
    "question",      # 反问/追问
    "long",          # 长段倾诉
    "emoji",         # 只发表情/表情包
    "no_reply",      # 不回
]


@dataclass
class ReplyPrediction:
    reply_type: str                          # REPLY_TYPES 之一
    probability: float                       # 0-1
    expected_delay_sec: float = 0.0          # 预期她多久回
    top_alternatives: list = field(default_factory=list)   # [(type, prob), ...]
    reasons: list = field(default_factory=list)            # 命中的规则解释

    def to_dict(self) -> dict:
        return asdict(self)


# ============== 模块4：动作推荐 ==============
ACTIONS = [
    "send_message",     # 发一条消息（带 text_suggestion）
    "wait",             # 保持沉默等她
    "share_article",    # 分享一个链接/段子
    "ask_out",          # 邀约线下
    "call",             # 直接打电话
    "apologize",        # 主动道歉/修复
]


@dataclass
class ActionRec:
    action: str                          # ACTIONS 之一
    text_suggestion: str = ""            # send_message 时给的话术草稿
    expected_value: float = 0.0           # EV，越大越推荐
    risk: float = 0.3                    # 0-1，搞砸概率
    reason: str = ""                     # 一句话解释
    confidence: float = 0.5

    def to_dict(self) -> dict:
        return asdict(self)


# ============== 模块5：学习闭环 ==============
@dataclass
class OutcomeRecord:
    """一次动作→结果的观察，喂给 learner。"""
    state_key: str             # 紧凑状态 hash（learner 内部算也行）
    action: str                # ACTIONS 之一
    reward: float              # -1 ~ +1，人工/自动标定
    context: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return asdict(self)

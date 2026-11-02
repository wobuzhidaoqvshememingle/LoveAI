# -*- coding: utf-8 -*-
"""模块3：回复预测器。

纯规则 + 概率。输入我刚发的一条消息 + 她的依恋画像 + 上下文，
输出她【大概率会怎么回】（6 类）以及【预计多久回】。

不 import sklearn / torch / LoveAI 旧模块；只依赖同包 types / lexicon / io_utils。
类可独立实例化，不依赖 learner。
"""
from __future__ import annotations
import re
import time as _time

from .types import Persona, ReplyPrediction, REPLY_TYPES
from .lexicon import QUESTION_HINTS
from . import io_utils


# ---- 消息特征检测正则（手写，不依赖任何第三方库）----
_LINK_RE = re.compile(
    r"(https?://|www\.|\.com|\.cn|\.net|mp\.weixin|t\.cn|douyin\.com)",
    re.I,
)
# emoji：U+1F300-1FAFF 符号图形 / U+2600-27BF 杂项符号 / U+1F900-1F9FF / U+FE0F 变体选择符
_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F900-\U0001F9FF\ufe0f]"
)
# 邀约检测：必须出现【明确的邀约措辞】，而不是"吃饭/周末"这类单独出现
# 也会出现在问句里（"你吃饭了吗？"/"你周末干嘛？"）的词，避免误判。
_INVITE_RE = re.compile(
    r"(一起|出来|请你|约.{0,3}(你|我|吗)|要不要.{0,8}(去|吃|看|玩|出来|见)|"
    r"有空.{0,8}(吗|出来|一起|见)|周末.{0,4}(去|吃|看|玩|出来|见)|"
    r"陪我|陪你|看电影|喝咖啡|见面|视频一下)"
)


class ReplyPredictor:
    """根据我发的消息和她的画像，预测她会怎么回、多久回。

    用法：
        rp = ReplyPredictor()
        pred = rp.predict("你吃饭了吗？", persona, {"hour": 20})
    """

    def __init__(self, model_dir: str = None):
        self.model_dir = model_dir or io_utils.DEFAULT_MODEL_DIR
        # 6 类回复的概率初值：均匀 1/6
        self._base = {rt: 1.0 / len(REPLY_TYPES) for rt in REPLY_TYPES}

    # ---------- 消息特征 ----------
    @staticmethod
    def _extract_features(text: str) -> dict:
        t = (text or "").strip()
        length = len(t)
        is_question = (
            ("?" in t) or ("？" in t)
            or any(h in t for h in QUESTION_HINTS)
        )
        has_link = bool(_LINK_RE.search(t))
        is_invite = bool(_INVITE_RE.search(t))
        has_emoji = bool(_EMOJI_RE.search(t))
        return {
            "length": length,
            "is_question": is_question,
            "has_link": has_link,
            "is_invite": is_invite,
            "has_emoji": has_emoji,
        }

    # ---------- 小时延迟系数 ----------
    @staticmethod
    def _hour_factor(hour: int) -> float:
        # 深夜 22-2 点：她要睡觉了，延迟 ×2
        if hour in (22, 23, 0, 1, 2):
            return 2.0
        # 工作时间 9-18：在忙，延迟 ×1.3
        if 9 <= hour <= 18:
            return 1.3
        # 其他时段（通勤/晚上放松）：基线
        return 1.0

    # ---------- 主预测 ----------
    def predict(self, my_message: str, persona: Persona,
                context: dict = None) -> ReplyPrediction:
        ctx = context or {}
        hour = ctx.get("hour", None)
        if hour is None:
            hour = _time.localtime().tm_hour
        hour = int(hour)

        feats = self._extract_features(my_message)
        probs = dict(self._base)
        reasons = []

        # ===== 规则加减（硬要求条目）=====
        # 1) 我发的是提问 → question +0.25
        if feats["is_question"]:
            probs["question"] += 0.25
            reasons.append("我发的是提问句，她倾向反问/追问")

        # 2) 依恋画像
        if persona.attachment == "anxious":
            probs["fast_warm"] += 0.20
            reasons.append("焦虑型依恋：她怕被冷落，倾向秒回且热情")
        elif persona.attachment == "avoidant":
            # 规范写的是 no_reply/short +0.2，拆成两边各 +0.1，避免单侧过冲
            probs["no_reply"] += 0.10
            probs["short"] += 0.10
            reasons.append("回避型依恋：她倾向短句敷衍或暂时不回")

        # 3) 消息长度
        if feats["length"] < 8:
            probs["short"] += 0.15
            reasons.append("我这条消息很短，她大概率回短句")

        # 4) emoji / 表情包
        if feats["has_emoji"]:
            probs["emoji"] += 0.15
            reasons.append("我带了表情，她可能回表情包互动")

        # 5) 她上一条情绪
        if ctx.get("her_last_emotion") == "angry":
            probs["no_reply"] += 0.25
            reasons.append("她上一条情绪愤怒，可能冷战不回")

        # ===== 自加的弱信号（不干扰主规则）=====
        if feats["has_link"]:
            probs["short"] += 0.05
            reasons.append("我甩了链接，她可能只回一句'看了'")
        if feats["is_invite"]:
            probs["fast_warm"] += 0.10
            reasons.append("我发出邀约，她若接招会热情回应")

        # ===== 归一化到 sum=1 =====
        # 先把极小值夹到 0.01，避免出现负概率导致归一化爆炸
        for k in probs:
            if probs[k] < 0.01:
                probs[k] = 0.01
        total = sum(probs.values())
        probs = {k: v / total for k, v in probs.items()}

        ordered = sorted(probs.items(), key=lambda kv: kv[1], reverse=True)
        top_type, top_p = ordered[0]
        # top_alternatives：除 argmax 外的 top-2
        alternatives = [(t, round(p, 4)) for t, p in ordered[1:3]]

        # ===== 预期延迟 =====
        baseline = float(persona.avg_reply_delay_sec or 180.0)
        delay = baseline * self._hour_factor(hour)
        # 预测到 no_reply 就别让她干等，抬到至少 4 小时
        if top_type == "no_reply":
            delay = max(delay, 4 * 3600)
        # 预测到 fast_warm 则压到最多 30 秒
        elif top_type == "fast_warm":
            delay = min(delay, 30.0)

        return ReplyPrediction(
            reply_type=top_type,
            probability=round(top_p, 4),
            expected_delay_sec=round(delay, 1),
            top_alternatives=alternatives,
            reasons=reasons,
        )

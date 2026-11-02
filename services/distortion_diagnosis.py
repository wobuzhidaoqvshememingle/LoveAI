# -*- coding: utf-8 -*-
"""信息传递失真三层诊断。

三层模型：
  encoding  表达者没说清        → 修复 = 补全
  channel   上下文没传足        → 修复 = 传足上下文
  decoding  接收者按自己预设解读 → 修复 = 换频道/读弦外之音/先接情绪

diagnose(message, context) 按信号识别最可能的失真层，
返回 {layer, confidence, repair_action, suggested_fix}，修复动作具体可执行。

纯标准库，import 无副作用。
"""
from __future__ import annotations

# encoding 层信号：含糊/甩锅式措辞
VAGUE_MARKERS = (
    "你看着办", "随便", "差不多", "大概", "可能吧", "都行",
    "无所谓", "看看再说", "你定", "再说吧",
)

# decoding 层信号：语气/反讽/情绪信号
TONE_MARKERS = (
    "呵呵", "？？", "可真是", "行吧", "好吧", "随便你怎么想",
    "哈？", "（笑）", "就这", "还行吧",
)

REPAIR_ACTION = {
    "encoding": "补全",
    "channel": "传足上下文",
    "decoding": "换频道",
    "none": "none",
}

SUGGESTED_FIX = {
    "encoding": "AI先手补全一版（把含糊处替成具体选项），再让用户确认，别直接按模糊词执行",
    "channel": "先把完整上下文（前因后果、目标、约束、已尝试过什么）传足，再处理",
    "decoding": "先接情绪/复述弦外之音，别急着给方案；必要时换频道（文字→语音/当面）",
    "none": "无明显失真信号，按字面意思处理并复述一句确认",
}


class DistortionDiagnoser:
    """信息传递失真三层诊断器。"""

    def diagnose(self, message: str, context: str = "") -> dict:
        """识别 message 中的失真信号，返回最可能的失真层与修复动作。"""
        msg = str(message or "")
        ctx = str(context or "")

        vague_hits = [m for m in VAGUE_MARKERS if m in msg]
        tone_hits = [m for m in TONE_MARKERS if m in msg]
        # 信道缺失：上下文为空，且消息短/有代词悬空（它/这个 无先行词）
        channel_gap = (
            ctx.strip() == ""
            and (len(msg.strip()) < 20 or "它" in msg or "这个" in msg)
        )

        if vague_hits:
            layer = "encoding"
            confidence = min(0.6 + 0.15 * len(vague_hits), 0.95)
        elif tone_hits:
            layer = "decoding"
            confidence = min(0.6 + 0.15 * len(tone_hits), 0.95)
        elif channel_gap:
            layer = "channel"
            confidence = 0.55
        else:
            layer = "none"
            confidence = 0.3

        return {
            "layer": layer,
            "confidence": round(confidence, 2),
            "repair_action": REPAIR_ACTION[layer],
            "suggested_fix": SUGGESTED_FIX[layer],
            "matched_signals": {
                "vague": vague_hits,
                "tone": tone_hits,
                "channel_gap": channel_gap,
            },
        }

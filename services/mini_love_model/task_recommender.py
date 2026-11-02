# -*- coding: utf-8 -*-
"""模块4：动作推荐器。

基于 ReplyPrediction + Persona + 当前关系状态，给每个候选动作打一个
期望值（EV），选 EV 最大的那个，并给一句话术草稿和风险估计。

纯规则决策树，不 import sklearn/torch/LoveAI 旧模块。
类可独立实例化，不依赖 learner。
"""
from __future__ import annotations
import time as _time

from .types import Persona, ReplyPrediction, ActionRec, ACTIONS
from . import io_utils


class TaskRecommender:
    """根据预测结果与关系状态，推荐下一步该做什么。

    用法：
        tr = TaskRecommender()
        rec = tr.recommend({"last_msg_age_sec": 300}, persona, prediction)
    """

    # ---- 各动作基线 EV（规范给定）----
    BASE_EV = {
        "send_message": 0.50,
        "wait": 0.30,
        "share_article": 0.40,
        "ask_out": 0.60,
        "call": 0.50,
        "apologize": 0.40,
    }
    # 防御：确保 ACTIONS 里的每个动作都有基线
    for _a in ACTIONS:
        BASE_EV.setdefault(_a, 0.40)

    # ---- send_message 话术模板（按 prediction.reply_type 分桶）----
    TEMPLATES = {
        "question": [
            "你刚才问我的事，我认真想了下，跟你说说我的想法～",
            "这个问题我也纠结过，我是这么看的……",
        ],
        "fast_warm": [
            "哈哈看你心情不错，我也跟着开心了",
            "你今天好像有点飘呀，发生什么好事了？",
        ],
        "short": [
            "没什么大事，就是突然想找你说说话",
            "在忙吗？不忙的话陪我聊五毛钱的",
        ],
        "emoji": [
            "你这个表情包我存了哈哈哈",
            "来，我也回你一个（配表情）",
        ],
        "long": [
            "你说的这些我都认真看完了，我懂你",
            "辛苦了，愿意跟我讲这些我很珍惜",
        ],
        "no_reply": [
            "没什么，就是看到一个东西突然想到你",
            "忙你的吧，我不催你，有空回我就行",
        ],
    }
    # 依恋画像后缀
    ANXIOUS_TAIL = "（在呢在呢，刚才在忙，别多想哈）"
    AVOIDANT_TAIL = "（不着急，你有空再说）"

    def __init__(self, model_dir: str = None):
        self.model_dir = model_dir or io_utils.DEFAULT_MODEL_DIR

    # ---------- EV 计算 ----------
    def _compute_ev(self, state: dict, persona: Persona,
                    prediction: ReplyPrediction):
        ev = dict(self.BASE_EV)
        rules = []

        # 1) 她这次会怎么回 → 最直接的杠杆
        if prediction.reply_type == "no_reply":
            ev["wait"] += 0.30
            ev["send_message"] -= 0.40
            rules.append("她倾向不回，追发只会掉价")
        elif prediction.reply_type == "question":
            ev["send_message"] += 0.35
            rules.append("她在等你回答，这个话头必须接住")

        # 2) 依恋画像调整
        if persona.attachment == "avoidant":
            ev["call"] -= 0.30
            ev["ask_out"] -= 0.15
            ev["wait"] += 0.20
            rules.append("回避型：别直接打电话/逼邀约，给她空间")
        elif persona.attachment == "anxious":
            ev["wait"] -= 0.20
            ev["send_message"] += 0.20
            rules.append("焦虑型：冷太久她会慌，得主动冒个泡")

        # 3) 关系状态
        last_age = float(state.get("last_msg_age_sec", 0) or 0)
        if last_age > 3600 * 6:
            ev["send_message"] += 0.20
            rules.append("超过 6 小时没联系，该主动破冰")

        n_unanswered = int(state.get("n_unanswered_from_her", 0) or 0)
        if n_unanswered > 0:
            ev["apologize"] += 0.30
            ev["send_message"] -= 0.20
            rules.append("有她发来的消息你还没回，先补一句道歉")

        # 4) 时段：深夜不适合邀约/打电话
        hour = state.get("hour", None)
        if hour is None:
            hour = _time.localtime().tm_hour
        hour = int(hour)
        if not (9 <= hour <= 23):
            ev["ask_out"] -= 0.30
            ev["call"] -= 0.30
            rules.append("这个点不适合邀约或打电话")

        return ev, rules

    # ---------- 话术草稿 ----------
    def _pick_text(self, prediction: ReplyPrediction, persona: Persona) -> str:
        pool = self.TEMPLATES.get(prediction.reply_type, self.TEMPLATES["short"])
        # 用 reply_type 字符和稳定选一条，避免同一次预测每次文案都跳
        idx = sum(ord(c) for c in prediction.reply_type) % len(pool)
        text = pool[idx]
        if persona.attachment == "anxious" and prediction.reply_type != "no_reply":
            text += self.ANXIOUS_TAIL
        elif persona.attachment == "avoidant":
            text += self.AVOIDANT_TAIL
        return text

    # ---------- 主入口 ----------
    def recommend(self, state: dict, persona: Persona,
                  prediction: ReplyPrediction) -> ActionRec:
        state = state or {}
        ev, rules = self._compute_ev(state, persona, prediction)

        ordered = sorted(ev.items(), key=lambda kv: kv[1], reverse=True)
        best_action, best_ev = ordered[0]
        second_ev = ordered[1][1] if len(ordered) > 1 else best_ev - 0.1

        # ---- risk：默认 0.3；avoidant 画像下 call/ask_out +0.3 ----
        risk = 0.30
        if persona.attachment == "avoidant" and best_action in ("call", "ask_out"):
            risk += 0.30
        # 自加：她都 no_reply 了你还 send_message，风险再 +0.25
        if prediction.reply_type == "no_reply" and best_action == "send_message":
            risk += 0.25
        risk = round(min(1.0, risk), 2)

        # ---- confidence：第一名与第二名 EV 差距越大越自信 ----
        margin = best_ev - second_ev
        confidence = round(max(0.35, min(0.95, 0.45 + margin * 1.5)), 2)

        text = (
            self._pick_text(prediction, persona)
            if best_action == "send_message" else ""
        )

        reason = "；".join(rules) if rules else "按基线 EV 选了当前最优动作"

        return ActionRec(
            action=best_action,
            text_suggestion=text,
            expected_value=round(best_ev, 3),
            risk=risk,
            reason=reason,
            confidence=confidence,
        )

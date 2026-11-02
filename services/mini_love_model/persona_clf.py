# -*- coding: utf-8 -*-
"""模块2：人格/依恋画像分析器。

算法定位（诚实声明）：
  - 纯规则：共享词典的依恋信号词命中次数 + 行为统计特征加权打分。
  - 不 import sklearn/torch/任何 LoveAI 旧模块（persona_analyzer 等）。
  - 只统计 direction="in" 的消息作为"她"的行为；"out" 仅用于定位她的回复延迟。

依恋判定权重表（行为加成，叠加在信号词命中次数之上）：
  anxious  : H_anx                                   # ANXIOUS_SIGNALS 命中次数
             + 1.5   if avg_delay<120s 且 question_rate>=0.5
             + 0.8   else if question_rate>=0.5
  avoidant : H_avoid                                  # AVOIDANT_SIGNALS 命中次数
             + 1.5   if avg_delay>600s 且 init_rate<=0.2
             + 0.3   else if avg_delay>120s
  fearful  : H_fear                                   # FEARFUL_SIGNALS 命中次数
             + 2.0   if H_avoid>=1 且 H_anx>=1（推拉/对立信号同时出现）
  secure   : H_sec                                    # SECURE_SIGNALS 命中次数
             + 1.0   if max(H_avoid, H_anx, H_fear)==0（信号分散、无对立拉扯）
  选四类中得分最高者；attachment_conf = 该类得分 / 四类总得分。

样本口径（为保证小样本下仍能给出方向性判断）：
  - n_in < 2        → 证据不足，中性默认 secure，conf=0.25；
  - 2 <= n_in < 5   → 正常判定方向，但 conf 封顶 0.3（样本太少压置信）；
  - n_in >= 5       → 使用原始 conf。
"""
from __future__ import annotations

import statistics

from .types import Message, Persona, ATTACHMENT_TYPES
from . import lexicon


# ---- 行为阈值（权重表参数，集中放这里便于调） ----
_FAST_REPLY_SEC = 120.0    # 平均延迟 < 此值视为"回得快"
_MID_REPLY_SEC = 120.0     # 平均延迟 > 此值视为"偏慢"
_SLOW_REPLY_SEC = 600.0    # 平均延迟 > 此值视为"回得很慢"
_HIGH_Q = 0.5               # question_rate >= 此值视为高提问
_LOW_INIT = 0.2            # init_rate <= 此值视为不主动

# 行为加成
_BONUS_ANX_FAST_Q = 1.5
_BONUS_ANX_Q = 0.8
_BONUS_AVO_SLOW_LOWINIT = 1.5
_BONUS_AVO_MIDSLOW = 0.3
_BONUS_FEAR_PUSHPULL = 2.0
_BONUS_SEC_DISPERSED = 1.0

# 样本口径
_MIN_SAMPLE_DEFAULT = 2     # n_in < 2 → 中性默认
_SMALL_SAMPLE = 5           # n_in < 5 → 置信压到 0.3 以下
_SMALL_SAMPLE_CONF_CAP = 0.3

# 风格词典
_HUMOR_HINTS = ["哈哈", "嘿嘿", "😆", "😂", "233", "笑死"]
_FORMAL_HINTS = ["您", "请", "谢谢", "麻烦", "劳驾", "不好意思"]

# 情感方差归一参考：score_text 取值约 [-1, 1]，方差 1.5 视为极不稳定
_EMO_VAR_REF = 1.5


def _has_any(text: str, words) -> bool:
    return any(w in text for w in words)


class PersonaClassifier:
    """规则信号词 + 行为统计 → 依恋类型与沟通风格。"""

    def __init__(self, model_dir: str = None):
        self.model_dir = model_dir  # 纯规则无落盘权重；保留接口对齐契约

    # ------------------------------------------------------------------ #
    def build(self, person_id: str, messages: list) -> Persona:
        msgs = sorted(messages, key=lambda m: m.created_at)
        in_msgs = [m for m in msgs if m.direction == "in"]
        n_in = len(in_msgs)
        n_out = len(msgs) - n_in

        # ---------- 行为特征：回复延迟 / 主动性 ----------
        delays = []
        init_count = 0
        for i, m in enumerate(msgs):
            if m.direction != "in":
                continue
            prev = msgs[i - 1] if i > 0 else None
            if prev is not None and prev.direction == "out":
                d = m.created_at - prev.created_at
                if d >= 0:
                    delays.append(d)
            else:
                # 上一条不是"我"发的（或她就是开场）→ 主动发起话题
                init_count += 1

        avg_delay = statistics.mean(delays) if delays else 0.0
        delay_std = statistics.pstdev(delays) if len(delays) >= 1 else 0.0
        init_rate = init_count / n_in if n_in else 0.0

        # ---------- 行为特征：提问率 / 长度 / 情感方差 ----------
        q_hits = sum(
            1 for m in in_msgs
            if ("？" in m.content or "?" in m.content
                or _has_any(m.content, lexicon.QUESTION_HINTS))
        )
        question_rate = q_hits / n_in if n_in else 0.0
        avg_len = statistics.mean([len(m.content) for m in in_msgs]) if n_in else 0.0

        emo_scores = [lexicon.score_text(m.content) for m in in_msgs]
        emo_var = statistics.pvariance(emo_scores) if len(emo_scores) >= 2 else 0.0

        # ---------- 信号词命中 ----------
        def _hits(words) -> int:
            return sum(m.content.count(w) for m in in_msgs for w in words)

        h_avoid = _hits(lexicon.AVOIDANT_SIGNALS)
        h_anx = _hits(lexicon.ANXIOUS_SIGNALS)
        h_sec = _hits(lexicon.SECURE_SIGNALS)
        h_fear = _hits(lexicon.FEARFUL_SIGNALS)

        scores = {
            "avoidant": float(h_avoid),
            "anxious": float(h_anx),
            "secure": float(h_sec),
            "fearful": float(h_fear),
        }

        # ---------- 行为加成（见模块 docstring 权重表） ----------
        has_reply = avg_delay > 0
        fast = has_reply and avg_delay < _FAST_REPLY_SEC
        midslow = has_reply and avg_delay > _MID_REPLY_SEC
        slow = has_reply and avg_delay > _SLOW_REPLY_SEC
        high_q = question_rate >= _HIGH_Q
        low_init = init_rate <= _LOW_INIT

        if fast and high_q:
            scores["anxious"] += _BONUS_ANX_FAST_Q
        elif high_q:
            scores["anxious"] += _BONUS_ANX_Q
        if slow and low_init:
            scores["avoidant"] += _BONUS_AVO_SLOW_LOWINIT
        elif midslow:
            scores["avoidant"] += _BONUS_AVO_MIDSLOW
        if h_avoid >= 1 and h_anx >= 1:
            scores["fearful"] += _BONUS_FEAR_PUSHPULL
        if max(h_avoid, h_anx, h_fear) == 0:
            scores["secure"] += _BONUS_SEC_DISPERSED

        # ---------- 选类 + 置信 ----------
        total = sum(scores.values())
        if n_in < _MIN_SAMPLE_DEFAULT or total <= 0:
            attachment = "secure"
            conf = 0.25 if n_in < _MIN_SAMPLE_DEFAULT else 0.3
        else:
            # 稳定 tie-break：按 ATTACHMENT_TYPES 顺序取第一个最高
            attachment = None
            best = -1.0
            for k in ATTACHMENT_TYPES:
                if scores[k] > best:
                    best = scores[k]
                    attachment = k
            conf = best / total if total > 0 else 0.3
            if n_in < _SMALL_SAMPLE:
                conf = min(conf, _SMALL_SAMPLE_CONF_CAP)

        # ---------- 沟通风格三维（0-1） ----------
        humor_hits = sum(1 for m in in_msgs if _has_any(m.content, _HUMOR_HINTS))
        form_hits = sum(1 for m in in_msgs if _has_any(m.content, _FORMAL_HINTS))
        low_inv_hits = sum(1 for m in in_msgs
                           if _has_any(m.content, lexicon.LOW_INVESTMENT))
        period_hits = sum(1 for m in in_msgs if "。" in m.content)

        if n_in >= 3:
            humor = humor_hits / n_in
            formality = form_hits / n_in
            # 句号多 + 低投入词多 = 收着说/绕弯子 → directness 下调
            directness = 0.5 - 0.4 * (low_inv_hits / n_in) - 0.1 * (period_hits / n_in)
        else:
            humor = formality = directness = 0.5
        humor = max(0.0, min(1.0, humor))
        formality = max(0.0, min(1.0, formality))
        directness = max(0.0, min(1.0, directness))

        # ---------- 情绪稳定性 ----------
        stability = 1.0 - min(1.0, emo_var / _EMO_VAR_REF)
        stability = max(0.1, min(0.95, stability))

        features = {
            "n_in": n_in,
            "n_out": n_out,
            "avg_reply_delay_sec": round(avg_delay, 2),
            "reply_delay_std_sec": round(delay_std, 2),
            "init_rate": round(init_rate, 3),
            "question_rate": round(question_rate, 3),
            "avg_len": round(avg_len, 1),
            "emo_var": round(emo_var, 4),
            "signal_hits": {
                "avoidant": h_avoid, "anxious": h_anx,
                "secure": h_sec, "fearful": h_fear,
            },
            "scores": {k: round(v, 3) for k, v in scores.items()},
            "behavior": {
                "fast": fast, "slow": slow, "high_q": high_q, "low_init": low_init,
                "n_delays": len(delays),
            },
            "style_hits": {
                "humor": humor_hits, "formality": form_hits,
                "low_investment": low_inv_hits, "period": period_hits,
            },
        }

        return Persona(
            person_id=person_id,
            attachment=attachment,
            attachment_conf=round(conf, 3),
            directness=round(directness, 3),
            humor=round(humor, 3),
            formality=round(formality, 3),
            emotion_stability=round(stability, 3),
            avg_reply_delay_sec=round(avg_delay, 2),
            reply_delay_std_sec=round(delay_std, 2),
            init_rate=round(init_rate, 3),
            question_rate=round(question_rate, 3),
            avg_len=round(avg_len, 1),
            features=features,
            n_messages=len(messages),
        )

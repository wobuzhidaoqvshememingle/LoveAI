# -*- coding: utf-8 -*-
"""
LoveAI v4.0 - 好感度引擎（双重保险一体化架构）

设计哲学（用户死命令）：
  好感度 = 心理好感 + 行为表现，不是嘴甜堆砌。
    · 第一层（硬编码兜底）：从聊天记录直接算出的数值指标，防 LLM 偷懒；
    · 第二层（LLM 综合判断）：把 167 条判断准则塞 system prompt，让 AI 综合打分；
    · 一体化捆绑：两层都必须看全维度，交叉校验，偏差>15 分记入 deviation_notes。

双口径：
  · baseline   = 全量聊天记录 → 整体关系判断；
  · recent500  = 最近 500 条 → 近期趋势；
  · comparison.trend = rising / stable / falling。

向后兼容：
  · 不覆盖 v3.0（affection_engine.py 保持不动）；
  · to_legacy_scores_dict(v4_result) 映射成 v3 的 18 维 scores_json 形状，
    UI 环 affection_ring.py 直接消费。

消息规范（与 v3.0 chat_messages 表对齐）：
  每条消息 dict 字段：
    content       : str   文本内容
    ts            : str   时间戳（兼容 "YYYY-MM-DD HH:MM:SS[.f]" / ISO）
    is_from_user  : bool  True=我发的(direction='sent')，False=对方发的('received')
    msg_type      : str   text/image/voice/sticker/video/...
"""
from __future__ import annotations

import json
import logging
import math
import os
import re
import statistics
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


# ====================================================================== #
# 词表（纯函数用，模块级常量，便于单测与后续维护）
# ====================================================================== #

# 问句特征（用于 question_ratio：对方在问我 = 感兴趣）
_QUESTION_RE = re.compile(r"[?？]|吗|呢|嘛|么|为什么|为啥|怎么|多少|几时|哪里|哪位|是不是|有没有")

# 情绪词表（粗粒度，0 LLM；v3 的 relation_metrics 里有更细的，这里保持独立纯函数）
_POS_WORDS = (
    "想你", "爱你", "喜欢你", "好想", "开心", "哈哈", "哈哈哈", "嘻嘻", "嘿嘿",
    "真好", "太好了", "谢谢", "辛苦", "心疼", "抱抱", "亲亲", "么么", "惦记",
    "担心你", "注意身体", "早点睡", "记得吃饭", "晚安", "早安", "爱死", "棒棒",
    "厉害", "牛", "羡慕", "期待", "舍不得", "离不开", "陪你", "陪你一起",
)
_NEG_WORDS = (
    "滚", "别烦", "懒得", "无所谓", "随便你", "你走吧", "分手", "讨厌", "气死",
    "烦", "心累", "累了", "冷淡", "呵呵", "随便吧", "不想说", "不想聊", "别理我",
    "拉黑", "删除", "你滚", "别闹", "失望", "伤心", "难过", "哭", "痛苦",
    "你再也", "从来都不", "一点都不",
)

# 修复词（冲突后主动示好）
_REPAIR_WORDS = (
    "对不起", "抱歉", "别生气", "别气", "消消气", "我错了", "是我不好",
    "怪我", "算了我错了", "好好好", "行行行", "别吵了", "和好吧", "不闹了",
)

# 未来指向（承诺/规划）
_FUTURE_WORDS = (
    "以后", "下次", "周末", "下周", "下个月", "明年", "等我们", "一起去",
    "改天", "将来", "攒钱", "计划", "准备带", "到时候", "我们以后", "等有空",
    "过节", "生日", "纪念日", "放假", "一起",
)

# 边界侵犯（控制/查岗/贬低）
_BOUNDARY_WORDS = (
    "你必须", "你怎么还", "你是不是不爱", "你到底", "你给我", "不准你",
    "为什么不回", "查岗", "跟谁", "在哪儿呢", "拍给我看", "把手机给我",
)

# 抱怨/末日四骑士（批评）
_COMPLAINT_WORDS = (
    "你从来不", "你总是", "你又", "每次都", "跟你说也没用", "你根本",
    "你就知道", "你从来", "每次都这样", "说了多少次",
)

# 记忆回指（提到之前的话题）
_MEMORY_CALLBACK_WORDS = (
    "上次", "你之前", "还记得", "你上次", "就像你说的", "不是说好了",
    "之前说的", "上次说的", "你上次说", "前几天", "那天你说",
)

# 实际行动/花费/体贴
_COST_CARE_WORDS = (
    "我给你买", "给你带", "我请", "帮你", "寄给你", "给你点了", "打车",
    "你不用", "我来安排", "花了", "转你", "报销", "给你寄", "我已经",
    "我帮你", "买好了", "订好了", "抢了票", "排队",
)

# 主动汇报日常
_ACTIVE_REPORT_WORDS = (
    "今天我", "刚下班", "刚吃完", "我现在", "跟你说个事", "告诉你",
    "我刚刚", "今天去了", "今天在", "我这边", "我刚到", "刚到家",
)

# 共享口头禅（"哈哈"互相刷 = 共振）
_SHARED_PHRASES = ("哈哈", "哈哈哈", "嗯嗯", "哦哦", "好的", "好嘞", "收到", "对对对")

# emoji 正则（覆盖常见 emoji 区段）
_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F02F"
    "\U0001F0A0-\U0001F0FF\U0001F100-\U0001F64F\U0001F680-\U0001F6FF"
    "\U0001F900-\U0001F9FF\U0001FA00-\U0001FA6F\U0001FA70-\U0001FAFF"
    "\u2640-\u2642\u2694-\u2699\u2705\u274C\u2728]"
)

# 第一人称（自我暴露）
_SELF_RE = re.compile(r"我|俺|本人|咱")

# 时间戳解析（与 v3 保持完全一致的 4 种格式）
_DT_FORMATS = (
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S.%f",
)


def _parse_dt(s: str) -> Optional[datetime]:
    if not s:
        return None
    for fmt in _DT_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except (ValueError, TypeError):
            continue
    return None


def _clamp(v: float, lo: float = 0.0, hi: float = 100.0) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return 50.0
    if math.isnan(f) or math.isinf(f):
        return 50.0
    return max(lo, min(hi, f))


def _trend_from_medians(first: Optional[float], second: Optional[float]) -> str:
    """前半段 vs 后半段对比，返回 rising/stable/falling。
    rising = 指标在上升；falling = 在下降；stable = 变化不大。
    调用方根据指标语义自行解释方向好坏。
    """
    if first is None or second is None or first <= 0:
        return "stable"
    ratio = second / first if first > 0 else 1.0
    if ratio >= 1.2:
        return "rising"
    if ratio <= 0.8:
        return "falling"
    return "stable"


# ====================================================================== #
# 纯函数区：对一组消息算 27 个指标（无 DB / 无 LLM，全部可单测）
# ====================================================================== #
def compute_hardcoded_metrics(messages: list[dict]) -> dict:
    """对一组消息计算全部硬编码指标。

    入参 messages 每条 dict：
      - content: str
      - ts: str（时间戳）
      - is_from_user: bool（True=我发的，False=对方发的）
      - msg_type: str（text/image/voice/sticker/video/...）

    返回 dict 键名固定（见模块 docstring），空输入时所有比率类指标为 0、计数类为 0、
    趋势类为 stable，绝不抛异常。
    """
    m: dict[str, Any] = {}
    if not messages:
        return {
            "initiate_rate": 0.0, "reply_delay_median_sec": 0.0,
            "reply_delay_trend": "stable", "msg_length_avg_chars": 0.0,
            "msg_length_trend": "stable", "question_ratio": 0.0,
            "talk_share": 0.0, "emoji_freq": 0.0,
            "image_voice_ratio": 0.0, "night_active_ratio": 0.0,
            "pos_msg_ratio": 0.0, "neg_msg_ratio": 0.0, "neutral_msg_ratio": 1.0,
            "instant_reply_ratio": 0.0, "self_disclosure_proxy": 0.0,
            "future_ref_count": 0, "complaint_ratio": 0.0,
            "memory_callback_count": 0, "shared_phrase_reuse": 0,
            "repair_attempt_count": 0, "cost_care_mention": 0,
            "active_report_ratio": 0.0, "boundary_violation_count": 0,
            "topic_continuation_ratio": 0.0, "burstiness": 0.0,
            "total_messages": 0, "time_span_days": 0,
        }

    # 规范化 + 预解析时间
    parsed: list[dict] = []
    for msg in messages:
        content = (msg.get("content") or "") if isinstance(msg, dict) else ""
        ts_raw = (msg.get("ts") or "") if isinstance(msg, dict) else ""
        is_from_user = bool(msg.get("is_from_user", False)) if isinstance(msg, dict) else False
        msg_type = (msg.get("msg_type") or "text") if isinstance(msg, dict) else "text"
        ann_category = (msg.get("ann_category") or "") if isinstance(msg, dict) else ""
        ann_text = (msg.get("ann_text") or "") if isinstance(msg, dict) else ""
        dt = _parse_dt(ts_raw) if isinstance(ts_raw, str) else None
        parsed.append({
            "content": content, "dt": dt, "is_from_user": is_from_user,
            "msg_type": msg_type, "ann_category": ann_category, "ann_text": ann_text,
        })

    total = len(parsed)
    m["total_messages"] = total

    # ---- 时间跨度 ----
    days = {p["dt"].strftime("%Y-%m-%d") for p in parsed if p["dt"] is not None}
    m["time_span_days"] = max(1, len(days))

    # ---- 对方(received)消息子集 ----
    their_msgs = [p for p in parsed if not p["is_from_user"]]
    my_msgs = [p for p in parsed if p["is_from_user"]]
    n_their = len(their_msgs)
    n_my = len(my_msgs)

    # ---- talk_share：对方发言占比 ----
    m["talk_share"] = (n_their / total) if total else 0.0

    # ---- initiate_rate：对方主动发起的轮次占比 ----
    # 轮次切分：相邻两条消息间隔 > 30 分钟 = 新轮次。
    # 若新轮次第一条是对方消息 = 对方主动发起。
    TURN_GAP_SEC = 30 * 60
    turns = 0
    their_initiates = 0
    prev_dt = None
    prev_was_turn_start = True
    for p in parsed:
        dt = p["dt"]
        is_new_turn = True
        if prev_dt is not None and dt is not None:
            gap = (dt - prev_dt).total_seconds()
            is_new_turn = gap > TURN_GAP_SEC
        if is_new_turn:
            turns += 1
            if not p["is_from_user"]:
                their_initiates += 1
        prev_dt = dt
    m["initiate_rate"] = (their_initiates / turns) if turns else 0.0

    # ---- reply_delay：我发消息 → 对方下一条消息 的秒差 ----
    delays: list[float] = []
    # 对每条我发的消息 i，找 i 之后第一条对方消息
    for i, p in enumerate(parsed):
        if not p["is_from_user"]:
            continue
        if p["dt"] is None:
            continue
        for j in range(i + 1, total):
            if parsed[j]["is_from_user"]:
                continue  # 我又自己补了一条，不算
            if parsed[j]["dt"] is None:
                continue
            gaps = (parsed[j]["dt"] - p["dt"]).total_seconds()
            if gaps >= 0:
                delays.append(gaps)
            break
    if delays:
        m["reply_delay_median_sec"] = round(statistics.median(delays), 1)
    else:
        m["reply_delay_median_sec"] = 0.0

    # reply_delay_trend：前半段 vs 后半段 median
    half = len(delays) // 2
    if half >= 2:
        first_med = statistics.median(delays[:half])
        second_med = statistics.median(delays[half:])
        m["reply_delay_trend"] = _trend_from_medians(first_med, second_med)
    else:
        m["reply_delay_trend"] = "stable"

    # ---- instant_reply_ratio：对方 60 秒内秒回占比 ----
    instant = sum(1 for d in delays if d <= 60)
    m["instant_reply_ratio"] = (instant / len(delays)) if delays else 0.0

    # ---- 消息长度（对方消息平均字数）----
    their_lens = [len(p["content"]) for p in their_msgs]
    m["msg_length_avg_chars"] = round(statistics.mean(their_lens), 1) if their_lens else 0.0
    if len(their_lens) >= 4:
        h2 = len(their_lens) // 2
        first_avg = statistics.mean(their_lens[:h2])
        second_avg = statistics.mean(their_lens[h2:])
        m["msg_length_trend"] = _trend_from_medians(first_avg, second_avg)
    else:
        m["msg_length_trend"] = "stable"

    # ---- question_ratio：对方消息里含问句的比例 ----
    if n_their:
        q = sum(1 for p in their_msgs if _QUESTION_RE.search(p["content"]))
        m["question_ratio"] = q / n_their
    else:
        m["question_ratio"] = 0.0

    # ---- emoji_freq：每条消息平均 emoji 个数 ----
    emo_count = sum(len(_EMOJI_RE.findall(p["content"])) for p in parsed)
    m["emoji_freq"] = round(emo_count / total, 2) if total else 0.0

    # ---- image_voice_ratio：图片/语音/视频/表情 占比 ----
    nontext = sum(
        1 for p in parsed
        if p["msg_type"] in ("image", "voice", "video", "sticker", "animation", "emoji")
    )
    m["image_voice_ratio"] = nontext / total if total else 0.0

    # ---- R7-G7d-v4：非文本真实注解维度（来自 nontext_annotations）----
    # 为你花钱（红包/转账）：她(received)发给你的 = 正向行为投入；我发她收=观察索取。
    _COST_CATS = ("红包", "转账")
    her_cost = sum(1 for p in their_msgs if p["ann_category"] in _COST_CATS)
    my_cost = sum(1 for p in my_msgs if p["ann_category"] in _COST_CATS)
    m["her_cost_send_count"] = her_cost
    m["my_cost_send_count"] = my_cost
    # 花钱 reciprocation：她回礼占比；只我发她收(<0.3) = 单向索取/赎买反信号
    tot_cost = her_cost + my_cost
    m["cost_reciprocation_ratio"] = (her_cost / tot_cost) if tot_cost else 1.0
    m["unidirectional_cost_flag"] = 1 if (my_cost > 0 and her_cost == 0) else 0
    # 通话（语音）行为投入 + 引用回复对话质量
    m["voice_call_count"] = sum(1 for p in their_msgs if p["ann_category"] == "语音")
    m["quote_reply_count"] = sum(1 for p in their_msgs if p["ann_category"] == "引用回复")
    # R7-G7e：非文本情绪/内容信号摘要（表情=情绪信号、OCR 图中文字=内容信号），
    # 随 metrics 进 LLM prompt JSON，不再是孤岛。
    _cat_counter: dict[str, int] = {}
    _emo_hints: list[str] = []
    for p in their_msgs:
        cat = p.get("ann_category") or ""
        if cat:
            _cat_counter[cat] = _cat_counter.get(cat, 0) + 1
            txt = (p.get("ann_text") or "").strip()
            if txt and len(_emo_hints) < 8:
                _emo_hints.append(txt[:60])
    m["nontext_annotation_summary"] = (
        "非文本注解分布 " + json.dumps(_cat_counter, ensure_ascii=False)
        + "；内容样本 " + " | ".join(_emo_hints)
    )

    # ---- night_active_ratio：23:00-06:00 消息占比 ----
    night = 0
    with_dt = 0
    for p in parsed:
        if p["dt"] is None:
            continue
        with_dt += 1
        h = p["dt"].hour
        if h >= 23 or h < 6:
            night += 1
    m["night_active_ratio"] = (night / with_dt) if with_dt else 0.0

    # ---- pos/neg/neutral：对方消息情绪粗分 ----
    pos = neg = 0
    for p in their_msgs:
        c = p["content"]
        if any(w in c for w in _NEG_WORDS):
            neg += 1
        elif any(w in c for w in _POS_WORDS):
            pos += 1
    if n_their:
        m["pos_msg_ratio"] = pos / n_their
        m["neg_msg_ratio"] = neg / n_their
        m["neutral_msg_ratio"] = (n_their - pos - neg) / n_their
    else:
        m["pos_msg_ratio"] = m["neg_msg_ratio"] = 0.0
        m["neutral_msg_ratio"] = 1.0

    # ---- self_disclosure_proxy：对方消息里第一人称密度 ----
    if n_their:
        words = 0
        for p in their_msgs:
            words += len(_SELF_RE.findall(p["content"]))
        m["self_disclosure_proxy"] = round(words / n_their, 2)
    else:
        m["self_disclosure_proxy"] = 0.0

    # ---- future_ref_count：对方提到未来规划的消息数 ----
    m["future_ref_count"] = sum(
        1 for p in their_msgs if any(w in p["content"] for w in _FUTURE_WORDS)
    )

    # ---- complaint_ratio：对方抱怨/批评占比 ----
    if n_their:
        c = sum(1 for p in their_msgs if any(w in p["content"] for w in _COMPLAINT_WORDS))
        m["complaint_ratio"] = c / n_their
    else:
        m["complaint_ratio"] = 0.0

    # ---- memory_callback_count：对方跨消息回指 ----
    m["memory_callback_count"] = sum(
        1 for p in their_msgs if any(w in p["content"] for w in _MEMORY_CALLBACK_WORDS)
    )

    # ---- shared_phrase_reuse：共享口头禅出现次数 ----
    m["shared_phrase_reuse"] = sum(
        1 for p in parsed if any(w in p["content"] for w in _SHARED_PHRASES)
    )

    # ---- repair_attempt_count：对方修复冲突次数 ----
    m["repair_attempt_count"] = sum(
        1 for p in their_msgs if any(w in p["content"] for w in _REPAIR_WORDS)
    )

    # ---- cost_care_mention：对方提到实际付出/花费/体贴 ----
    m["cost_care_mention"] = sum(
        1 for p in their_msgs if any(w in p["content"] for w in _COST_CARE_WORDS)
    )

    # ---- active_report_ratio：对方主动汇报日常占比 ----
    if n_their:
        ar = sum(1 for p in their_msgs if any(w in p["content"] for w in _ACTIVE_REPORT_WORDS))
        m["active_report_ratio"] = ar / n_their
    else:
        m["active_report_ratio"] = 0.0

    # ---- boundary_violation_count：对方越界/查岗 ----
    m["boundary_violation_count"] = sum(
        1 for p in their_msgs if any(w in p["content"] for w in _BOUNDARY_WORDS)
    )

    # ---- topic_continuation_ratio：对方在 2 小时内接我话的比例 ----
    # （我发的消息中，2h 内被对方接话的比例）
    if n_my:
        continued = 0
        for i, p in enumerate(parsed):
            if not p["is_from_user"] or p["dt"] is None:
                continue
            for j in range(i + 1, total):
                if not parsed[j]["is_from_user"] and parsed[j]["dt"] is not None:
                    gap = (parsed[j]["dt"] - p["dt"]).total_seconds()
                    if 0 <= gap <= 7200:
                        continued += 1
                    break
        m["topic_continuation_ratio"] = continued / n_my
    else:
        m["topic_continuation_ratio"] = 0.0

    # ---- burstiness：消息到达间隔的 CV（标准差/均值），越大说明聊天越"脉冲式" ----
    gaps: list[float] = []
    for i in range(1, total):
        a = parsed[i - 1]["dt"]
        b = parsed[i]["dt"]
        if a is None or b is None:
            continue
        g = (b - a).total_seconds()
        if g >= 0:
            gaps.append(g)
    if len(gaps) >= 3:
        mean_g = statistics.mean(gaps)
        sd_g = statistics.pstdev(gaps)
        m["burstiness"] = round(sd_g / mean_g, 2) if mean_g > 0 else 0.0
    else:
        m["burstiness"] = 0.0

    return m


# ====================================================================== #
# LLM 返回 JSON 容错解析
# ====================================================================== #
def _parse_llm_json(raw: str) -> Optional[dict]:
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    # 去掉 markdown 代码块
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    # 找第一个 { 到最后一个 }
    a = s.find("{")
    b = s.rfind("}")
    if a < 0 or b <= a:
        return None
    try:
        obj = json.loads(s[a:b + 1])
        if isinstance(obj, dict):
            return obj
    except (json.JSONDecodeError, ValueError):
        return None
    return None


# ====================================================================== #
# 类：AffectionEngineV4
# ====================================================================== #
class AffectionEngineV4:
    """v4 双重保险一体化好感度引擎。

    用法：
        eng = AffectionEngineV4(db, llm_gateway=llm)
        result = eng.analyze("person_123")
    """

    PROMPT_REL_PATH = ("services", "prompts", "affection_judge_prompt.txt")

    def __init__(self, db: Any, llm_gateway: Any = None) -> None:
        self.db = db
        self.llm = llm_gateway
        # prompt 路径：相对于本文件
        self.prompt_path: str = os.path.normpath(
            os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "prompts", "affection_judge_prompt.txt")
        )

    # ------------------------------------------------------------------ #
    # R7-G7f-7：v4 完整报告落库（affection_v4_report），历史趋势可查
    # ------------------------------------------------------------------ #
    def ensure_report_table(self) -> None:
        """建 affection_v4_report（幂等）：存双口径完整 v4_result + 27 指标 + 19 维 scores。"""
        try:
            self.db.execute(
                """CREATE TABLE IF NOT EXISTS affection_v4_report (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    person_id TEXT NOT NULL,
                    computed_at TEXT DEFAULT (datetime('now')),
                    mode TEXT,
                    trend TEXT,
                    delta REAL,
                    confidence REAL,
                    baseline_psych REAL,
                    baseline_behav REAL,
                    recent_psych REAL,
                    recent_behav REAL,
                    attachment_type TEXT,
                    seriousness TEXT,
                    priority TEXT,
                    one_line_summary TEXT,
                    protection_risks_json TEXT,
                    top_positive_json TEXT,
                    top_negative_json TEXT,
                    scores_json TEXT,
                    baseline_metrics_json TEXT,
                    recent500_metrics_json TEXT,
                    full_json TEXT
                )""")
        except Exception as e:  # noqa: BLE001
            logger.warning("ensure_report_table 失败: %s", e)

    def persist_report(self, person_id: str, v4_result: dict, scores: dict) -> Optional[int]:
        """把一轮 v4 analyze 完整结果落一份快照（含 27 指标双口径）。返回行 id 或 None。"""
        self.ensure_report_table()
        base = v4_result.get("baseline", {}) or {}
        recent = v4_result.get("recent500", {}) or {}
        comp = v4_result.get("comparison", {}) or {}
        try:
            cur = self.db.execute(
                """INSERT INTO affection_v4_report
                   (person_id, mode, trend, delta, confidence,
                    baseline_psych, baseline_behav, recent_psych, recent_behav,
                    attachment_type, seriousness, priority, one_line_summary,
                    protection_risks_json, top_positive_json, top_negative_json,
                    scores_json, baseline_metrics_json, recent500_metrics_json, full_json)
                   VALUES (:pid,:mode,:trend,:delta,:conf,:bpsy,:bbeh,:rpsy,:rbeh,
                           :att,:ser,:pri,:ols,:prot,:pos,:neg,:sc,:bm,:rm,:full)""",
                {"pid": person_id, "mode": v4_result.get("mode"), "trend": comp.get("trend"),
                 "delta": comp.get("delta"), "conf": v4_result.get("confidence"),
                 "bpsy": base.get("psych_affection"), "bbeh": base.get("behavior_investment"),
                 "rpsy": recent.get("psych_affection"), "rbeh": recent.get("behavior_investment"),
                 "att": base.get("attachment_type"), "ser": base.get("seriousness"),
                 "pri": base.get("priority"), "ols": base.get("one_line_summary"),
                 "prot": json.dumps(base.get("protection_risks") or [], ensure_ascii=False),
                 "pos": json.dumps(base.get("top_positive_signals") or [], ensure_ascii=False),
                 "neg": json.dumps(base.get("top_negative_signals") or [], ensure_ascii=False),
                 "sc": json.dumps(scores, ensure_ascii=False),
                 "bm": json.dumps(v4_result.get("baseline_metrics") or {}, ensure_ascii=False),
                 "rm": json.dumps(v4_result.get("recent500_metrics") or {}, ensure_ascii=False),
                 "full": json.dumps(v4_result, ensure_ascii=False)})
            return cur.lastrowid
        except Exception as e:  # noqa: BLE001
            logger.warning("persist_report 失败 person=%s: %s", person_id, e)
            return None

    # ------------------------------------------------------------------ #
    # DB 读取
    # ------------------------------------------------------------------ #
    def _fetch_messages(self, person_id: str) -> list[dict]:
        # R7-G7d-v4：LEFT JOIN nontext_annotations，把非文本（红包/转账/语音/引用/位置/分享卡片）
        # 的真实注解（category/text_content）带到每条消息，不再是 [占位符] 被丢。
        # fail-soft：注解表不存在（老库/测试库）时退回纯 chat_messages 查询，不抛栈。
        try:
            rows = self.db.fetch_all(
                "SELECT cm.id AS _id, cm.direction, cm.content, cm.msg_type, cm.created_at, "
                "       na.category AS ann_category, na.text_content AS ann_text "
                "FROM chat_messages cm "
                "LEFT JOIN nontext_annotations na ON na.chat_message_id = cm.id "
                "WHERE cm.person_id=:pid ORDER BY cm.id ASC",
                {"pid": person_id},
            )
        except Exception:
            rows = self.db.fetch_all(
                "SELECT direction, content, msg_type, created_at FROM chat_messages "
                "WHERE person_id=:pid ORDER BY id ASC",
                {"pid": person_id},
            )
        out: list[dict] = []
        for r in rows or []:
            out.append({
                "content": r.get("content") or "",
                "msg_type": r.get("msg_type") or "text",
                "ts": r.get("created_at") or "",
                "is_from_user": (r.get("direction") == "sent"),
                "ann_category": r.get("ann_category") or "",
                "ann_text": r.get("ann_text") or "",
            })
        return out

    # ------------------------------------------------------------------ #
    # 硬编码指标 → 粗分数（用于 hardcode_only 降级 + 交叉校验基准）
    # ------------------------------------------------------------------ #
    @staticmethod
    def _hardcode_to_scores(m: dict) -> dict:
        behav = 50.0
        behav += (m.get("initiate_rate", 0.3) - 0.3) * 60
        delay = float(m.get("reply_delay_median_sec") or 0)
        if delay > 0:
            if delay <= 300:
                behav += 10
            elif delay <= 900:
                behav += 5
            elif delay >= 86400:
                behav -= 15
            elif delay >= 3600:
                behav -= 5
        behav += float(m.get("active_report_ratio", 0)) * 20
        behav += min(20.0, float(m.get("future_ref_count", 0)) * 2)
        behav += min(15.0, float(m.get("memory_callback_count", 0)) * 2)
        behav += min(15.0, float(m.get("cost_care_mention", 0)) * 3)
        behav += min(10.0, float(m.get("msg_length_avg_chars", 0)) * 0.3)
        behav -= min(20.0, float(m.get("boundary_violation_count", 0)) * 6)
        # R7-G7d-v4：非文本真实花钱/通话/引用（行为投入，有界）
        behav += min(8.0, float(m.get("her_cost_send_count", 0)) * 2.0)      # 她为你花钱
        behav += min(5.0, float(m.get("voice_call_count", 0)) * 1.5)       # 语音通话
        behav += min(4.0, float(m.get("quote_reply_count", 0)) * 1.0)     # 引用回复对话质量
        behav -= min(8.0, float(m.get("unidirectional_cost_flag", 0)) * 6.0)  # 单向索取反信号

        psych = 50.0
        psych += float(m.get("pos_msg_ratio", 0.3)) * 40
        psych -= float(m.get("neg_msg_ratio", 0.1)) * 50
        psych += min(15.0, float(m.get("repair_attempt_count", 0)) * 3)
        psych -= min(30.0, float(m.get("boundary_violation_count", 0)) * 8)
        psych -= float(m.get("complaint_ratio", 0)) * 40
        psych += min(10.0, float(m.get("question_ratio", 0)) * 20)

        health = 50.0
        p = float(m.get("pos_msg_ratio", 0.0))
        n = float(m.get("neg_msg_ratio", 0.0))
        if n > 0:
            ratio = p / n
            if ratio >= 5:
                health += 15
            elif ratio >= 1:
                health += (ratio - 1) * 3
            else:
                health -= (1 - ratio) * 20
        health -= min(25.0, float(m.get("complaint_ratio", 0)) * 50)
        health -= min(20.0, float(m.get("boundary_violation_count", 0)) * 5)

        return {
            "psych": _clamp(psych),
            "behav": _clamp(behav),
            "health": _clamp(health),
        }

    # ------------------------------------------------------------------ #
    # 组装单个口径输出
    # ------------------------------------------------------------------ #
    @staticmethod
    def _build_side(hard: dict, llm_side: Optional[dict],
                    notes: list[str]) -> dict:
        if llm_side and isinstance(llm_side, dict):
            psych = _clamp(float(llm_side.get("psych_affection", hard["psych"])))
            behav = _clamp(float(llm_side.get("behavior_investment", hard["behav"])))
            # 交叉校验
            for label, llm_v, hard_v in (
                ("心理好感", psych, hard["psych"]),
                ("行为投入", behav, hard["behav"]),
            ):
                d = llm_v - hard_v
                if abs(d) > 15:
                    notes.append(f"LLM与硬编码{label}偏差{d:+.0f}分")
            health = _clamp(float(llm_side.get("health", hard["health"])))
            return {
                "psych_affection": psych,
                "behavior_investment": behav,
                "trend": llm_side.get("trend", "stable"),
                "health": health,
                "attachment_type": llm_side.get("attachment_type", "unknown"),
                "seriousness": llm_side.get("seriousness", "unknown"),
                "priority": llm_side.get("priority", "unknown"),
                "protection_risks": llm_side.get("protection_risks") or [],
                "top_positive_signals": llm_side.get("top_positive_signals") or [],
                "top_negative_signals": llm_side.get("top_negative_signals") or [],
                "one_line_summary": llm_side.get("one_line_summary", ""),
                "confidence": _clamp(float(llm_side.get("confidence", 0.5)), 0.0, 1.0),
                "deviation_notes": list(notes),
            }
        # hardcode_only
        return {
            "psych_affection": hard["psych"],
            "behavior_investment": hard["behav"],
            "trend": "stable",
            "health": hard["health"],
            "attachment_type": "unknown",
            "seriousness": "unknown",
            "priority": "unknown",
            "protection_risks": [],
            "top_positive_signals": [],
            "top_negative_signals": [],
            "one_line_summary": "hardcode_only 模式（prompt缺失或LLM不可用，基于硬编码指标粗算）",
            "confidence": 0.3,
            "deviation_notes": list(notes),
        }

    # ------------------------------------------------------------------ #
    # 主入口
    # ------------------------------------------------------------------ #
    def analyze(self, person_id: str) -> dict:
        messages = self._fetch_messages(person_id)
        baseline_metrics = compute_hardcoded_metrics(messages)
        recent500 = messages[-500:] if len(messages) > 500 else messages
        recent_metrics = compute_hardcoded_metrics(recent500)

        baseline_hard = self._hardcode_to_scores(baseline_metrics)
        recent_hard = self._hardcode_to_scores(recent_metrics)

        notes: list[str] = []
        mode = "hardcode_only"
        llm_baseline: Optional[dict] = None
        llm_recent: Optional[dict] = None

        # 尝试读 prompt 并调 LLM
        prompt_loaded = False
        if os.path.exists(self.prompt_path):
            try:
                with open(self.prompt_path, "r", encoding="utf-8") as f:
                    tpl = f.read()
                payload = {"baseline": baseline_metrics, "recent500": recent_metrics}
                user_prompt = tpl.replace(
                    "{{HARDCODED_METRICS_JSON}}",
                    json.dumps(payload, ensure_ascii=False, indent=2),
                )
                prompt_loaded = True
            except Exception as e:  # noqa: BLE001
                notes.append(f"读取prompt失败: {e}")
        else:
            notes.append("prompt缺失，未调LLM")

        if prompt_loaded and self.llm is not None:
            try:
                raw = self.llm.chat(
                    system_prompt=(
                        "你是感情关系评估师。严格按用户给出的JSON Schema输出，"
                        "不要输出任何多余解释。所有数值在0-100之间，confidence在0-1之间。"
                    ),
                    user_prompt=user_prompt,  # type: ignore[name-defined]
                    complexity="l3",
                    temperature=0.2,
                    max_tokens=2500,
                    allow_rule_fallback=False,
                )
                parsed = _parse_llm_json(raw)
                if parsed is not None:
                    # 兼容两种返回：双口径或单口径
                    if isinstance(parsed.get("baseline"), dict) and isinstance(parsed.get("recent500"), dict):
                        llm_baseline = parsed["baseline"]
                        llm_recent = parsed["recent500"]
                    else:
                        llm_baseline = parsed
                        llm_recent = parsed
                    mode = "llm"
                else:
                    notes.append("LLM返回无法解析为JSON，降级hardcode_only")
            except Exception as e:  # noqa: BLE001
                notes.append(f"LLM调用异常: {e}")
        elif prompt_loaded and self.llm is None:
            notes.append("llm_gateway未注入，hardcode_only")

        baseline_out = self._build_side(baseline_hard, llm_baseline, list(notes))
        recent_out = self._build_side(recent_hard, llm_recent, list(notes))

        # 近期趋势：recent vs baseline 心理好感差
        delta = recent_out["psych_affection"] - baseline_out["psych_affection"]
        if delta > 5:
            trend = "rising"
        elif delta < -5:
            trend = "falling"
        else:
            trend = "stable"

        # 若 LLM 本身给了 trend（仅 llm 模式单口径时），以其为准
        if mode == "llm" and isinstance(llm_recent, dict) and llm_recent.get("trend") in ("rising", "stable", "falling"):
            trend = llm_recent["trend"]

        return {
            "baseline": baseline_out,
            "recent500": recent_out,
            "comparison": {
                "trend": trend,
                "baseline_affection": baseline_out["psych_affection"],
                "recent_affection": recent_out["psych_affection"],
                "delta": round(delta, 2),
            },
            "mode": mode,
            "confidence": round(
                (baseline_out["confidence"] + recent_out["confidence"]) / 2, 2
            ),
            # R7-G7f-7：挂载双口径原始 27+ 硬编码指标，供 to_legacy 真分配到 19 维
            # 及落库排查"这个分数怎么算出来的"。
            "baseline_metrics": baseline_metrics,
            "recent500_metrics": recent_metrics,
        }

    # ------------------------------------------------------------------ #
    # 向后兼容：v4 → v3 scores_json
    # ------------------------------------------------------------------ #
    @staticmethod
    def to_legacy_scores_dict(v4_result: dict) -> dict:
        """把 v4 analyze() 结果映射成 v3 的 scores_json 字典形状。

        R7-G7f-7 重写：从「7 core 全=psych、11 invest 全=(psych+behav)/2」豆腐渣
        改为按 27+ 硬编码指标语义真分配到 19 维，每维由 2-3 个真实指标驱动，
        维值之间不再雷同。指标来源 = v4_result['baseline_metrics']。
        """
        base = (v4_result or {}).get("baseline", {}) or {}
        m = (v4_result or {}).get("baseline_metrics", {}) or {}
        psych = _clamp(float(base.get("psych_affection", 50)))
        behav = _clamp(float(base.get("behavior_investment", 50)))
        health = _clamp(float(base.get("health", 50)))

        def g(k, d=0.0):
            try:
                return float(m.get(k, d))
            except (TypeError, ValueError):
                return d

        def blend(anchor, *parts):
            """anchor=该维基线；parts=(权重, 0-100 信号)，合成 0-100。

            R7-G7f-7 校准：以中性 60 为锚（与 v3 温度尺度对齐），避免 v4 psych 偏低
            （硬编码正负比口径）把全部维度拖到个位数、导致 v3 get_total 暴跌。
            信号以有界偏离 ±20 作用于锚，维度间仍因指标不同而分化。
            """
            base = 60.0
            s = base
            for w, v in parts:
                dev = max(-20.0, min(20.0, (v - anchor)))
                s += w * dev
            return _clamp(s)

        # 0-100 归一辅助
        def r100(x):  # ratio 0-1 -> 0-100
            return _clamp(x * 100)
        def cap(n, scale):  # 计数 -> 有界加分
            return min(100.0, n * scale)

        # ---- 各维真分配（指标→维度，每维 2-3 源）----
        out: dict[str, float] = {}
        # trust 信任：主动报备率 + 细节记忆回指 + 冲突修复
        out["trust"] = round(blend(psych, (1.0, r100(g("active_report_ratio"))),
                                  (0.8, 50 + cap(g("memory_callback_count"), 4))), 1)
        # intimacy 亲密：消息长度 + 自我暴露密度 + 表情频率
        out["intimacy"] = round(blend(psych, (0.8, 50 + min(30, g("msg_length_avg_chars") * 1.5)),
                                      (0.6, 50 + cap(g("self_disclosure_proxy"), 20)),
                                      (0.4, 50 + cap(g("emoji_freq"), 100))), 1)
        # emotional_value 情绪价值：正负消息比 + 提问比例 + 即时回复
        out["emotional_value"] = round(blend(psych, (1.0, r100(g("pos_msg_ratio"))),
                                            (0.5, 40 + r100(g("question_ratio")) * 0.6),
                                            (0.4, 40 + r100(g("instant_reply_ratio")) * 0.5)), 1)
        # future_alignment 未来对齐：未来提及次数
        out["future_alignment"] = round(blend(behav, (0.8, 40 + cap(g("future_ref_count"), 5))), 1)
        # chat_resonance 聊天共鸣：即时回复率 + 话题延续 + 引用回复（原 0，真喂信号）
        out["chat_resonance"] = round(blend(psych, (1.0, 30 + r100(g("instant_reply_ratio")) * 0.5),
                                            (0.8, 30 + r100(g("topic_continuation_ratio")) * 0.5),
                                            (0.4, 40 + cap(g("quote_reply_count"), 8))), 1)
        # thoughtfulness 体贴：细节记忆 + 成本付出/关心提及
        out["thoughtfulness"] = round(blend(behav, (1.0, 45 + cap(g("memory_callback_count"), 4)),
                                            (0.8, 45 + cap(g("cost_care_mention"), 6))), 1)
        # security 安全感：边界不侵犯(反) + 主动报备
        out["security"] = round(blend(psych, (1.0, 90 - g("boundary_violation_count") * 12),
                                     (0.5, 50 + r100(g("active_report_ratio")) * 0.4)), 1)
        # physical_attraction 外在吸引：图片/语音非文本占比代理
        out["physical_attraction"] = round(blend(behav, (0.8, 40 + r100(g("image_voice_ratio")) * 0.6)), 1)
        # humor 幽默：表情频率 + 正向消息比
        out["humor"] = round(blend(psych, (0.8, 50 + cap(g("emoji_freq"), 120)),
                                   (0.6, r100(g("pos_msg_ratio")))), 1)
        # romance 浪漫：未来提及 + 语音通话 + 深夜活跃
        out["romance"] = round(blend(behav, (0.7, 45 + cap(g("future_ref_count"), 4)),
                                     (0.6, 45 + cap(g("voice_call_count"), 8)),
                                     (0.4, 45 + r100(g("night_active_ratio")) * 0.4)), 1)
        # common_interest 共同兴趣：话题延续 + 共同梗复用 + 引用回复
        out["common_interest"] = round(blend(psych, (1.0, 40 + r100(g("topic_continuation_ratio")) * 0.5),
                                            (0.7, 45 + cap(g("shared_phrase_reuse"), 5)),
                                            (0.4, 45 + cap(g("quote_reply_count"), 6))), 1)
        # growth 成长：自我暴露/未来提及代理（无独立成长指标，用行为投入锚定+未来提及）
        out["growth"] = round(blend(behav, (0.6, 45 + cap(g("future_ref_count"), 3))), 1)
        # family 家庭：future_ref 家庭规划代理（无独立家庭关键词指标，如实以未来提及代理）
        out["family"] = round(blend(behav, (0.5, 40 + cap(g("future_ref_count"), 3))), 1)
        # spending 消费：付出回报比 + 单向索取反信号
        out["spending"] = round(blend(behav, (1.0, 50 + g("cost_reciprocation_ratio") * 30),
                                      (1.2, 90 - g("unidirectional_cost_flag") * 40)), 1)
        # lifestyle 生活方式：深夜活跃 + 话题延续代理
        out["lifestyle"] = round(blend(behav, (0.6, 45 + r100(g("night_active_ratio")) * 0.3),
                                      (0.4, 45 + r100(g("topic_continuation_ratio")) * 0.2)), 1)
        # independence 独立：聊天占比平衡（非单向倾诉）
        out["independence"] = round(blend(psych, (0.8, 100 - abs(g("talk_share") - 0.5) * 120)), 1)
        # respect 尊重：抱怨率(反) + 边界侵犯(反)
        out["respect"] = round(blend(psych, (1.0, 90 - g("complaint_ratio") * 80),
                                     (0.8, 90 - g("boundary_violation_count") * 10)), 1)
        # emotional_stability 情绪稳定：抱怨率(反) + 负向消息比(反)
        out["emotional_stability"] = round(blend(psych, (1.0, 90 - g("complaint_ratio") * 70),
                                                (0.8, 90 - g("neg_msg_ratio") * 60)), 1)
        out["health"] = round(health, 1)
        return out

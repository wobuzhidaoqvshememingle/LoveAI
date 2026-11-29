"""Reply triage for LoveAI candidate generation.

Borrowed mechanism from API auto-reply products: they do not treat every inbound
message as equally worth a reply. They first classify the message, then decide
whether it deserves an answer and how much energy the reply should get.

LoveAI keeps its existing hard boundary: the system only generates candidates.
It never sends, schedules, batches, or operates the platform on the user's behalf.

This module is a pure, deterministic classifier. It has no network, no platform
coupling, no quota, and no reply-rate target. A fixed "reply to 20-30%" policy
would be wrong for a one-to-one chat, so the classifier returns a per-message
signal, not a quota.

20261129 hardening:
- Pure punctuation/emoji is no longer a blanket ``skip``. A question mark is a
  question, a thumb/ok/pray emoji is a low acknowledgement, a heart is affection,
  and only an empty/non-text message is ``skip``.
- Question/invitation/emotion/closing patterns are phrase-level enough to avoid
  common false positives such as ``哪怕``, ``积累``, ``压力测试``, ``麻烦你了``,
  ``我大约六点到``, ``我正忙着呢`` or ``我下了个软件``.
- Closing no longer suppresses an explicit emotion/question/invitation.
- ``context_text`` is parsed by speaker label and only partner lines are used;
  production callers should pass a partner-only ``triage_context`` as well.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Signal patterns. Keep them language-local and explainable; do not turn this
# into a hidden model. The caller can inspect every matched signal.
# ---------------------------------------------------------------------------

_QUESTION_RE = re.compile(r"[?？]")
_INTERROGATIVE_RE = re.compile(
    r"(吗|怎么|为什么|为啥|咋|哪(?:里|儿|个|些|么|边|位|种|样|天|年|次|回|有|能|会|是|在|去|来|好)|"
    r"谁|几点|多少|要不要|是不是|有没有|能不能|可以吗|行不行|好不好|什么|干嘛|干啥|如何|"
    r"几时|多久|多远|多大|你呢)"
)
# 邀约必须带邀约结构，不能只靠「明天/周末/约」裸子串；否则「我明天要交报告」
# 「我大约六点到」「周末我加班」都会被误判。
_INVITATION_RE = re.compile(
    r"(一起|见面|见个面|约(?:个|你|一起|饭|会|时间|吗|不|好)|"
    r"来不来|去不去|"
    r"看电影(?:吗|不|一起|吧)(?![\u4e00-\u9fff])|"
    r"吃饭(?:吗|不|一起|吧)(?![\u4e00-\u9fff])|"
    r"(?<!我)喝杯(?:茶|咖啡|酒|水|饮料)?(?:吧|吗|不)?(?![\u4e00-\u9fff])|"
    r"(?<!我)出来(?:玩|吃|见|坐|走|逛)?(?:吗|不)?(?![\u4e00-\u9fff])|"
    r"(?<!我)走走|(?<!我)逛逛|"
    r"(?<!我)周末(?:有空|一起|见|吃|出来|约)|"
    r"(?<!我)明天(?:有空|一起|见|吃|出来|约)|"
    r"(?<!我)今晚(?:有空|一起|见|吃|出来|约))"
)
# 情绪词也做最小消歧：积累/压力测试/麻烦/哪怕再累 不是情绪披露。
_EMOTION_RE = re.compile(
    r"(难过|难受|不开心|(?<!麻)烦|(?<!积)(?<!哪怕再)累|疲惫|焦虑|害怕|失眠|"
    r"睡不着|生病|发烧|疼|哭|委屈|压力(?!测试)|崩溃|开心|高兴|兴奋|幸福|郁闷|孤独)"
)
_DISTRESS_RE = re.compile(
    r"(难过|难受|不开心|(?<!麻)烦|(?<!积)(?<!哪怕再)累|疲惫|焦虑|害怕|失眠|"
    r"睡不着|生病|发烧|疼|哭|委屈|压力(?!测试)|崩溃|郁闷|孤独)"
)
_SELF_DISCLOSURE_RE = re.compile(
    r"(我今天|我刚|我最近|我在|我昨天|我明天|我周末|我家里|我工作|我朋友|我发现|我觉得)"
)
_YOU_FOCUS_RE = re.compile(r"(你呢|你怎么|你觉得|你说|你愿意|你会|你那边|你在干嘛|你干什么)")
_MEDIA_RE = re.compile(r"(\[图片\]|\[语音\]|\[视频\]|图片|照片|语音|视频|拍了张|发了一张)")
_GREETING_RE = re.compile(r"^(在吗|在么|干嘛呢|干什么呢|忙吗|睡了吗)$")
# 收尾词按短语边界匹配；不把「忙了/下了/先睡」当裸子串全局命中。
_CLOSING_RE = re.compile(
    r"(?:^|[，。！？、；：\s])(?:晚安|拜拜|再见|先这样|改天聊|不聊了|回聊|"
    r"(?:我)?先?去?睡了?|(?:我)?先?下了|(?:我)?先?去?忙了|"
    r"(?:我)?先?去?休息了|(?:我)?先?忙了)(?:吧|啦|咯|哈|哦|呀)?(?:$|[，。！？、；：\s])"
)
_LAUGH_RE = re.compile(r"^(哈+|呵+|嘿+|笑死|233+|666+)$")
_LAUGH_EMOJI_RE = re.compile(r"^(?:😂|🤣|😆|😄|😁|😊|😝|😜)+$")
_AFFECTION_RE = re.compile(r"(❤️|❤|♥️|♥|💕|💖|💗|💓|💞|💘|💋|😘|😍|🥰|😻)")
_LOW_ACK_EMOJI_RE = re.compile(r"^(?:👍|👌|🙏|👏|💪|🙌|🤝|✅|☑️)+$")

_LOW_ACK_RE = re.compile(
    r"^(ok|okay|嗯+|哦+|噢+|好+|好的|好滴|收到|知道了|明白|行|可以|谢谢|谢了|多谢|辛苦了|厉害|牛|牛逼|赞)$",
    re.IGNORECASE,
)
_PURE_SYMBOL_RE = re.compile(r"^[\s\W_]+$", re.UNICODE)

# 生产上下文的真实格式是 ``[我] ...`` / ``[对方] ...``；只取对方发言，
# 避免把风格块/长期记忆/人物指纹误当成对方情绪。
_PARTNER_LINE_RE = re.compile(r"^\s*(?:\[对方\]|对方[:：]|她[:：]|他[:：])\s*(.*)$")
_SELF_LINE_RE = re.compile(r"^\s*(?:\[我\]|我[:：])\s*(.*)$")

_HIGH_SIGNAL_MIN_CHARS = 30
_CONTEXT_TAIL_CHARS = 400
_VERSION = "soul-api-borrow-v3"


def _normalize(text: str) -> str:
    """Collapse whitespace so matching is stable across mobile/desktop input."""
    return re.sub(r"\s+", "", text or "")


def _has_any(text: str, pattern: re.Pattern[str]) -> bool:
    return bool(pattern.search(text))


def partner_context_text(context_text: str) -> str:
    """Return only the other person's lines from labelled context.

    ``[我] ...`` lines are deliberately ignored. If the context has no speaker
    labels, it is treated as a legacy bare partner context and returned as-is;
    that keeps old callers/tests working without letting production style or
    memory blocks leak into the distress scan.
    """
    raw = context_text or ""
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if not lines:
        return ""
    has_labels = any(_PARTNER_LINE_RE.match(ln) or _SELF_LINE_RE.match(ln)
                     for ln in lines)
    if not has_labels:
        return raw
    partner_lines: List[str] = []
    for line in lines:
        m = _PARTNER_LINE_RE.match(line)
        if m:
            content = (m.group(1) or "").strip()
            if content:
                partner_lines.append(content)
    return "\n".join(partner_lines)


def _priority_from_score(score: int) -> str:
    if score >= 3:
        return "high"
    if score <= -2:
        return "low"
    return "medium"


def _suggested_length(priority: str, text_len: int) -> str:
    if priority == "low":
        return "short"
    if priority == "high" and text_len >= 55:
        return "normal"
    if priority == "high":
        return "normal"
    return "normal"


def _reason_for(signals: List[str], priority: str) -> str:
    if "no_text" in signals:
        return "没有可回的文字信号；建议不回，避免自言自语"
    if "affection" in signals:
        return "对方在表达好感/亲密；可以接住，不用过度解读"
    if "emotion" in signals and "question" in signals:
        return "对方有情绪且有提问；先接情绪，再回答具体问题"
    if "emotion" in signals:
        return "对方在披露情绪；先接住感受，再决定是否推进"
    if "context_emotion" in signals:
        return "对方上文在讲难受的事；这句短确认不能当普通寒暄，先接情绪"
    if "invitation" in signals:
        return "对方在邀约/安排；需要明确回应，不要绕开或装作没看见"
    if "question" in signals:
        return "对方在提问；候选要正面回答，不要只回语气词"
    if "closing" in signals:
        return "对方在收尾；可回可不回，回一句收尾即可，不继续推进或硬抛新话题"
    if "low_ack" in signals:
        return "低信息量确认；可回可不回，要回就短回，不硬拉新话题"
    if "symbol_only" in signals:
        return "对方只发了符号/表情；可回可不回，别过度解读"
    if "self_disclosure" in signals:
        return "对方在讲自己的事；候选要接住具体信息，不要空泛夸赞"
    if "you_focus" in signals:
        return "对方把话题抛给你；候选要有自己的态度，不要只反问"
    if "media" in signals:
        return "对方发了图片/语音/视频；候选要先回应内容，再决定是否延伸"
    if "long_text" in signals:
        return "对方发了长文本；候选要接住至少一个具体细节"
    if priority == "high":
        return "对方给了较高信息量；值得给一条有内容的候选"
    return "常规消息，按正常长度给候选即可"


def _result(priority: str, reply_policy: str, timing: str, reason: str,
            signals: List[str], length: str, tone: str, score: int) -> Dict[str, Any]:
    return {
        "priority": priority,
        "reply_policy": reply_policy,
        "timing": timing,
        "should_reply": bool(reply_policy != "skip"),
        "reason": reason,
        "signals": signals,
        "suggested_length": length,
        "suggested_tone": tone,
        "score": score,
        "version": _VERSION,
    }


def _symbol_only_signals(norm: str, lowered: str) -> tuple[List[str], int]:
    """Classify a pure punctuation/emoji message without swallowing semantics."""
    if _QUESTION_RE.search(norm):
        return ["question"], 3
    if _AFFECTION_RE.search(norm):
        return ["affection"], 2
    if _LOW_ACK_EMOJI_RE.match(norm) or _LOW_ACK_RE.match(lowered):
        return ["low_ack"], -2
    if _LAUGH_EMOJI_RE.match(norm):
        return ["low_ack"], -2
    return ["symbol_only"], 0


def triage_message(text: str, stage: str = "",
                   context_text: str = "") -> Dict[str, Any]:
    """Classify one inbound message for candidate generation.

    Args:
        text: the other person's latest message.
        stage: optional relationship stage (stranger/acquaintance/friend/close/lover).
            It only adjusts the suggested tone; it never changes the hard boundary.
        context_text: optional recent conversation text. It is used only for one
            conservative upgrade: a low-information acknowledgement that directly
            follows a distress disclosure should not be treated as ordinary small
            talk. It never invents facts and never changes the send boundary.
            Speaker labels ``[我]/[对方]`` are respected; only partner lines are
            scanned.

    Returns:
        A JSON-safe dict. ``reply_policy`` is the real decision:
        ``must`` = worth replying; ``optional`` = can reply or not; ``skip`` =
        suggest not replying. ``should_reply`` is kept for old callers and is
        simply ``reply_policy != "skip"``. ``timing`` is ``now``/``later``/``none``.
    """
    raw = text or ""
    norm = _normalize(raw)
    lowered = norm.lower()
    signals: List[str] = []
    score = 0

    if not norm:
        signals.append("no_text")
        return _result("low", "skip", "none", _reason_for(signals, "low"),
                       signals, "short", "neutral", -5)

    is_symbol_only = bool(_PURE_SYMBOL_RE.match(norm))
    if is_symbol_only:
        symbol_signals, symbol_score = _symbol_only_signals(norm, lowered)
        signals.extend(symbol_signals)
        score += symbol_score
    else:
        has_question = bool(_QUESTION_RE.search(norm) or _INTERROGATIVE_RE.search(norm))
        has_invitation = bool(_INVITATION_RE.search(norm))
        has_emotion = bool(_EMOTION_RE.search(norm))
        has_affection = bool(_AFFECTION_RE.search(norm))

        # Closing is a real signal, but it must not erase an explicit
        # emotion/question/invitation. Only a pure closing gets the penalty.
        if _CLOSING_RE.search(norm):
            signals.append("closing")
            if not (has_question or has_invitation or has_emotion):
                score -= 2

        if _LOW_ACK_RE.match(lowered) or (_LAUGH_RE.match(norm) and len(norm) <= 6):
            signals.append("low_ack")
            score -= 2

        if has_question:
            signals.append("question")
            score += 3

        # A lone invitation is a clear request, not "optional background noise".
        if has_invitation:
            signals.append("invitation")
            score += 3

        if has_emotion:
            signals.append("emotion")
            score += 3

        if has_affection:
            signals.append("affection")
            score += 2

        if _SELF_DISCLOSURE_RE.search(norm):
            signals.append("self_disclosure")
            score += 1

        if _YOU_FOCUS_RE.search(norm):
            signals.append("you_focus")
            score += 1

        if _MEDIA_RE.search(norm):
            signals.append("media")
            score += 1

        if _GREETING_RE.match(norm):
            signals.append("greeting")
            score += 1

        if len(norm) >= _HIGH_SIGNAL_MIN_CHARS:
            signals.append("long_text")
            score += 1

        # A message with two or more sentence enders usually carries more than a
        # one-word acknowledgement; count it once, not per punctuation mark.
        if len(re.findall(r"[。！？!?]", norm)) >= 2:
            signals.append("multi_sentence")
            score += 1

    # Context-aware guard: a bare "嗯/好/晚安" right after a distress disclosure
    # is not ordinary small talk. Only partner lines and only the tail are read;
    # do not scan the whole session and do not infer unstated facts.
    ctx_norm = _normalize(partner_context_text(context_text or ""))
    if ("low_ack" in signals or "closing" in signals or "symbol_only" in signals) and ctx_norm:
        if _DISTRESS_RE.search(ctx_norm[-_CONTEXT_TAIL_CHARS:]):
            signals.append("context_emotion")
            # "晚安" after distress is still a closing; keep it optional.
            # "嗯/好/👍" after distress becomes a must-reply.
            if "closing" not in signals:
                score += 5

    priority = _priority_from_score(score)
    reply_policy = "must" if priority == "high" else "optional"
    # must + later is contradictory in the UI; high-priority always means now.
    # Low acknowledgements / closings / bare punctuation can wait.
    timing = "now"
    if priority != "high" and ("low_ack" in signals or "closing" in signals
                               or "symbol_only" in signals):
        timing = "later"

    tone = "neutral"
    if "emotion" in signals or "context_emotion" in signals or "affection" in signals:
        tone = "warm"
    elif "invitation" in signals:
        tone = "playful"
    elif "closing" in signals:
        tone = "warm"
    elif stage in ("close", "lover") and priority != "low":
        tone = "warm"

    return _result(priority, reply_policy, timing, _reason_for(signals, priority),
                   signals, _suggested_length(priority, len(norm)), tone, score)


def build_triage_block(result: Dict[str, Any]) -> str:
    """Render a compact prompt section. Empty/invalid results return ''.

    The block deliberately repeats the hard boundary: triage changes candidate
    energy, never the send decision. Length and tone stay owned by the rhythm
    and style sections, so this block must not issue a second, conflicting
    length/tone instruction.
    """
    if not isinstance(result, dict) or not result.get("priority"):
        return ""

    priority = str(result.get("priority") or "medium")
    policy = str(result.get("reply_policy") or "optional")
    timing = str(result.get("timing") or "now")
    reason = str(result.get("reason") or "")
    signals = result.get("signals") or []
    signal_text = "、".join(str(s) for s in signals) if signals else "无"

    head = (
        "【本轮回复分诊】\n"
        f"- 优先级：{priority}\n"
        f"- 策略：{policy}（must=值得回 / optional=可回可不回 / skip=建议不回）\n"
        f"- 时机：{timing}（now=现在 / later=晚点 / none=不用回）\n"
        f"- 判断：{reason}\n"
        f"- 信号：{signal_text}\n"
        "- 用途：只决定这一轮候选的投入程度；具体长度和语气以【节律耦合】"
        "与候选风格为准，不在这里重复下指令。\n"
    )
    if policy == "skip":
        return head + (
            "硬边界：本轮默认不生成候选，用户可手动回一句；分诊不触发发送、"
            "不排定时、不批量操作。"
        )
    invitation_note = ""
    if "invitation" in signals:
        invitation_note = "本轮含邀约：必须明确接受/拒绝/改时间，不要绕开或装作没看见。"
    return head + (
        "硬边界：仍然只生成3条候选，由用户选、改、发；分诊不触发发送、"
        "不排定时、不批量操作。低优先级/可回可不回时不要为了凑长度硬邀约或硬抛话题；"
        "高优先级时先接住对方的具体信息，再决定是否推进。"
        + invitation_note
    )

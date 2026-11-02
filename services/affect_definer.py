# -*- coding: utf-8 -*-
"""
LoveAI v2.0 - 感受反应链（Affect Definer）· 纯规则模块

设计哲学：不假装 AI 真的"感受"，而是给它一条显式的
    刺激（聊天文本）→ 命名（情绪标签+强度）→ 反馈（好感度/语气/长度）→ 连锁（3轮衰减）
的硬规则管道。本模块：
  - 禁止调 LLM、禁止联网，全部中文关键词词典驱动；
  - 不 import memory_service，保持单向依赖（memory_service 反过来延迟 import 本模块）。

对外暴露：
  - define_affect(text, speaker=None) -> AffectReading
  - FEEDBACK_CHAIN            硬编码反馈表（刺激强度 -> 关系动作）
  - match_feedback(reading)   按阈值命中反馈表，未命中返回 None
  - record_reaction(person_id, reading, state_path=None) /
    current_reaction(person_id, state_path=None)
      短期连锁状态：记录某对象当前生效的反应，默认持续 3 轮对话后自然过期；
      持久化到 .state/affect_reactions.json（独立小 JSON，不碰 production db）。
  - describe_demo() / __main__ 自演示。
"""
from __future__ import annotations

import json
import logging
import threading
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

# ------------------------------------------------------------------ #
# 常量
# ------------------------------------------------------------------ #
#: 合法感受标签
AFFECT_TAGS = ("happy", "sad", "angry", "anxious",
               "safe", "disappointed", "surprised", "neutral")

#: 负面标签集合（记忆衰减时"再打 0.7 折"用）
NEGATIVE_TAGS = frozenset({"angry", "sad", "disappointed", "anxious"})

#: 标签仲裁优先级（同分时排在前面的赢）——把"需要行动"的反应排前面
_TAG_PRIORITY = ("angry", "sad", "disappointed", "anxious",
                 "happy", "safe", "surprised", "neutral")

#: 强词：命中即判定高强度（起始强度 7）
_STRONG: dict[str, tuple[str, ...]] = {
    "happy": (
        "太开心了", "好幸福", "太棒了", "开心死了", "快乐死了",
        "爱死了", "狂喜", "美滋滋", "笑出声", "太喜欢了",
        "太好了吧", "幸福死了",
    ),
    "sad": (
        "好难过", "想哭", "心碎", "委屈死了", "伤心死了",
        "泪奔", "泪流满面", "崩溃了", "好失落", "难过死了",
        "撑不住了",
    ),
    "angry": (
        "气死我了", "受够", "忍无可忍", "火大", "滚开",
        "讨厌死了", "气死", "不可理喻", "烦死了", "吵死了",
        "再也不想理你",
    ),
    "anxious": (
        "好焦虑", "焦虑死了", "慌死了", "紧张死了", "担心死了",
        "压力好大", "好慌", "忐忑不安", "失眠", "慌得不行",
    ),
    "safe": (
        "有你在真好", "有你就踏实", "好安心", "好踏实",
        "安全感", "被你接住了", "心里有底",
    ),
    "disappointed": (
        "太失望了", "失望透顶", "心寒", "看错人了", "白期待了",
        "指望错了", "好失望", "再也不抱希望",
    ),
    "surprised": (
        "真的假的", "不会吧", "万万没想到", "震惊", "大吃一惊",
        "吓了一跳", "居然是这样",
    ),
}

#: 弱词：命中即判定低强度（起始强度 3）
_WEAK: dict[str, tuple[str, ...]] = {
    "happy": (
        "开心", "高兴", "喜欢", "不错", "愉快", "快乐",
        "满意", "挺好", "幸福", "棒", "笑",
    ),
    "sad": (
        "难过", "失落", "低落", "伤心", "郁闷", "不开心",
        "难受", "委屈", "丧", "想哭", "心酸",
    ),
    "angry": (
        "生气", "烦", "讨厌", "恼火", "不爽", "愤怒",
        "急眼", "来气",
    ),
    "anxious": (
        "担心", "紧张", "焦虑", "慌", "不安", "压力",
        "顾虑", "犹豫", "怕是", "发愁",
    ),
    "safe": (
        "安心", "踏实", "放心", "依赖", "依靠", "暖",
    ),
    "disappointed": (
        "失望", "遗憾", "可惜", "落差", "落空", "没劲",
    ),
    "surprised": (
        "惊讶", "意外", "吃惊", "没想到", "居然", "竟然",
        "哇", "咦",
    ),
}

#: 强词基线强度 / 弱词基线强度
_STRONG_BASE = 7
_WEAK_BASE = 3

# ------------------------------------------------------------------ #
# 硬编码反馈表（核心：不是 AI 自己感受出来，是规则定死的）
# ------------------------------------------------------------------ #
#: 每个条目：阈值 + 关系动作。
#:   affection_delta  好感度增量（正=加分，负=扣分）
#:   tone             回复语气方向
#:   reply_length     回复长度方向（None=维持常态）
#:   seek_comfort / share / confirm / open_up  本轮主动意图布尔位
#:   affects_next_n_turns  该反应生效轮数（到期自然衰减）
FEEDBACK_CHAIN: dict[str, dict[str, Any]] = {
    "angry": {
        "threshold": 7,
        "affection_delta": -5,
        "tone": "colder",
        "reply_length": "shorter",
        "seek_comfort": False,
        "share": False,
        "confirm": False,
        "open_up": False,
        "affects_next_n_turns": 3,
    },
    "sad": {
        "threshold": 6,
        "affection_delta": -2,
        "tone": "gentle",
        "reply_length": None,
        "seek_comfort": True,
        "share": False,
        "confirm": False,
        "open_up": False,
        "affects_next_n_turns": 3,
    },
    "happy": {
        "threshold": 7,
        "affection_delta": 3,
        "tone": "livelier",
        "reply_length": None,
        "seek_comfort": False,
        "share": True,
        "confirm": False,
        "open_up": False,
        "affects_next_n_turns": 3,
    },
    "anxious": {
        "threshold": 6,
        "affection_delta": 0,
        "tone": "cautious",
        "reply_length": None,
        "seek_comfort": False,
        "share": False,
        "confirm": True,
        "open_up": False,
        "affects_next_n_turns": 3,
    },
    "safe": {
        "threshold": 8,
        "affection_delta": 0,
        "tone": "relaxed",
        "reply_length": None,
        "seek_comfort": False,
        "share": False,
        "confirm": False,
        "open_up": True,
        "affects_next_n_turns": 3,
    },
    "disappointed": {
        # 介于 angry / sad 之间：好感度 -3，语气变冷
        "threshold": 6,
        "affection_delta": -3,
        "tone": "colder",
        "reply_length": "shorter",
        "seek_comfort": False,
        "share": False,
        "confirm": False,
        "open_up": False,
        "affects_next_n_turns": 3,
    },
}

# ------------------------------------------------------------------ #
# 数据结构
# ------------------------------------------------------------------ #
@dataclass
class AffectReading:
    """单条文本的感受判定结果。"""
    text: str
    tag: str
    intensity: int          # 1-10
    attribution: str       # 一句话归因（命中了哪些词）
    speaker: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


# ------------------------------------------------------------------ #
# 判定核心
# ------------------------------------------------------------------ #
def _score_tag(text: str, tag: str) -> tuple[int, list[str], list[str]]:
    """对单个标签打分：返回 (intensity, strong_hits, weak_hits)。

    强词命中起始 7 分，弱词命中起始 3 分；每多一个命中词 +1，封顶 10。
    """
    strong_hits = [w for w in _STRONG.get(tag, ()) if w in text]
    weak_hits = [w for w in _WEAK.get(tag, ()) if w in text]
    if not strong_hits and not weak_hits:
        return 0, [], []
    if strong_hits:
        intensity = _STRONG_BASE + (len(strong_hits) - 1) + len(weak_hits)
    else:
        intensity = _WEAK_BASE + (len(weak_hits) - 1)
    intensity = max(1, min(10, intensity))
    return intensity, strong_hits, weak_hits


def define_affect(text: str, speaker: Optional[str] = None) -> AffectReading:
    """对一条中文聊天文本做纯规则感受判定。

    Args:
        text: 一条聊天内容（谁对谁说了什么，中文）。
        speaker: 可选，说话人标注（仅随结果带出，不参与判定）。

    Returns:
        AffectReading: tag ∈ AFFECT_TAGS，intensity 1-10，attribution 一句话归因。
    """
    text = text or ""
    best_tag = "neutral"
    best_score = 0
    best_strong: list[str] = []
    best_weak: list[str] = []

    for tag in _TAG_PRIORITY:
        score, s_hits, w_hits = _score_tag(text, tag)
        if score > best_score:  # 同分不换：优先级表靠前的标签先占住
            best_score, best_tag = score, tag
            best_strong, best_weak = s_hits, w_hits

    if best_tag == "neutral":
        attribution = "未命中任何情绪关键词 → 中性"
        intensity = 1
    else:
        if best_strong:
            attribution = "命中强词「" + "」「".join(best_strong) + "」"
            if best_weak:
                attribution += "，弱词「" + "」「".join(best_weak) + "」"
        else:
            attribution = "命中弱词「" + "」「".join(best_weak) + "」"
        attribution += f" → 判定 {best_tag}"
        intensity = best_score

    return AffectReading(text=text, tag=best_tag, intensity=intensity,
                         attribution=attribution, speaker=speaker)


def match_feedback(reading: AffectReading) -> Optional[dict]:
    """按 FEEDBACK_CHAIN 阈值匹配反馈。未跨过阈值返回 None。"""
    rule = FEEDBACK_CHAIN.get(reading.tag)
    if not rule:
        return None
    if reading.intensity < rule["threshold"]:
        return None
    fb = dict(rule)
    fb["tag"] = reading.tag
    fb["intensity"] = reading.intensity
    return fb


# ------------------------------------------------------------------ #
# 短期连锁状态（person_id -> 本轮应套用的 tone/length/好感度增量）
# ------------------------------------------------------------------ #
def _default_state_path() -> Path:
    """P1#9：反应链状态文件落到 writable_data_dir()/.state/。

    旧实现 ``Path(__file__).parent.parent/.state`` 在冻结包内指向只读 _MEIPASS。
    """
    try:
        from services import runtime_paths
        return Path(runtime_paths.writable_data_dir()) / ".state" / "affect_reactions.json"
    except Exception:
        return Path(__file__).resolve().parent.parent / ".state" / "affect_reactions.json"


DEFAULT_STATE_PATH = _default_state_path()

_state_lock = threading.Lock()


def _load_state(state_path: Optional[Path] = None) -> dict:
    path = Path(state_path) if state_path else _default_state_path()
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("persons"), dict):
                return data
    except Exception:  # noqa: BLE001 - 状态文件损坏就当空
        logger.warning("反应链状态文件读取失败，按空处理: %s", path, exc_info=True)
    return {"persons": {}}


def _save_state(state: dict, state_path: Optional[Path] = None) -> None:
    path = Path(state_path) if state_path else _default_state_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    except Exception:  # noqa: BLE001
        logger.warning("反应链状态文件写入失败: %s", path, exc_info=True)


def _neutral_effect() -> dict:
    return {
        "active": False,
        "tag": "neutral",
        "intensity": 0,
        "affection_delta": 0,
        "tone": None,
        "reply_length": None,
        "seek_comfort": False,
        "share": False,
        "confirm": False,
        "open_up": False,
        "turns_remaining": 0,
    }


def record_reaction(person_id: str, reading: AffectReading,
                    state_path: Optional[Path] = None) -> dict:
    """记录某对象当前生效的反应。

    - 命中 FEEDBACK_CHAIN 阈值：写入连锁状态，生效 turns=N 轮；
    - 未命中阈值：清除该对象的旧连锁（本轮起恢复常态）。

    Returns:
        dict: 写入后的本轮反馈（未命中时为 neutral 模板）。
    """
    if not person_id or reading is None:
        return _neutral_effect()
    fb = match_feedback(reading)
    with _state_lock:
        state = _load_state(state_path)
        persons = state["persons"]
        if fb is None:
            persons.pop(person_id, None)
            _save_state(state, state_path)
            effect = _neutral_effect()
            effect["tag"] = reading.tag
            effect["intensity"] = reading.intensity
            return effect
        effect = _neutral_effect()
        effect.update({
            "active": True,
            "tag": fb["tag"],
            "intensity": fb["intensity"],
            "affection_delta": fb["affection_delta"],
            "tone": fb["tone"],
            "reply_length": fb["reply_length"],
            "seek_comfort": fb["seek_comfort"],
            "share": fb["share"],
            "confirm": fb["confirm"],
            "open_up": fb["open_up"],
            "turns_remaining": fb["affects_next_n_turns"],
        })
        persons[person_id] = effect
        _save_state(state, state_path)
        return effect


def current_reaction(person_id: str,
                     state_path: Optional[Path] = None) -> dict:
    """返回本轮应套用的反应（每调用一次消耗一轮，到期自动过期）。"""
    if not person_id:
        return _neutral_effect()
    with _state_lock:
        state = _load_state(state_path)
        entry = state["persons"].get(person_id)
        if not entry or entry.get("turns_remaining", 0) <= 0:
            state["persons"].pop(person_id, None)
            if entry:
                _save_state(state, state_path)
            return _neutral_effect()
        entry["turns_remaining"] = entry.get("turns_remaining", 1) - 1
        if entry["turns_remaining"] <= 0:
            # 本轮是最后一轮：效果照常带出，之后自然过期清除
            out = dict(entry)
            out["active"] = True
            state["persons"].pop(person_id, None)
            _save_state(state, state_path)
            return out
        entry["active"] = True
        _save_state(state, state_path)
        return dict(entry)


# ------------------------------------------------------------------ #
# 自演示
# ------------------------------------------------------------------ #
def describe_demo() -> None:
    """喂几句中文（吵架 / 惊喜 / 倾诉焦虑），打印 tag/intensity/反馈。"""
    samples = [
        ("她", "我真是受够你了！每次答应的事都做不到，气死我了！"),
        ("她", "天啊，你居然偷偷准备了求婚？！太开心了吧！"),
        ("她", "最近工作压力好大，我好焦虑，怕搞砸，晚上都失眠了……"),
    ]
    print("=" * 64)
    print("感受反应链 · 自演示（纯规则，无 LLM / 无网络）")
    print("=" * 64)
    for speaker, text in samples:
        r = define_affect(text, speaker=speaker)
        fb = match_feedback(r)
        print(f"\n[{speaker}] 说：{text}")
        print(f"  → tag={r.tag}  intensity={r.intensity}/10")
        print(f"  → 归因：{r.attribution}")
        if fb:
            print(f"  → 反馈：好感度{fb['affection_delta']:+d}，语气={fb['tone']}，"
                  f"长度={fb['reply_length'] or '常态'}，"
                  f"求安慰={fb['seek_comfort']}，分享={fb['share']}，"
                  f"确认={fb['confirm']}，敞开心扉={fb['open_up']}，"
                  f"生效{fb['affects_next_n_turns']}轮")
        else:
            print("  → 反馈：未跨阈值，维持常态")


if __name__ == "__main__":
    describe_demo()

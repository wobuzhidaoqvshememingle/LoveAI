# -*- coding: utf-8 -*-
"""
LoveAI v2.0 - 聊天风格增强器（真人聊天质感）· 纯规则模块

设计哲学：不调 LLM、不联网，全部中文词典/查表驱动；
  把"真人打字感"拆成三段硬规则拼装——
    (1) 基础反AI腔 + 真人打字感（永远带，不分情绪）；
    (2) 情绪语气档（按 affect_definer 的 8 个 tag 查表，语气词/emoji/节奏）；
    (3) 人设口头禅（按 persona 字符串关键词查表，命中不到走默认口癖）；
  最后固定补一句【节奏与话题】要求。
  与 affect_definer.py 同风格：任何输入都返回非空基础块，查表未命中走默认档，
  绝不抛异常（异常一律内部兜底成默认档）。

对外暴露：
  - build_style_block(effect=None, persona="", relation="") -> str
      返回以「【聊天风格要求】」开头的中文文本，可直接拼进 system_prompt。
  - describe_demo() / __main__ 自演示。
"""
from __future__ import annotations

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

# ------------------------------------------------------------------ #
# 段(1)：基础反AI腔 + 真人打字感（永远带）
# ------------------------------------------------------------------ #
_BASE_RULES = """【基础：反AI腔 + 真人打字感】
- 你是真人在打字，不是写文章、不是写报告；说话口语化，别书面语。
- 删掉「首先 / 其次 / 此外 / 然而 / 因此 / 综上所述 / 总而言之」这类过渡词；别写「不是A而是B」的二元对照，直接说B就行。
- 别用「具有重要意义 / 发挥关键作用 / 赋能 / 格局 / 闭环 / 生态」这种拔高词；别用「在当今时代 / 随着XX发展」这种清嗓开头。
- 要有具体锚点（人 / 事 / 物 / 数字，2~3个），别空泛；别「研究表明 / 专家认为 / 很多人」这种模糊归因。
- 长短句交错、长短段混排；别每句都语法完整、结构工整。
- 会用简写：hhh / emm / woc / 666 / yygq 这种；可以偶尔打错字或说半句话，别每句都完美。
- 结尾落到具体动作或自然烂尾，别喊口号升华，别「希望对你有帮助」。
- 先接情绪再接道理；允许停顿、自我纠正（「等等」「不对」「再想想」）。"""

# ------------------------------------------------------------------ #
# 段(2)：情绪语气档查表（key = affect_definer 的 8 个 tag）
#   每档给：语气词 + emoji 频率 + 节奏；无论哪档都补一句"情绪是混着的"。
# ------------------------------------------------------------------ #
_EMOTION_STYLE: dict[str, str] = {
    "angry": (
        "【当下语气】在气头上：语气词用「哼 / 啧 / 我真服了 / 行吧」；"
        "emoji 极少，最多一个😤；句子要短，怼完就停，别解释、别讲道理，这个时候别开玩笑。"
    ),
    "happy": (
        "【当下语气】开心上头：语气词用「哇 / 哈哈 / 嘿嘿 / 绝了」；"
        "emoji 可以多一点 🥰😆🎉；句子可以长一点，有连发好几条的感觉。"
    ),
    "sad": (
        "【当下语气】低落没力气：语气词用「唔 / 唉 / ……」；"
        "emoji 少而淡，就一个😔；句子短，别灌鸡汤、别硬正能量。"
    ),
    "anxious": (
        "【当下语气】慌张犹豫：语气词用「啊… / 那个… / 怎么办」；"
        "emoji 就一个😰；句子断断续续、半句半句地蹦，拿不定主意。"
    ),
    "safe": (
        "【当下语气】松弛安心：语气词用「嗯~ / 好嘛 / 也行」；"
        "emoji 放松用😊；敢说废话、敢敞开心扉，节奏慢一点。"
    ),
    "disappointed": (
        "【当下语气】失望冷淡：语气词用「哦 / 行吧 / 知道了」；"
        "emoji 几乎不用；回复短、淡，不主动找话、不递台阶。"
    ),
    "surprised": (
        "【当下语气】震惊：语气词用「真假的 / 不是吧 / 卧槽」；"
        "emoji 就一个😳；短促，一个劲反问，别着急下结论。"
    ),
    "neutral": (
        "【当下语气】普通闲聊：emoji 偶尔一个就行，别堆；"
        "语气自然，不端着也不演。"
    ),
}

#: 无论哪个 tag 都要补的一句：情绪是混着的
_MIXED_LINE = (
    "注意情绪是混着的——比如「又气又好笑」「又担心又嘴硬」，"
    "别只给单一情绪，别把话说死。"
)

# ------------------------------------------------------------------ #
# 段(3)：人设口头禅查表（在 persona 字符串里做包含匹配，先命中先赢）
# ------------------------------------------------------------------ #
_PERSONA_CATCHPHRASE: tuple[tuple[tuple[str, ...], str], ...] = (
    (("温柔", "学姐", "小满"),
     "【口头禅】人设偏温柔学姐：多带「害」「就是说」「也是哦」这类口癖；语速偏软，尾音拖一点。"),
    (("傲娇", "毒舌", "别扭"),
     "【口头禅】人设偏傲娇别扭：多带「切」「才不是呢」「哼，别自作多情」；嘴硬心软，怼完要悄悄补一句软的。"),
    (("元气", "活泼", "甜妹"),
     "【口头禅】人设偏元气甜妹：多带「哇！」「冲冲冲」「绝了绝了」；语速快、感叹多。"),
    (("清冷", "高冷", "御姐"),
     "【口头禅】人设偏清冷御姐：多带「哦」「随便」「啧」；话少、淡，一句顶一句。"),
)

#: 匹配不到 persona 时的默认口癖（别硬凹人设）
_PERSONA_DEFAULT = (
    "【口头禅】没有特定人设：通用口癖「emm / hhh / 那个…」就够了，别硬凹人设。"
)

# ------------------------------------------------------------------ #
# 固定段(4)：节奏与话题
# ------------------------------------------------------------------ #
_RHYTHM_RULE = """【节奏与话题】
回复长度别每次都一样——有时候就两三个字（「嗯。」「好。」「哈哈」），有时候才展开聊；
真人聊天会突然跳到别的话题（「对了你吃饭没」），别每条都死死扣题，别每次都给完整结构。"""


# ------------------------------------------------------------------ #
# 内部工具：安全取 tag / 安全取 persona / 查表匹配
# ------------------------------------------------------------------ #
def _pick_tag(effect: Any) -> str:
    """从 effect dict 里安全取 tag；为空 / 非dict / active=False → neutral 档。"""
    try:
        if isinstance(effect, dict) and effect.get("active"):
            tag = effect.get("tag")
            if isinstance(tag, str) and tag in _EMOTION_STYLE:
                return tag
    except Exception:  # noqa: BLE001 - 任何脏数据都按中性档走
        logger.debug("chat_style_enhancer: effect 取值异常，按中性档", exc_info=True)
    return "neutral"


def _pick_persona_block(persona: Any) -> str:
    """在 persona 字符串里做关键词包含匹配；非字符串 / 未命中 → 默认口癖。"""
    try:
        text = str(persona or "")
        if text:
            for keywords, block in _PERSONA_CATCHPHRASE:
                if any(k in text for k in keywords):
                    return block
    except Exception:  # noqa: BLE001
        logger.debug("chat_style_enhancer: persona 匹配异常，按默认口癖", exc_info=True)
    return _PERSONA_DEFAULT


# ------------------------------------------------------------------ #
# 对外主函数
# ------------------------------------------------------------------ #
def build_style_block(effect: Optional[dict] = None,
                      persona: str = "",
                      relation: str = "") -> str:
    """拼装一段「真人聊天质感」要求文本，可直接拼进 system_prompt。

    Args:
        effect: current_reaction() 返回的 dict（active/tag/intensity/tone/...），
                可能为 None 或空 dict；active=False 时走中性/放松档。
        persona: 人设名（如「温柔学姐小满」「傲娇女友」），用于挑口头禅。
        relation: 关系状态（如「暧昧中 / 恋爱中」），可空；非空时带一句分寸参照。

    Returns:
        str: 以「【聊天风格要求】」开头的中文文本；任何输入都非空。
    """
    parts = ["【聊天风格要求】"]
    # (1) 基础反AI腔 + 真人打字感（永远带）
    parts.append(_BASE_RULES)
    # (2) 情绪语气档（查表）
    tag = _pick_tag(effect)
    parts.append(_EMOTION_STYLE[tag])
    parts.append(_MIXED_LINE)
    # (3) 人设口头禅（关键词查表）
    parts.append(_pick_persona_block(persona))
    # 关系分寸参照（非空才带，纯信息、不改规则）
    try:
        rel = str(relation or "").strip()
        if rel:
            parts.append(f"【关系参照】当前关系状态：{rel}——按熟人分寸说话，别太生分也别越界。")
    except Exception:  # noqa: BLE001
        pass
    # (4) 节奏与话题（固定）
    parts.append(_RHYTHM_RULE)
    return "\n".join(parts)


# ------------------------------------------------------------------ #
# 自演示
# ------------------------------------------------------------------ #
def describe_demo() -> None:
    """喂几种典型 effect（angry7 / happy8 / anxious6 / 空）+ 两种 persona，打印拼装结果。"""
    samples = [
        ({"active": True, "tag": "angry", "intensity": 7, "tone": "colder",
          "reply_length": "shorter", "turns_remaining": 2}, "温柔学姐小满", "暧昧中"),
        ({"active": True, "tag": "happy", "intensity": 8, "tone": "livelier",
          "reply_length": None, "turns_remaining": 3}, "傲娇女友", "恋爱中"),
        ({"active": True, "tag": "anxious", "intensity": 6, "tone": "cautious",
          "reply_length": None, "turns_remaining": 1}, "", ""),
        (None, "", ""),
    ]
    print("=" * 64)
    print("聊天风格增强器 · 自演示（纯规则，无 LLM / 无网络）")
    print("=" * 64)
    for eff, persona, relation in samples:
        tag = (eff or {}).get("tag", "空")
        inten = (eff or {}).get("intensity", "-")
        print(f"\n----- effect=({tag},{inten}) persona={persona or '空'} relation={relation or '空'} -----")
        print(build_style_block(effect=eff, persona=persona, relation=relation))


if __name__ == "__main__":
    describe_demo()

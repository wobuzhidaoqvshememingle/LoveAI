# -*- coding: utf-8 -*-
"""
draft_killer.py — 草稿破坏法（Draft-Then-Ruin-It）去 AI 味

灵感来源：
  - WingAI："草稿-破坏法"——先生成干净完美的 AI 草稿，再自动加"不完美的人类细节"，
    专治 AI 味。两步管线：(1) 检测 AI 特征（过于工整/过于积极/过于完整句/过于书面）；
    (2) 破坏器（ruin patterns）随机选一种破坏方式。
  - 理论：人际可信度中的不完美效应（imperfection effect / pratfall effect, Aronson）
    ——能力者偶尔暴露小瑕疵反而更招人喜欢；完美无瑕的文本在真实社交里不可信。
  - part02_Rizz僚机.md：语域错位（register mismatch）——LLM 默认输出正式、周全、礼貌的
    书面语域，而约会聊天需要随意、有情绪、带点锋芒的口语语域。
  - LoveAI 中文版破坏器对应手段（来自借鉴建议）：
      加"哈哈/好吧/其实"口头禅、故意半句结尾、删掉过度书面的词、加个小自嘲。

输入：一段 AI 生成的草稿文本 str
输出：去 AI 味后的文本 str
"""
from __future__ import annotations
import re
import random

# 书面/AI 腔词汇 → 口语替换
FORMAL_TO_CASUAL = [
    (r"非常", "挺"),
    (r"十分", "挺"),
    (r"十分感谢", "谢啦"),
    (r"因此", "所以"),
    (r"然而", "不过"),
    (r"此外", "对了"),
    (r"并且", "而且"),
    (r"关于这一点", "说到这个"),
    (r"我认为", "我觉得吧"),
    (r"我觉得可以", "我觉得行"),
    (r"希望能够", "希望能"),
    (r"期待您的", "等你"),
    (r"请您", "你"),
    (r"您好", "在吗"),
    (r"很高兴认识你", "终于加上了"),
    (r"祝你", "祝你"),
    (r"一切顺利", "顺顺利利"),
    (r"度过一个愉快", "玩得开心"),
    (r"在这个", "这"),
    (r"的情况之下", ""),
]

# AI 过度热情的套话 → 删除或弱化
AI_FLANNERY = [
    "我完全理解你的感受",
    "这真的很不容易",
    "你一定很辛苦吧",
    "我非常能体会",
    "这是一个很好的问题",
    "感谢你的分享",
    "希望对你有帮助",
]

# 可加的口头禅/filler
FILLERS = ["哈哈", "好吧", "其实", "怎么说呢", "嗯", "嘛", "害", "哎"]

# 可加的小自嘲（句尾）
SELF_DEPRECATE = [
    "我也是闲的",
    "说出来有点丢人",
    "我怎么这个都记不住",
    "我这脑子",
    "别学我",
]

# 过长句子的断点（按标点切，故意砍成短句）
def _shorten(s: str, max_len: int = 18) -> str:
    """把超过 max_len 的长句，在中间逗号/句号处砍成短句。"""
    if len(s) <= max_len:
        return s
    # 找中间位置的标点
    mid = len(s) // 2
    puncts = [i for i, c in enumerate(s) if c in "，,。.!！？?；;"]
    if not puncts:
        return s[:max_len] + "…"
    # 选最接近 mid 的标点
    cut = min(puncts, key=lambda i: abs(i - mid))
    # 保留前半句，后半句截断加省略号
    return s[:cut+1] + "…"

def detect_ai_tells(text: str) -> list[str]:
    """检测草稿里的 AI 特征，返回命中列表。"""
    tells = []
    if len(text) > 80:
        tells.append(f"过长({len(text)}字>80)")
    if any(f in text for f in AI_FLANNERY):
        tells.append("AI 套话")
    formal_hits = sum(1 for pat, _ in FORMAL_TO_CASUAL if re.search(pat, text))
    if formal_hits >= 2:
        tells.append(f"书面词({formal_hits}处)")
    # 对称排比：连续两个分号/顿号长句
    if text.count("；") >= 2 or text.count("、") >= 3:
        tells.append("排比过工整")
    # 结尾过于礼貌
    if text.rstrip().endswith(("呢。", "的。", "了。")) and len(text) > 40:
        tells.append("结尾过于完整")
    return tells

def ruin_it(text: str, seed: int | None = None) -> str:
    """
    把 AI 草稿"破坏"成人味。
    seed 可指定随机种子以便复现。
    """
    rng = random.Random(seed)
    out = text

    # 1) 书面词替换
    for pat, rep in FORMAL_TO_CASUAL:
        out = re.sub(pat, rep, out)

    # 2) 删掉 AI 套话
    for f in AI_FLANNERY:
        out = out.replace(f, "").replace("  ", " ").strip()

    # 3) 砍长句（故意一句变两句或半句）
    parts = re.split(r"(?<=[。！？!?])", out)
    new_parts = []
    for p in parts:
        if len(p) > 25 and rng.random() < 0.6:
            p = _shorten(p, max_len=rng.randint(14, 20))
        new_parts.append(p)
    out = "".join(new_parts)

    # 4) 加一个口头禅（随机位置）
    if rng.random() < 0.7:
        filler = rng.choice(FILLERS)
        if not out.startswith(filler):
            out = filler + out[0].lower() + out[1:] if out else out

    # 5) 偶尔加个小自嘲（句尾，30% 概率）
    if rng.random() < 0.3:
        sd = rng.choice(SELF_DEPRECATE)
        out = out.rstrip("。.!！") + f"，{sd}"

    # 6) 清理多余空格/重复标点
    out = re.sub(r"\s+", " ", out).strip()
    # 连续 2 个及以上的标点（。，. , ；; 等）压成单个句号——专杀被删套话留下的孤儿标点
    out = re.sub(r"[。.，,；;]{2,}", "。", out)
    # 句首标点去掉
    out = re.sub(r"^[，,。.、；;：:]+", "", out)
    return out

if __name__ == "__main__":
    # 自测 1：典型 AI 草稿
    ai_draft = (
        "非常感谢你今天分享这么多。我完全理解你的感受，这真的很不容易。"
        "我认为我们可以找一个时间，关于这一点进行更深入的交流，"
        "希望能够彼此更加了解，期待你的回复。"
    )
    print("=== 原 AI 草稿 ===")
    print(ai_draft)
    print(f"AI 特征: {detect_ai_tells(ai_draft)}")
    ruined = ruin_it(ai_draft, seed=42)
    print("\n=== 破坏后 ===")
    print(ruined)

    # 自测 2：过于工整的长回复
    ai_draft2 = (
        "你好，很高兴认识你。关于这个话题，我想从三个方面来回答："
        "第一，我们需要明确目标；第二，我们需要制定计划；第三，我们需要执行落地。"
        "希望我的回答对你有帮助。"
    )
    print("\n=== 原 AI 草稿 2 ===")
    print(ai_draft2)
    print(f"AI 特征: {detect_ai_tells(ai_draft2)}")
    ruined2 = ruin_it(ai_draft2, seed=7)
    print("\n=== 破坏后 2 ===")
    print(ruined2)

    # 自测 3：本来就短的草稿
    short = "好呀，周末见。"
    print("\n=== 原短草稿 ===")
    print(short)
    print(f"AI 特征: {detect_ai_tells(short)}")
    ruined3 = ruin_it(short, seed=1)
    print(f"破坏后: {ruined3}")

    # 断言：破坏后不应再包含主要 AI 套话
    for f in AI_FLANNERY:
        assert f not in ruined, f"破坏后仍含 AI 套话: {f}"
    print("\n[OK] 全部断言通过")

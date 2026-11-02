# -*- coding: utf-8 -*-
"""
four_color_signal_density.py — 四色信号密度计算

灵感来源：
  - simp / Love Strategist（BeamusWayne）：用"绿/黄/红/朋友区"四色信号灯给对方兴趣度打分，
    配合五阶段路线图（陌生人→认识→吸引→暧昧→约会），按"当前色+当前阶段"路由话术。
      绿 = 主动开启/延长/邀约/撒娇 = 高兴趣
      黄 = 礼貌回应/偶尔主动       = 中等
      红 = 短句/转移话题/已读不回 = 低兴趣
      朋友区 = "你是个好人"式定位/聊别的异性 = 锁定 friendzone
  - part01_中文军师.md：四色是 IOI/IOD 的离散化版本；鼓励追踪"颜色曲线"。
  - 竞品全量深挖整合方案：按趋势密度判断而非单条。

输入：对话文本（或消息列表）
输出：四色各自密度向量、主导颜色、密度比
"""
from __future__ import annotations
from dataclasses import dataclass, field

# ---- 四色词典 ----
# 绿：高兴趣信号
GREEDY_WORDS = [
    "在吗", "在干嘛", "忙什么", "想你", "想见", "约", "周末", "吃饭", "看电影",
    "你呢", "你呢？", "哈哈哈哈", "哈哈哈", "好呀", "好啊", "可以呀", "真的吗",
    "嘿嘿", "🥰", "😘", "❤️", "~", "～", "呀", "呢", "嘛",
    "我今天", "我刚才", "我跟你说", "我给你看", "你猜",
]
# 黄：礼貌/中等
YELLOW_WORDS = [
    "好的", "好呀", "嗯呢", "可以", "行", "谢谢", "辛苦", "加油",
    "不错", "挺好", "是嘛", "这样啊", "原来如此",
]
# 红：低兴趣/冷淡
RED_WORDS = [
    "哦", "嗯", "呵呵", "随便", "都行", "不知道", "忙", "累",
    "再说吧", "看情况", "再说", "下次吧", "以后", "算了",
]
# 朋友区：friendzone 锁定
FRIENDZONE_WORDS = [
    "你是个好人", "好兄弟", "哥们", "姐妹", "闺蜜", "男闺蜜",
    "我把你当", "当哥哥", "当妹妹", "当朋友", "我男朋友", "我女朋友",
    "我对象", "我在追", "我喜欢他", "我喜欢她",
]

@dataclass
class ColorDensity:
    green: float = 0.0
    yellow: float = 0.0
    red: float = 0.0
    friendzone: float = 0.0
    dominant: str = "neutral"
    ratio: dict = field(default_factory=dict)
    hits: dict = field(default_factory=dict)  # 每色命中的具体词

def _hits(text: str, words: list[str]) -> list[str]:
    return [w for w in words if w in text]

def color_one_message(text: str) -> str:
    """单条消息打一个色标：green/yellow/red/friendzone/neutral"""
    fz = _hits(text, FRIENDZONE_WORDS)
    if fz:
        return "friendzone"
    g = _hits(text, GREEDY_WORDS)
    r = _hits(text, RED_WORDS)
    y = _hits(text, YELLOW_WORDS)
    # 计分
    score = len(g)*2 - len(r)*2 + len(y)*0.5
    L = len(text.strip())
    if L <= 2:
        score -= 1  # 单字
    if score >= 2:
        return "green"
    if score <= -2:
        return "red"
    if score >= 0:
        return "yellow"
    return "neutral"

def density(messages: list[str]) -> ColorDensity:
    """
    messages: 对方的消息列表（list[str]）
    返回四色密度向量（占比）+ 主导色。
    """
    n = max(len(messages), 1)
    counts = {"green":0, "yellow":0, "red":0, "friendzone":0, "neutral":0}
    all_hits = {"green": set(), "yellow": set(), "red": set(), "friendzone": set()}
    for msg in messages:
        c = color_one_message(msg)
        counts[c] += 1
        if c in all_hits:
            for w in _hits(msg, GREEDY_WORDS if c=="green" else
                          YELLOW_WORDS if c=="yellow" else
                          RED_WORDS if c=="red" else FRIENDZONE_WORDS):
                all_hits[c].add(w)
    d = ColorDensity()
    d.green = round(counts["green"]/n, 3)
    d.yellow = round(counts["yellow"]/n, 3)
    d.red = round(counts["red"]/n, 3)
    d.friendzone = round(counts["friendzone"]/n, 3)
    # 朋友区一旦出现即锁定主导（simp 规则：friendzone 是硬判定）
    if counts["friendzone"] > 0:
        d.dominant = "friendzone"
    else:
        scores = {"green": d.green, "yellow": d.yellow, "red": d.red}
        d.dominant = max(scores, key=scores.get)
    total = d.green + d.yellow + d.red + d.friendzone
    d.ratio = {k: round(v/total, 2) for k, v in
               {"green":d.green,"yellow":d.yellow,"red":d.red,"friendzone":d.friendzone}.items()} if total else {}
    d.hits = {k: sorted(v) for k, v in all_hits.items()}
    return d

if __name__ == "__main__":
    # 自测 1：绿色主导
    msgs_green = [
        "在吗在吗，你在干嘛呀~",
        "哈哈哈我今天路过你说的那家店了！",
        "周末要不要一起吃饭呀？我发现一家超好吃的日料",
        "你呢？周末有啥安排",
    ]
    d1 = density(msgs_green)
    print("=== 用例1 绿色主导 ===")
    print(f"密度: 绿={d1.green} 黄={d1.yellow} 红={d1.red} 朋友区={d1.friendzone}")
    print(f"主导: {d1.dominant}  比率: {d1.ratio}")
    print(f"命中词: {d1.hits}")

    # 自测 2：红色主导
    msgs_red = [
        "哦",
        "嗯",
        "呵呵，再说吧",
        "忙",
        "随便",
    ]
    d2 = density(msgs_red)
    print("\n=== 用例2 红色主导 ===")
    print(f"密度: 绿={d2.green} 黄={d2.yellow} 红={d2.red} 朋友区={d2.friendzone}")
    print(f"主导: {d2.dominant}")

    # 自测 3：朋友区锁定
    msgs_fz = [
        "你是个好人，我一直把你当哥哥",
        "我跟你说，我最近在追一个男生",
    ]
    d3 = density(msgs_fz)
    print("\n=== 用例3 朋友区 ===")
    print(f"密度: 绿={d3.green} 黄={d3.yellow} 红={d3.red} 朋友区={d3.friendzone}")
    print(f"主导: {d3.dominant}")

    # 自测 4：黄色礼貌
    msgs_yellow = [
        "好的，收到",
        "谢谢啦",
        "不错，挺好的",
    ]
    d4 = density(msgs_yellow)
    print("\n=== 用例4 黄色礼貌 ===")
    print(f"密度: 绿={d4.green} 黄={d4.yellow} 红={d4.red}")
    print(f"主导: {d4.dominant}")

    assert d1.dominant == "green", f"用例1应green，实际{d1.dominant}"
    assert d2.dominant == "red", f"用例2应red，实际{d2.dominant}"
    assert d3.dominant == "friendzone", f"用例3应friendzone，实际{d3.dominant}"
    print("\n[OK] 全部断言通过")

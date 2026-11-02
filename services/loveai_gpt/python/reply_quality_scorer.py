# -*- coding: utf-8 -*-
"""
reply_quality_scorer.py — 话术质量五维评分

灵感来源：
  - 现有 batch_generate_select.py：长度 30-100 字最佳、情感词命中+0.2、禁忌词-1.0。
  - LoveAI-统一实施总纲 v3.0：六维对比、综合评分、不回风险、3 条候选+归一化推荐权重、
    每条"为什么这样回"。
  - part02_Rizz僚机.md #25 五阶段状态机：阶段推进判据（对方正面反应才升级）。
  - part01_中文军师.md #5 simp：三层话术结构（注意/感受/希望）= 注意力/情绪波动/升级期待。
  - 推拉平衡（push-pull）：发出兴趣信号同时不渴望对方认可（间歇性强化）。
  - 可回复性：对方能不能接话（提问/留钩子 > 陈述句堵死）。

五维：
  1. relevance      与上下文相关性（候选是否接得上上一句）
  2. emotion_match  情绪匹配度（对方情绪 vs 回复情绪）
  3. push_pull      推拉平衡（既不跪舔也不冷漠）
  4. progression    推进度（是否推动关系而非原地打转）
  5. replyability   可回复性（对方好不好接话）
输入：上一句女生说了什么 her_text + 候选回复 candidate
输出：各维度分数(0-1)、总分、改进建议
"""
from __future__ import annotations
from dataclasses import dataclass

# 跪舔/过度索取（推不够）
SUBSERVIENT = ["你别生气", "都是我的错", "求你", "好不好嘛", "我马上", "请你", "你说什么都对",
               "我错了还不行吗", "别不理我", "你在哪", "在干嘛在干嘛"]
# 冷漠/怼人（拉不够）
COLD = ["哦", "嗯", "随便", "都行", "无所谓", "关我什么事", "嗯哦"]
# 推进信号（邀约/未来/自我披露加深）
PROGRESS = ["周末", "明天", "下次", "一起", "出来", "吃饭", "电影", "见", "我带你", "我请"]
# 提问 = 给对方留话口
QUESTION_END = ("?", "？", "吗", "呢", "嘛", "啥", "什么", "怎么", "哪")
# 情绪词粗分
POS = ["哈哈", "好呀", "开心", "不错", "喜欢", "期待", "~", "～", "！", "呀"]
NEG = ["哦", "嗯", "累", "烦", "难过", "生气", "唉", "哎", "=_="]

@dataclass
class ScoreReport:
    relevance: float
    emotion_match: float
    push_pull: float
    progression: float
    replyability: float
    total: float
    advice: list

def _shared_chars(a: str, b: str) -> float:
    """粗粒度：候选和上一句共享的实词比例。"""
    sa = set(c for c in a if c not in "，。！？,.!? 的了是我你他她也都就很在有和")
    sb = set(c for c in b if c not in "，。！？,.!? 的了是我你他她也都就很在有和")
    if not sa or not sb:
        return 0.0
    inter = sa & sb
    return len(inter) / max(len(sa | sb), 1)

def _sentiment(text: str) -> str:
    p = sum(1 for w in POS if w in text)
    n = sum(1 for w in NEG if w in text)
    if p > n: return "pos"
    if n > p: return "neg"
    return "neu"

def score_reply(her_text: str, candidate: str) -> ScoreReport:
    advice = []
    # 1) 相关性
    rel = _shared_chars(her_text, candidate)
    # 完全不沾边但也算正常接话？用阈值
    if rel > 0.2:
        relevance = 0.9
    elif rel > 0.05:
        relevance = 0.6
    else:
        relevance = 0.3
        advice.append("回复和上一句话题相关性低，建议接她刚才说的具体内容。")

    # 2) 情绪匹配
    her_s = _sentiment(her_text)
    cand_s = _sentiment(candidate)
    if her_s == cand_s:
        emotion_match = 0.9
    elif her_s == "neg" and cand_s == "pos":
        emotion_match = 0.4
        advice.append("她在负面情绪里，别上来就嗨，先共情一下。")
    elif her_s == "pos" and cand_s == "neg":
        emotion_match = 0.5
        advice.append("她开心的时候别泼冷水。")
    else:
        emotion_match = 0.7

    # 3) 推拉平衡
    sub = sum(1 for w in SUBSERVIENT if w in candidate)
    cold = sum(1 for w in COLD if w in candidate)
    pp = 0.7  # 中性默认
    if sub >= 1:
        pp -= 0.5
        advice.append("有点跪舔/过度讨好，收一收，别暴露需求感。")
    if cold >= 1:
        pp -= 0.4
        advice.append("回复偏冷，加点温度或调侃。")
    if sub == 0 and cold == 0 and len(candidate) > 8:
        pp += 0.2
    push_pull = max(0.0, min(1.0, pp))

    # 4) 推进度
    prog = sum(1 for w in PROGRESS if w in candidate)
    if prog >= 1:
        progression = 0.9
    elif len(candidate) > 15 and any(w in candidate for w in ["我", "你", "以后"]):
        progression = 0.6  # 有自我披露
    else:
        progression = 0.3
        advice.append("这条回复只是在原地接话，没有推进关系（没有邀约/未来/深化话题）。")

    # 5) 可回复性
    ends_q = candidate.rstrip().endswith(QUESTION_END)
    has_hook = any(w in candidate for w in ["吗", "呢", "？", "?", "你呢", "你猜", "哈哈哈"])
    if ends_q or has_hook:
        replyability = 0.9
    elif len(candidate) > 40:
        replyability = 0.5
        advice.append("回复太长太满，对方不知道从哪接，留个话口。")
    else:
        replyability = 0.6

    total = round((relevance + emotion_match + push_pull + progression + replyability) / 5, 3)

    if total >= 0.75:
        advice.insert(0, "整体不错，可以发。")
    elif total >= 0.55:
        advice.insert(0, "能用，但有上面几条可优化。")
    else:
        advice.insert(0, "这条回复风险较高，建议换一版。")

    return ScoreReport(
        relevance=round(relevance, 2),
        emotion_match=round(emotion_match, 2),
        push_pull=round(push_pull, 2),
        progression=round(progression, 2),
        replyability=round(replyability, 2),
        total=total,
        advice=advice,
    )

if __name__ == "__main__":
    # 自测 1：好回复
    her = "今天加班到九点，好累啊"
    good = "我靠也太惨了，吃饭了吗？周末带你去吃那家你说过的日料补补"
    r1 = score_reply(her, good)
    print("=== 用例1 好回复 ===")
    print(f"女: {her}")
    print(f"回: {good}")
    print(f"relevance={r1.relevance} emotion={r1.emotion_match} pp={r1.push_pull} "
          f"prog={r1.progression} reply={r1.replyability}  total={r1.total}")
    for a in r1.advice: print(f"  - {a}")

    # 自测 2：跪舔回复
    bad = "你别生气，都是我的错，我马上给你点外卖好不好嘛，你说什么都对"
    r2 = score_reply(her, bad)
    print("\n=== 用例2 跪舔 ===")
    print(f"回: {bad}")
    print(f"relevance={r2.relevance} emotion={r2.emotion_match} pp={r2.push_pull} "
          f"prog={r2.progression} reply={r2.replyability}  total={r2.total}")
    for a in r2.advice: print(f"  - {a}")

    # 自测 3：冷漠堵死
    cold = "哦"
    r3 = score_reply(her, cold)
    print("\n=== 用例3 冷漠 ===")
    print(f"回: {cold}")
    print(f"relevance={r3.relevance} emotion={r3.emotion_match} pp={r3.push_pull} "
          f"prog={r3.progression} reply={r3.replyability}  total={r3.total}")
    for a in r3.advice: print(f"  - {a}")

    assert r1.total > r2.total, "好回复应比跪舔分高"
    assert r3.total < r1.total, "冷漠应比好回复分低"
    assert r2.push_pull < 0.5, "跪推拉分应低"
    print("\n[OK] 全部断言通过")

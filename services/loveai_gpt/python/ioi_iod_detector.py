# -*- coding: utf-8 -*-
"""
ioi_iod_detector.py — IOI/IOD 兴趣信号检测器

灵感来源（从 749 个恋爱竞品深挖文档中提炼）：
  - 情圣 qingsheng-skill（tomwong001，1400+真实对话语料）：IOI/IOD 信号分类轴，
    IOI=Interest Indicator 兴趣指标，IOD=Disinterest Indicator 失兴趣指标，
    源自 Pickup Artist 体系（Ross Jefferies / Mystery Method）。
  - 竞品借鉴深挖_代码级_20261027.md P0-3：评分公式
      score = (latency<30s?+1) + (reply_len>20?+1) + (有表情/波浪号?+1) + (有"你"字?+1)
            - (reply_len<=3?2) - (latency>3600s?2) - (单字"嗯/哦/好"?1)
      score>=2 → ioi；score<=-2 → iod；else neutral
  - part01_中文军师.md：IOI=主动开启话题/延长回复/主动分享生活/邀约；
    IOD=短句/已读不回/转移话题/敷衍。
  - part02_Rizz僚机.md Interessent Test：信号检测理论（Signal Detection Theory）——
    先判断对方兴趣高低，再决定投入力度。
  - part01_中文军师.md #4 沟通不对称：谁发得多/谁回得快是硬指标。

输入：对话历史 list[dict]，每条 {speaker:"me"|"other", text:str, ts:unix秒}
输出：IOI得分(0-1)、IOD得分(0-1)、触发信号列表、整体判定 ioi/iod/neutral
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Iterable

# ---- 词典（人工规则，可复现，不靠 LLM 打分——借鉴 DSM 的工程纪律）----
IOI_EMOJI = ["~", "～", "!", "！", "？", "呀", "呢", "嘛", "哦❤️", "❤️", "😂", "😊", "嘿嘿", "哈哈", "哈哈哈"]
IOI_QUESTION = ("吗", "呢？", "？", "?")
IOD_SHORT = {"嗯", "哦", "好", "好的", "哈哈", "呵呵", "行", "好吧", "ok", "OK", "噢", "喔"}
IOD_COLD = ["呵呵", "随便", "哦好", "知道了"]

@dataclass
class Signal:
    label: str          # "ioi" / "iod"
    reason: str         # 触发原因（人话）
    weight: float       # 权重

@dataclass
class IOIReport:
    ioi_score: float        # 0-1
    iod_score: float        # 0-1
    label: str              # "ioi" / "iod" / "neutral"
    signals: list = field(default_factory=list)   # list[Signal]
    avg_latency_s: float = 0.0
    avg_len_ratio: float = 0.0  # 对方回复长度 / 我方发言长度

def _len(t: str) -> int:
    return len(t.strip())

def detect_signals(history: list[dict]) -> IOIReport:
    """
    history: [{"speaker":"me"|"other", "text":str, "ts":float}, ...]
      ts 为 Unix 秒（可选，缺失时用 None）。
    只看 other 方的消息与其相对 me 方的时序。
    """
    signals: list[Signal] = []
    other_msgs = [m for m in history if m.get("speaker") == "other"]
    me_msgs = [m for m in history if m.get("speaker") == "me"]

    # 1) 回复长度比（沟通不对称硬指标）
    me_avg = sum(_len(m["text"]) for m in me_msgs) / max(len(me_msgs), 1)
    other_avg = sum(_len(m["text"]) for m in other_msgs) / max(len(other_msgs), 1)
    len_ratio = other_avg / max(me_avg, 1)

    # 2) 逐条扫 other 消息
    latencies = []
    for i, m in enumerate(other_msgs):
        text = m.get("text", "").strip()
        L = _len(text)
        # 回复延迟：找上一条 me 消息的 ts
        if m.get("ts") is not None:
            prev_me = [p for p in me_msgs if p.get("ts") is not None and p["ts"] < m["ts"]]
            if prev_me:
                lat = m["ts"] - prev_me[-1]["ts"]
                latencies.append(lat)
                if lat < 30:
                    signals.append(Signal("ioi", f"回复极快({int(lat)}s<30s)", 1.0))
                elif lat > 3600:
                    signals.append(Signal("iod", f"已读不回({int(lat/60)}min>1h)", 2.0))
                elif lat > 600:
                    signals.append(Signal("iod", f"回复偏慢({int(lat/60)}min)", 0.5))

        # 文本特征
        if L > 20:
            signals.append(Signal("ioi", f"回复较长({L}字>20)", 1.0))
        if L <= 3:
            signals.append(Signal("iod", f"单字敷衍({L}字)", 2.0))
        if text in IOD_SHORT:
            signals.append(Signal("iod", f"敷衍词「{text}」", 1.0))
        if any(e in text for e in IOI_EMOJI):
            signals.append(Signal("ioi", "用表情/语气词", 1.0))
        if "你" in text:
            signals.append(Signal("ioi", "主动问你的情况(含'你')", 1.0))
        # 主动提问
        if text.endswith("?") or text.endswith("？") or text.endswith("吗"):
            signals.append(Signal("ioi", "主动提问", 1.0))
        # 自我披露：长句+情绪词
        if L > 15 and any(w in text for w in ["今天", "我", "好累", "开心", "难过", "刚"]):
            signals.append(Signal("ioi", "自我披露", 0.8))
        # 转移话题到自己（IOD）：开头是"我..."且不回我方问题
        if text.startswith("我") and L < 10 and not any(q in text for q in IOI_QUESTION):
            signals.append(Signal("iod", "只顾说自己/不接话", 0.5))
        # 冷词
        if any(c in text for c in IOD_COLD):
            signals.append(Signal("iod", f"冷词「{text[:6]}」", 1.5))

    # 3) 汇总
    ioi_w = sum(s.weight for s in signals if s.label == "ioi")
    iod_w = sum(s.weight for s in signals if s.label == "iod")
    # 归一化到 0-1：用 sigmoid 风格压缩
    ioi_score = 1.0 - 1.0 / (1.0 + ioi_w / 3.0)
    iod_score = 1.0 - 1.0 / (1.0 + iod_w / 3.0)
    avg_lat = sum(latencies)/max(len(latencies),1) if latencies else 0.0

    # 判定
    if ioi_w - iod_w >= 2:
        label = "ioi"
    elif iod_w - ioi_w >= 2:
        label = "iod"
    else:
        label = "neutral"

    return IOIReport(
        ioi_score=round(ioi_score, 3),
        iod_score=round(iod_score, 3),
        label=label,
        signals=signals,
        avg_latency_s=round(avg_lat, 1),
        avg_len_ratio=round(len_ratio, 2),
    )

if __name__ == "__main__":
    # 自测 1：高兴趣对话
    case1 = [
        {"speaker": "me", "text": "今天加班好累", "ts": 1000.0},
        {"speaker": "other", "text": "啊？又加班到这么晚呀，吃饭了吗~ 我今天也超级忙哈哈哈", "ts": 1005.0},
        {"speaker": "me", "text": "还没吃", "ts": 1010.0},
        {"speaker": "other", "text": "那你快去吃呀！你一般加班都吃什么呀？", "ts": 1015.0},
    ]
    r1 = detect_signals(case1)
    print("=== 用例1 高兴趣 ===")
    print(f"label={r1.label}  ioi={r1.ioi_score}  iod={r1.iod_score}  avg_lat={r1.avg_latency_s}s")
    for s in r1.signals: print(f"  [{s.label}] {s.reason} (+{s.weight})")

    # 自测 2：冷淡对话
    case2 = [
        {"speaker": "me", "text": "周末打算去哪玩", "ts": 2000.0},
        {"speaker": "other", "text": "哦", "ts": 5000.0},
        {"speaker": "me", "text": "那要不要一起吃饭", "ts": 6000.0},
        {"speaker": "other", "text": "呵呵", "ts": 20000.0},
    ]
    r2 = detect_signals(case2)
    print("\n=== 用例2 冷淡 ===")
    print(f"label={r2.label}  ioi={r2.ioi_score}  iod={r2.iod_score}  avg_lat={r2.avg_latency_s}s")
    for s in r2.signals: print(f"  [{s.label}] {s.reason} (+{s.weight})")

    # 自测 3：中性
    case3 = [
        {"speaker": "me", "text": "今天天气不错", "ts": 3000.0},
        {"speaker": "other", "text": "是啊，适合出去走走", "ts": 3300.0},
    ]
    r3 = detect_signals(case3)
    print("\n=== 用例3 中性 ===")
    print(f"label={r3.label}  ioi={r3.ioi_score}  iod={r3.iod_score}")
    for s in r3.signals: print(f"  [{s.label}] {s.reason} (+{s.weight})")

    assert r1.label == "ioi", f"用例1应为ioi，实际{r1.label}"
    assert r2.label == "iod", f"用例2应为iod，实际{r2.label}"
    print("\n[OK] 全部断言通过")

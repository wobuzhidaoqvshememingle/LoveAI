# -*- coding: utf-8 -*-
"""
analyze_corpus.py — 统计 all_training.jsonl 高频情感词，产出标签体系 + 话术库候选
"""
import json
import re
from collections import Counter
from pathlib import Path

# 由本文件位置推导项目根（LoveAI-v2）：python -> loveai_gpt -> services -> LoveAI-v2
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA = str(PROJECT_ROOT / "data" / "training" / "all_training.jsonl")
OUT_LABELS = str(PROJECT_ROOT / "data" / "emotion_labels_20261026.json")
OUT_PHRASES = str(PROJECT_ROOT / "data" / "phrase_bank_candidates_20261026.jsonl")

# 读数据
users = []
assistants = []
with open(DATA, "r", encoding="utf-8") as f:
    for line in f:
        try:
            obj = json.loads(line)
            text = obj.get("text", "")
            if "用户:" in text and "蛋卷:" in text:
                u = text.split("用户:")[-1].split("蛋卷:")[0].strip()
                a = text.split("蛋卷:")[-1].strip()
                users.append(u)
                assistants.append(a)
        except Exception:
            pass

print(f"[语料] {len(users)} 条")

# 高频情感词（手动词典统计）
emotion_words = {
    "开心": ["开心", "高兴", "哈哈", "嘿嘿", "笑", "喜欢", "爱你", "想你", "爱"],
    "疲惫": ["累", "疲惫", "加班", "困", "下班", "撑不住"],
    "难过": ["难过", "伤心", "哭", "委屈", "失落", "emo", "郁闷"],
    "孤独": ["孤独", "一个人", "寂寞", "没人", "无聊"],
    "生气": ["生气", "气", "讨厌", "烦", "怒", "火大"],
    "焦虑": ["焦虑", "担心", "紧张", "怕", "慌", "压力"],
    "思念": ["想你", "念你", "好久没见", "想见", "回忆"],
    "求助": ["怎么办", "该不该", "要不要", "求建议", "帮我"],
    "日常": ["你好", "在吗", "吃饭", "干嘛", "早安", "晚安"],
    "冲突": ["吵架", "冷战", "误会", "分手", "出轨", "背叛"],
}
counts = Counter()
for u in users:
    for label, words in emotion_words.items():
        if any(w in u for w in words):
            counts[label] += 1

print("[情感标签命中]")
for k, v in counts.most_common():
    print(f"  {k}: {v}")

# 标签体系
labels = []
for k, v in counts.most_common():
    sample = next((u for u in users if any(w in u for w in emotion_words[k])), "")
    labels.append({
        "label": k,
        "count": v,
        "definition": f"用户表达{['',''][0]}{k}相关情绪",
        "example": sample,
    })

with open(OUT_LABELS, "w", encoding="utf-8") as f:
    json.dump({
        "total_samples": len(users),
        "labels": labels,
    }, f, ensure_ascii=False, indent=2)
print(f"[标签] → {OUT_LABELS}")

# 话术库候选：按回复长度+词分5类
categories = {
    "共情": ["辛苦", "心疼", "理解", "懂你", "抱抱"],
    "建议": ["建议", "试试", "可以", "不如", "不如"],
    "幽默": ["哈哈", "嘿嘿", "玩笑", "皮", "逗"],
    "直球": ["直接", "别想", "先做", "就这么", "听我的"],
    "含蓄": ["也许", "或许", "可能", "慢慢", "时间"],
}
phrases = []
for cat, words in categories.items():
    found = [a for a in assistants if any(w in a for w in words) and 20 < len(a) < 200]
    for p in found[:15]:
        phrases.append({"category": cat, "text": p})

with open(OUT_PHRASES, "w", encoding="utf-8") as f:
    for p in phrases:
        f.write(json.dumps(p, ensure_ascii=False) + "\n")
print(f"[话术] {len(phrases)} 条 → {OUT_PHRASES}")

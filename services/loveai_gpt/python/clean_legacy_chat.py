# -*- coding: utf-8 -*-
"""
clean_legacy_chat.py — 从 legacy chat_history.json 抽真实对话对
"""
import json
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
SRC = str(_PROJECT_ROOT / "tools" / "legacy_archive" / "LoveAI_archive_20261009" / "loveai" / "chat_history.json")
OUT = str(_PROJECT_ROOT / "data" / "distill_legacy_20261026.jsonl")

with open(SRC, "r", encoding="utf-8") as f:
    msgs = json.load(f)

print(f"[原始] {len(msgs)} 条消息")

pairs = []
for i in range(len(msgs) - 1):
    u = msgs[i]
    a = msgs[i + 1]
    if u.get("role") != "user" or a.get("role") != "assistant":
        continue
    u_text = u.get("content", "").strip()
    a_text = a.get("content", "").strip()
    # 清洗：去错消息、去太短、去重复
    if not u_text or not a_text:
        continue
    if len(u_text) < 3 or len(a_text) < 6:
        continue
    if "连接失败" in a_text or "Error" in a_text or "error" in a_text:
        continue
    # 乱码过滤（GBK 读错成 UTF-8 的典型字符）
    if any(g in a_text for g in ["鈿", "狅", "笍", "鏌", "綉", "璇", "锋"]):
        continue
    if "module" in a_text.lower() and "subscriptable" in a_text:
        continue
    if u_text == "你好":  # 太简单
        continue
    pairs.append({"user": u_text, "assistant": a_text, "source": "legacy_chat_history"})

# 去重
seen = set()
uniq = []
for p in pairs:
    k = (p["user"], p["assistant"])
    if k in seen:
        continue
    seen.add(k)
    uniq.append(p)

print(f"[清洗后] {len(uniq)} 条有效对话对")
Path(OUT).parent.mkdir(parents=True, exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    for p in uniq:
        f.write(json.dumps(p, ensure_ascii=False) + "\n")
print(f"[落盘] {OUT}")

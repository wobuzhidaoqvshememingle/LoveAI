# -*- coding: utf-8 -*-
"""
skill_auto_distill.py — 技能完善自动流
用户采纳某条回复后，自动把 (input, output) 追加到训练集，
每周/每月离线蒸馏成规则。
接口：auto_distill(input, output, was_accepted, rating=None)
"""
from __future__ import annotations
import os, json, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DISTILL_FILE = ROOT / "data" / "training" / "skills_distilled.jsonl"
LOG_FILE = ROOT / "data" / "training" / "feedback_log.jsonl"


def auto_distill(user_input: str, assistant_output: str,
                 was_accepted: bool, rating: int = None,
                 note: str = ""):
    """
    用户采纳/否决一条回复，自动记录。
    was_accepted=True 且 rating>=4 的会进 skills_distilled.jsonl（正样本）
    was_accepted=False 的进 feedback_log.jsonl（负样本，用于蒸馏避坑规则）
    """
    DISTILL_FILE.parent.mkdir(parents=True, exist_ok=True)
    ts = int(time.time())
    rec = {"ts": ts, "input": user_input, "output": assistant_output,
           "accepted": was_accepted, "rating": rating, "note": note}
    # 全量记录到 feedback_log
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    # 正样本进训练集（jsonl 格式对齐 love_tactics.jsonl）
    good = was_accepted and (rating is None or rating >= 4)
    if good:
        text = f"用户: {user_input}\n蛋卷: {assistant_output}"
        with open(DISTILL_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps({"text": text}, ensure_ascii=False) + "\n")
    return {"logged": True, "to_training": good,
            "total_positive": _count(DISTILL_FILE),
            "total_log": _count(LOG_FILE)}


def _count(p: Path) -> int:
    if not p.exists():
        return 0
    with open(p, encoding="utf-8") as f:
        return sum(1 for _ in f)


if __name__ == "__main__":
    r = auto_distill("她回消息越来越慢", "别追，放慢节奏", True, rating=5,
                     note="用户直接采纳并发出去了")
    print(json.dumps(r, ensure_ascii=False, indent=2))

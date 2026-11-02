# -*- coding: utf-8 -*-
"""
trace_log.py — 决策轨迹记录
每条回复记录"我为什么这么回"（调了哪个规则/读了哪条记忆/概率多少）
用户可回放
"""
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TRACE = ROOT / "data" / "trace.jsonl"


def log_trace(step: str, detail: dict):
    """记一步决策轨迹"""
    TRACE.parent.mkdir(parents=True, exist_ok=True)
    rec = {"ts": int(time.time()), "step": step, "detail": detail}
    with open(TRACE, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def replay_last(n: int = 10):
    """回放最近 n 步"""
    if not TRACE.exists():
        return []
    lines = open(TRACE, encoding="utf-8").readlines()[-n:]
    return [json.loads(l) for l in lines]


if __name__ == "__main__":
    log_trace("收到消息", {"msg": "今天好热"})
    log_trace("过规则", {"fsm": "闲聊", "bayes_p": 0.65})
    log_trace("生成候选", {"candidates": ["是啊", "我在吹空调", "去哪避暑"]})
    log_trace("选最优", {"picked": "去哪避暑", "ev": 1.2})
    log_trace("风控检查", {"risk": "低", "passed": True})
    print("=== 最近 5 步轨迹 ===")
    for r in replay_last(5):
        print(f"  [{r['ts']}] {r['step']}: {r['detail']}")

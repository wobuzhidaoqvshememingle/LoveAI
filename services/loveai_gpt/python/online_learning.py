# -*- coding: utf-8 -*-
"""
online_learning.py — 在线学习回测统计
记录每条策略的胜率（用户采纳/不采纳），每周回测调低胜率低的策略权重
"""
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DATA = ROOT / "data" / "strategy_stats.json"


def _load():
    if not DATA.exists():
        return {}
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)


def _save(d):
    DATA.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


def log_strategy_result(strategy: str, accepted: bool):
    """记录一次策略使用结果。accepted=True 表示主人采纳并发出去了。"""
    d = _load()
    if strategy not in d:
        d[strategy] = {"used": 0, "accepted": 0, "weight": 1.0,
                       "last_ts": 0}
    d[strategy]["used"] += 1
    if accepted:
        d[strategy]["accepted"] += 1
    d[strategy]["last_ts"] = int(time.time())
    # 胜率低自动降权
    if d[strategy]["used"] >= 10:
        wr = d[strategy]["accepted"] / d[strategy]["used"]
        if wr < 0.3:
            d[strategy]["weight"] = max(0.2, d[strategy]["weight"] * 0.8)
        elif wr > 0.6:
            d[strategy]["weight"] = min(1.5, d[strategy]["weight"] * 1.05)
    _save(d)


def backtest_weekly():
    """每周回测：返回按胜率排序的策略列表和权重"""
    d = _load()
    rows = []
    for name, s in d.items():
        wr = s["accepted"] / s["used"] if s["used"] else 0
        rows.append({"strategy": name, "used": s["used"],
                     "accepted": s["accepted"], "winrate": round(wr, 2),
                     "weight": round(s["weight"], 2)})
    rows.sort(key=lambda x: -x["winrate"])
    return rows


def get_weight(strategy: str) -> float:
    d = _load()
    return d.get(strategy, {}).get("weight", 1.0)


if __name__ == "__main__":
    # 演示：记录10次
    for _ in range(7): log_strategy_result("推拉开场", True)
    for _ in range(3): log_strategy_result("推拉开场", False)
    for _ in range(9): log_strategy_result("舔狗早安", False)
    for _ in range(1): log_strategy_result("舔狗早安", True)
    for _ in range(5): log_strategy_result("冷读开场", True)
    print("=== 周回测 ===")
    for r in backtest_weekly():
        print(f"  {r['strategy']:12s} used={r['used']:2d} 胜率={r['winrate']:.2f} 权重={r['weight']:.2f}")

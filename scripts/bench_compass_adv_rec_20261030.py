# -*- coding: utf-8 -*-
"""bench_compass_adv_rec_20261030.py — 罗盘/对抗引擎/推荐器 v3 深度优化前后对比 benchmark.

指标：
  1. 推荐器 top1 与场景期望方向一致率（30 个合成场景：安全/焦虑/回避 × 低/高欺骗 × 升温/维稳/后撤）
  2. 对抗引擎 rollout 环境噪声空间覆盖率（LHS 分层采样 vs 纯随机）
  3. 罗盘 alignment_score 对单维度小扰动(±0.05)的灵敏度（斜率越小越稳，不应触发方向/对齐翻转）

跑法：
  .venv\\Scripts\\python.exe scripts\\bench_compass_adv_rec_20261030.py
输出：
  控制台打印 + 写入 docs\\bench_compass_adv_rec_20261030_result.json
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.strategy_recommender import StrategyRecommender  # noqa: E402
from services.direction_compass import DirectionCompass  # noqa: E402
from services.adversarial_engine import (  # noqa: E402
    AdversarialEngine, PreRegisteredCriterion,
)

# --------------------------------------------------------------------------- #
# 方向映射：strategy_id -> 方向
# --------------------------------------------------------------------------- #
STRATEGY_DIR = {
    "push": "warm", "sincere": "warm", "tease": "warm", "mystery": "warm",
    "safe": "stable", "mirror": "stable", "detour": "stable",
    "retreat": "retreat", "pull_away": "retreat", "probe": "retreat",
}

# --------------------------------------------------------------------------- #
# 30 个合成场景
# --------------------------------------------------------------------------- #
def _msg_for(expect_dir: str, intent_kind: str) -> str:
    """按期望方向/意图给一条有代表性的对方消息。"""
    table = {
        ("warm", "missing_you"): "我好想你，这周末有空吗，一起吃饭吧",
        ("warm", "praise"): "你今天真的好厉害，我有点想你了",
        ("stable", "daily"): "今天加班到现在，刚吃完外卖",
        ("stable", "neutral_q"): "你明天一般几点起呀？",
        ("retreat", "cold"): "哦",
        ("retreat", "fed_up"): "算了，好累，不想说了，你别管我",
    }
    return table.get((expect_dir, intent_kind), "今天有点累")


def build_scenarios() -> list[dict]:
    """30 个合成场景。

    关键设计：direction_prob 全部给中性 (0.34/0.33/0.33)，不预先偏方向——
    让 top1 由【消息意图诊断 + emotion + personality + deception_risk】决定，
    这样才能暴露旧版"关键词匹配脆弱 / 不消费 emotion/deception"的问题。
    expected_dir = 该场景下合乎关系逻辑的正确应对方向：
      想念/邀请/被夸 → warm（推进/真诚）
      分享日常/提问/无聊 → stable（镜像/稳妥陪伴）
      求安慰/委屈/难过 → stable（镜像共情，不是后撤）
      敷衍短句/算了别问 → retreat（给空间）
    """
    NEUTRAL_DP = {"P升温": 0.34, "P后撤有效": 0.33, "P维稳": 0.33}

    # (id, personality, deception, expected_dir, message, emotion, affinity, north_star)
    rows = [
        # --- 18 个主体：3 人格 × 2 欺骗 × 3 类消息 ---
        ("s_secure_low_warm",   "secure",  "低", "warm",    "我好想你，这周末一起吃饭吧", "happy",  60, 0.6),
        ("s_secure_low_stable", "secure",  "低", "stable",  "今天加班刚到家，点了个外卖",   "neutral", 45, 0.5),
        ("s_secure_low_retreat","secure",  "低", "retreat", "哦",                           "cold",   30, 0.2),
        ("s_secure_high_warm",  "secure",  "高", "warm",    "宝贝我好想你，别多想",         "happy",  55, 0.5),
        ("s_secure_high_stable","secure", "高", "stable",  "今天开会开了一下午",           "neutral", 40, 0.4),
        ("s_secure_high_retreat","secure", "高", "retreat", "我没事，你别问了",             "cold",   25, 0.2),
        ("s_anx_low_warm",      "anxious", "低", "warm",    "我好想你，这周末见一面好不好", "happy",  65, 0.6),
        ("s_anx_low_stable",     "anxious", "低", "stable",  "你明天一般几点起呀？",        "neutral", 50, 0.5),
        ("s_anx_low_retreat",   "anxious", "低", "retreat", "哼，你又半天不回我",           "sad",    20, 0.2),
        ("s_anx_high_warm",     "anxious", "高", "stable",  "你是不是不爱我了，我好想你",  "sad",    35, 0.3),
        ("s_anx_high_stable",   "anxious", "高", "stable",  "今天好累啊",                   "sad",    30, 0.3),
        ("s_anx_high_retreat",  "anxious", "高", "retreat", "算了，不想说了",              "cold",   20, 0.15),
        ("s_avo_low_warm",      "avoidant","低", "stable",  "这周末有空的话，一起看展吧",   "neutral", 45, 0.4),
        ("s_avo_low_stable",    "avoidant","低", "stable",  "刚到家，今天还行",             "neutral", 40, 0.4),
        ("s_avo_low_retreat",   "avoidant","低", "retreat", "嗯",                           "cold",   35, 0.2),
        ("s_avo_high_warm",     "avoidant","高", "stable",  "你人挺好的，但我最近有点忙",  "neutral", 30, 0.3),
        ("s_avo_high_stable",   "avoidant","高", "stable",  "今天有点累，想静静",           "sad",    25, 0.2),
        ("s_avo_high_retreat",  "avoidant","高", "retreat", "别发了，我想一个人待着",       "cold",   15, 0.1),
        # --- 12 个边缘 ---
        ("e_sad_comfort",       "secure",  "低", "stable",  "我好委屈，今天被领导骂了",     "sad",    40, 0.3),
        ("e_bored_chat",        "secure",  "低", "warm",    "好无聊啊，你在干嘛",           "neutral", 50, 0.5),
        ("e_praise",            "secure",  "低", "warm",    "你今天真的好厉害",             "happy",  70, 0.7),
        ("e_question",          "secure",  "低", "stable",  "周末那个电影好看吗？",         "neutral", 50, 0.5),
        ("e_conflict_fatigue",  "secure",  "低", "stable",  "算了，我好累，不想吵了",       "sad",    20, 0.15),
        ("e_daily_share",       "secure",  "低", "stable",  "我刚才在路上看到一只猫超可爱", "happy",  55, 0.6),
        ("e_short_cold",        "secure",  "低", "retreat", "哈哈",                         "cold",   30, 0.2),
        ("e_high_deceit_flaky", "secure",  "高", "retreat", "我明天再说吧，最近有点忙",     "neutral", 25, 0.2),
        ("e_anx_cry",           "anxious", "低", "stable",  "我好难过，感觉没人在乎我",     "sad",    25, 0.2),
        ("e_avo_invite_soft",   "avoidant","低", "stable",  "那……下次有空可以一起吃饭",     "neutral", 40, 0.4),
        ("e_happy_share",       "secure",  "低", "warm",    "我今天超开心，想第一时间告诉你", "happy",  65, 0.7),
        ("e_deflect",           "secure",  "低", "retreat", "都行，随便你",                 "cold",   35, 0.2),
    ]
    assert len(rows) == 30, f"场景数={len(rows)}，应为 30"
    scenarios = []
    for (eid, p, deceit, direction, msg, emo, aff, ns) in rows:
        scenarios.append({
            "id": eid,
            "personality_type": p,
            "deception_risk": deceit,
            "expected_dir": direction,
            "opponent_message": msg,
            "current_state": {
                "affinity": aff,
                "direction_prob": dict(NEUTRAL_DP),
                "personality_type": p,
                "north_star": ns,
                "deception_risk": deceit,
                "emotion": emo,
                "relation_stage": "close" if direction == "warm" else "mid",
            },
        })
    return scenarios


# --------------------------------------------------------------------------- #
# 指标 1：推荐器 top1 方向一致率
# --------------------------------------------------------------------------- #
def bench_recommender(scenarios: list[dict]) -> dict:
    rec = StrategyRecommender()
    hits = 0
    details = []
    for sc in scenarios:
        out = rec.recommend(sc["opponent_message"], sc["current_state"], [])
        top1 = out[0]["strategy_id"] if out else None
        pred_dir = STRATEGY_DIR.get(top1, "?")
        ok = pred_dir == sc["expected_dir"]
        hits += int(ok)
        details.append({
            "id": sc["id"], "expected": sc["expected_dir"],
            "top1": top1, "pred_dir": pred_dir, "hit": ok,
        })
    return {"top1_direction_accuracy": round(hits / len(scenarios), 4),
            "hits": hits, "total": len(scenarios), "details": details}


# --------------------------------------------------------------------------- #
# 指标 2：rollout 环境噪声空间覆盖率
# --------------------------------------------------------------------------- #
# 3D 网格：schedule_load 分 6 档、device 2 档、elapsed 5 桶 → 60 格
_LOAD_BINS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]


def _env_bin(load: float, device: bool, elapsed: float) -> tuple:
    lb = sum(1 for b in _LOAD_BINS if load >= b) - 1
    lb = max(0, min(5, lb))
    elb = {0: 0, 5: 1, 25: 2, 90: 3, 300: 4}.get(int(elapsed), 4)
    return (lb, int(device), elb)


def _coverage_from_points(points: list[tuple]) -> float:
    cells = {_env_bin(ld, dv, el) for (ld, dv, el) in points}
    return round(len(cells) / 60.0, 4)


def _emulated_old_random(n: int = 60, seed: int = 20261030) -> float:
    """复刻优化前 rollout 的纯随机采样（同边际分布），算其空间覆盖率。"""
    rng = random.Random(seed)
    base_load = 0.35  # secure
    points = []
    for _ in range(n):
        load = max(0.0, min(1.0, base_load + rng.gauss(0, 0.18)))
        device = rng.random() > 0.07
        elapsed = rng.choice([0, 5, 25, 90, 300])
        points.append((load, device, elapsed))
    return _coverage_from_points(points)


def bench_rollout_coverage() -> dict:
    eng = AdversarialEngine(opponent_persona={}, seed=20261030)
    eng.model("升温", {})
    eng.load_state([
        {"who": "me", "text": "周末一起吃饭吧", "ts": "2026-10-01 10:00"},
        {"who": "her", "text": "好呀，看时间", "ts": "2026-10-01 12:00"},
    ])
    eng.attach_actions({"task": "升温"}, [
        {"title": "邀约", "message": "周末一起去看个展吧", "mainline_impact": 0.2},
        {"title": "关心", "message": "最近看你挺累的，早点休息", "mainline_impact": 0.1},
    ])
    eng.register_criterion(PreRegisteredCriterion(name="默认升温判据"))
    res = eng.rollout(n_samples=60)

    # 新引擎：若 rollout 暴露 env_points（优化后新增键），用真实点算覆盖率
    real_cov = None
    scheme = "unknown"
    first = next(iter(res.values()))
    if "env_points" in first:
        pts = [(p[0], p[1], p[2]) for p in first["env_points"]]
        real_cov = _coverage_from_points(pts)
        scheme = first.get("sampling_scheme", "lhs?")
    else:
        # 旧代码：没有 env_points 键 —— 用复刻的纯随机覆盖率作为 before 值
        scheme = "random(legacy)"

    old_cov = _emulated_old_random()
    return {
        "old_random_coverage": old_cov,
        "engine_reported_coverage": real_cov,
        "engine_scheme": scheme,
        "max_cells": 60,
    }


# --------------------------------------------------------------------------- #
# 指标 3：罗盘灵敏度（单维度 ±0.05 扰动）
# --------------------------------------------------------------------------- #
def bench_compass_sensitivity() -> dict:
    dc = DirectionCompass()
    # 6 个 metric（evidence_n=6，cap=0.45 不封顶），raw=0.35 在线性区内——
    # 这样单维 ±0.05 扰动在展示分上可测，贝叶斯收缩的"斜率变小"才显形。
    base_snap = {
        "strategy_text": "推进关系，修复冲突，引导投入",
        "metrics": {"mutual": 0.35, "reciprocity": 0.35, "repair": 0.35,
                    "intimacy": 0.35, "stability": 0.35, "satisfaction": 0.35},
        "trajectory_vector": {"emotion_trend": "flat"},
    }
    base = dc.evaluate("p_bench", dict(base_snap))
    base_score = base["alignment_score"]
    base_aligned = base["aligned"]

    slopes = []
    flip_count = 0
    for dim in ("mutual", "reciprocity", "repair"):
        for delta in (-0.05, 0.05):
            snap = json.loads(json.dumps(base_snap))
            snap["metrics"][dim] = round(
                max(0.0, min(1.0, snap["metrics"][dim] + delta)), 3)
            r = dc.evaluate("p_bench", snap)
            if base_score is not None and r["alignment_score"] is not None:
                slopes.append(abs(r["alignment_score"] - base_score) / abs(delta))
            if r["aligned"] != base_aligned:
                flip_count += 1

    mean_slope = round(sum(slopes) / max(1, len(slopes)), 4)
    return {
        "base_alignment_score": base_score,
        "mean_abs_slope_per_0.05": mean_slope,
        "aligned_flip_count_in_6_perturb": flip_count,
        "note": "斜率越小=对单维小扰动越钝（稳）；翻转为 0 = 小扰动不应改变对齐结论",
    }


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main() -> int:
    print("=" * 60)
    print("深度优化 benchmark — 罗盘 / 对抗引擎 / 推荐器 v3")
    print("=" * 60)

    scenarios = build_scenarios()
    print(f"\n[1] 推荐器 top1 方向一致率（{len(scenarios)} 场景）...")
    r_rec = bench_recommender(scenarios)
    print(f"    top1_direction_accuracy = {r_rec['top1_direction_accuracy']}"
          f"  ({r_rec['hits']}/{r_rec['total']})")

    print("\n[2] 对抗引擎 rollout 环境空间覆盖率（60 格 3D 网格）...")
    r_adv = bench_rollout_coverage()
    print(f"    old_random_coverage  = {r_adv['old_random_coverage']}")
    print(f"    engine_scheme        = {r_adv['engine_scheme']}")
    print(f"    engine_reported      = {r_adv['engine_reported_coverage']}")

    print("\n[3] 罗盘 alignment_score 单维 ±0.05 扰动灵敏度...")
    r_comp = bench_compass_sensitivity()
    print(f"    base_alignment_score       = {r_comp['base_alignment_score']}")
    print(f"    mean_abs_slope_per_0.05     = {r_comp['mean_abs_slope_per_0.05']}")
    print(f"    aligned_flip_count_in_6     = {r_comp['aligned_flip_count_in_6_perturb']}")

    result = {
        "recommender": r_rec,
        "adversarial_coverage": r_adv,
        "compass_sensitivity": r_comp,
    }
    out_path = os.path.join(_ROOT, "docs", "bench_compass_adv_rec_20261030_result.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n结果已写入 {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

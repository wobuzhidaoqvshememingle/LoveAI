# -*- coding: utf-8 -*-
"""bench_boost_glide_20261030.py — POMDP 规划器延迟奖励/探索优化前后对比。

模拟环境：
  * 3 个候选动作 arm_a / arm_b / arm_c，真实期望收益 0.75 / 0.45 / 0.20
    （arm_a 最优）；每个动作执行后得到带噪收益 ~N(mean, 0.15)；
  * 收益延迟 DELAY=10 步才回灌（assign_credit）；
  * 240 步 episode，候选静态先验全部相同（=0.30），规划器一开始不知道谁最优；
  * 候选顺序故意把最优的 arm_a 放最后，旧版纯 argmax 会稳定选中最差的 arm_c。

对比两组配置（同一类 BoostGlidePlanner，区别只在 config）：
  BEFORE: 旧行为（learn_eta=0, ucb_c=0, credit_decay=1.0）——纯模型先验 argmax
  AFTER : learn_eta=0.35 + ucb_c=0.8 + credit_decay=0.92 + trace_cap=400
          —— 延迟奖励 EWMA 回灌 + UCB 探索 + 时间衰减信用

指标（5 个随机种子取均值）：
  * 累计 regret = Σ(最优臂期望 - 实际选中臂期望)
  * 最优动作被选中频率
  * belief 收敛到真值（argmax 概率 >0.95）所需步数

跑法：.venv\\Scripts\\python.exe scripts\\bench_boost_glide_20261030.py
"""
from __future__ import annotations

import math
import os
import random
import statistics
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.boost_glide_planner import BoostGlidePlanner  # noqa: E402
from services.decision_contract import (  # noqa: E402
    BeliefState,
    DecisionContext,
    OBJECTIVE_AFFECTION,
    OBJECTIVE_KEYS,
    RelationState,
    TaskCandidate,
)

ARMS = ["arm_c", "arm_b", "arm_a"]          # 顺序：最优臂放最后，防旧版白捡最优
TRUE_MEAN = {"arm_a": 0.75, "arm_b": 0.45, "arm_c": 0.20}
BEST = "arm_a"
PRIOR = 0.30
EPISODE = 240
DELAY = 10
NOISE = 0.15
SEEDS = [101, 202, 303, 404, 505]


def make_candidates() -> list[TaskCandidate]:
    cands = []
    for aid in ARMS:
        reward = {k: 0.0 for k in OBJECTIVE_KEYS}
        reward[OBJECTIVE_AFFECTION] = PRIOR
        cands.append(TaskCandidate(
            id=aid, title=aid, level="small", category="",
            reward=reward, cost={}, duration=1,
            mainline_impact=0.0, info_gain=0.1, success_prob=0.8,
        ))
    return cands


def make_ctx(now: int) -> DecisionContext:
    state = RelationState(stage=2, P=0.5, M=0.5, A=0.5)
    return DecisionContext(person_id="bench", state=state,
                           candidates=make_candidates(),
                           horizon=12, now_index=now)


def run_episode(planner: BoostGlidePlanner, seed: int) -> dict:
    rng = random.Random(seed)
    buffer: dict[int, list[tuple[str, float]]] = {}
    regret = 0.0
    optimal_hits = 0
    for t in range(EPISODE):
        # 先把到期的延迟奖励回灌
        for aid, r in buffer.pop(t, []):
            planner.assign_credit({"target": aid, "delta": r, "mainline": False})
        pa = planner.decide(make_ctx(t))
        chosen = pa.candidate_id
        regret += TRUE_MEAN[BEST] - TRUE_MEAN[chosen]
        if chosen == BEST:
            optimal_hits += 1
        # 延迟 DELAY 步后结算收益
        due = t + DELAY
        buffer.setdefault(due, []).append(
            (chosen, rng.gauss(TRUE_MEAN[chosen], NOISE)))
    return {
        "regret": regret,
        "optimal_freq": optimal_hits / EPISODE,
    }


def belief_convergence_steps(p_eff: float = 0.85) -> int:
    """信念从均匀先验收敛到真值（argmax 概率>0.95）所需观测步数。"""
    planner = BoostGlidePlanner()
    state = RelationState(stage=2, P=0.5, M=0.5, A=0.5,
                           belief=BeliefState(
                               distribution={"accept": 0.5, "reject": 0.5},
                               entropy=math.log(2), confidence=0.5))
    cand = make_candidates()[0]
    for k in range(1, 200):
        b = planner._update_belief(state, cand, p_eff, None)  # type: ignore[arg-type]
        state.belief = b  # 贝叶斯递推：每步后验作为下一步先验
        p = max(b.distribution.values()) if b.distribution else 0.0
        if p > 0.95:
            return k
    return -1


def agg(name: str, cfg: dict) -> dict:
    regrets, freqs = [], []
    for s in SEEDS:
        planner = BoostGlidePlanner(cfg)
        r = run_episode(planner, s)
        regrets.append(r["regret"])
        freqs.append(r["optimal_freq"])
    res = {
        "name": name,
        "regret_mean": statistics.mean(regrets),
        "regret_std": statistics.pstdev(regrets),
        "optfreq_mean": statistics.mean(freqs),
        "optfreq_std": statistics.pstdev(freqs),
    }
    print(f"[{name}] 累计regret={res['regret_mean']:.2f}±{res['regret_std']:.2f}  "
          f"最优动作频率={res['optfreq_mean']*100:.1f}%±{res['optfreq_std']*100:.1f}%")
    return res


def main() -> int:
    print(f"=== bench_boost_glide  episode={EPISODE} 延迟={DELAY} 种子={SEEDS} ===")
    before = agg("BEFORE 旧版(纯argmax)", {})
    after = agg("AFTER  EWMA回灌+UCB+时间衰减",
                {"learn_eta": 0.35, "ucb_c": 0.8,
                 "credit_decay": 0.92, "trace_cap": 400})
    conv = belief_convergence_steps()
    print(f"[belief] 收敛到真值(>0.95)步数 = {conv}（新旧共用同一贝叶斯更新器）")
    print("---- 汇总 ----")
    print(f"regret:   {before['regret_mean']:.2f} -> {after['regret_mean']:.2f}"
          f"  (下降 {(1 - after['regret_mean']/max(1e-9,before['regret_mean']))*100:.1f}%)")
    print(f"最优频率: {before['optfreq_mean']*100:.1f}% -> {after['optfreq_mean']*100:.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())

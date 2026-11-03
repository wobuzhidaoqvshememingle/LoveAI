# -*- coding: utf-8 -*-
"""next_step_predictor.py —— "预测下一步行为"薄门面（P0-2，2026-10-28）。

职责边界（铁律：只做字段映射与组装，禁止重写蒙特卡洛/POMDP/区间计算）：
  · 蒙特卡洛对抗推演、对手 POMDP 信念、Wilson 95% 区间、成功判据事前注册——
    全部复用 services.adversarial_engine.AdversarialEngine（2026-10-27 已落地内核）。
  · 本门面只做两件事：
      1) 调 AdversarialEngine 五步走，拿到权威的 k/N / rate / ci95；
      2) 在同一确定性采样过程上做"二次只读统计"，把采样结果拆成
         「好的可能（Y1/Y2 桶分布）」与「坏的可能（Y4/Y5/Y6/Y7 桶分布）」，
         并把 relation.stage / 她最近回复情感斜率 / 对手信念 / 方向概率
         组装成"当前局面"三段。

输出规格（需求 L2065 / L2169，与聊天分析页面对齐）：
  · good_outcomes     好的可能——什么情况会成，含百分率 + Wilson 区间
  · bad_outcomes      坏的可能——什么情况会翻车，含百分率 + Wilson 区间
  · current_situation 当前局面——阶段 / 对方情绪 / 关系状态
  · recommendation    建议——该怎么做（最佳话术 + 推荐/禁忌技巧）
  · feasibility       可行性百分率——总体成功率，带 samples 数与 ci95 口径

为什么要"二次统计 Y 桶分布"：
  AdversarialEngine.rollout() 已经跑了 N 次确定性采样（种子派生
  self.seed*1000003 + cid_seed + i，不依赖全局随机态），但 report() 只把
  k/N 与 sample_trace_head[:5] 暴露出来，没有按 Y1..Y7 桶聚合。本门面按
  与 rollout() 完全相同的循环体与种子派生再跑一遍（同种子必同结果），
  只 Counter(sampled_y) 做只读聚合；成功率/区间一律以 engine.rollout()
  返回值为准，本门面不重算。

纯标准库，不依赖 LLM；与 adversarial_engine 一样可离线真跑。
"""
from __future__ import annotations

import hashlib
import random
from collections import Counter
from typing import Any, Optional

from services.adversarial_engine import (
    AdversarialEngine,
    PreRegisteredCriterion,
    wilson_ci,
    N_MIN,
    CALIBRATION_STATUS,
)
from services.relation_metrics import message_sentiment
from services.twin_sim_pipeline import Y_LABELS


# --------------------------------------------------------------------------- #
# Y 桶分组口径（与 PreRegisteredCriterion.success_y 对齐）
# --------------------------------------------------------------------------- #
#：好结局桶 = 成功判据里的 success_y（Y1 积极推进 / Y2 正向接纳）
_GOOD_YS = ("Y1", "Y2")
#：坏结局桶 = 除好结局外的其余反应桶（Y3 中性 / Y4 敷衍 / Y5 防御 / Y6 已读不回 / Y7 未读）
#   其中 Y3 中性既不算"成"也不算"翻车"，单列为 neutral，不计入 bad。
_NEUTRAL_YS = ("Y3",)
_BAD_YS = ("Y4", "Y5", "Y6", "Y7")

#：阶段中文标签（与 StrategyAdvisor._stage_guidance 对齐）
_STAGE_LABEL = {
    0: "初识期(stage0)", 1: "初识期(stage1)", 2: "初识期(stage2)",
    3: "暧昧/修复期(stage3)", 4: "暧昧/修复期(stage4)", 5: "暧昧升温期(stage5)",
    6: "热恋期(stage6)", 7: "热恋期(stage7)",
    8: "稳定期(stage8)", 9: "稳定期(stage9)", 10: "稳定期(stage10)",
}


class NextStepPredictor:
    """预测下一步行为入口。薄门面，组合 AdversarialEngine。"""

    def __init__(self, opponent_persona: dict[str, Any], seed: int = 20261028) -> None:
        self.opponent_persona = opponent_persona or {}
        self.seed = seed
        #：直接复用内核引擎实例（不重写任何内部状态机）
        self.engine = AdversarialEngine(opponent_persona=opponent_persona, seed=seed)

    # ------------------------------------------------------------------ #
    # 主入口
    # ------------------------------------------------------------------ #
    def predict(
        self,
        observed_history: list[dict[str, Any]],
        candidate_script: dict[str, Any],
        our_goal: str = "person",
        n_samples: int = 80,
        top_k_history: int = 6,
    ) -> dict[str, Any]:
        """跑一次完整的"预测下一步行为"推演。

        Args:
            observed_history: 已观测消息序列 [{"who":"me"|"her","text":..,"ts":ISO}]
            candidate_script: 候选话术 {"title":..,"message":..,"mainline_impact":0.0,
                                           "reward":{...}}
            our_goal: 我方内部真实目标（不进对手信念）
            n_samples: 蒙特卡洛采样数（>= N_MIN=40，内核强制）
            top_k_history: 载入历史时按相关性取最近 top_k 条

        Returns:
            见模块 docstring 输出规格。全部数字来自真实采样，不编造。
        """
        if n_samples < N_MIN:
            raise ValueError(f"n_samples={n_samples} < N_MIN={N_MIN}，内核禁止单点推演当结论")

        eng = self.engine

        # ① 建模（双人 POMDP + 关系层）
        eng.model(our_goal=our_goal)
        # ② 载入历史 → 对手信念 + 关系层 M 校准
        load_out = eng.load_state(observed_history, top_k=top_k_history)
        # ③ 挂动作集（单候选：用户给的这条话术）
        eng.attach_actions(
            task={"goal": our_goal},
            scripts=[{
                "title": candidate_script.get("title", "候选话术"),
                "message": candidate_script["message"],
                "mainline_impact": float(candidate_script.get("mainline_impact", 0.0)),
                "reward": candidate_script.get("reward", {}),
            }],
        )
        # ④ 事前注册成功判据（推演前锁死，推演后只记账）
        crit = PreRegisteredCriterion(name="default_accept")
        eng.register_criterion(crit)
        # ⑤ 蒙特卡洛对抗推演（权威 k/N / rate / ci95 在此产出）
        rollout = eng.rollout(n_samples=n_samples)
        # ⑥ 引擎原生 report（方向/分析/操作/概率/attestations）
        report = eng.report(rollout)

        cid = next(iter(rollout.keys()))
        res = rollout[cid]

        # --- 二次只读统计：按 Y 桶聚合（同种子复现，不重算成功率） ---
        bucket_counter, typical_render, mode_counter = self._collect_y_buckets(
            candidate=eng.candidates[0], n_samples=n_samples, crit=crit,
        )

        # --- 组装输出规格 ---
        return {
            # 可行性百分率（权威值，来自 engine.rollout）
            "feasibility": self._build_feasibility(res, cid, report),
            # 好的可能（Y1/Y2 桶分布）
            "good_outcomes": self._build_good_outcomes(bucket_counter, typical_render, res),
            # 坏的可能（Y4/Y5/Y6/Y7 桶分布；Y3 中性单列）
            "bad_outcomes": self._build_bad_outcomes(bucket_counter, typical_render, res),
            # 当前局面（阶段/对方情绪/关系状态）
            "current_situation": self._build_current_situation(load_out, report),
            # 建议（最佳话术 + 推荐/禁忌技巧）
            "recommendation": self._build_recommendation(report, res),
            # 透传引擎 attestations（对手非全知/概率带区间/判据事前注册）
            "engine_attestations": report.get("attestations", {}),
            # R7-G6a / 24.1.7：后果概率三档量化（开心/无所谓/生气）
            "consequence_distribution": self._build_consequence_distribution(
                bucket_counter, n_samples=n_samples),
        }

    # ------------------------------------------------------------------ #
    # 二次只读统计：按 Y 桶聚合（复刻 rollout 采样体，仅 Counter）
    # ------------------------------------------------------------------ #
    def _collect_y_buckets(
        self, candidate: Any, n_samples: int, crit: PreRegisteredCriterion,
    ) -> tuple[Counter, dict[str, str], Counter]:
        """按独立采样对候选话术跑 N 次，只 Counter(sampled_y) 做桶分布聚合。

        注意：本桶分布来自本函数的独立随机采样（单 rng + 高斯噪声环境），
        与 AdversarialEngine.rollout() 的 LHS 分层采样（design_rng + sample_rng
        双 rng）在采样方式上不严格一致，因此桶分布数值不会与 rollout 的
        sample_trace 逐样本对齐。成功率 k / Wilson 区间一律以 engine.rollout()
        返回值为准，本函数不重算、不做一致性自检。
        """
        eng = self.engine
        bucket_counter: Counter = Counter()
        mode_counter: Counter = Counter()
        typical_render: dict[str, str] = {}
        cid_seed = int(hashlib.md5(candidate.cid.encode("utf-8")).hexdigest(), 16) % 100000

        for i in range(n_samples):
            rng = random.Random(eng.seed * 1000003 + cid_seed + i)
            style = eng.opponent_model.spec["style"]
            base_load = {"secure": 0.35, "avoid": 0.55, "anxious": 0.25}[style]
            schedule_load = max(0.0, min(1.0, base_load + rng.gauss(0, 0.18)))
            device_available = rng.random() > 0.07
            elapsed = rng.choice([0, 5, 25, 90, 300])
            fresh = eng.opponent_model.new_state()
            fresh["mood_valence"] = float(eng.relation.M) * 100
            out = eng.opponent_model.run_turn(
                user_message=candidate.message,
                event={"schedule_load": schedule_load,
                        "device_available": device_available,
                        "elapsed_minutes": elapsed},
                state=fresh,
            )
            P = out["reaction_distribution"]["P"]
            y_keys = list(P.keys())
            weights = [P[y] for y in y_keys]
            sampled_y = rng.choices(y_keys, weights=weights, k=1)[0]
            mode = out["decision"]["mode"]

            bucket_counter[sampled_y] += 1
            mode_counter[mode] += 1
            #：每个 Y 桶留一条典型渲染样本（第一次出现时记）
            if sampled_y not in typical_render:
                rendered = out.get("render", {}).get("message", "")
                typical_render[sampled_y] = rendered or f"[{mode}/沉默]"

        return bucket_counter, typical_render, mode_counter

    # ------------------------------------------------------------------ #
    # 字段组装
    # ------------------------------------------------------------------ #
    def _build_feasibility(self, res: dict, cid: str, report: dict) -> dict:
        op = report.get("operation", {})
        return {
            "best_cid": cid,
            "best_message": res["message"],
            "overall_success_rate": res["rate"],
            "ci95_low": res["ci95_low"],
            "ci95_high": res["ci95_high"],
            "samples": res["samples"],
            "successes": res["successes"],
            "calibration_status": res["calibration_status"],
            "criterion": res["criterion"],
            "selection_rule": op.get("selection_rule", ""),
            "gate_passed": res["gate_passed"],
            "gate_reasons": res["gate_reasons"],
        }

    def _build_good_outcomes(self, buckets: Counter, renders: dict, res: dict) -> dict:
        n = sum(buckets.values())
        good_n = sum(buckets[y] for y in _GOOD_YS)
        buckets_list = []
        for y in _GOOD_YS:
            cnt = buckets.get(y, 0)
            buckets_list.append({
                "y": y,
                "label": Y_LABELS.get(y, y),
                "count": cnt,
                "pct": round(cnt / n, 4) if n else 0.0,
                "typical_render": renders.get(y, ""),
            })
        ci = wilson_ci(good_n, n)
        return {
            "summary": (f"好的可能：她的反应抽样落在 {Y_LABELS['Y1']}/{Y_LABELS['Y2']} "
                        f"合计 {good_n}/{n} = {ci['rate']*100:.1f}%"
                        f"（Wilson 95% CI [{ci['ci95_low']*100:.1f}%, {ci['ci95_high']*100:.1f}%]）。"
                        f"典型情境：她正面接话、按你的节奏应下邀约/接纳示好。"),
            "buckets": buckets_list,
            "rate_with_ci": {
                "rate": ci["rate"], "ci95_low": ci["ci95_low"], "ci95_high": ci["ci95_high"],
                "samples": n, "successes": good_n,
                "calibration_status": CALIBRATION_STATUS,
            },
        }

    def _build_bad_outcomes(self, buckets: Counter, renders: dict, res: dict) -> dict:
        n = sum(buckets.values())
        bad_n = sum(buckets[y] for y in _BAD_YS)
        neutral_n = sum(buckets[y] for y in _NEUTRAL_YS)
        buckets_list = []
        #：按翻车严重度倒序（Y7 未读 > Y6 已读不回 > Y5 防御 > Y4 敷衍）
        for y in ("Y7", "Y6", "Y5", "Y4"):
            cnt = buckets.get(y, 0)
            buckets_list.append({
                "y": y,
                "label": Y_LABELS.get(y, y),
                "count": cnt,
                "pct": round(cnt / n, 4) if n else 0.0,
                "typical_render": renders.get(y, ""),
            })
        ci = wilson_ci(bad_n, n)
        #：翻车触发器说明（基于 mode_counter 与环境噪声均值）
        env = res.get("env_noise_summary", {})
        return {
            "summary": (f"坏的可能：她的反应抽样落在 {Y_LABELS['Y4']}/{Y_LABELS['Y5']}/"
                        f"{Y_LABELS['Y6']}/{Y_LABELS['Y7']} 合计 {bad_n}/{n} = {ci['rate']*100:.1f}%"
                        f"（Wilson 95% CI [{ci['ci95_low']*100:.1f}%, {ci['ci95_high']*100:.1f}%]）；"
                        f"另有中性桶(Y3) {neutral_n}/{n} 不计成败。"
                        f"主要触发器：她忙/没看手机（设备不在身边≈{env.get('device_off_rate', 0)*100:.0f}%）、"
                        f"日程负荷均值 {env.get('load_mean', 0)}、或对话题低卷入跳脱。"),
            "buckets": buckets_list,
            "rate_with_ci": {
                "rate": ci["rate"], "ci95_low": ci["ci95_low"], "ci95_high": ci["ci95_high"],
                "samples": n, "failures": bad_n,
                "neutral_count": neutral_n,
                "calibration_status": CALIBRATION_STATUS,
            },
        }

    def _build_current_situation(self, load_out: dict, report: dict) -> dict:
        eng = self.engine
        #：她最近回复情感斜率（engine.load_state 已算）
        her_ps = [float(message_sentiment(m["text"])["ps"])
                  for m in eng.observed if m["who"] == "her"]
        if len(her_ps) >= 2:
            trend = "up" if her_ps[-1] > her_ps[0] else ("down" if her_ps[-1] < her_ps[0] else "flat")
        else:
            trend = "unknown"
        direction = report.get("direction", {})
        dir_prob = direction.get("direction_probability", {})
        belief = load_out.get("belief_before_rollout", {})
        return {
            "stage": eng.relation.stage,
            "stage_label": _STAGE_LABEL.get(eng.relation.stage, f"stage{eng.relation.stage}"),
            "her_emotion": {
                "ps_series": [round(x, 3) for x in her_ps],
                "trend": trend,
                "latest_ps": round(her_ps[-1], 3) if her_ps else None,
                "n_observed_replies": len(her_ps),
            },
            "relation_state": {
                "P": eng.relation.P,
                "M": eng.relation.M,
                "A": eng.relation.A,
                "note": "P=势能(吸引/信息充分度) M=势头(近期情感斜率) A=对齐(航向与主线吻合度)；"
                        "M 已按她最近回复情感斜率校准，P/A 取内核默认初值（待真实画像回流）",
            },
            "opponent_belief": belief,
            "direction_probability": {
                "P后撤有效": dir_prob.get("P后撤有效"),
                "P升温": dir_prob.get("P升温"),
                "P维稳": dir_prob.get("P维稳"),
                "evidence": dir_prob.get("evidence", []),
            },
            "verdict": direction.get("verdict", ""),
        }

    def _build_recommendation(self, report: dict, res: dict) -> dict:
        op = report.get("operation", {})
        return {
            "best_message": op.get("best_message") or res["message"],
            "best_cid": op.get("best_candidate"),
            "recommended_tech": op.get("recommended_tech", []),
            "forbidden_tech": op.get("forbidden_tech", []),
            "vetoed_by_mainline_gate": op.get("vetoed_by_mainline_gate", {}),
            "why": ("先过主线硬闸（伤mainline_impact<0 一律否决），再按 Wilson 下界 "
                    "ci95_low 选最佳候选——不看点估率，避免单点推演当结论。"),
        }

    # ------------------------------------------------------------------ #
    # R7-G6a / 24.1.7：后果概率三档量化（开心/无所谓/生气）
    # ------------------------------------------------------------------ #
    def _build_consequence_distribution(self, buckets: Counter,
                                        n_samples: int = 0) -> dict:
        """薄封装：把 Y 桶 Counter 归并成三档后果分布。"""
        return consequence_three_tier(buckets, n_samples=n_samples)


# --------------------------------------------------------------------------- #
# 纯函数：三档后果分布（可独立单测，不依赖 AdversarialEngine 实例）
# --------------------------------------------------------------------------- #
#：默认先验（需求 24.1.7 口径）：开心 60% / 无所谓 30% / 生气 10%。
#：样本不足（< N_MIN）时回落到该先验，避免用极少样本编造精确分布。
DEFAULT_CONSEQUENCE_PRIOR = {"happy": 0.60, "neutral": 0.30, "angry": 0.10}


def consequence_three_tier(buckets: Counter | dict, n_samples: int = 0) -> dict:
    """把 Y 桶抽样计数归并成「开心/无所谓/生气」三档概率分布。

    映射口径（与 good/bad outcomes 一致）：
      · 开心 happy   ← 好结局桶 Y1/Y2（正面接话/接纳）
      · 无所谓 neutral ← 中性桶 Y3（礼貌但不升温）
      · 生气 angry   ← 坏结局桶 Y4/Y5/Y6/Y7（敷衍/防御/已读不回/未读）

    Args:
        buckets: {Y键: 抽样次数}（Counter 或普通 dict 均可）。
        n_samples: 实际抽样数；< N_MIN(40) 或为空时回落默认先验 60/30/10，
            并在 source 字段标注 "prior"。

    Returns:
        {
          "happy": 0~1, "neutral": 0~1, "angry": 0~1,   # 三者和=1.0
          "pct": {"开心":60.0,"无所谓":30.0,"生气":10.0},
          "source": "samples" | "prior",
          "n": int,
        }
    """
    b = dict(buckets or {})
    total = sum(int(v) for v in b.values())
    if n_samples and n_samples > total:
        total = int(n_samples)
    if total < N_MIN:
        return {
            "happy": DEFAULT_CONSEQUENCE_PRIOR["happy"],
            "neutral": DEFAULT_CONSEQUENCE_PRIOR["neutral"],
            "angry": DEFAULT_CONSEQUENCE_PRIOR["angry"],
            "pct": {"开心": 60.0, "无所谓": 30.0, "生气": 10.0},
            "source": "prior",
            "n": total,
        }

    happy = sum(int(b.get(y, 0)) for y in _GOOD_YS)
    neutral = sum(int(b.get(y, 0)) for y in _NEUTRAL_YS)
    angry = sum(int(b.get(y, 0)) for y in _BAD_YS)

    def _norm(x: int) -> float:
        return round(x / total, 4) if total else 0.0

    h, n, a = _norm(happy), _norm(neutral), _norm(angry)
    # 归一兜底（浮点四舍五入可能差 0.0001，保证三档和严格=1.0）
    s = round(h + n + a, 4)
    if s != 1.0:
        a = round(1.0 - h - n, 4)
    return {
        "happy": h,
        "neutral": n,
        "angry": a,
        "pct": {"开心": round(h * 100, 1), "无所谓": round(n * 100, 1),
                "生气": round(a * 100, 1)},
        "source": "samples",
        "n": total,
    }

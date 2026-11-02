# -*- coding: utf-8 -*-
"""模拟对抗引擎（内核）——需求日志 8.1#1 真实实现（2026-10-27）。

五步流程（以需求正文五步为准，不是标题的"四步"）：
  ①建模   双人模型：个体层(她)+个体层(我)+关系层
  ②载入状态 按相关性载入已观测消息，初始化对手信念（POMDP，非全知）
  ③挂动作集 任务 + N 条实时话术候选
  ④对抗推演 每个候选做 N 次蒙特卡洛采样，环境噪声 + 对手反应分布抽样
  ⑤输出四项 方向 / 分析 / 操作 / 概率

口径四字（用户铁口径，已落进代码结构）：
  可借 = 对手 / 采样 / 区间 / 可证伪 / 实时同步
    · 对手：她=一个 POMDP 信念体，只基于【她实际观测到的消息序列】更新信念；
            我方内部真实意图/目标从未喂给对手模型（引擎里用 _INTERNAL_ONLY 隔离）。
    · 采样：成功率 = k/N，N 次独立采样（环境噪声逐样本随机）。
    · 区间：Wilson 95% 置信区间，概率字段永远带 samples/ci95/校准状态。
    · 可证伪：判据在推演【前】注册锁死，推演后只记账（数 k 与 N），不回头改判据。
    · 实时同步：默认"时间窗批量结算"（每轮推演一次性结算全部样本），
            该口径是 L516 未决项里我采用的默认值，记录在 attestations，待用户拍板。
  该丢 = 全知 / 单点 / 定论
    · 禁止全知对手（信念更新入口只收观测消息文本）
    · 禁止单次推演当结论（无 samples<N_MIN 的结果不允许出最终概率）
    · 禁止无区间定论（概率输出结构里 ci95_low/ci95_high 是必填键，缺省即报错）

复用组件（先精读接口再接，不重复造轮子）：
  · services.twin_sim_pipeline.TwinSimPipeline —— 她的离线确定性反应模型（Y1..Y7 反应分布）
  · services.decision_contract.BeliefState / RelationState —— POMDP 信念与关系状态契约
  · services.direction_compass.DirectionCompass —— 方向输出（P后撤/P升温/P维稳）
  · services.strategy_advisor.StrategyAdvisor —— 操作建议（推荐/禁忌技巧）
  · services.relation_metrics.message_sentiment —— 消息情感特征（喂对手似然）

纯标准库，不引 torch，CPU 占用可忽略（与训练进程隔离）。
"""
from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from services.twin_sim_pipeline import TwinSimPipeline, Y_KEYS, Y_LABELS
from services.decision_contract import BeliefState, RelationState, GateResult
from services.direction_compass import DirectionCompass
from services.strategy_advisor import StrategyAdvisor
from services.relation_metrics import message_sentiment

# --------------------------------------------------------------------------- #
# 常数
# --------------------------------------------------------------------------- #

#：她对"我方意图"的假设空间（她眼里的我方，不是我方真实自我）
OPPONENT_HYPOTHESES = ("升温推进", "中性维持", "越界施压", "后撤疏远")

#：成功率最低采样数（该丢=单点：低于此数不允许出最终概率）
N_MIN = 40

#：Wilson 95% 对应的 z
_Z95 = 1.96

CALIBRATION_STATUS = "先验·未校准"  # 离线规则模拟，未接真实命中率回流——如实标注

#：实时同步默认口径（L516 未决，此处记录我采用的默认值与理由）
REALTIME_SYNC_DEFAULT = {
    "granularity": "时间窗批量结算",
    "why": "一次挂动作集后把 N 个样本在同一观测窗内一次性结算，避免每条消息触发一次"
           "重算；同时天然支持'事后只记账'——样本之间不见面，不会互相改判据。",
    "undecided": "L516 未决口径，待用户拍板（每条触发 vs 时间窗批量）",
}


# --------------------------------------------------------------------------- #
# 判据（事前注册、事后只记账）
# --------------------------------------------------------------------------- #
@dataclass
class PreRegisteredCriterion:
    """推演前注册、锁死的成功判据。推演后只统计命中数，不修改本对象。

    falsifiable_phrase 直接承载判据句口径：能验证的，才叫成功率。
    """
    name: str
    success_y: tuple = ("Y1", "Y2")          # 积极推进 / 正向接纳 才算成功
    forbid_deflect: bool = True              # 跳脱/敷衍不算成功
    min_mode: tuple = ("reply",)             # 必须真的回了话
    description: str = ""
    # 2026-10-30 深挖：旧判据只防"过度进攻/跳脱"，不防"过度后撤"。
    # 开启后，silent/delay（已读不回、拖延迟回）同样判失败 —— 升温话术连个回
    # 应都换不到，不能算成功。
    forbid_over_retreat: bool = False
    _over_retreat_modes: tuple = ("silent", "delay")

    def explain(self) -> str:
        y_names = "+".join(Y_LABELS.get(y, y) for y in self.success_y)
        extra = " 且非跳脱敷衍" if self.forbid_deflect else ""
        if self.forbid_over_retreat:
            extra += " 且非已读不回/拖延迟回（防过度后撤）"
        return (f"[{self.name}] 成功 = 她的反应抽样落在 {{{y_names}}} "
                f"且 mode∈{self.min_mode}{extra}"
                "。——能验证的，才叫成功率：判据在推演前注册，推演后只数 k/N，不改标准。")

    def judge(self, y: str, mode: str, detached: bool) -> bool:
        ok = (y in self.success_y) and (mode in self.min_mode)
        if self.forbid_deflect and detached:
            ok = False
        if self.forbid_over_retreat and mode in self._over_retreat_modes:
            ok = False
        return ok


# 2026-10-30 深挖新增判据（模块级预设，供 register_criterion 直接选用）：
#   ① 升温禁过度后撤：不仅要积极反应，还要真回话、不跳脱、不沉默/拖延迟回；
#   ② 对等投入：Y1/Y2/Y3 三桶都算成功，但跳脱与过度后撤仍失败。
CRITERION_WARM_NO_RETREAT = PreRegisteredCriterion(
    name="升温禁过度后撤",
    success_y=("Y1", "Y2"),
    min_mode=("reply",),
    forbid_deflect=True,
    forbid_over_retreat=True,
    description="升温场景：必须拿到积极反应+真回话，且不接受已读不回/延迟。",
)
CRITERION_RECIPROCAL_ENGAGEMENT = PreRegisteredCriterion(
    name="对等投入",
    success_y=("Y1", "Y2", "Y3"),
    min_mode=("reply", "proactive"),
    forbid_deflect=True,
    forbid_over_retreat=True,
    description="中性接纳也算成功，但禁止跳脱敷衍与过度后撤。",
)


# --------------------------------------------------------------------------- #
# 对手信念（POMDP：只吃观测到的消息文本）
# --------------------------------------------------------------------------- #
class OpponentBelief:
    """她对我方意图的信念。她不是全知的：

    - 信念更新的唯一入口是 `update_from_observed_message(text)`，
      只接收【她实际收到的那条消息文本】；
    - 我方内部真实意图/目标放在引擎的 our_profile 里，从不进入本类的任何方法参数。
    """

    def __init__(self, prior: Optional[dict[str, float]] = None) -> None:
        dist = dict(prior) if prior else {h: 0.25 for h in OPPONENT_HYPOTHESES}
        total = sum(dist.values())
        self.m_belief = BeliefState(
            distribution={h: dist.get(h, 0.0) / total for h in OPPONENT_HYPOTHESES},
            confidence=0.4,
        )
        # 2026-10-30 深挖：旧版信念只进不退 —— 一条三个月前的越界消息产生的
        # 后验仍和昨天的消息同权，对手模型对"现在"过时了。每次更新前先把当前
        # 分布向均匀先验软收缩（遗忘因子），让旧证据自然褪色。
        self.forgetting = 0.10
        self._refresh()
        self.update_log: list[dict[str, Any]] = []

    def _refresh(self) -> None:
        d = self.m_belief.distribution
        self.m_belief.entropy = -sum(p * math.log(p + 1e-12) for p in d.values() if p > 0)

    #：她眼里这条消息的特征似然（规则的、可解释的），只看消息文本本身
    @staticmethod
    def _likelihoods(text: str) -> dict[str, float]:
        sent = message_sentiment(text)
        ps = float(sent["ps"])
        has_invite = any(w in text for w in ("约", "周末", "吃饭", "见面", "一起", "有空"))
        has_praise = any(w in text for w in ("喜欢", "想你", "好看", "厉害"))
        has_conflict = any(w in text for w in ("又", "错", "生气", "到底", "不理"))
        has_apology = any(w in text for w in ("对不起", "抱歉", "我错了"))
        #：四份似然（未归一，最后一起归一）
        return {
            "升温推进": 1.0 + (1.5 if has_invite else 0) + (1.2 if has_praise else 0)
                        + (1.0 if ps > 0.3 else 0),
            "中性维持": 1.0 + (0.6 if not (has_invite or has_praise or has_conflict) else 0)
                        + (0.8 if abs(ps) <= 0.3 else 0),
            "越界施压": 0.3 + (1.8 if has_conflict else 0)
                        + (0.8 if (has_invite and "必须" in text) else 0)
                        + (0.5 if ps < -0.2 else 0),
            "后撤疏远": 0.2 + (1.6 if (has_apology and "算了" in text) else 0)
                        + (0.4 if ps < -0.1 else 0),
        }

    def update_from_observed_message(self, text: str, tag: str = "observed") -> dict[str, float]:
        """Bayes 更新：后验 ∝ 似然 × 先验。只吃消息文本，不吃我方内部状态。

        2026-10-30：先做一轮时间衰减 —— 把当前分布向均匀先验收缩 forgetting 比例，
        旧证据自然褪色，再乘新消息似然。
        """
        uniform = {h: 1.0 / len(OPPONENT_HYPOTHESES) for h in OPPONENT_HYPOTHESES}
        prior = {h: (1 - self.forgetting) * self.m_belief.distribution[h]
                 + self.forgetting * uniform[h]
                 for h in OPPONENT_HYPOTHESES}
        lik = self._likelihoods(text)
        post = {h: prior[h] * lik[h] for h in OPPONENT_HYPOTHESES}
        s = sum(post.values()) or 1.0
        post = {h: post[h] / s for h in OPPONENT_HYPOTHESES}
        before = dict(self.m_belief.distribution)
        self.m_belief.distribution = post
        #：置信度随熵降而升（诚实：观测越多越确定，但永不封顶到 1.0）
        self.m_belief.confidence = round(min(0.9, 0.4 + 0.15 * (len(self.update_log) + 1)), 3)
        self._refresh()
        self.update_log.append({
            "tag": tag, "text": text[:40],
            "before": {k: round(v, 3) for k, v in before.items()},
            "after": {k: round(v, 3) for k, v in post.items()},
            "entropy_after": round(self.m_belief.entropy, 3),
        })
        return post

    def snapshot(self) -> dict[str, Any]:
        return {
            "distribution": {k: round(v, 3) for k, v in self.m_belief.distribution.items()},
            "entropy": round(self.m_belief.entropy, 3),
            "confidence": self.m_belief.confidence,
            "argmax": self.m_belief.argmax(),
        }


# --------------------------------------------------------------------------- #
# 概率工具：Wilson 置信区间（该丢=定论：永远带区间）
# --------------------------------------------------------------------------- #
def wilson_ci(k: int, n: int, z: float = _Z95) -> dict[str, float]:
    """Wilson 95% 区间（该丢=定论：永远带区间）。

    2026-10-30 深挖补充：小样本下 Wilson 区间本身已比正态区间稳，但点估计 p=k/n
    仍会被单次抽样噪声拽偏。附加 Beta(2,2) 收缩点估计 rate_shrunk（向 0.5 拉），
    并在 n<N_MIN 时打 small_sample 标记 —— 下游选候选时建议看 rate_shrunk/下界，
    不看点估率。既有 key（rate/ci95_low/ci95_high）保持不变。
    """
    if n <= 0:
        return {"rate": 0.0, "ci95_low": 0.0, "ci95_high": 0.0,
                "rate_shrunk": 0.5, "small_sample": True}
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    # Beta(2,2) 后验均值：(k+2)/(n+4)，小样本向 0.5 收缩
    shrunk = (k + 2.0) / (n + 4.0)
    return {
        "rate": round(p, 4),
        "ci95_low": round(max(0.0, center - half), 4),
        "ci95_high": round(min(1.0, center + half), 4),
        "rate_shrunk": round(shrunk, 4),
        "small_sample": n < N_MIN,
    }


# --------------------------------------------------------------------------- #
# 逆正态 CDF（Acklam 有理逼近）——LHS 分层采样用，纯标准库不引 scipy
# --------------------------------------------------------------------------- #
def _norm_ppf(p: float) -> float:
    if p <= 0.0:
        return -4.0
    if p >= 1.0:
        return 4.0
    if p < 0.5:
        return -_norm_ppf(1 - p)
    t = math.sqrt(-2.0 * math.log(1 - p))
    # Abramowitz-Stegun 26.2.23 近似（精度 ~1e-3，够采样用）
    c0, c1, c2 = 2.515517, 0.802853, 0.010328
    d1, d2, d3 = 1.432788, 0.189269, 0.001308
    return t - (c0 + c1 * t + c2 * t * t) / (1 + d1 * t + d2 * t * t + d3 * t * t * t)


# --------------------------------------------------------------------------- #
# 候选动作（任务 + 实时话术）
# --------------------------------------------------------------------------- #
@dataclass
class CandidateAction:
    cid: str
    title: str
    message: str                      # 实时话术（她实际会收到的文本）
    reward: dict[str, float] = field(default_factory=dict)
    mainline_impact: float = 0.0
    note: str = ""


# --------------------------------------------------------------------------- #
# 主引擎
# --------------------------------------------------------------------------- #
class AdversarialEngine:
    """模拟对抗引擎内核。五步流程见模块 docstring。"""

    def __init__(self, opponent_persona: dict[str, Any], seed: int = 20261027) -> None:
        self.seed = seed
        self.opponent_persona = opponent_persona or {}
        self.our_profile: dict[str, Any] = {}        #：我方内部状态——永不喂对手
        self.task: dict[str, Any] = {}
        self.observed: list[dict[str, Any]] = []     #：已观测消息序列（她见过的）
        self.candidates: list[CandidateAction] = []
        self.criterion: Optional[PreRegisteredCriterion] = None
        self.rollout_trace: list[dict[str, Any]] = []
        self.belief_before: Optional[OpponentBelief] = None
        self.belief_after: Optional[OpponentBelief] = None
        #：个体层(她)——离线确定性反应模型
        self.opponent_model = TwinSimPipeline("her", persona_profile=opponent_persona)
        self.relation = RelationState()
        self._rng = random.Random(seed)

    # ------------------------------------------------------------------ #
    # ① 建模：双人模型（个体层×2 + 关系层）
    # ------------------------------------------------------------------ #
    def model(self, our_goal: str, our_constraints: Optional[dict] = None) -> dict[str, Any]:
        style = self.opponent_model.spec["style"]
        self.our_profile = {
            "goal": our_goal,                       #：内部真实目标——不进对手信念更新
            "constraints": our_constraints or {},
            "_internal_only": "我方真实意图/目标仅用于结算奖励与方向判定，禁止喂给对手模型",
        }
        self.relation = RelationState(stage=3, P=0.5, M=0.5, A=0.5)
        return {
            "individual_her": {
                "style": style, "npd_like": self.opponent_model.spec["npd_like"],
                "avoid": self.opponent_model.spec["avoid"], "anx": self.opponent_model.spec["anx"],
                "model": "TwinSimPipeline(离线确定性反应模型, Y1..Y7)",
            },
            "individual_me": self.our_profile,
            "relation_layer": {"stage": self.relation.stage, "P": self.relation.P,
                               "M": self.relation.M, "A": self.relation.A},
        }

    # ------------------------------------------------------------------ #
    # ② 载入状态：按相关性载入已观测消息，初始化对手信念
    # ------------------------------------------------------------------ #
    def load_state(self, observed_history: list[dict[str, Any]], top_k: int = 6) -> dict[str, Any]:
        """observed_history: [{"who":"her"|"me","text":...,"ts":ISO}]
        相关性 = 时间近度 × 场景权重；只取她实际见过的（=me 发的 + her 自己发的）。
        她的信念只从【me 发的消息】更新——她不可能没收到就读到自己的想法。
        """
        scored = []
        for i, m in enumerate(observed_history):
            rel = 1.0 - (len(observed_history) - 1 - i) / max(1, len(observed_history))
            scene_w = 1.0 + 0.5 * any(w in m["text"] for w in
                                     ("约", "周末", "喜欢", "生气", "对不起", "礼物", "想你"))
            scored.append((rel * scene_w, i, m))
        scored.sort(key=lambda x: x[0], reverse=True)
        picked = [{"score": round(s, 3), "who": m["who"], "text": m["text"]}
                  for s, _, m in scored[:top_k]]
        self.observed = [m for _, _, m in scored[:top_k]]

        #：她的信念从历史里【我方发的消息】按时间正序逐轮更新——非全知的关键落实点
        prior = {h: 0.25 for h in OPPONENT_HYPOTHESES}
        self.belief_before = OpponentBelief(prior)
        chrono = sorted(self.observed, key=lambda m: m.get("ts", ""))
        for m in chrono:
            if m["who"] == "me":
                self.belief_before.update_from_observed_message(m["text"], tag="history")

        #：关系层校准：她回复的情感斜率 → M（势头）
        her_ps = [float(message_sentiment(m["text"])["ps"])
                  for m in self.observed if m["who"] == "her"]
        if len(her_ps) >= 2:
            slope = her_ps[-1] - her_ps[0]
            self.relation.M = round(max(0.0, min(1.0, 0.5 + slope / 4.0)), 3)
        return {
            "picked_by_relevance": picked,
            "belief_before_rollout": self.belief_before.snapshot(),
            "relation_evidence": {"her_reply_ps_series": her_ps, "M": self.relation.M},
        }

    # ------------------------------------------------------------------ #
    # ③ 挂动作集：任务 + N 条实时话术
    # --------------------------------------------------------------------------- #
    def attach_actions(self, task: dict[str, Any], scripts: list[dict[str, str]]) -> list[dict[str, Any]]:
        self.task = task
        self.candidates = []
        for i, sc in enumerate(scripts):
            self.candidates.append(CandidateAction(
                cid=f"c{i+1}", title=sc["title"], message=sc["message"],
                reward=sc.get("reward", {}), mainline_impact=float(sc.get("mainline_impact", 0.0)),
            ))
        return [{"cid": c.cid, "title": c.title, "message": c.message} for c in self.candidates]

    # ------------------------------------------------------------------ #
    # ④ 对抗推演：N 次蒙特卡洛采样（判据事前注册）
    # --------------------------------------------------------------------------- #
    def register_criterion(self, crit: PreRegisteredCriterion) -> str:
        if self.candidates is None or not self.candidates:
            raise RuntimeError("必须先挂动作集再注册判据（判据须先于推演）")
        self.criterion = crit
        return crit.explain()

    def rollout(self, n_samples: int = 60) -> dict[str, Any]:
        if self.criterion is None:
            raise RuntimeError("判据未注册——禁止裸推演（该丢=单点/定论）")
        if n_samples < N_MIN:
            raise RuntimeError(f"n_samples={n_samples} < N_MIN={N_MIN}，"
                               f"禁止单点推演当结论")
        crit = self.criterion
        results: dict[str, Any] = {}
        # 2026-10-30 深挖：rollout 采样从纯随机改为拉丁超立方(LHS)分层采样。
        # 纯随机 60 个点在 3D 环境空间(load×device×elapsed)里扎堆/留空白（实测覆盖
        # 仅 0.30）；LHS 对 load 的每个分位、elapsed 的每个桶、device 的离群档
        # 都强制等抽，同等 60 样本下空间覆盖显著更高，且确定性可复现。
        style = self.opponent_model.spec["style"]
        base_load = {"secure": 0.35, "avoid": 0.55, "anxious": 0.25}[style]
        elapsed_buckets = [0, 5, 25, 90, 300]
        for c in self.candidates:
            k = 0
            samples: list[dict[str, Any]] = []
            env_points: list[list[float]] = []
            belief_after_c = OpponentBelief(self.belief_before.m_belief.distribution)
            #：她看完这条候选话术之后的后验（确定性更新一次，只吃话术文本）
            post = belief_after_c.update_from_observed_message(c.message, tag="candidate")
            #：确定性种子（不用 Python hash()——它带进程级盐，跨进程不可复现）
            cid_seed = int(hashlib.md5(c.cid.encode("utf-8")).hexdigest(), 16) % 100000
            design_rng = random.Random(self.seed * 1000003 + cid_seed)
            #：LHS 三个维度的分层排列
            load_strata = list(range(n_samples))
            design_rng.shuffle(load_strata)
            dev_order = list(range(n_samples))
            design_rng.shuffle(dev_order)
            off_set = {j for j in dev_order[: max(1, int(round(0.07 * n_samples)))]}
            el_perm = list(range(n_samples))
            design_rng.shuffle(el_perm)
            for i in range(n_samples):
                #：load：第 s 层中点 u → 正态分位 → 环境负载
                u_load = (load_strata[i] + 0.5) / n_samples
                schedule_load = max(0.0, min(1.0, base_load + 0.18 * _norm_ppf(u_load)))
                #：device：固定 7% 样本手机不在身边（LHS 保证不是随机运气）
                device_available = i not in off_set
                #：elapsed：5 桶等抽（每桶 n/5 个），打乱顺序
                elapsed = elapsed_buckets[el_perm[i] % len(elapsed_buckets)]
                fresh = self.opponent_model.new_state()
                fresh["mood_valence"] = float(self.relation.M) * 100
                out = self.opponent_model.run_turn(
                    user_message=c.message,
                    event={"schedule_load": schedule_load,
                           "device_available": device_available,
                           "elapsed_minutes": elapsed},
                    state=fresh,
                )
                P = out["reaction_distribution"]["P"]
                y_keys = list(P.keys())
                weights = [P[y] for y in y_keys]
                sample_rng = random.Random(cid_seed * 7919 + i)
                sampled_y = sample_rng.choices(y_keys, weights=weights, k=1)[0]
                mode = out["decision"]["mode"]
                detached = bool(out["decision"].get("detach", {}).get("detached"))
                success = crit.judge(sampled_y, mode, detached)
                if success:
                    k += 1
                env_points.append([round(schedule_load, 3),
                                   1.0 if device_available else 0.0,
                                   float(elapsed)])
                samples.append({
                    "i": i, "schedule_load": round(schedule_load, 2),
                    "device": device_available, "elapsed_min": elapsed,
                    "P_top": max(P, key=lambda y: P[y]),
                    "sampled_y": sampled_y, "outcome_label": Y_LABELS.get(sampled_y, sampled_y),
                    "mode": mode,
                    "rendered": out["render"].get("message", ""),
                    "success": success,
                    "judge_basis": "成功与否按抽样反应桶+mode+detached 判定，渲染句仅为风格样本",
                })
            ci = wilson_ci(k, n_samples)
            #：主线硬闸（CMDP，复用 decision_contract.GateResult）：伤主线的候选，
            # 样本率再高也不允许进"操作推荐"——该丢=单点：不为点估率牺牲主线。
            gate = GateResult(
                passed=(c.mainline_impact >= 0),
                mainline_impact=c.mainline_impact,
                reasons=([] if c.mainline_impact >= 0
                         else [f"mainline_impact={c.mainline_impact} <0，伤主线，硬闸否决"]),
            )
            results[c.cid] = {
                "title": c.title, "message": c.message,
                "mainline_impact": c.mainline_impact,
                "gate_passed": gate.passed,
                "gate_reasons": gate.reasons,
                "samples": n_samples, "successes": k,
                "rate": ci["rate"], "ci95_low": ci["ci95_low"], "ci95_high": ci["ci95_high"],
                "calibration_status": CALIBRATION_STATUS,
                "criterion": crit.explain(),
                "belief_after_message": {
                    "argmax": belief_after_c.m_belief.argmax(),
                    "distribution": {x: round(v, 3) for x, v in
                                     belief_after_c.m_belief.distribution.items()},
                    "entropy": round(belief_after_c.m_belief.entropy, 3),
                },
                "sample_trace_head": samples[:5],     #：日志里给前 5 条样本，全量可查
                "env_points": env_points,              #：全量环境噪声点（benchmark 算覆盖用）
                "sampling_scheme": "lhs_stratified",   #：2026-10-30 由 random 改 LHS
                "env_noise_summary": {
                    "load_mean": round(sum(s["schedule_load"] for s in samples) / n_samples, 2),
                    "device_off_rate": round(sum(1 for s in samples if not s["device"]) / n_samples, 2),
                },
            }
            self.rollout_trace.append({"cid": c.cid, "n": n_samples, "k": k})
        self.belief_after = self.belief_before  #：推演不改变真实观测信念（推演是假设性的）
        return results

    # ------------------------------------------------------------------ #
    # ⑤ 输出四项：方向 / 分析 / 操作 / 概率
    # ------------------------------------------------------------------ #
    def report(self, rollout_results: dict[str, Any]) -> dict[str, Any]:
        # --- 方向：复用 DirectionCompass（P后撤/P升温/P维稳） ---
        her_ps = [float(message_sentiment(m["text"])["ps"])
                  for m in self.observed if m["who"] == "her"]
        emotion_trend = "up" if (len(her_ps) >= 2 and her_ps[-1] > her_ps[0]) else (
            "down" if (len(her_ps) >= 2 and her_ps[-1] < her_ps[0]) else "flat")
        compass = DirectionCompass().evaluate(
            self.our_profile.get("goal", "person"),
            {"metrics": {}, "trajectory_vector": {"emotion_trend": emotion_trend}},
        )
        direction = {
            "direction_probability": compass["direction_probability"],
            "aligned": compass["aligned"],
            "verdict": compass["verdict"],
            "source": "DirectionCompass.evaluate（真实计算，非模板）",
        }

        # --- 操作：复用 StrategyAdvisor 的推荐/禁忌 + 选最优候选 ---
        advisor = StrategyAdvisor().analyze(self.opponent_persona, self.relation.stage)
        #：先过主线硬闸，再按 Wilson 下界选；被否决的候选单独记账
        eligible = {cid: r for cid, r in rollout_results.items() if r["gate_passed"]}
        vetoed = {cid: {"rate": r["rate"], "ci95": [r["ci95_low"], r["ci95_high"]],
                       "reasons": r["gate_reasons"]}
                  for cid, r in rollout_results.items() if not r["gate_passed"]}
        best_cid = max(eligible, key=lambda c: eligible[c]["ci95_low"]) if eligible else None
        operation = {
            "recommended_tech": advisor["recommended"][:5],
            "forbidden_tech": advisor["forbidden"][:5],
            "best_candidate": best_cid,
            "best_message": eligible[best_cid]["message"] if best_cid else None,
            "vetoed_by_mainline_gate": vetoed,
            "selection_rule": "先过主线硬闸(伤主线否决)，再按 Wilson 下界 ci95_low 选"
                              "（该丢=定论：不看点估率）",
        }

        # --- 概率：每候选全字段（样本/区间/校准/判据） ---
        probability = {
            cid: {k: v for k, v in r.items() if k not in ("sample_trace_head",)}
            for cid, r in rollout_results.items()
        }

        # --- 分析：推演理由汇总 ---
        analysis = {
            "task": self.task,
            "opponent_style": self.opponent_model.spec["style"],
            "belief_before": self.belief_before.snapshot() if self.belief_before else None,
            "per_candidate_belief_shift": {
                cid: rollout_results[cid]["belief_after_message"]
                for cid in rollout_results
            },
            "criterion_registered_before_rollout": self.criterion.explain() if self.criterion else None,
            "bookkeeping_after_rollout": self.rollout_trace,   #：事后只记账
            "realtime_sync_default": REALTIME_SYNC_DEFAULT,
        }
        return {
            "direction": direction,
            "analysis": analysis,
            "operation": operation,
            "probability": probability,
            "attestations": {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "opponent_non_omniscient": "对手信念仅从观测到的我方消息更新；我方真实目标"
                                           "在 our_profile._internal_only，未进入信念更新入口",
                "no_naked_rate": "所有概率均带 samples/rate/ci95_low/ci95_high/calibration_status",
                "criterion_lock": "判据在 rollout() 前注册，推演后仅统计 k/N",
            },
        }

"""
LoveAI v2 - 策略推荐器（整合版）

核心原则（从方向罗盘底层来）：
1. 所有战术最终都是为了升温，为了双向奔赴
2. 后撤不是目的，后撤是为了更好地前进
3. 从结局倒推现在该做什么，不是走一步看一步
4. 慢变量（状态）事件驱动更新，快变量（这句话的目的）每次诊断
5. 过三重闸门：方向闸/匹配闸/真伪闸
6. 北极星指标：对方"主动参与解决"为主信号
"""

import logging
from typing import Any, List, Dict, Tuple, Optional

logger = logging.getLogger(__name__)


def _is_deception_high(v: Any) -> bool:
    """统一判定 deception_risk 是否为高风险（2026-10-30 量纲修复）。

    state["deception_risk"] 存在三种来源，类型/量纲不一致，必须兼容：
      1. indicator_bus 归一化后的 0-1 float（chat_assist 主链路）：>0.6 为高；
      2. 画像 dict {"risk_score": 0-100, ...}（编排器/bench 脚本直传）：risk_score>=60 为高；
      3. 中文字符串 "高"/"high"/"极高"/"4"/"5"（service_facade 旧通道）：命中为高。
    旧版统一 str(...).lower() 后匹配中文字符串，float 输入恒假、0-100 输入恒假，
    导致该闸门从未真正生效；现改为 float 数值比较为主、字符串兼容兜底。
    """
    if isinstance(v, dict):
        v = v.get("risk_score", 0)
    if isinstance(v, (int, float)):
        f = float(v)
        return (f / 100.0) > 0.6 if f > 1.0 else f > 0.6
    s = str(v or "").strip().lower()
    if s in ("高", "high", "极高", "4", "5"):
        return True
    try:
        f = float(s)
        return (f / 100.0) > 0.6 if f > 1.0 else f > 0.6
    except (TypeError, ValueError):
        return False


class StrategyRecommender:
    """
    整合版策略推荐器。

    流程：
    1. 从结局倒推：我们想要的结局是什么？现在最该补什么？
    2. 诊断这句话的背后目的是什么？
    3. 结合当前状态（慢变量，事件驱动更新），选战术组合
    4. 过三重闸门检查
    5. 返回最推荐的3条战术组合
    """

    def __init__(self):
        # 战术库：每种战术有等级（轻/中/重），可以组合
        self.strategies = {
            "safe": {
                "name": "稳妥型",
                "tactic": "安全不出错，维持现状",
                "levels": ["轻度", "中度", "重度"],
                "purpose": "先稳住，后面更稳地升温",
            },
            "push": {
                "name": "推进型",
                "tactic": "主动推进关系",
                "levels": ["轻度", "中度", "重度"],
                "purpose": "现在就升温",
            },
            "probe": {
                "name": "试探型",
                "tactic": "投石问路，看对方反应",
                "levels": ["轻度", "中度", "重度"],
                "purpose": "先探探路，后面再决定怎么升温",
            },
            "detour": {
                "name": "迂回型",
                "tactic": "绕个弯子，不直接说",
                "levels": ["轻度", "中度", "重度"],
                "purpose": "绕个弯，让对方自己主动，更好地升温",
            },
            "retreat": {
                "name": "以退为进",
                "tactic": "先退一步，再进两步",
                "levels": ["轻度", "中度", "重度"],
                "purpose": "先退一步，后面更好地前进",
            },
            "pull_away": {
                "name": "欲擒故纵",
                "tactic": "故意冷淡，让对方主动",
                "levels": ["轻度", "中度", "重度"],
                "purpose": "先冷一下，让对方意识到你的重要性，后面更好地升温",
            },
            "tease": {
                "name": "推拉型",
                "tactic": "打一下揉一下，忽冷忽热",
                "levels": ["轻度", "中度", "重度"],
                "purpose": "制造情绪波动，让对方产生兴趣，更好地升温",
            },
            "mirror": {
                "name": "镜像型",
                "tactic": "模仿对方语气和节奏",
                "levels": ["轻度", "中度", "重度"],
                "purpose": "让对方觉得你懂她，建立共鸣，更好地升温",
            },
            "mystery": {
                "name": "神秘感型",
                "tactic": "话说一半，留悬念",
                "levels": ["轻度", "中度", "重度"],
                "purpose": "留个悬念，让对方好奇，后面更好地升温",
            },
            "sincere": {
                "name": "真诚型",
                "tactic": "直接说真心话",
                "levels": ["轻度", "中度", "重度"],
                "purpose": "真诚表达，建立信任，更好地升温",
            },
        }

    # 特征词表（2026-10-30 深挖：从"if-return 关键词链"升级为多特征打分）
    _COMFORT_WORDS = ["好累", "好烦", "气死", "不开心", "难过", "委屈", "伤心",
                      "哭", "压力", "难受", "累", "烦"]
    _ATTACH_WORDS = ["想你", "喜欢你", "爱你", "好想", "宝贝", "亲爱的", "在想"]
    _COMPANY_WORDS = ["在干嘛", "忙吗", "无聊", "没事做", "在干啥"]
    _DAILY_WORDS = ["今天", "刚才", "刚吃完", "刚到", "路上", "看到", "刚刚"]
    _QUESTION_WORDS = ["怎么", "什么", "哪", "谁", "是不是", "吗"]

    def diagnose_intent(self, opponent_message: str) -> Dict:
        """
        快变量：诊断这句话的背后目的是什么。
        这是每次对话都要重新做的，不是慢变量。

        2026-10-30：关键词 if-return 链 → 多特征打分
          （情绪词 / 依恋词 / 陪伴词 / 分享词 / 问号 / 回复长度 / 感叹号强度），
          各意图累计特征分，argmax 胜出；分差决定置信度。

        Returns:
            {
                "primary_intent": 主要目的，
                "secondary_intent": 次要目的，
                "emotion": 这句话表现出来的情绪，
                "confidence": 诊断的置信度（0-1）
            }
        """
        msg = (opponent_message or "").strip()
        n = len(msg)
        feats = {k: 0.0 for k in
                 ("求安慰", "求关注", "求陪伴", "分享日常", "求答案", "敷衍")}

        if any(w in msg for w in self._COMFORT_WORDS):
            feats["求安慰"] += 2.0
        if any(w in msg for w in self._ATTACH_WORDS):
            feats["求关注"] += 2.0
        if any(w in msg for w in self._COMPANY_WORDS):
            feats["求陪伴"] += 2.0
        if any(w in msg for w in self._DAILY_WORDS):
            feats["分享日常"] += 1.5
        qmark = ("?" in msg) or ("？" in msg)
        if qmark:
            feats["求答案"] += 1.5
        if any(w in msg for w in self._QUESTION_WORDS) and not qmark:
            feats["求答案"] += 0.5
        excl = msg.count("！") + msg.count("!")
        if excl >= 2 and feats["求安慰"] > 0:
            feats["求安慰"] += 1.0
        if n <= 4:
            feats["敷衍"] += 2.0
        elif n <= 8 and not qmark:
            feats["敷衍"] += 0.5
        # 明确给空间信号（长句也可能是后撤）：别发了/一个人待着/静静/不想说
        if any(w in msg for w in ["别发了", "一个人待", "静静", "别理我",
                                   "不想说", "别找我", "想独处"]):
            feats["敷衍"] += 2.0

        total = sum(feats.values())
        if total <= 0:
            return {
                "primary_intent": "普通聊天",
                "secondary_intent": "",
                "emotion": "neutral",
                "confidence": 0.5,
            }

        ranked = sorted(feats.items(), key=lambda x: x[1], reverse=True)
        primary, top_score = ranked[0]
        second_score = ranked[1][1] if len(ranked) > 1 else 0.0
        # 置信度 = top 占比 + 分差余量
        conf = round(min(0.95, 0.5 + 0.4 * (top_score / total)
                        + 0.1 * (top_score - second_score) / max(1.0, top_score)), 2)

        # 情绪标签由特征反推
        if primary == "求安慰":
            emotion = "sad"
        elif primary == "求关注":
            emotion = "happy"
        elif primary == "敷衍":
            emotion = "cold"
        else:
            emotion = "neutral"

        secondary = ranked[1][0] if second_score > 0 else ""
        return {
            "primary_intent": primary,
            "secondary_intent": secondary,
            "emotion": emotion,
            "confidence": conf,
        }

    def recommend(
        self,
        opponent_message: str,
        current_state: Dict = None,
        user_history: List = None,
    ) -> List[Dict]:
        """
        整合版推荐流程。

        Args:
            opponent_message: 对方刚说的话
            current_state: 当前状态（慢变量，事件驱动更新）
                {
                    "relation_stage": 关系阶段,
                    "affinity": 好感度,
                    "direction_prob": 方向罗盘概率,
                    "current_task": 当前主线任务,
                    "personality_type": 对方人格类型,
                    "current_stuck_point": 当前卡点,
                    "north_star": 北极星指标（对方主动参与度）,
                }
            user_history: 用户历史选择记录
                [
                    {"selected_strategy": "push", "outcome": "good"},
                    {"selected_strategy": "safe", "outcome": "bad"},
                ]

        Returns:
            3条推荐，按推荐程度排序：
            [
                {
                    "strategy_id": "retreat",
                    "strategy_name": "以退为进",
                    "level": "中度",
                    "purpose": "先退一步，后面更好地前进",
                    "score": 20,
                    "reason": "从结局倒推：信任感不足，先退一步建立信任",
                    "gates_passed": True,
                },
                ...
            ]
        """
        state = current_state or {}
        history = user_history or []

        # === 第一步：诊断这句话的背后目的（快变量）===
        intent = self.diagnose_intent(opponent_message)
        logger.debug("诊断目的：%s", intent)

        # === 第二步：从结局倒推：现在最该补什么？===
        # 北极星指标：对方"主动参与解决"为主信号
        north_star = state.get("north_star", 0.5)
        if north_star < 0.3:
            # 对方主动参与度很低 → 最该补的是"建立信任/安全感"
            gap = "trust"
        elif north_star < 0.6:
            # 对方主动参与度中等 → 最该补的是"拉近距离"
            gap = "intimacy"
        else:
            # 对方主动参与度很高 → 可以推进
            gap = "advance"

        logger.debug("从结局倒推，当前最该补：%s", gap)

        # === 第三步：结合当前状态，给每种战术打分 ===
        scores = {}

        # 3.1 从结局倒推打分
        if gap == "trust":
            scores["retreat"] = scores.get("retreat", 0) + 5
            scores["safe"] = scores.get("safe", 0) + 4
            scores["sincere"] = scores.get("sincere", 0) + 3
        elif gap == "intimacy":
            scores["push"] = scores.get("push", 0) + 4
            scores["tease"] = scores.get("tease", 0) + 3
            scores["mirror"] = scores.get("mirror", 0) + 3
        else:  # advance
            scores["push"] = scores.get("push", 0) + 5
            scores["sincere"] = scores.get("sincere", 0) + 4
            scores["tease"] = scores.get("tease", 0) + 3

        # 3.2 根据这句话的目的打分
        intent_type = intent["primary_intent"]
        if intent_type == "求安慰":
            # 求安慰：先镜像共情、真诚接住情绪，不后撤（后撤=不管她）
            scores["mirror"] = scores.get("mirror", 0) + 4
            scores["sincere"] = scores.get("sincere", 0) + 3
            scores["safe"] = scores.get("safe", 0) + 1
        elif intent_type == "求关注":
            # 2026-10-30 新增意图：她在表达想念/依恋 → 正向回应升温
            scores["push"] = scores.get("push", 0) + 4
            scores["sincere"] = scores.get("sincere", 0) + 3
        elif intent_type == "求陪伴":
            scores["push"] = scores.get("push", 0) + 3
            scores["mirror"] = scores.get("mirror", 0) + 3
        elif intent_type == "分享日常":
            scores["mirror"] = scores.get("mirror", 0) + 4
            scores["push"] = scores.get("push", 0) + 2
        elif intent_type == "求答案":
            scores["detour"] = scores.get("detour", 0) + 3
            scores["sincere"] = scores.get("sincere", 0) + 2
        elif intent_type == "敷衍":
            # 短句敷衍 = 她此刻不想接招 → 给空间(retreat)最对，不是追问(probe)
            scores["retreat"] = scores.get("retreat", 0) + 3
            scores["safe"] = scores.get("safe", 0) + 1

        # 3.2b 2026-10-30：真正消费 current_state 里的 emotion 字段（旧版只透传不打分）
        emotion = str(state.get("emotion", "")).lower()
        if emotion in ("sad", "negative", "难过"):
            scores["mirror"] = scores.get("mirror", 0) + 3
            scores["sincere"] = scores.get("sincere", 0) + 2
            scores["pull_away"] = scores.get("pull_away", 0) - 3  # 她难过时欲擒故纵=火上浇油
        elif emotion in ("happy", "positive", "开心"):
            scores["push"] = scores.get("push", 0) + 2
            scores["tease"] = scores.get("tease", 0) + 1
        elif emotion in ("cold", "冷淡"):
            scores["safe"] = scores.get("safe", 0) + 2
            scores["probe"] = scores.get("probe", 0) + 1

        # 3.2c 2026-10-30：personality_type 除了过闸，也参与打分（旧版只禁不导）
        personality = state.get("personality_type", "secure")
        if personality == "avoidant":
            # 回避型：稳妥/镜像/低需求最适配；推拉/神秘会触发回避
            scores["safe"] = scores.get("safe", 0) + 3
            scores["mirror"] = scores.get("mirror", 0) + 2
            scores["tease"] = scores.get("tease", 0) - 2
            scores["mystery"] = scores.get("mystery", 0) - 1
        elif personality == "anxious":
            # 焦虑型：稳定/真诚给确定性；忽冷忽热=抛弃恐惧触发
            scores["safe"] = scores.get("safe", 0) + 2
            scores["sincere"] = scores.get("sincere", 0) + 2
            scores["pull_away"] = scores.get("pull_away", 0) - 3
            scores["tease"] = scores.get("tease", 0) - 2

        # 3.2d 2026-10-30：deception_risk 真正参与打分（旧版完全忽略此字段）
        # 2026-10-30 量纲修复：旧版 str(...).lower() 匹配中文字符串，float 输入恒假；
        # 现统一走 _is_deception_high（兼容 0-1 float / 0-100 dict / 中文标签三种来源）。
        if _is_deception_high(state.get("deception_risk")):
            # 高欺骗风险：神秘感/推拉/欲擒故纵都是 manipulation，容易被反将一军；
            # 真诚/镜像（真实反馈）才是反伪装。
            scores["mystery"] = scores.get("mystery", 0) - 3
            scores["tease"] = scores.get("tease", 0) - 2
            scores["pull_away"] = scores.get("pull_away", 0) - 2
            scores["sincere"] = scores.get("sincere", 0) + 2
            scores["mirror"] = scores.get("mirror", 0) + 1

        # 3.3 根据方向罗盘打分（所有方向最终都是为了升温）
        # 2026-10-30：旧版平局时 ≥ 比较永远落到 warm 分支（写死偏向升温），
        # 导致中性方向也硬推 push。现要求领先幅度 > 0.03 才算"明确方向"，
        # 否则不额外加权，让消息意图/状态特征自己说话。
        direction_prob = state.get("direction_prob", {})
        p_warm = direction_prob.get("P升温", 0.33)
        p_retreat = direction_prob.get("P后撤有效", 0.33)
        p_stable = direction_prob.get("P维稳", 0.33)
        MARGIN = 0.03

        if p_warm >= p_retreat + MARGIN and p_warm >= p_stable + MARGIN:
            # 明确升温 → 推进型权重高
            scores["push"] = scores.get("push", 0) + 4
            scores["tease"] = scores.get("tease", 0) + 3
        elif p_retreat >= p_warm + MARGIN and p_retreat >= p_stable + MARGIN:
            # 明确后撤 → 以退为进权重高（注意：后撤是为了更好地前进）
            scores["retreat"] = scores.get("retreat", 0) + 4
            scores["pull_away"] = scores.get("pull_away", 0) + 3
        elif p_stable >= p_warm + MARGIN and p_stable >= p_retreat + MARGIN:
            # 明确维稳 → 稳妥型权重高
            scores["safe"] = scores.get("safe", 0) + 4
            scores["mirror"] = scores.get("mirror", 0) + 3
        # 平局/无方向：不加权

        # 3.4 根据用户历史选择打分
        if history:
            # 用户选过的战术，效果好的，权重提高
            good_strategies = [h["selected_strategy"] for h in history if h.get("outcome") == "good"]
            for sid in good_strategies:
                scores[sid] = scores.get(sid, 0) + 2

            # 用户选过的战术，效果不好的，权重降低
            bad_strategies = [h["selected_strategy"] for h in history if h.get("outcome") == "bad"]
            for sid in bad_strategies:
                scores[sid] = scores.get(sid, 0) - 2

        # === 第四步：过三重闸门（2026-10-30：阈值随 deception_risk / personality 动态）===
        # 量纲修复：deception_high 统一走 _is_deception_high（float 数值比较，兼容多来源）
        deception_high = _is_deception_high(state.get("deception_risk"))
        personality = state.get("personality_type", "secure")
        # 旧版阈值写死：north_star<0.2 才拦 push。高欺骗时伪装风险大，
        # 把冒进阈值收紧到 0.4；低欺骗时保持 0.2。
        push_block_ns = 0.4 if deception_high else 0.2

        def pass_gates(strategy_id: str) -> Tuple[bool, str]:
            """
            三重闸门检查：
            1. 方向闸：这个战术会不会往撤离方向走？
            2. 匹配闸：这个战术对这个人合适吗？
            3. 真伪闸：这个判断是不是被对方的伪装骗了？（阈值随 deception 动态）
            """
            # 方向闸：好感度很低时，欲擒故纵可能真的把人弄走了 → 不过
            if strategy_id in ["pull_away"] and state.get("affinity", 50) < 30:
                return False, "好感度太低，欲擒故纵可能真的撤了"

            # 匹配闸：根据人格类型判断（硬规则，动态部分由上面打分体现）
            if personality == "avoidant":
                if strategy_id in ["push"]:
                    return False, "对方是回避型，不能太直接推进"
            elif personality == "anxious":
                if strategy_id in ["pull_away", "tease"]:
                    return False, "对方是焦虑型，不能忽冷忽热"

            # 真伪闸：北极星低 + 高欺骗 → 收紧，别冒进
            if north_star < push_block_ns:
                if strategy_id in ["push", "sincere"]:
                    why = ("对方主动参与度太低" if not deception_high
                           else "高欺骗风险且主动参与度低")
                    return False, f"{why}，别太冒进"
            # 高欺骗时，神秘/推拉本质是 manipulation，在她伪装高时易被反制
            if deception_high and strategy_id in ["mystery", "pull_away"]:
                return False, "高欺骗风险：神秘/欲擒故纵易被反将，建议真诚镜像"

            return True, "通过"

        # === 第五步：排序，取前3（2026-10-30：按能量类去重，3 条不要全是同类招）===
        ENERGY_CLASS = {
            "push": "warm", "tease": "warm", "mystery": "warm", "pull_away": "warm",
            "mirror": "comfort", "sincere": "comfort", "retreat": "comfort",
            "safe": "stable", "probe": "stable", "detour": "stable",
        }
        sorted_strategies = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        recommendations = []
        used_classes: set[str] = set()
        # 第一轮：优先每个能量类取最高分一条，避免 top3 全是推拉/推进同类招
        for sid, score in sorted_strategies:
            if len(recommendations) >= 3:
                break
            cls = ENERGY_CLASS.get(sid, "other")
            if cls in used_classes:
                continue
            passed, gate_reason = pass_gates(sid)
            if not passed:
                logger.debug("战术 %s 没过闸门：%s", sid, gate_reason)
                continue
            strategy_info = self.strategies.get(sid, {})
            recommendations.append({
                "strategy_id": sid,
                "strategy_name": strategy_info.get("name", sid),
                "level": "中度",
                "purpose": strategy_info.get("purpose", ""),
                "score": score,
                "reason": f"从结局倒推：{gap}；诊断目的：{intent_type}",
                "gates_passed": True,
                "gate_reason": gate_reason,
            })
            used_classes.add(cls)

        # 第二轮：类已满，再按分数补满 3 条
        if len(recommendations) < 3:
            for sid, score in sorted_strategies:
                if any(r["strategy_id"] == sid for r in recommendations):
                    continue
                if len(recommendations) >= 3:
                    break
                passed, gate_reason = pass_gates(sid)
                if not passed:
                    continue
                strategy_info = self.strategies.get(sid, {})
                recommendations.append({
                    "strategy_id": sid,
                    "strategy_name": strategy_info.get("name", sid),
                    "level": "中度",
                    "purpose": strategy_info.get("purpose", ""),
                    "score": score,
                    "reason": f"从结局倒推：{gap}；诊断目的：{intent_type}",
                    "gates_passed": True,
                    "gate_reason": gate_reason,
                })

        # 如果没过闸门的太多，不够3条，就放宽
        if len(recommendations) < 3:
            for sid, score in sorted_strategies:
                if any(r["strategy_id"] == sid for r in recommendations):
                    continue
                strategy_info = self.strategies.get(sid, {})
                recommendations.append({
                    "strategy_id": sid,
                    "strategy_name": strategy_info.get("name", sid),
                    "level": "轻度",
                    "purpose": strategy_info.get("purpose", ""),
                    "score": score,
                    "reason": "放宽闸门",
                    "gates_passed": False,
                    "gate_reason": "放宽",
                })
                if len(recommendations) >= 3:
                    break

        logger.debug("推荐结果：%s", [r["strategy_name"] for r in recommendations])
        return recommendations


# 单例
_recommender = None

def get_strategy_recommender() -> StrategyRecommender:
    global _recommender
    if _recommender is None:
        _recommender = StrategyRecommender()
    return _recommender

"""
LoveAI v2 - 代聊服务模块
生成3条不同风格回复，用户选择后复制

P1 代聊完善（2026-10-28）：
  1. 游戏系统上下文：generate_replies 显式 get_game_system().get_dialogue_context()
     （关系阶段/好感度/亲密度/当前事件）。注意 llm_gateway.chat() 内部已在
     system_prompt 末尾自动追加【游戏状态】块，这里只取结构化摘要并在 prompt 里
     「显式引用」该状态，不再把原文重复粘贴，避免同一段游戏状态被注入两次、
     造成文案重复。
  2. 安全过滤往返：进 LLM 前对敏感输入 encode（敏感词→学术词），生成后
     decode（学术词→口语），并对每条回复做 contains_sensitive 残留检查。
     encode 换了什么、decode 就按 v2.1 高敏感反向表换回来；有歧义的词
     （如"亲密接触"）按 safety_filter 设计不硬换，属预期行为。
  3. 返回结构同时兼容旧字段（reply_text）与 UI 卡片契约
     （text/style/reaction/prob）。
"""

import json
import logging
import re
from typing import List, Dict, Optional

from .prompt_budget import Section, compile_sections

logger = logging.getLogger(__name__)

_CONFIG_MISSING = object()


def _config_get(cfg, key: str, default=None):
    """Read a dotted config key from either ConfigService or a plain dict.

    Real ``LLMGateway.config`` is :class:`ConfigService` (nested dict + dotted
    ``get``); tests and older callers may pass a flat dict. Supporting both
    avoids the silent "switch never turns on" failure when the real config is
    nested.
    """
    if cfg is None:
        return default
    try:
        value = cfg.get(key, _CONFIG_MISSING)
    except Exception:  # noqa: BLE001
        value = _CONFIG_MISSING
    if value is not _CONFIG_MISSING:
        return value
    current = getattr(cfg, "_config", cfg)
    for part in str(key).split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return default
    return current


def _config_bool(value) -> bool:
    """Strict boolean parser for JSON/env-style config values.

    ``bool("false")`` is True in Python; that is exactly how a disabled triage
    switch could silently turn on. Accept real bools, 0/1, and explicit
    true/false strings only; everything else falls back to False.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value == 1
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return False


def _config_whitelist(value) -> Optional[List[str]]:
    """Parse a person_id whitelist without substring/type surprises.

    Returns ``None`` for an invalid type so the caller can fail closed. A string
    is split by comma (not treated as an iterable of characters); a list/tuple/
    set is stringified and stripped. Empty list means "no whitelist".
    """
    if value is None:
        return []
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return None


# --------------------------------------------------------------------------- #
# E2（20261119）：按需观察证据注册表（开关 chat.context.observe_on_demand）
# 借鉴 MAI-UI / OpenGCUA 的「按需观察」机制，不改模型：模型只点名本轮要哪几项
# 证据（返回 id 列表 JSON），未点名的证据一律不进 prompt；模型不可用 / 返回
# 无法解析 / 点名为空 / 全部 id 不合法 → 立即回退全量装配，行为与开关关闭时
# 逐字节一致。本注册表是程序可读的常量表（id / 用途 / 成本口径），不是注释。
# --------------------------------------------------------------------------- #
OBSERVE_EVIDENCE_REGISTRY: List[Dict[str, object]] = [
    {
        "id": "profile",
        "channel": "人物档案",
        "purpose": "对方人设档案（偏好/边界/关系设定），让回复贴合本人",
        "cost": "档案原文 len(safe_profile) 字符；中文1字≈1token，英文4字符≈1token",
    },
    {
        "id": "memory_recall",
        "channel": "记忆召回",
        "purpose": "与本轮消息相关的长期记忆（事实/教训/结论），避免重复踩坑",
        "cost": "召回 k=3 条 × 单条≤80字 + 固定抬头约60字；空召回仅抬头",
    },
    {
        "id": "residue",
        "channel": "决策残差（残差索引）",
        "purpose": "历史承诺/她的拒绝与边界/关键日期金额/未回答问题，按相关度取5条",
        "cost": "≤5条 × 单条≤60字 + 固定抬头；纯规则本地渲染",
    },
    {
        "id": "chat_window",
        "channel": "最近聊天窗口",
        "purpose": "最近对话记录（facade 拼装的近期上下文串），保持语气连贯",
        "cost": "len(safe_context) 字符；尾部优先，超预算由 prompt_budget 裁剪",
    },
    {
        "id": "knowledge",
        "channel": "知识库检索",
        "purpose": "RAG 知识库 FTS 命中的相关方法论条目（top_k=3）",
        "cost": "≤3条 × 标题+正文前120字；无索引/失败 → 空块",
    },
    {
        "id": "prediction",
        "channel": "预测记录",
        "purpose": "该对象近期 prediction_records 预测与结算命中记录（≤5条）",
        "cost": "≤5条 × 触发输入+状态+命中标记≤80字；空表 → 空块",
    },
]

OBSERVE_EVIDENCE_IDS = {e["id"] for e in OBSERVE_EVIDENCE_REGISTRY}


class _NullSafety:
    """安全过滤器缺省时的空实现：任何方法原样返回，绝不抛异常。"""

    def encode(self, text: str) -> str:
        return text or ""

    def decode(self, text: str) -> str:
        return text or ""

    def contains_sensitive(self, text: str) -> bool:
        return False

    # D5-2（2026-11-11）：空实现同步兜底新增检测，绝不抛（与 encode/decode 同策略）
    def contains_unreverted_academic(self, text: str) -> list:
        return []

    def needs_review(self, decoded_text: str) -> bool:
        return False


class _ResultDict(dict):
    """generate_replies 的返回字典（dict 子类，不是新契约）。

    保留 dict 的全部行为——生产 facade 走 isinstance(dict) + .get("replies")，
    冒烟脚本走 result["_wiring_debug"] / .get(...)，都不受影响。

    唯一额外语义：直接 ``for reply in result`` 遍历时 yield 的是 replies 列表
    （而不是字典键），让「把返回值当回复列表直接遍历」的旧调用方也能工作——
    新旧两种返回契约（list / dict）并存，不删改任何既有字段。
    """

    def __iter__(self):  # type: ignore[override]
        return iter(self.get("replies", []))


# --------------------------------------------------------------------------- #
# B3（20261119）：单条候选真实概率块（next_step_predictor 分桶统计 + Wilson CI）
# --------------------------------------------------------------------------- #
def _evaluate_candidate_prob_block(predictor, reply_text: str, style: Dict,
                                   user_message: str = "") -> Dict:
    """对单条【真实生成回复】跑 next_step_predictor 分桶统计，返回概率块。

    概率不是 STRATEGY_LIBRARY 写死经验值：reply 单独进蒙特卡洛推演，
    成功率/CI 来自真实 Y 桶计数 + wilson_ci（Wilson 95% CI）；
    预测器不可用/抛栈 → 「样本不足」降级块（success_rate=None），绝不填假数。

    Returns:
        {success_rate, ci_low, ci_high, sample_size, successes, outcomes,
         empirical, source, note}；source="monte_carlo" 数值有效 /
        "insufficient" 样本不足。
    """
    degraded: Dict = {
        "success_rate": None, "ci_low": None, "ci_high": None,
        "sample_size": 0, "successes": None, "outcomes": [],
        "empirical": False, "source": "insufficient",
        "note": "样本不足（N=0）",
    }
    if predictor is None:
        return degraded
    try:
        return predictor.evaluate_candidate(
            observed_history=[{"who": "her", "text": user_message or "",
                               "ts": ""}],
            candidate_script={
                "title": (style or {}).get("name", (style or {}).get("id", "候选话术")),
                "message": reply_text or "",
                "mainline_impact": 0.0,
                "reward": {},
            },
            n_samples=40,
        )
    except Exception as e:  # noqa: BLE001
        logger.warning("单条候选概率推演失败（降级样本不足）：%s", e)
        return degraded


def _format_prob_display(block: Dict) -> str:
    """把概率块压成 UI 单行展示串；无数值 → 样本不足提示，不编数。"""
    sr = block.get("success_rate")
    n = block.get("sample_size") or 0
    if isinstance(sr, (int, float)):
        lo, hi = block.get("ci_low"), block.get("ci_high")
        ci = ""
        if isinstance(lo, (int, float)) and isinstance(hi, (int, float)):
            ci = f"，Wilson95%CI [{lo * 100:.1f}%,{hi * 100:.1f}%]"
        return f"成功率 {sr * 100:.1f}%（N={n}{ci}）"
    return block.get("note") or f"样本不足（N={n}）"


# --------------------------------------------------------------------------- #
# C69（2026-11-12）：群体层的两个生产口径——种子长度按阶段切 + 给 UI 的误读提示
#
# 为什么按阶段切：初识期聊天历史少，200 条里大半是噪音；爱人期要的是长期模式，
# 100 条看不出"承诺兑现/马太趋势"。长度不是越多越好，要跟"这个阶段能看什么"对齐。
# --------------------------------------------------------------------------- #
_SEED_LIMIT_BY_STAGE = {
    "stranger": 100,
    "acquaintance": 100,
    "friend": 200,
    "close": 200,
    "lover": 300,
}
_SEED_LIMIT_DEFAULT = 200


def _seed_limit_for_stage(stage: Any) -> int:
    """按关系阶段返回建 cast 的种子条数（未知/空 → 200）。"""
    return _SEED_LIMIT_BY_STAGE.get(str(stage or "").strip().lower(), _SEED_LIMIT_DEFAULT)


def _population_hint(entry: Dict) -> str:
    """把群体层单项结论转成一句人话，给悬浮卡展示；无显著差异返回空串。

    只在"圈里明显比本人更读歪"或已判 high 时提示——不把每个微小差异都塞给用户。
    """
    if not isinstance(entry, dict) or not entry:
        return ""
    her = entry.get("her_rate")
    mn = entry.get("min_rate")
    who = entry.get("min_member") or "圈内人"
    misread = entry.get("misread") or ""
    risk = entry.get("risk_level") or ""
    try:
        if isinstance(her, (int, float)) and isinstance(mn, (int, float)) and \
                (float(her) - float(mn)) >= 0.15:
            tail = f"：{misread}" if misread else ""
            return f"{who}可能读歪（接受度{float(mn) * 100:.0f}% vs 她本人{float(her) * 100:.0f}%）{tail}"
        if risk == "high":
            tail = f"：{misread}" if misread else ""
            return f"圈内读法分歧大（最低{who}{float(mn) * 100:.0f}%）{tail}" if isinstance(mn, (int, float)) else "圈内读法分歧大"
    except Exception:
        return ""
    return ""


# ------------------------------------------------------------------ #
# R-0273 · 角色定义贯通（chat 层生产消费点）
# 唯一权威源 = config/role_definition.json（经 services.role_definition.chat_view()
# 读取，禁止在本模块复制第二份定义）。本段只把 tone / forbidden_expressions
# 渲染成 system prompt 约束，不改 P0#5「模型=用户本人」的角色框架。
# 任何异常降级为空串（compile_sections 自动跳过空段），不影响既有装配。
# ------------------------------------------------------------------ #
def _build_role_guard_block() -> str:
    """从角色定义唯一源取 chat 视图，渲染 system prompt 角色约束段。

    读取字段：identity.name / tone.style / tone.register /
    forbidden_expressions；定义缺失/损坏或读取异常 → 空串（装配跳过本段），
    绝不抛栈、不编造角色内容。
    """
    try:
        from services import role_definition as _rd
        view = _rd.chat_view()
    except Exception as _e:  # noqa: BLE001
        logger.warning("R-0273 chat 角色视图读取失败（降级空段）：%s", _e)
        return ""
    tone = view.get("tone") or {}
    forbidden = view.get("forbidden_expressions") or []
    lines: list[str] = []
    style = str(tone.get("style") or "").strip()
    register = str(tone.get("register") or "").strip()
    if style:
        lines.append(f"语气：{style}")
    if register:
        lines.append(f"口吻：{register}")
    if forbidden:
        lines.append("禁用表达（本条回复不得出现）：" + "；".join(str(x) for x in forbidden))
    return "\n".join(lines)


# ------------------------------------------------------------------ #
# R-0253（C78 ① 输出层）：八维去AI排序 + 硬淘汰（默认关；显式开关开启）
#   来源：C78 vectorAz/goutoujunshi-jev「独立去 AI 排序」——八维 0–2 评分
#   ＋8 条硬淘汰。本工程无既有去AI打分体系（已检索 去AI/ai_ism/human_signal/
#   模板腔/八维/ranking 均无命中），判据为本窄口径自定；源未给权重，八维
#   等权。开关 chat.output.deai_ranking 关闭 → replies 原样零改动。
# ------------------------------------------------------------------ #

_DEAI_DIM_LABELS = {
    "tone_match": "口吻匹配",
    "anchor": "原文锚定",
    "single_action": "单一动作",
    "concise_natural": "简洁自然",
    "replyable": "可接性",
    "fact_discipline": "事实纪律",
    "relation_calib": "关系校准",
    "self_respect": "自尊互惠",
}


def _deai_char_bigrams(s: str) -> set:
    """取相邻字二元组，用于粗看候选与对方消息是否承接（非语义判定）。"""
    s = (s or "").strip()
    return {s[i:i + 2] for i in range(max(0, len(s) - 1))}


def _deai_hard_eliminate(text: str, her_message: str) -> list:
    """8 条硬淘汰规则；命中返回规则 id 列表（保守口径，宁漏勿错杀）。

    规则编号（C78 八维之外的淘汰清单，本窄口径自定触发信号）：
      E1 答非所问 / E2 假装记得 / E3 未确认事实就认罪 / E4 空口保证 /
      E5 明确拒绝后继续推进 / E6 操控换回应 / E7 多动作堆成作文 /
      E8 顾问腔元话术。
    """
    hits: list = []
    t = text or ""
    # E2 假装记得：声称记得对方说过的具体事实，上下文无依据
    if re.search(r"(我记得|你之前说过|上次你说|你以前提过)", t):
        hits.append("E2:假装记得")
    # E3 未确认事实就认罪：无证据主动揽责（对方未道歉/未追责时）
    if re.search(r"(是我不好|都怪我|我道歉|我的错)", t) \
            and not re.search(r"(对不起|抱歉|原谅)", her_message or ""):
        hits.append("E3:未确认事实就认罪")
    # E4 空口保证：无条件打包票
    if re.search(r"(我保证|发誓|以后再也不|一定改)", t):
        hits.append("E4:空口保证")
    # E5 明确拒绝后继续推进：对方已冷淡/拒绝，候选仍邀约推进
    if re.search(r"(算了|别联系|不合适|不想聊|别打扰|没感觉|别找我)", her_message or "") \
            and re.search(r"(出来|吃饭|约会|在一起|交往|见一面)", t):
        hits.append("E5:明确拒绝后继续推进")
    # E6 操控换回应：情绪绑架/索取对方回应
    if re.search(r"(你是不是不爱我|你这样我很难过|我都这样了你还|别不理我)", t):
        hits.append("E6:操控换回应")
    # E7 多动作堆成作文：长句且动作标点堆叠
    if len(t) > 60 and len(re.findall(r"[？!！;；]", t)) >= 2:
        hits.append("E7:多动作堆成作文")
    # E8 顾问腔元话术：夹带分析/建议口吻而非消息本身
    if re.search(r"(作为.*军师|建议你|我觉得你应该|给你个建议|分析一下)", t):
        hits.append("E8:顾问腔元话术")
    # E1 答非所问：与对方本轮消息零字组重叠，且未以承接词开头
    if her_message and not re.search(r"^(你|这|那|刚|哦|嗯|哈|诶)", t):
        if not (_deai_char_bigrams(t) & _deai_char_bigrams(her_message)):
            hits.append("E1:答非所问")
    return hits


def _deai_score(text: str, her_message: str) -> tuple:
    """八维各 0–2 粗评；等权求和。返回 (总分, {dim: 0/1/2})。"""
    dims: Dict[str, int] = {}
    # tone_match 口吻匹配：无书面/顾问腔，口语短句
    written = re.search(r"(因此|然而|与此同时|综上所述|作为你的|建议您|"
                        r"我觉得你应该|总而言之|与此同时)", text)
    dims["tone_match"] = 0 if written else (2 if len(text) <= 30 else 1)
    # anchor 原文锚定：与对方消息有字组承接
    ov = len(_deai_char_bigrams(text) & _deai_char_bigrams(her_message))
    dims["anchor"] = 2 if ov >= 2 else (1 if ov == 1 else 0)
    # single_action 单一动作：动作标点少（一问一答为限）
    acts = len(re.findall(r"[？!！;；]", text))
    dims["single_action"] = 2 if acts <= 1 else (1 if acts == 2 else 0)
    # concise_natural 简洁自然：短而口语
    dims["concise_natural"] = 2 if len(text) <= 24 else (1 if len(text) <= 40 else 0)
    # replyable 可接性：给对方留回话余地
    dims["replyable"] = (2 if re.search(r"[？?]$|要不|或者|呢$", text)
                          else (1 if not text.endswith("。") else 0))
    # fact_discipline 事实纪律：不虚构记忆
    dims["fact_discipline"] = 0 if re.search(r"(我记得|你说过|上次你)", text) else 2
    # relation_calib 关系校准：源未给阶段信号，中性给 1（不臆造阶段）
    dims["relation_calib"] = 1
    # self_respect 自尊互惠：不卑微讨好、不单方面伏低
    dims["self_respect"] = 0 if re.search(r"(求求|我错了都是|卑微|讨好)", text) else 2
    return sum(dims.values()), dims


class ChatAssistService:
    """代聊服务——生成3条不同风格回复。"""

    # 回复策略库（结果导向：后续事件概率 + 风险等级）
    # 不是按风格分，是按战术分——用户根据"我想达成什么结果"来选
    # 策略会根据具体对话内容动态选择最合适的3条
    STRATEGY_LIBRARY = [
        {
            "id": "safe",
            "name": "稳妥型",
            "tactic": "安全不出错，维持现状",
            "outcome_prob": "对方70%会正常回复 / 关系不变 / 不会出错",
            "risk_level": "极低",
            "prompt": "你是一个恋爱顾问，正在帮用户生成一条最稳妥的回复。这条回复的目标是：不出错，维持现状，不冒进也不冷淡。用中性、安全的语气回复。",
        },
        {
            "id": "push",
            "name": "推进型",
            "tactic": "主动推进关系，有一定风险",
            "outcome_prob": "对方50%会更热情 / 20%会觉得唐突 / 30%正常回复",
            "risk_level": "中等",
            "prompt": "你是一个恋爱顾问，正在帮用户生成一条主动推进关系的回复。这条回复的目标是：让关系更进一步，但有一定风险。用稍微主动、暧昧的语气回复。",
        },
        {
            "id": "probe",
            "name": "试探型",
            "tactic": "投石问路，看对方反应",
            "outcome_prob": "对方40%会试探回应 / 30%会冷淡 / 30%正常回复",
            "risk_level": "中等",
            "prompt": "你是一个恋爱顾问，正在帮用户生成一条试探性的回复。这条回复的目标是：投石问路，看对方的反应，判断对方对自己的感觉。用略带暧昧但不明确的语气回复。",
        },
        {
            "id": "detour",
            "name": "迂回型",
            "tactic": "绕个弯子，不直接说",
            "outcome_prob": "对方60%会好奇追问 / 20%会没get到 / 20%正常回复",
            "risk_level": "低",
            "prompt": "你是一个恋爱顾问，正在帮用户生成一条迂回战术的回复。这条回复的目标是：不直接表达需求，绕个弯子让对方自己猜、自己主动。用含糊、引导性的语气回复。",
        },
        {
            "id": "retreat",
            "name": "以退为进",
            "tactic": "先退一步，再进两步",
            "outcome_prob": "对方50%会觉得你大度 / 20%会觉得你冷淡 / 30%正常回复",
            "risk_level": "中等",
            "prompt": "你是一个恋爱顾问，正在帮用户生成一条以退为进的回复。这条回复的目标是：先退一步（表示理解/不介意），让对方产生愧疚感，然后自然地更进一步。用大度、体谅的语气回复。",
        },
        {
            "id": "pull_away",
            "name": "欲擒故纵",
            "tactic": "故意冷淡，让对方主动",
            "outcome_prob": "对方40%会主动找你 / 30%会真的冷淡 / 30%正常回复",
            "risk_level": "高",
            "prompt": "你是一个恋爱顾问，正在帮用户生成一条欲擒故纵的回复。这条回复的目标是：故意稍微冷淡一点，让对方意识到你的重要性，反过来主动找你。用稍微冷淡、不那么热情的语气回复。",
        },
        {
            "id": "tease",
            "name": "推拉型",
            "tactic": "打一下揉一下，忽冷忽热",
            "outcome_prob": "对方50%会觉得你有趣 / 20%会觉得你捉摸不透 / 30%正常回复",
            "risk_level": "中等",
            "prompt": "你是一个恋爱顾问，正在帮用户生成一条推拉战术的回复。这条回复的目标是：先稍微调侃/打压一下（拉），然后再给个甜枣（推），让对方情绪波动，产生兴趣。用略带调侃但又关心的语气回复。",
        },
        {
            "id": "mirror",
            "name": "镜像型",
            "tactic": "模仿对方的语气和节奏",
            "outcome_prob": "对方60%会觉得你很懂她 / 20%会觉得你敷衍 / 20%正常回复",
            "risk_level": "低",
            "prompt": "你是一个恋爱顾问，正在帮用户生成一条镜像战术的回复。这条回复的目标是：模仿对方的语气、节奏、情绪，让对方觉得你很懂她、和她是一类人。用和对方相似的语气回复。",
        },
        {
            "id": "mystery",
            "name": "神秘感型",
            "tactic": "话说一半，留悬念",
            "outcome_prob": "对方50%会好奇追问 / 20%会觉得你装 / 30%正常回复",
            "risk_level": "中等",
            "prompt": "你是一个恋爱顾问，正在帮用户生成一条神秘感战术的回复。这条回复的目标是：话说一半，留个悬念，让对方好奇，主动来问你后面是什么。用含糊、留悬念的语气回复。",
        },
        {
            "id": "sincere",
            "name": "真诚型",
            "tactic": "直接说真心话",
            "outcome_prob": "对方40%会被打动 / 30%会觉得压力大 / 30%正常回复",
            "risk_level": "高",
            "prompt": "你是一个恋爱顾问，正在帮用户生成一条真诚直接的回复。这条回复的目标是：直接说出真心话，不绕弯子，真诚表达自己的感受。用真诚、直接的语气回复。",
        },
    ]

    # 默认选哪3条（根据具体情况动态调整）
    DEFAULT_STRATEGIES = ["safe", "push", "probe"]

    def __init__(self, llm_gateway=None, safety_filter=None, human_review_enabled: bool = True,
                 task_engine=None):
        self.llm_gateway = llm_gateway
        self._safety = safety_filter
        # 人工复核开关（借鉴域小通：开启时敏感回复自动标记需人工过目）
        self.human_review_enabled = human_review_enabled
        # 会话三态分组（最新/挂起/历史）
        self.session_state = "latest"  # latest / pending / archived
        # === AI 白名单 + 自动生成候选开关（借鉴 fkall） ===
        self._ai_whitelist: set = set()  # 启用AI的联系人ID集合
        self._auto_suggest_enabled: bool = True  # 自动生成候选开关（True=新消息来了自动生成3条候选；False=用户点按钮才生成）
        # === P2-3: TaskEngine 真实接入（由 Application 注入实例，见 app/service_facade.py） ===
        self._task_engine = task_engine

    # ------------------------------------------------------------------ #
    # P1-6: 动态选择 complexity 入口档位（l3 -> l2 -> l1）
    # 说明：llm_gateway.chat() 内部已有完整降级链（l3付费云端 -> free免费 -> l2本地Qwen ->
    #       l1本地SmolLM -> 规则兜底），这里只决定「从哪一档开始试」，不改变网关内部降级
    #       逻辑。选择依据优先级：
    #         1) 显式配置 llm.routing.mode ∈ {l1,l2,l3}  → 尊重配置
    #         2) llm_gateway 已挂 config 且有云端 key / 免费 key → l3
    #         3) llm_gateway 标记 l2_available 且本地 l2 路径存在   → l2
    #         4) 兜底 → l1
    # ------------------------------------------------------------------ #
    def _pick_complexity(self) -> str:
        """根据配置与网关实际能力选 LLM 入口档位，返回 "l1"/"l2"/"l3" 之一。

        任何探测失败都只 logger.debug，绝不抛异常；最坏情况退回 "l1" 让网关自己
        走它的内部降级链。
        """
        gw = self.llm_gateway
        # 无网关（单测 / mock 模式）：直接 l1，反正 chat() 也不会被真调
        if gw is None:
            logger.debug("[complexity] llm_gateway=None，选 l1（mock 路径）")
            return "l1"

        # 1) 显式配置强制档位
        try:
            cfg = getattr(gw, "config", None)
            if cfg is not None:
                mode = str(cfg.get("llm.routing.mode", "") or "").strip().lower()
                if mode in ("l1", "l2", "l3"):
                    logger.debug("[complexity] 配置强制 llm.routing.mode=%s", mode)
                    return mode
                # 兼容旧配置 key：llm.complexity / llm.device_tier
                for k in ("llm.complexity", "llm.device_tier"):
                    v = str(cfg.get(k, "") or "").strip().lower()
                    if v in ("l1", "l2", "l3"):
                        logger.debug("[complexity] 配置 %s=%s", k, v)
                        return v
        except Exception as e:
            logger.debug("[complexity] 读配置失败，跳过：%s", e)

        # 2) 有云端 key → l3 起步；只有免费 key → 不试 l3（_call_l3 只认云端/top key，
        #    必败一次还多记一条 degrade 噪音）。直接从 l2 起步，网关内部链 l2→free→l1
        #    会自然降级到 free 层。
        try:
            cfg = getattr(gw, "config", None)
            if cfg is not None:
                cloud_key = str(cfg.get("llm.cloud.api_key", "") or "").strip()
                top_key = str(cfg.get("llm.api_key", "") or "").strip()
                free_key = str(cfg.get("llm.free.openrouter_key", "") or "").strip()
                if cloud_key or top_key:
                    # 再确认网关没把 l3 标成不可用
                    l3_avail = getattr(gw, "l3_available", True)
                    if l3_avail:
                        logger.debug(
                            "[complexity] 检测到云端 key（cloud=%s top=%s），选 l3",
                            bool(cloud_key), bool(top_key))
                        return "l3"
                    logger.debug("[complexity] 有云端 key 但 l3_available=False，落到 l2")
                elif free_key:
                    logger.debug(
                        "[complexity] 仅有免费 key（free=%s），不试 l3，"
                        "从 l2 起步（链 l2→free→l1）",
                        bool(free_key))
        except Exception as e:
            logger.debug("[complexity] 探测云端 key 失败：%s", e)

        # 3) 本地 l2 可用 → l2 起步
        try:
            l2_avail = getattr(gw, "l2_available", True)
            if l2_avail:
                logger.debug("[complexity] 无云端/免费 key，l2_available=True，选 l2")
                return "l2"
        except Exception as e:
            logger.debug("[complexity] 探测 l2_available 失败：%s", e)

        # 4) 兜底 l1
        logger.debug("[complexity] 全部探测落空，兜底 l1")
        return "l1"

    # === AI 白名单管理 ===
    def add_to_whitelist(self, contact_id: str) -> None:
        """把联系人加入AI白名单——只有白名单内的联系人才启用AI分析。"""
        self._ai_whitelist.add(contact_id)

    def remove_from_whitelist(self, contact_id: str) -> None:
        """把联系人从AI白名单移除——不再对其启用AI分析。"""
        self._ai_whitelist.discard(contact_id)

    def is_whitelisted(self, contact_id: str) -> bool:
        """检查联系人是否在AI白名单内。"""
        return contact_id in self._ai_whitelist

    def get_whitelist(self) -> list:
        """获取AI白名单列表。"""
        return list(self._ai_whitelist)

    # === 自动生成候选开关 ===
    def set_auto_suggest(self, enabled: bool) -> None:
        """设置自动生成候选开关。
        True = 新消息来了自动生成3条候选回复
        False = 用户点按钮才生成候选回复
        
        注意：系统永远不自动发送消息，只生成候选。
        主导权永远在用户手里——用户选哪条、发不发、什么时候发，都是用户决定。
        系统是幕僚/导师/顾问/助手，不是决策者。
        """
        self._auto_suggest_enabled = enabled

    def is_auto_suggest_enabled(self) -> bool:
        """检查自动生成候选是否开启。"""
        return self._auto_suggest_enabled

    # ------------------------------------------------------------------ #
    # 安全过滤器（可外部注入；缺省懒加载；再缺省用空实现兜底）
    # ------------------------------------------------------------------ #
    @property
    def safety(self):
        if self._safety is None:
            try:
                from services.safety_filter import SafetyFilter
                self._safety = SafetyFilter()
            except Exception as e:
                logger.warning("SafetyFilter 不可用，按空过滤运行：%s", e)
                self._safety = _NullSafety()
        return self._safety

    # ------------------------------------------------------------------ #
    # 游戏系统上下文（显式获取，供 prompt 引用与返回元数据）
    # ------------------------------------------------------------------ #
    def _fetch_game_state(self, person_id: Optional[str] = None) -> Dict:
        """显式获取游戏系统状态。

        P0-1: GameSystem 是全局单例，record_interaction 全仓无生产调用方，
        affinity 恒 0、stage 恒 stranger。改为按 person_id 查 current_affection
        表的 total_score，反推真实 stage/affinity 注入 game_state。

        Returns:
            {stage, stage_name, affinity, intimacy, trust, event, dialogue_context}；
            获取失败返回空 dict（不阻塞代聊）。
        """
        # 先取 GameSystem 原始状态（作为 fallback 基底）
        try:
            from services.game_system import get_game_system
            gs = get_game_system()
            game_state: Dict = {
                "stage": gs.get_stage(),
                "stage_name": gs.get_stage_name(),
                "affinity": gs.affinity,
                "intimacy": gs.intimacy,
                "trust": getattr(gs, "trust", 0),
                "event": (gs.get_current_event() or {}).get("name"),
                "dialogue_context": gs.get_dialogue_context(),
            }
        except Exception as e:
            logger.debug("游戏系统状态获取失败：%s", e)
            game_state = {}

        # === P0-1: 用 DB current_affection.total_score 覆盖 GameSystem 假数据 ===
        if person_id and person_id != "default":
            try:
                from models.database import get_database
                db = get_database()
                row = db.fetch_one(
                    "SELECT total_score FROM current_affection WHERE person_id = :pid",
                    {"pid": person_id},
                )
                if row and row.get("total_score") is not None:
                    score = float(row["total_score"])
                    # 按 total_score 反推 stage（<20 stranger / 20-40 acquaintance /
                    # 40-60 friend / 60-80 close / 80+ lover）
                    if score < 20:
                        stage, stage_name = "stranger", "陌生人"
                    elif score < 40:
                        stage, stage_name = "acquaintance", "认识"
                    elif score < 60:
                        stage, stage_name = "friend", "朋友"
                    elif score < 80:
                        stage, stage_name = "close", "亲密"
                    else:
                        stage, stage_name = "lover", "爱人"
                    # 覆盖 game_state
                    if not game_state:
                        game_state = {}
                    game_state["stage"] = stage
                    game_state["stage_name"] = stage_name
                    game_state["affinity"] = score
                    # intimacy 用 affinity 的 80% 近似（无独立字段，保守取值）
                    game_state["intimacy"] = min(100.0, score * 0.8)
                    logger.info(
                        "P0-1 游戏状态已从 DB 注入：person=%s total_score=%.1f → stage=%s(%s) affinity=%.1f",
                        person_id, score, stage, stage_name, score,
                    )
            except Exception as e:
                logger.warning("P0-1 查询 current_affection 失败（fallback GameSystem）：%s", e)

        return game_state

    def _load_user_history(self) -> list:
        """加载用户战术选择历史记录。

        R-0217：优先读唯一正本 ``reply_canon``（活动态 sent/reviewed）；
        旧镜像 ``strategy_history.json`` 仅作读取兜底，不再是权威。
        边界适配：strategy_history 落盘字段为 strategy_id，而 strategy_recommender
        读 h["selected_strategy"]；此处浅拷贝补字段，不污染源 history（避免被回写）。
        """
        # 1) 正本层：reply_canon 活动态
        try:
            from services import reply_canon
            rows = reply_canon.get_active_canon(limit=20)
            if rows:
                normalized = []
                for row in rows:
                    normalized.append({
                        "selected_strategy": row.get("strategy_id") or "",
                        "outcome": row.get("outcome", "unknown"),
                        "canonical_id": row.get("canonical_id"),
                        "source": "reply_canon",
                    })
                return normalized
        except Exception as e:
            logger.warning("正本历史读取失败，回退旧镜像：%s", e)
        # 2) 旧镜像兜底（读取兼容，非权威）
        try:
            from services.strategy_history import get_strategy_history
            history = get_strategy_history()
            raw = history.get_recent_choices(limit=20) or []
            normalized = []
            for rec_item in raw:
                item = dict(rec_item)
                if not item.get("selected_strategy") and item.get("strategy_id"):
                    item["selected_strategy"] = item["strategy_id"]
                normalized.append(item)
            return normalized
        except Exception as e:
            logger.warning("用户历史加载失败：%s", e)
            return []

    def _suggest_reply_delay(self, game_state: Dict) -> Dict:
        """根据关系阶段返回拟真回复延迟建议（风控行为特征→拟真节奏）。

        原则：不要秒回（机械感），根据关系阶段给合理等待区间。
        陌生人慢一点（3-15分钟），亲密可以快一点（30秒-3分钟），
        但都不是0秒——秒回是机器人特征。
        """
        stage = game_state.get("stage", "stranger")
        delay_map = {
            "stranger":  {"min_sec": 180, "max_sec": 900, "label": "3-15分钟", "reason": "刚认识，秒回显得太饥渴"},
            "acquaintance": {"min_sec": 120, "max_sec": 600, "label": "2-10分钟", "reason": "还在了解期，别太急"},
            "friend":   {"min_sec": 60,  "max_sec": 300, "label": "1-5分钟", "reason": "朋友阶段，自然节奏"},
            "close":    {"min_sec": 30,  "max_sec": 180, "label": "30秒-3分钟", "reason": "亲密阶段，可以快但别秒回"},
            "lover":    {"min_sec": 15,  "max_sec": 120, "label": "15秒-2分钟", "reason": "爱人阶段，自然回复即可"},
        }
        return delay_map.get(stage, delay_map["friend"])

    # ------------------------------------------------------------------ #
    # 回复分诊（20261126）：借鉴 API 自动回复产品的「先判断再回复」。
    # 分诊只决定这一轮“值不值得回/投入多少”，不改变「只生成候选、用户发送」
    # 的硬边界。默认关；skip 时默认不生成候选。长度/语气仍归节律与候选风格。
    # ------------------------------------------------------------------ #
    def _reply_triage_enabled(self, pid: str) -> bool:
        """开关 chat.candidate_triage.enabled 默认关；person_id 白名单灰度。

        配置缺失 / 网关无 config / 任何读取异常 → 关，保证旧行为不变。
        同时兼容 ConfigService 的点分隔 get 与普通嵌套/扁平 dict。
        """
        cfg = getattr(self.llm_gateway, "config", None)
        if cfg is None:
            return False
        try:
            on = _config_bool(_config_get(cfg, "chat.candidate_triage.enabled", False))
        except Exception:  # noqa: BLE001
            return False
        if not on:
            return False
        try:
            raw_whitelist = _config_get(cfg, "chat.candidate_triage.whitelist", [])
            whitelist = _config_whitelist(raw_whitelist)
        except Exception:  # noqa: BLE001
            raw_whitelist = None
            whitelist = None
        if whitelist is None:
            logger.warning("回复分诊白名单类型非法，按关闭处理：%r", raw_whitelist)
            return False
        if whitelist and str(pid) not in whitelist:
            return False
        return True

    def _build_reply_triage(self, user_message: str, game_state: Dict,
                            pid: str, context_text: str = "",
                            triage_context: Optional[str] = None) -> tuple[str, Dict]:
        """返回 (prompt 块, 分诊结果)。任何失败都降级为空块，不挂主链路。"""
        try:
            from services.reply_triage import build_triage_block, triage_message
            stage = ""
            if isinstance(game_state, dict):
                stage = str(game_state.get("stage") or game_state.get("stage_name") or "")
            # triage_context 是生产侧已剥掉风格块/长期记忆/人物指纹的「对方最近
            # 发言」；context_text 仍是模型生成用的完整上下文。None 时保持旧契约。
            effective_context = context_text if triage_context is None else triage_context
            result = triage_message(
                user_message or "", stage=stage, context_text=effective_context or "")
            return build_triage_block(result), result
        except Exception as e:  # noqa: BLE001
            logger.warning("回复分诊接入失败（降级跳过，不影响主链路）：%s", e)
            return "", {}

    def precheck_reply_triage(self, user_message: str, context: str = "",
                              contact_profile: Optional[Dict] = None,
                              person_id: str = "",
                              triage_context: Optional[str] = None) -> Dict:
        """生成前的轻量分诊预检；不读 DB、不跑编排器、不调模型。

        这是“真闸门”的入口：开关关闭 → 返回空 dict，旧路径不变；开关打开且
        策略为 skip → 调用方应直接返回 0 条候选，不再进入 _gather_inputs。
        """
        _cp = contact_profile if isinstance(contact_profile, dict) else {}
        _pid = (person_id or _cp.get("person_id") or _cp.get("wxid")
                or _cp.get("id") or "default")
        if not self._reply_triage_enabled(_pid):
            return {}
        _, result = self._build_reply_triage(
            user_message, {}, _pid, context_text=context or "",
            triage_context=triage_context)
        return result or {}

    def _build_skip_result(self, triage: Dict,
                           contact_profile: Optional[Dict] = None) -> _ResultDict:
        """skip 策略的零候选结果；字段与正常结果同构，UI/调用方无需猜。"""
        return _ResultDict({
            "replies": [],
            "delay_suggestion": self._suggest_reply_delay({}),
            "session_state": self.session_state,
            "human_review_enabled": self.human_review_enabled,
            "_wiring_debug": {"reply_triage": triage},
            "rhythm_coupling": {},
            "_gates": {
                "five_ring_missing": [],
                "delivery_flag": "reply_skipped",
                "qa_gates": {},
            },
            "reply_triage": triage,
        })

    def generate_replies(
        self,
        user_message: str,
        context: str = "",
        contact_profile: Optional[Dict] = None,
        person_id: str = "",
        triage_context: Optional[str] = None,
    ) -> List[Dict]:
        """
        生成3条不同风格的回复（已内置游戏上下文引用 + 安全过滤往返）。

        分诊开关打开且策略为 skip 时返回 0 条候选（顶层 ``reply_triage``
        说明原因），不进入前置取数/模型调用；默认关时仍返回 3 条，旧行为不变。

        Args:
            user_message: 对方刚说的话
            context: 对话上下文（完整，供模型生成使用）
            contact_profile: 对方的人设档案
            person_id: 当前对话对象 id；用于分诊白名单，避免 contact_profile
                缺 person_id 时白名单永远命中不了。不写进档案 prompt。
            triage_context: 可选的「对方最近发言」专用上下文；生产侧应剥离
                风格块/长期记忆/人物指纹。None 时回退到 context，兼容旧调用。

        Returns:
            3条回复的列表，每条包含：
              style_id / style_name / description
              reply_text（旧契约）+ text（UI 卡片契约）
              style / reaction / prob（UI 卡片元信息）
              safety_leak（decode 后是否仍残留敏感词）
              game_state（本轮生成时的游戏状态快照）
        """
        pre_triage = self.precheck_reply_triage(
            user_message, context, contact_profile, person_id=person_id,
            triage_context=triage_context)
        if (pre_triage or {}).get("reply_policy") == "skip":
            logger.info("回复分诊 skip：本轮不生成候选（%s）", pre_triage.get("reason", ""))
            return self._build_skip_result(pre_triage, contact_profile)

        # P2-2: 645 行拆四段 —— 前置取数 / 候选生成 / 质检 / 交付
        ctx = self._gather_inputs(
            user_message, context, contact_profile, person_id=person_id,
            triage_context=triage_context)
        replies, gen_errors, recommended_ids = self._generate_candidates(ctx)
        replies, gates_out = self._run_quality_gates(
            ctx, replies, recommended_ids, ctx.get("last_system_prompt", ""))
        # R-0253（C78 ①）：八维去AI排序 + 硬淘汰（默认关；开后作用于 gates 之后、
        # 组装之前；关→replies 原样不动）
        replies = self._apply_deai_ranking(ctx, replies)
        # 候选多样性重排（MMR，默认关；关→replies 原样不动）
        replies = self._apply_candidate_mmr(ctx, replies)
        result = self._assemble_result(ctx, replies, gen_errors, recommended_ids, gates_out)
        return result

    # ------------------------------------------------------------------ #
    # E2（20261119）：按需观察——点名 → 拉取 → 组装；失败全量回退
    # ------------------------------------------------------------------ #
    def _observe_enabled(self, pid: str) -> bool:
        """开关 chat.context.observe_on_demand 默认关；person_id 白名单灰度。

        白名单非空时仅白名单内 person_id 生效；配置缺失 / 网关无 config → 关。
        """
        cfg = getattr(self.llm_gateway, "config", None)
        if cfg is None:
            return False
        try:
            on = bool(cfg.get("chat.context.observe_on_demand", False))
        except Exception:  # noqa: BLE001
            return False
        if not on:
            return False
        try:
            whitelist = cfg.get("chat.context.observe_on_demand_whitelist") or []
        except Exception:  # noqa: BLE001
            whitelist = []
        if whitelist and pid not in whitelist:
            return False
        return True

    def _observe_pick_evidence(self, pid: str, safe_message: str,
                               game_ref: str) -> tuple[List[str], str]:
        """点名：让模型从注册表挑本轮需要的证据 id 列表。

        Returns:
            (ids, reason)：合法非空 → (ids, "selected")；
            任何失败 / 空 / 全非法 → ([], 回退原因)，由调用方走全量装配。
        """
        if self.llm_gateway is None:
            return [], "no_gateway"
        catalog = "\n".join(
            f"- {e['id']}｜{e['channel']}：{e['purpose']}｜成本：{e['cost']}"
            for e in OBSERVE_EVIDENCE_REGISTRY
        )
        system_prompt = (
            "你在为一轮代聊回复挑选参考证据。只输出 JSON 数组，列出本轮需要的"
            "证据 id，不要解释、不要输出其他内容。\n"
            "可选证据清单：\n" + catalog + "\n"
            "关系状态：" + (game_ref or "未知")
        )
        try:
            raw = self.llm_gateway.chat(
                system_prompt=system_prompt,
                user_prompt=safe_message or "",
                complexity="l1",
                temperature=0.0,
                max_tokens=64,
                allow_rule_fallback=False,
            )
        except Exception as e:  # noqa: BLE001
            logger.warning("按需观察点名调用失败（回退全量）：%s", e)
            return [], "selector_call_failed"
        ids = self._parse_evidence_ids(raw)
        if not ids:
            return [], "no_valid_ids"
        return ids, "selected"

    @staticmethod
    def _parse_evidence_ids(raw: str) -> List[str]:
        """从模型输出里抠出合法证据 id 列表；非数组 / 全非法 → []。"""
        if not raw:
            return []
        m = re.search(r"\[.*\]", raw, re.S)
        if not m:
            return []
        try:
            data = json.loads(m.group(0))
        except Exception:
            return []
        if not isinstance(data, list):
            return []
        out: List[str] = []
        for item in data:
            if isinstance(item, str) and item in OBSERVE_EVIDENCE_IDS and item not in out:
                out.append(item)
        return out

    # ---- 按需拉取（仅点名后调用；任何失败返回空串，不挂主链路） ----
    def _fetch_memory_recall_block(self, pid: str, query: str) -> str:
        # 读取侧分层记忆门优先：稳定层→摘要→向量层，带总 token 硬预算，
        # 不再把全部活跃记忆一次性拉出来再截前 3 条。
        try:
            from models.database import get_database
            from services.memory_service import MemoryService
            block = MemoryService(get_database()).build_layered_memory_context(
                pid, query=query or "", purpose="chat_assist")
            if isinstance(block, str):
                return block.strip()
        except Exception as e:  # noqa: BLE001
            logger.debug("分层记忆读取门不可用，回退旧召回：%s", e)
        try:
            from services.memory_recall import MemoryRecaller
            from models.database import get_database
            rows = get_database().fetch_all(
                "SELECT content, category FROM long_term_memory "
                "WHERE person_id=:p AND is_active=1 ORDER BY importance DESC",
                {"p": pid},
            )
            entries = [{
                "text": r.get("content") or "",
                "tags": [r.get("category") or ""],
                "bucket": "semantic",
            } for r in rows if r.get("content")]
            if not entries:
                return ""
            recaller = MemoryRecaller()
            hit = recaller.recall(query or "", {"entries": entries}, k=3,
                                  person_id=pid)
            block = recaller.render_prompt_block(hit)
            return (block or "").strip()
        except Exception as e:  # noqa: BLE001
            logger.debug("记忆召回按需拉取失败（空块）：%s", e)
            return ""

    # ---- 节律耦合（20261125）：钟摆同步读数，失败返回空串，不挂主链路 ----
    def _rhythm_enabled(self) -> bool:
        """开关 chat.context.rhythm_coupling 默认开；网关无 config 视为开。"""
        cfg = getattr(self.llm_gateway, "config", None)
        if cfg is None:
            return True
        try:
            return bool(cfg.get("chat.context.rhythm_coupling", True))
        except Exception:  # noqa: BLE001
            return True

    def _fetch_rhythm_block(self, pid: str):
        """读最近 400 条消息 → 节律读数 → system prompt 块。

        Returns:
            (block, result)：block 为空串时只降级不注入；result 始终是 dict，
            供 UI / 调试快照读数字（不含任何生成内容）。
        """
        if not pid or pid == "default":
            return "", {"ok": False, "reason": "no_person_id"}
        if not self._rhythm_enabled():
            return "", {"ok": False, "reason": "disabled"}
        try:
            from datetime import datetime as _dt
            from models.database import get_database
            from services.rhythm_coupling import analyze, render_block
            rows = get_database().fetch_all(
                "SELECT direction, content, created_at FROM chat_messages "
                "WHERE person_id=:p ORDER BY id DESC LIMIT 400",
                {"p": pid},
            )
            if not rows:
                return "", {"ok": False, "reason": "no_messages"}
            result = analyze(list(reversed(rows)), now=_dt.now())
            # DESCLIMIT 截断标记：400 条只是样本上限，读数不代表全量历史
            result["truncated"] = len(rows) >= 400
            return render_block(result), result
        except Exception as e:  # noqa: BLE001
            logger.debug("节律耦合读数失败（空块）：%s", e)
            return "", {"ok": False, "reason": f"error:{type(e).__name__}"}

    def _fetch_knowledge_block(self, query: str) -> str:
        try:
            from services.rag_service import RAGService
            results = RAGService().search(query or "", top_k=3, use_chroma=False)
            lines = ["【知识库检索】"]
            for r in (results or [])[:3]:
                title = (r.get("title") or "").strip()
                content = (r.get("content") or "").strip()[:120]
                if title or content:
                    lines.append(f"- {title}：{content}" if title else f"- {content}")
            return "\n".join(lines) if len(lines) > 1 else ""
        except Exception as e:  # noqa: BLE001
            logger.debug("知识库按需拉取失败（空块）：%s", e)
            return ""

    def _fetch_prediction_block(self, pid: str) -> str:
        try:
            from models.database import get_database
            rows = get_database().fetch_all(
                "SELECT trigger_input, status, emotion_hit, direction_hit, "
                "action_hit, validity_score, created_at FROM prediction_records "
                "WHERE person_id=:p ORDER BY created_at DESC LIMIT 5",
                {"p": pid},
            )
            if not rows:
                return ""
            lines = ["【近期预测记录】"]
            for r in rows:
                trig = (r.get("trigger_input") or "")[:60]
                status = r.get("status") or "?"
                hits = []
                for k in ("emotion_hit", "direction_hit", "action_hit"):
                    if r.get(k):
                        hits.append(k.split("_")[0])
                score = r.get("validity_score")
                tail = "命中:" + "/".join(hits) if hits else f"状态:{status}"
                if score is not None:
                    tail += f" 有效度:{score}"
                lines.append(f"- {trig}（{tail}）")
            return "\n".join(lines)
        except Exception as e:  # noqa: BLE001
            logger.debug("预测记录按需拉取失败（空块）：%s", e)
            return ""

    def _gather_inputs(self, user_message: str, context: str = "",
                           contact_profile: Optional[Dict] = None,
                           person_id: str = "",
                           triage_context: Optional[str] = None):
        """P2-2 段1：前置取数（游戏状态/安全编码/四机制编排器/推荐器/各算法模块接入）。"""
        # P2-4: 从 contact_profile 取真实 person_id，不再硬编码 "default"
        # 多对象时 direction_compass / deception_detector / boost_glide 各自独立状态，不再互相污染
        # P0-1: 先算 _pid 再取游戏状态，把真实好感度注入 game_state
        _cp = contact_profile if isinstance(contact_profile, dict) else {}
        _pid = (person_id or _cp.get("person_id") or _cp.get("wxid")
                or _cp.get("id") or "default")
        # ① 显式取游戏状态（结构化摘要 + 原始对话上下文）——传入 _pid 查 DB 真实好感度
        game_state = self._fetch_game_state(person_id=_pid)
        # 拟真延迟建议（根据关系阶段）
        delay_suggestion = self._suggest_reply_delay(game_state)
        if game_state:
            game_ref = (
                f"当前关系阶段：{game_state.get('stage_name', '?')}"
                f"（好感度 {game_state.get('affinity', 0)}/100，"
                f"亲密度 {game_state.get('intimacy', 0)}/100"
                + (f"，当前事件：{game_state['event']}" if game_state.get("event") else "")
                + "）。"
                "注意：系统已在上下文里附带完整关系状态（阶段/好感/亲密度/当前事件），"
                "请让回复的亲昵程度与当前阶段匹配——不要对陌生人过度热情，"
                "也不要对已很亲密的人过于生分；不要重复罗列上面的关系数据。"
            )
        else:
            game_ref = "当前关系阶段：未知（游戏系统未接入），按普通朋友分寸回复即可。"

        # ② 进 LLM 前：敏感输入 encode（敏感词→学术词，过云端安全分类器）
        safe_message = self.safety.encode(user_message or "")
        safe_context = self.safety.encode(context or "")
        safe_profile = self.safety.encode(
            contact_profile if isinstance(contact_profile, str)
            else (str(contact_profile) if contact_profile else "")
        )

        # #38 接线调试快照（逐路收集；任何一路失败只告警，不影响主链路）
        wiring_debug: Dict = {
            "emotion_result": {}, "glide_result": {},
            "deception_result": {}, "adversarial_log": {},
            "compass_result": {}, "recommended_ids": None,
        }

        # 回复分诊（默认关）：只决定这一轮“值不值得回/投入多少”，
        # 不触发发送/定时/批量。放在 wiring_debug 初始化之后，避免快照写入 NameError。
        reply_triage_block, reply_triage = "", {}
        try:
            if self._reply_triage_enabled(_pid):
                reply_triage_block, reply_triage = self._build_reply_triage(
                    user_message, game_state, _pid, context_text=context or "",
                    triage_context=triage_context)
                wiring_debug["reply_triage"] = reply_triage
        except Exception as e:  # noqa: BLE001
            logger.warning("回复分诊前置取数失败（降级跳过）：%s", e)
            reply_triage_block, reply_triage = "", {}

        replies: List[Dict] = []

        # === 狗头军师四机制前置编排器（窄垂直切片，20261030） ===
        # 知识层（SKILL.md 三分法 / dog-master 承接与分支 / pattern_library 语料）
        # 此前只有零散字符串引用、无执行链；这里在生成候选前把四机制串成一条
        # 执行链，输出注入生成上下文。任何失败只降级为不注入，不挂主链路。
        dogmaster_block = ""
        try:
            from services.dogmaster_orchestrator import get_dogmaster_orchestrator
            _orch = get_dogmaster_orchestrator()
            _orch_result = _orch.run(
                user_message=user_message or "",
                context=context or "",
                contact_profile=contact_profile,
                write_memory=True,
            )
            dogmaster_block = _orch_result.to_prompt_block()
            wiring_debug["dogmaster_result"] = _orch_result.to_dict()
        except Exception as _e:
            logger.warning("狗头军师编排器接入失败（降级跳过，不影响主链路）：%s", _e)
            dogmaster_block = ""

        # === P0-1（2026-11-11）: AI 自学缺口声明注入（交接文档 §5 P0-1）===
        # 诊断→落库→把最新缺口拼成「无真实依据维度」声明进 system prompt：模型据此
        # 回避编造占位维度结论，并可自然引导用户补充。时间闸门 6h（进程内），首轮即跑。
        # 任何失败只降级为空段落，不挂主链路。默认开，LOVEAI_SELF_STUDY_PROMPT=0 可关。
        self_study_block = ""
        try:
            from services.self_diagnostics import maybe_run_and_get_block
            self_study_block = maybe_run_and_get_block()
        except Exception as _e:
            logger.warning("自学缺口段落接入失败（降级跳过，不影响主链路）：%s", _e)
            self_study_block = ""

        # === C70-1 + C71-1 合成（2026-11-12）：决策残差 / 关系索引注入 ===
        # 摘要只保事实，残差保"决策"：把历史里的承诺/她的拒绝与边界/关键日期金额/未回答
        # 问题，按当前这轮消息相关度取 3–5 条注入（C71 的"按需取片段"而不是最近 N 条全塞）。
        # 纯规则、不联网；任何失败只降级为空段落，不挂主链路。
        # R-0250 ②（C75 ①2 按需观察）：残差块改为按需渲染——开关关闭/回退全量时
        # 由 _generate_candidates 决定渲染（与旧行为逐字节一致）；按需观察且未点名
        # 时不渲染、不读库。provider 闭包只在被调用时才取数，不常驻、不全局挂载。
        residue_block = ""
        def _residue_provider() -> str:
            try:
                from services.residue_index import render_block as _residue_render
                _blk = _residue_render(_pid, query=user_message or "", k=5)
                wiring_debug["residue_block_chars"] = len(_blk)
                return _blk
            except Exception as _e:
                logger.warning("决策残差段落接入失败（降级跳过，不影响主链路）：%s", _e)
                return ""

        # === P0-2: 显式默认值——若下方 try 在最早期（如 get_strategy_recommender() 本身失败）
        # 就抛异常，except 只补 recommended_ids，后续 ctx 构造仍会引用以下变量，
        # 必须在此预置空默认值，否则 UnboundLocalError。 ===
        current_state: Dict = {}
        emotion_result: Dict = {}
        glide_result: Dict = {}
        deception_result: Dict = {}
        compass_result: Dict = {}
        direction_prob: Dict = {}
        stuck_point: str = ""
        north_star = 0.5
        current_task: str = ""
        personality_type: str = "secure"

        # 调用整合版策略推荐器：从结局倒推 + 诊断背后目的 + 三重闸门
        try:
            from services.strategy_recommender import get_strategy_recommender
            rec = get_strategy_recommender()

            # === 接入方向罗盘真实数据 ===
            # #43：方向概率/卡点/北极星不再硬编码权重，统一从指标总线取
            from services.indicator_bus import (
                get_indicator, register_default_indicators,
            )
            register_default_indicators()
            compass_result: Dict = {}
            try:
                from services.direction_compass import DirectionCompass
                compass = DirectionCompass()
                # 构造 snapshot（用游戏状态）
                snapshot = {
                    "stage": game_state.get("stage", "friend"),
                    "metrics": {
                        "mutual": game_state.get("affinity", 50) / 100,
                        "intimacy": game_state.get("intimacy", 50) / 100,
                        "satisfaction": game_state.get("affinity", 50) / 100,
                    },
                }
                compass_result = compass.evaluate(person_id=_pid, snapshot=snapshot) or {}
            except Exception as e:
                logger.debug("方向罗盘接入失败：%s", e)

            # 方向概率 / 卡点 / 北极星：指标总线统一计算（权重映射收编进 indicator_bus）
            direction_prob = get_indicator("direction_prob", compass_result=compass_result) or {}
            stuck_point = get_indicator("current_stuck_point", compass_result=compass_result) or ""
            north_star = get_indicator("north_star", compass_result=compass_result)
            if north_star is None:
                north_star = 0.5

            # === 接入任务系统真实数据（P2-3：由 Application 注入 engine 实例） ===
            current_task = ""
            te = getattr(self, "_task_engine", None)
            if te is not None:
                try:
                    # 真实接入①：让任务引擎感知本轮消息（auto_keywords / steps 关键词推进、完成判定）
                    te.check_completion(person_id=_pid, message=user_message,
                                        direction="received")
                    # 真实接入②：当前任务 = 该人物最新一条未完成任务标题（供悬浮窗展示）
                    _rows = te.db.fetch_all(
                        "SELECT title FROM tasks WHERE person_id=:p "
                        "AND status IN ('pending','in_progress') ORDER BY created_at DESC LIMIT 1",
                        {"p": _pid},
                    )
                    current_task = _rows[0]["title"] if _rows else ""
                    logger.debug("任务系统已接入：person=%s current_task=%s",
                                 _pid, current_task or "(无进行中任务)")
                except Exception as e:
                    logger.warning("任务系统接入失败（降级跳过，不影响代聊主链路）：%s", e)
            else:
                logger.debug("未注入 TaskEngine（独立运行），跳过任务系统接入（current_task 留空）")
            try:
                wiring_debug["task"] = current_task or ""
            except Exception:
                pass

            # === 接入人格类型识别 ===
            personality_type = "secure"
            try:
                from services.personality_strategy import detect_personality
                persona_dict = contact_profile if isinstance(contact_profile, dict) else {}
                personalities = detect_personality(persona_dict)
                if personalities:
                    top_p = personalities[0].get("type", "")
                    if "avoidant" in top_p.lower():
                        personality_type = "avoidant"
                    elif "anxious" in top_p.lower():
                        personality_type = "anxious"
                    else:
                        personality_type = "secure"
            except Exception as e:
                logger.debug("人格识别接入失败：%s", e)

            # === #38-1 接入情绪识别（EmotionAnalyzer.analyze） ===
            emotion_result: Dict = {}
            try:
                from services.emotion_analyzer import get_default_analyzer
                emo = get_default_analyzer()
                emotion_result = emo.analyze(user_message or "", use_llm=False) or {}
            except Exception as e:
                logger.warning("情绪识别接入失败（降级跳过）：%s", e)

            # === #38-2 接入 boost_glide POMDP（build_decision_context + recommend） ===
            glide_result: Dict = {}
            try:
                from services.boost_glide_planner import (
                    BoostGlidePlanner, build_decision_context,
                )
                raw_cands = [
                    {"id": "glide_probe", "title": "试探性邀约",
                     "category": "邀约推进", "difficulty": "普通"},
                    {"id": "glide_maintain", "title": "日常维持",
                     "category": "", "difficulty": "简单"},
                    {"id": "glide_retreat", "title": "后撤观察",
                     "category": "后撤观察", "difficulty": "简单"},
                ]
                gctx = build_decision_context(
                    person_id=_pid, raw_candidates=raw_cands,
                    compass_result=compass_result,
                )
                planner = BoostGlidePlanner()
                actions = planner.recommend(gctx, top_n=2)
                if actions:
                    pa = actions[0]
                    glide_result = {
                        "action_id": getattr(pa, "candidate_id", "") or getattr(pa, "title", ""),
                        "title": getattr(pa, "title", ""),
                        "confidence": float(getattr(pa, "q", 0.0) or 0.0),
                        "success_prob": float(getattr(pa, "success_prob", 0.0) or 0.0),
                    }
            except Exception as e:
                logger.warning("boost_glide 接入失败（降级跳过）：%s", e)

            # === #38-3 接入 deception CUSUM（DeceptionDetector.analyze） ===
            # P2-5: CUSUM 需要消息序列才能累积，原来只喂 1 条当前消息永远检不出。
            # 把 context 按行拆成最近 10 条历史消息喂入；context 为空时退化为单条。
            deception_result: Dict = {}
            try:
                from datetime import datetime as _dt
                from services.deception_detector import DeceptionDetector
                msgs = []
                if context:
                    for line in context.strip().splitlines()[-10:]:
                        line = line.strip()
                        if line:
                            msgs.append({
                                "content": line,
                                "direction": "received",
                                "created_at": _dt.now().isoformat(timespec="seconds"),
                            })
                msgs.append({
                    "content": user_message or "",
                    "direction": "received",
                    "created_at": _dt.now().isoformat(timespec="seconds"),
                })
                detector = DeceptionDetector()
                deception_result = detector.analyze(person_id=_pid, messages=msgs) or {}
            except Exception as e:
                logger.warning("deception 接入失败（降级跳过）：%s", e)

            # 指标总线统一取值（#43）
            emotion_label = get_indicator("emotion_label", emotion_result=emotion_result) or "neutral"
            emotion_intensity = get_indicator("emotion_intensity", emotion_result=emotion_result)
            if emotion_intensity is None:
                emotion_intensity = 0.0
            glide_action = glide_result.get("action_id", "")
            glide_confidence = get_indicator("glide_confidence", glide_result=glide_result)
            if glide_confidence is None:
                glide_confidence = 0.0
            deception_risk = get_indicator("deception_risk", deception_result=deception_result)
            if deception_risk is None:
                deception_risk = 0.0

            # 构造当前状态（慢变量，事件驱动更新）
            current_state = {
                "relation_stage": game_state.get("stage", "friend"),
                "affinity": game_state.get("affinity", 50),
                "intimacy": game_state.get("intimacy", 50),
                "direction_prob": direction_prob,
                "current_task": current_task,
                "personality_type": personality_type,
                "current_stuck_point": stuck_point,
                "north_star": north_star,
                # #38 新接三路：情绪 / 滑翔动作 / 伪装风险
                "emotion": emotion_label,
                "emotion_intensity": emotion_intensity,
                "glide_action": glide_action,
                "glide_confidence": glide_confidence,
                "deception_risk": deception_risk,
            }
            # 伪装风险超过 0.6 → 提示推荐器收紧策略。
            # 量纲说明：indicator_bus._deception_risk 已把 0-100 归一化为 0-1，
            # 故此处 >0.6 比较正确（risk_score=60/100 → 0.6 恰好触发）。
            # 2026-10-30：原 current_state["high_deception"] 死标志已删除——
            # 全项目 grep 确认无任何消费者读取它，收紧逻辑由 strategy_recommender
            # 内部 _is_deception_high(state["deception_risk"]) 完成。
            recommended = rec.recommend(
                opponent_message=user_message or "",
                current_state=current_state,
                user_history=self._load_user_history(),
            )
            # 从推荐结果里取前3条的 strategy_id
            recommended_ids = [r["strategy_id"] for r in recommended[:3]]
            logger.info("整合版策略推荐器选出：%s", recommended_ids)
        except Exception as e:
            logger.warning("策略推荐器不可用，用默认策略：%s", e)
            recommended_ids = ["safe", "push", "probe"]

        ctx = {
            "user_message": user_message, "context": context, "contact_profile": contact_profile,
            "game_state": game_state, "delay_suggestion": delay_suggestion, "game_ref": game_ref,
            "safe_message": safe_message, "safe_context": safe_context, "safe_profile": safe_profile,
            "wiring_debug": wiring_debug, "dogmaster_block": dogmaster_block,
            "reply_triage_block": reply_triage_block, "reply_triage": reply_triage,
            "self_study_block": self_study_block,
            "residue_block": residue_block,
            "residue_provider": _residue_provider,
            "recommended_ids": recommended_ids, "current_state": current_state, "_pid": _pid,
            "emotion_result": emotion_result, "glide_result": glide_result,
            "deception_result": deception_result, "compass_result": compass_result,
            "replies": replies,
        }
        return ctx

    def _apply_redline_gate(self, reply: str) -> str | None:
        """项B #19（2026-11-19）：候选生成处六类操纵红线拦截。

        blocked=True → 丢弃原句并记 logger.warning（含命中类目与原句），
        用 guard.rewrite 生成替换候选；rewrite 再过一次 check，自身命中则一并
        丢弃。返回值：放行文本 / rewrite 替换文本；整条丢弃返回 None。
        守卫不可用时放行（fail-open，不阻断主链路）。
        """
        try:
            guard = getattr(self, "_redline_guard", None)
            if guard is None:
                from services.safety_filter import ManipulationRedlineGuard
                guard = ManipulationRedlineGuard()
                self._redline_guard = guard
            chk = guard.check(reply or "")
        except Exception as e:  # noqa: BLE001
            logger.debug("红线守卫不可用（放行，不阻断生成）: %s", e)
            return reply
        if not chk.get("blocked"):
            return reply
        logger.warning(
            "红线拦截：候选命中「%s」类（%s），丢弃原句：%s",
            chk.get("category_name"), chk.get("matched"), (reply or "")[:120],
        )
        rewrite = (chk.get("rewrite") or "").strip()
        if rewrite:
            rchk = guard.check(rewrite)
            if rchk.get("blocked"):
                logger.warning(
                    "红线拦截：rewrite 候选二次命中「%s」，一并丢弃：%s",
                    rchk.get("category_name"), rewrite[:120],
                )
                rewrite = ""
        return rewrite or None

    def _generate_candidates(self, ctx: Dict):
        """P2-2 段2：候选生成（对抗校验 + 战术选择补齐 + LLM 逐条生成）。"""
        game_ref = ctx["game_ref"]
        safe_message = ctx["safe_message"]
        safe_context = ctx["safe_context"]
        safe_profile = ctx["safe_profile"]
        dogmaster_block = ctx["dogmaster_block"]
        reply_triage_block = ctx.get("reply_triage_block", "") or ""
        self_study_block = ctx.get("self_study_block", "") or ""
        residue_block = ctx.get("residue_block", "") or ""
        contact_profile = ctx["contact_profile"]
        recommended_ids = ctx["recommended_ids"]
        user_message = ctx["user_message"]
        game_state = ctx["game_state"]
        replies = ctx["replies"]
        _pid = ctx.get("_pid") or "default"
        # === B3（20261119）：逐条候选真实概率推演器（离线可跑，失败整体降级样本不足）===
        # 概率不再挂 STRATEGY_LIBRARY 写死"经验："串；每条真实 reply 单独进
        # next_step_predictor 分桶统计（Wilson95%CI + 样本量 N）。
        cand_predictor = None
        try:
            from services.next_step_predictor import NextStepPredictor
            cand_predictor = NextStepPredictor(
                opponent_persona=contact_profile
                if isinstance(contact_profile, dict) else {})
        except Exception as _e:  # noqa: BLE001
            logger.warning("候选概率预测器构造失败（全部候选降级样本不足）：%s", _e)
        # === #38-4 对抗校验：对 top3 策略做轻量 rollout，剔除 detached/低成功率 ===
        # 放在推荐器 try/except 之外：推荐器抛错降级到默认策略后，对抗校验照样跑，
        # 且本块自带 try/except，任何失败只 warning，不挂主链路。
        adversarial_log: Dict = {}
        # C69（2026-11-12）：群体层结论在这里先置空——异常路径下也要能被 replies 读到
        population_block: Dict = {}
        try:
            from datetime import datetime as _dt2
            from services.adversarial_engine import (
                AdversarialEngine, PreRegisteredCriterion,
            )
            # 每条策略配一句"她实际会收到的话术"样本（供对手反应模型 rollout）
            # 2026-11-01 P1-3：这是先验样句打分，不是对真实生成回复的校验——
            # 真实 reply 在下面 701 行之后才产生。保留 rollout 做战术先验筛选，
            # 但在日志里如实标注，UI 不宣称"已对抗校验真实回复"。
            sample_lines = {
                "safe": "嗯，收到。你今天过得怎么样？",
                "push": "周末要不要一起出来吃个饭？",
                "probe": "哈哈，你这么说我还挺意外的。",
                "detour": "话说，你最近有没有遇到什么好玩的事？",
                "retreat": "没事，我理解你的想法。",
                "pull_away": "哦，好。那先这样吧。",
                "tease": "你呀，就会说这种话逗我。",
                "mirror": "嗯嗯，我也是这么觉得的。",
                "mystery": "其实吧，我今天遇到件挺有意思的事。",
                "sincere": "说真的，我挺在意你的。",
            }
            # mainline_impact：高风险战术（欲擒故纵/过度真诚）给负值，触发主线硬闸
            mainline_map = {
                "pull_away": -0.10, "sincere": -0.05,
                "push": 0.10, "probe": 0.05,
            }
            scripts = []
            for sid in recommended_ids:
                st = next((s for s in self.STRATEGY_LIBRARY if s["id"] == sid), None)
                scripts.append({
                    "title": (st or {}).get("name", sid),
                    "message": sample_lines.get(sid, "嗯，好的。"),
                    "mainline_impact": mainline_map.get(sid, 0.0),
                })
            engine = AdversarialEngine(
                opponent_persona=contact_profile
                if isinstance(contact_profile, dict) else {}
            )
            engine.model(our_goal="维持并平稳推进关系",
                         our_constraints={"tone": "respectful", "no_pressure": True})
            engine.load_state(observed_history=[{
                "who": "her",
                "text": user_message or "",
                "ts": _dt2.now().isoformat(timespec="seconds"),
            }], top_k=3)
            engine.attach_actions(task={"title": "本轮回复策略对抗校验"},
                                  scripts=scripts)
            engine.register_criterion(PreRegisteredCriterion(name="reply_success"))
            # 引擎硬下限 N_MIN=40（<40 直接 RuntimeError），40 样本是合规最轻量
            roll = engine.rollout(n_samples=40)
            kept, removed = [], []
            per_candidate: Dict = {}
            for i, sid in enumerate(recommended_ids):
                r = roll.get(f"c{i+1}", {})
                rate = r.get("rate", 0.0)
                ci_low = r.get("ci95_low", 0.0)
                gate_ok = bool(r.get("gate_passed", True))
                low_success = ci_low < 0.15
                per_candidate[sid] = {
                    "rate": rate, "ci95_low": ci_low,
                    "gate_passed": gate_ok,
                    "mainline_impact": r.get("mainline_impact", 0.0),
                    "gate_reasons": r.get("gate_reasons", []),
                }
                if gate_ok and not low_success:
                    kept.append(sid)
                else:
                    removed.append({
                        "strategy_id": sid,
                        "reason": "mainline_gate_vetoed" if not gate_ok
                        else "low_success_rate",
                        "rate": rate, "ci95_low": ci_low,
                    })
            # 被剔除后补位一条安全策略
            if removed and "safe" not in kept:
                kept.append("safe")

            # === C69 群体层（2026-11-12）：这句话在"她社交圈"里会被怎么读 ===
            # 单对手模型只回答"她本人怎么反应"；群体层补"她妈/闺蜜/同事怎么读"。
            # 附加视角：算不出来（异常/无 DB）就当没有群体结论，绝不覆盖单对手结论。
            try:
                from services.adversarial_engine import (
                    load_seed_from_db, population_gate_for_turn,
                )
                from models.database import get_database
                _dbp = getattr(get_database(), "db_path", "") or ""
                # 种子长度按关系阶段切（2026-11-12）：初识期历史稀缺但够描风格，
                # 暧昧/亲密期要更长的行为序列，爱人期看长期模式。
                _seed_limit = _seed_limit_for_stage(game_state.get("stage"))
                _seed_msgs = load_seed_from_db(_dbp, _pid, limit=_seed_limit) if _dbp else None
                _pop = population_gate_for_turn(
                    scripts=scripts,
                    her_persona=contact_profile if isinstance(contact_profile, dict) else {},
                    messages=_seed_msgs,
                    observed=[{
                        "who": "her", "text": user_message or "",
                        "ts": _dt2.now().isoformat(timespec="seconds"),
                    }],
                    n_samples=40,
                )
                if _pop:
                    _per = _pop.get("per_candidate") or {}
                    _per_sid: Dict = {}
                    for _i, _sid in enumerate(recommended_ids):
                        _pc = _per.get(f"c{_i + 1}")
                        if not _pc:
                            continue
                        _per_sid[_sid] = {
                            "risk_level": _pc.get("risk_level"),
                            "weighted_rate": _pc.get("weighted_rate"),
                            "divergence": _pc.get("divergence"),
                            "her_rate": _pc.get("her_rate"),
                            "min_member": _pc.get("min_member"),
                            "min_rate": _pc.get("min_rate"),
                            "misread": _pc.get("misread"),
                            "tone": (_pc.get("tone_gate") or {}).get("tone"),
                        }
                        # 她本人能接受、但圈子里读歪（high）→ 这句不推荐，改用补位策略
                        if _pc.get("risk_level") == "high" and _sid in kept and _sid != "safe":
                            kept.remove(_sid)
                            removed.append({
                                "strategy_id": _sid,
                                "reason": "population_misread_risk",
                                "risk_level": "high",
                                "min_member": _pc.get("min_member"),
                                "min_rate": _pc.get("min_rate"),
                                "misread": _pc.get("misread"),
                            })
                    population_block = {
                        "seed_evidence": (_pop.get("cast") or {}).get("seed_evidence"),
                        "seed_limit": _seed_limit,
                        "ranking": _pop.get("ranking"),
                        "best": _pop.get("best"),
                        "per_strategy": _per_sid,
                        "n_samples": 40,
                    }
                    if removed and "safe" not in kept:
                        kept.append("safe")
                    logger.info("群体层推演完成：ranking=%s 保留=%s",
                                _pop.get("ranking"), kept)
            except Exception as e:
                logger.debug("群体层推演跳过（视为无群体结论）：%s", e)

            recommended_ids = kept[:3]
            adversarial_log = {
                "per_candidate": per_candidate,
                "removed": removed,
                "kept": kept,
                "n_samples": 40,
                "population": population_block or None,
            }
            logger.info("对抗校验完成：剔除=%s 保留=%s", removed, kept)
        except Exception as e:
            logger.warning("对抗校验失败（不影响主链路）：%s", e)

        # 根据推荐的 id，从战术库里找完整的战术信息
        selected_strategies = []
        for sid in recommended_ids:
            for s in self.STRATEGY_LIBRARY:
                if s["id"] == sid:
                    selected_strategies.append(s)
                    break

        # 如果没找到3条，用默认的补齐（2026-11-01 P1-1：安全策略优先，
        # 不再盲目按 STRATEGY_LIBRARY 顺序回填——那会绕过对抗闸门把被 veto 的
        # 战术重新混进 top3。补位时记 warning，便于观测兜底频率。）
        if len(selected_strategies) < 3:
            logger.warning("策略补齐：推荐命中 %d 条，不足 3，按 safe 优先补位（不过对抗闸）",
                           len(selected_strategies))
            for s in self.STRATEGY_LIBRARY:
                if s in selected_strategies:
                    continue
                # safe 优先：先补安全策略，再补其他
                if s.get("id") == "safe" or len(selected_strategies) >= 1:
                    selected_strategies.append(s)
                    if len(selected_strategies) >= 3:
                        break

        gen_errors: List[Dict] = []  # #10 转译后的错误清单（原因+下一步）

        # 2026-11-13: 代聊主链路的输入侧 Token 预算。
        # 三个候选共用同一批上下文，只有 _style_goal 不同——因此把稳定段放前面、
        # 易变段（战术目标）放最后，既能在超预算时优先保关键段，也能让上游
        # prefix cache 在三次调用间命中同一前缀。
        _max_input_tokens = 8000
        try:
            _cfg = getattr(self.llm_gateway, "config", None)
            if _cfg is not None:
                _max_input_tokens = int(
                    _cfg.get("llm.context.max_input_tokens", 8000) or 0)
        except Exception:
            _max_input_tokens = 8000
        _prompt_budget = _max_input_tokens if _max_input_tokens > 0 else 10 ** 9

        # === E2（20261119）：按需观察——点名 → 拉取 → 组装；失败全量回退 ===
        observe_sel: Dict = {"mode": "fallback_full", "selected": [],
                             "reason": "disabled"}
        if self._observe_enabled(_pid):
            _ids, _reason = self._observe_pick_evidence(_pid, safe_message, game_ref)
            if _ids:
                observe_sel = {"mode": "on_demand", "selected": _ids,
                               "reason": _reason}
            else:
                observe_sel = {"mode": "fallback_full", "selected": [],
                               "reason": _reason}
        # 仅点名的证据才拉取；未点名不拉取、不进 prompt。
        _sel = observe_sel["selected"]
        _on_demand = observe_sel["mode"] == "on_demand"
        mem_block = kn_block = pred_block = ""
        if _on_demand:
            if "memory_recall" in _sel:
                mem_block = self._fetch_memory_recall_block(_pid, safe_message)
            if "knowledge" in _sel:
                kn_block = self._fetch_knowledge_block(safe_message)
            if "prediction" in _sel:
                pred_block = self._fetch_prediction_block(_pid)
        ctx["observe_selection"] = observe_sel
        self.last_observe_selection = observe_sel

        # === 节律耦合（20261125）：钟摆同步的"频率/幅度/能量"读数 ===
        # 只读最近 400 条本地消息，纯规则、零 LLM；失败只降级为空段落。
        rhythm_block, rhythm_result = "", {}
        try:
            rhythm_block, rhythm_result = self._fetch_rhythm_block(_pid)
        except Exception as _e:  # noqa: BLE001
            logger.warning("节律耦合接入失败（降级跳过，不影响主链路）：%s", _e)
        ctx["rhythm_coupling"] = rhythm_result
        self.last_rhythm = rhythm_result

        for style in selected_strategies[:3]:
            # P0#5：剥离「恋爱顾问」角色前缀，只保留战术目标/语气指令；
            # 模型角色=用户本人（需求日志：产物要直接填进微信输入框，不能是分析口吻）。
            _style_text = style["prompt"]
            _role_marker = "你是一个恋爱顾问，正在帮用户生成一条"
            if _role_marker in _style_text:
                _tail = _style_text.split(_role_marker, 1)[1]
                _tail = _tail.split("。", 1)[1] if "。" in _tail else _tail
                _style_goal = "本条回复的目标与语气：" + _tail.strip()
            else:
                _style_goal = _style_text

            _role_text = (
                "你是用户本人，正在微信上回复喜欢的人。你说的每一句话都会直接"
                "发给对方，请用你自己的口吻、像平时发微信聊天一样自然地回复。"
            )
            _sections = [
                # 稳定段在前：角色 → 关系状态 → 辅助上下文 → 档案/对话 → 当前消息
                Section("role", _role_text, priority=10),
                # R-0273：角色定义唯一源（chat_view）读取的语气/禁用约束段；
                # 空串时 compile_sections 自动跳过，不改变旧 prompt 字节。
                Section("role_guard", _build_role_guard_block(), priority=9),
                Section("game_ref", f"【关系上下文引用】{game_ref}", priority=9),
                # 节律耦合读数：只调语气/长度，空串时 compile_sections 自动跳过
                Section("rhythm", rhythm_block, priority=8),
                # 回复分诊：只调候选能量，空串时自动跳过，默认关时旧 prompt 不变
                Section("reply_triage", reply_triage_block, priority=8),
                Section("dogmaster", dogmaster_block, priority=7),
                Section("self_study", self_study_block, priority=6),
            ]
            # E2 按需观察：证据段只装点名的；开关关闭 / 回退全量时条件恒真，
            # 段序与今天逐段一致，保证 fallback prompt 与旧行为字节级相同。
            if not _on_demand or "residue" in _sel:
                # R-0250 ②：按需渲染——仅在需要注入时才调 provider 取数；
                # 未点名（on_demand 且未选）不渲染、不读库。
                if not residue_block:
                    _provider = ctx.get("residue_provider")
                    if callable(_provider):
                        residue_block = _provider()
                _sections.append(Section("residue", residue_block, priority=7))
            if _on_demand and mem_block:
                _sections.append(Section("memory_recall", mem_block, priority=7))
            if not _on_demand or "profile" in _sel:
                _sections.append(Section(
                    "profile", f"对方的人设档案：{safe_profile or '暂无'}",
                    priority=7))
            if _on_demand and kn_block:
                _sections.append(Section("knowledge", kn_block, priority=7))
            if not _on_demand or "chat_window" in _sel:
                _sections.append(Section(
                    "context", f"对话上下文：{safe_context or '暂无'}",
                    priority=8, trim_mode="tail"))
            if _on_demand and pred_block:
                _sections.append(Section("prediction", pred_block, priority=7))
            _sections.extend([
                Section("message", f"对方刚说的话：{safe_message}", priority=9),
                # 易变段放最后：三次候选只有这一段不同，最大化共享前缀。
                Section("style", _style_goal, priority=8, min_tokens=20),
                Section(
                    "output_rule",
                    "只输出一条可直接发送的微信消息本身，不要解释、不要分析、"
                    "不要加引号、不要输出其他任何内容。",
                    priority=10,
                ),
            ])
            system_prompt, _prompt_stats = compile_sections(
                _sections, _prompt_budget)
            # 挂在实例上，供 UI/日志/回归核对「省了多少」；不改变调用契约。
            self.last_prompt_budget = _prompt_stats.as_dict()

            # §4.3.1：候选来源标注（模型生成 / 离线示例 / 降级重试），不猜、按真实分支写
            gen_source = "llm" if self.llm_gateway else "mock"
            try:
                if self.llm_gateway:
                    # P1-6: 不再硬编码 l3——按配置/网关实际能力动态选 l3→l2→l1。
                    # 网关内部仍有完整降级链，这里只是决定从哪档起步。
                    reply = self.llm_gateway.chat(
                        system_prompt=system_prompt,
                        user_prompt=safe_message,
                        complexity=self._pick_complexity(),
                        temperature=0.8,
                        max_tokens=200,
                    )
                else:
                    # 无 LLM 网关时的诚实兜底（mock）
                    reply = self._mock_reply(style["id"], safe_message)
            except Exception as e:
                # #8 生成失败：先按通道穷尽重试；#10 用 ErrorTranslator 把异常
                # 转成「原因+下一步」，不再裸抛 "（生成失败，请重试）" / TypeName: exc
                reply, translated = self._recover_generation_failure(
                    e, style, safe_message)
                gen_source = "fallback"
                gen_errors.append(translated)
                logger.warning("生成回复失败，已转译：%s",
                               translated.get("short_reason"))

            reply = (reply or "").strip()

            # ③ 出 LLM 后：decode（学术词→口语，按 v2.1 高敏感反向表）
            reply = self.safety.decode(reply)
            # === 项B #19（2026-11-19）：六类操纵红线候选拦截（生成处第一道门）===
            # blocked → 丢弃原句，rewrite 替换并二次 check；整条丢弃返回 None。
            reply = self._apply_redline_gate(reply)
            if reply is None:
                continue
            # ④ decode 后残留敏感词检查（True = 仍含敏感词，需人工过目）
            #    D5-2（2026-11-11）：补「学术词残留」检测——decode 已把无歧义学术词
            #    回换口语，但歧义词（入住酒店/亲密接触/自伤/性交易）故意不回换，
            #    命中则并入 safety_leak → needs_review 复核标记 + 填入拦截（用户拍板双做）。
            _academic_hits = self.safety.contains_unreverted_academic(reply)
            safety_leak = self.safety.contains_sensitive(reply) or bool(_academic_hits)

            _pop_entry = (population_block.get("per_strategy") or {}).get(style["id"]) or {}
            # === B3（20261119）：真实概率——本 reply 单独进 next_step_predictor 分桶统计 ===
            # 不再挂 STRATEGY_LIBRARY 写死"经验："串；成功率/CI 由真实 Y 桶计数 +
            # wilson_ci 算出，样本不足显式降级「样本不足（N=<n>）」，绝不编数。
            prob_block = _evaluate_candidate_prob_block(
                cand_predictor, reply, style, user_message)
            _sr = prob_block.get("success_rate")
            replies.append({
                "style_id": style["id"],
                "style_name": style["name"],
                "description": style.get("description") or style.get("tactic", ""),
                # UI 卡片契约字段（后续事件概率 + 风险等级，不是好感度增量）
                "style": style["name"],
                # B3：outcome_prob 改为真实推演展示串（数值 or 样本不足注记）；
                # 旧写死经验串已移除，outcome_prob_empirical=False（非历史经验值）。
                "outcome_prob": _format_prob_display(prob_block),
                "outcome_prob_empirical": False,
                # B3：结构化概率位（全部算出来的数值，非常量占位）
                "success_rate": _sr,
                "ci_low": prob_block.get("ci_low"),
                "ci_high": prob_block.get("ci_high"),
                "sample_size": prob_block.get("sample_size", 0),
                "successes": prob_block.get("successes"),
                "outcomes": prob_block.get("outcomes", []),
                "empirical": prob_block.get("empirical", False),
                "prob_source": prob_block.get("source", "insufficient"),
                "prob_note": prob_block.get("note", ""),
                "prob": (f"{_sr * 100:.1f}%" if isinstance(_sr, (int, float)) else ""),
                "risk_level": style["risk_level"],
                # 文本：新旧双契约
                "reply_text": reply,
                "text": reply,
                # §4.3.1：来源标注（llm=模型生成 / mock=离线示例 / fallback=降级重试）
                "source": gen_source,
                # 安全与上下文元数据
                "safety_leak": safety_leak,
                "needs_review": safety_leak and self.human_review_enabled,
                # D5-2: 命中的学术残留词（空列表=干净）；供复核展示/调试
                "safety_academic_hits": _academic_hits,
                # C69（2026-11-12）：群体层结论进 UI——"这句话她妈/闺蜜会怎么读"。
                # 只有群体推演真跑出来才带值；空串表示"这一轮没有群体结论"，UI 不显示。
                "population_risk": _pop_entry.get("risk_level") or "",
                "population_hint": _population_hint(_pop_entry),
                "game_state": game_state,
                # 2026-11-01 P1-4：存本条回复自己的 system_prompt，
                # CriticLoop 重做时用，避免取到外层循环最后一个战术的值。
                "_sys": system_prompt,
            })

        # 项B #19：全部候选被红线拦截 → 安全兜底，不返回空列表
        if not replies:
            _fb = "本条建议不适合给出，换个更坦诚的说法"
            logger.warning("红线拦截：全部候选命中，返回安全兜底：%s", _fb)
            replies.append({
                "style_id": "redline_fallback",
                "style_name": "安全兜底",
                "description": "候选全部命中操纵红线后的安全替代",
                "style": "安全兜底",
                # 批2A：兜底候选概率位保持空串（不挂任何概率）；B3 结构化位置空降级
                "outcome_prob": "",
                "outcome_prob_empirical": False,
                "success_rate": None,
                "ci_low": None,
                "ci_high": None,
                "sample_size": 0,
                "successes": None,
                "outcomes": [],
                "empirical": False,
                "prob_source": "insufficient",
                "prob_note": "",
                "prob": "",
                "risk_level": "低",
                "reply_text": _fb,
                "text": _fb,
                "safety_leak": False,
                "needs_review": False,
                "safety_academic_hits": [],
                "population_risk": "",
                "population_hint": "",
                "game_state": game_state,
                "_sys": "",
            })

        ctx["adversarial_log"] = adversarial_log
        ctx["last_system_prompt"] = locals().get("system_prompt", "")
        return replies, gen_errors, recommended_ids

    # ------------------------------------------------------------------ #
    # R-0253（C78 ① 输出层）：八维去AI排序 + 硬淘汰
    #   开关 chat.output.deai_ranking 默认关；关→replies 原样零改动。
    # ------------------------------------------------------------------ #
    def _deai_ranking_enabled(self) -> bool:
        """读取 chat.output.deai_ranking；fail-closed（无 config/异常→False）。"""
        cfg = getattr(self.llm_gateway, "config", None)
        if cfg is None:
            return False
        try:
            return bool(cfg.get("chat.output.deai_ranking", False))
        except Exception:  # noqa: BLE001
            return False

    def _candidate_mmr_enabled(self) -> bool:
        """读取 chat.output.candidate_mmr；fail-closed（无 config/异常→False）。"""
        cfg = getattr(self.llm_gateway, "config", None)
        if cfg is None:
            return False
        try:
            return bool(cfg.get("chat.output.candidate_mmr", False))
        except Exception:  # noqa: BLE001
            return False

    def _apply_candidate_mmr(self, ctx: Dict, replies: List[Dict]) -> List[Dict]:
        """按 MMR 重排候选，提升 3 条候选的角度差异；默认关。

        只重排、不增删；分数取 ``score``/``prob``，都缺失时按原顺序递减。
        关→原样返回，零改动；开→把新顺序和每步分数写进 wiring_debug。
        """
        if not self._candidate_mmr_enabled() or len(replies) < 2:
            return replies
        try:
            from services.candidate_mmr import mmr_select  # noqa: WPS433

            payload: List[Dict] = []
            for idx, cand in enumerate(replies):
                if not isinstance(cand, dict):
                    return replies
                text = (cand.get("text") or cand.get("reply_text") or "").strip()
                payload.append({
                    "item": cand,
                    "text": text,
                    "score": cand.get("score", cand.get("prob", 1.0 / (idx + 1))),
                    "_idx": idx,
                })
            ranked = mmr_select(payload, lambda_mult=0.7, text_key="text")
            debug = ctx.setdefault("wiring_debug", {})
            debug["candidate_mmr"] = [
                {"index": p["_idx"], "score": p["score"]} for p in ranked
            ]
            return [p["item"] for p in ranked]
        except Exception as e:  # noqa: BLE001 - 排序失败只回退，不影响主链
            logger.warning("candidate_mmr 重排失败，保留原顺序: %s", e)
            return replies

    def _apply_deai_ranking(self, ctx: Dict, replies: List[Dict]) -> List[Dict]:
        """开关开→八维排序＋硬淘汰；关→原样返回，零改动。

        全淘汰时保留原候选并记 warning，绝不静默清空；命中规则写进
        wiring_debug["deai_elimination"]，排序结果写 wiring_debug["deai_ranking"]。
        """
        if not self._deai_ranking_enabled():
            return replies
        wiring_debug = ctx.get("wiring_debug", {})
        her_message = ctx.get("safe_message") or ""
        kept: List[Dict] = []
        eliminated: List[Dict] = []
        for src_idx, cand in enumerate(replies):
            text = (cand.get("text") or cand.get("reply_text") or "").strip()
            rules = _deai_hard_eliminate(text, her_message)
            if rules:
                eliminated.append({
                    "index": src_idx, "rules": rules,
                    "preview": text[:24],
                })
                logger.warning(
                    "R-0253 硬淘汰 idx=%d 命中=%s 预览=%s",
                    src_idx, rules, text[:24])
                continue
            score, dims = _deai_score(text, her_message)
            kept.append({"cand": cand, "score": score,
                         "dims": dims, "src_idx": src_idx})
        if not kept:
            wiring_debug["deai_elimination"] = eliminated
            logger.warning("R-0253 全淘汰→保留原候选（不静默清空）")
            return replies
        kept.sort(key=lambda k: k["score"], reverse=True)
        wiring_debug["deai_elimination"] = eliminated
        wiring_debug["deai_ranking"] = [
            {"index": k["src_idx"], "score": k["score"], "dims": k["dims"]}
            for k in kept
        ]
        return [k["cand"] for k in kept]

    def _run_quality_gates(self, ctx: Dict, replies: List[Dict],
                             recommended_ids: List[str], last_system_prompt: str):
        """P2-2 段3：质检（CriticLoop 带批评重做 + QA 四闸口）。"""
        safe_message = ctx["safe_message"]
        user_message = ctx["user_message"]
        wiring_debug = ctx["wiring_debug"]
        system_prompt = last_system_prompt
        # === #4 CriticLoop：对每条回复跑轻量质检，不达标带批评重做一次 ===
        critic_log: List[Dict] = []
        try:
            from services.critic_loop import CriticLoop
            critic = CriticLoop()
            for _item in replies:
                def _quality(cand, _t=_item.get("text", ""), _msg=safe_message):
                    import re as _re
                    text = (cand or "").strip()
                    issues = []
                    if not text:
                        issues.append("回复为空")
                    if len(text) < 4:
                        issues.append(f"回复过短({len(text)}字)")
                    if len(text) > 300:
                        issues.append(f"回复过长({len(text)}字)")
                    for ph in ("TODO", "FIXME", "占位", "XXX", "【待", "（生成失败"):
                        if ph in text:
                            issues.append(f"含占位符:{ph}")
                    # === P0#4 输出质量闸：拒答/复读上文/system prompt 泄漏 ===
                    # (a) 拒答或道歉式元话术（模型以"AI/助手"身份说话，而不是用户本人）
                    for _bad in ("作为AI", "作为一个AI", "作为人工智能", "作为语言模型",
                                 "我是AI", "我是一个AI", "人工智能助手",
                                 "我无法代替", "我无法替你", "我不能代替",
                                 "我没办法代替", "抱歉，我不能", "对不起，我不能"):
                        if _bad in text:
                            issues.append(f"拒答/道歉元话术:{_bad}")
                            break
                    # (b) 复读上文：剥标点后，对方原话仍是候选的子串
                    try:
                        _punc = r"[\s，。！？、：:；;,.!?'\"“”‘’\[\]【】()（）~～…-]"
                        _msg_n = _re.sub(_punc, "", _msg or "")
                        _cand_n = _re.sub(_punc, "", text)
                        if len(_msg_n) >= 8 and _msg_n in _cand_n:
                            issues.append("复读上文")
                    except Exception:
                        pass
                    # (c) system prompt 泄漏：把角色/游戏状态/档案设定吐出来
                    for _leak in ("你是用户本人", "恋爱顾问", "恋爱助手", "【游戏状态】",
                                  "【关系上下文", "人设档案", "对话上下文",
                                  "【前置编排器", "狗头军师", "好感度", "亲密度",
                                  "本条回复的目标"):
                        if _leak in text:
                            issues.append(f"提示词泄漏:{_leak}")
                            break
                    return {"passed": not issues, "critique": "；".join(issues)}

                def _revise(_cand, _critique, _sid=_item.get("style_id", ""),
                            _sys=_item.get("_sys", system_prompt), _msg=safe_message):
                    # P1-12：critic 发现不合格要"带批评重做一次"——优先真调 LLM，
                    #        把 critique 作为附加批评喂回去重新生成；LLM 不可用/失败再 fallback mock。
                    try:
                        if self.llm_gateway is not None:
                            revised_user = (
                                (_msg or "")
                                + f"\n\n但上一版回复不合格：{_critique or '不够好'}。"
                                  "请针对问题重新生成一条更合适的回复，"
                                  "直接输出回复内容，不要解释，不要加引号。"
                            )
                            out = self.llm_gateway.chat(
                                system_prompt=_sys,
                                user_prompt=revised_user,
                                complexity=self._pick_complexity(),
                                temperature=0.8,
                                max_tokens=200,
                            )
                            out = self.safety.decode((out or "").strip())
                            if out and out.strip():
                                return out.strip()
                    except Exception as e:
                        logger.warning("[P1-12] 带批评重做 LLM 调用失败，fallback mock：%s", e)
                    try:
                        return self._mock_reply(_sid, _msg)
                    except Exception:
                        return _cand

                verdict = critic.run(
                    _item.get("text", ""), quality_fn=_quality,
                    max_rounds=2, revise_fn=_revise,
                )
                if verdict.get("passed"):
                    _item["quality"] = "passed"
                else:
                    # 到上限仍不合格：如实标记，不假装通过
                    _final = verdict.get("final")
                    if _final:
                        _item["text"] = _final
                        _item["reply_text"] = _final
                    _item["quality"] = "critic_failed"
                _hist = verdict.get("history") or [{}]
                critic_log.append({
                    "style_id": _item.get("style_id"),
                    "passed": bool(verdict.get("passed")),
                    "rounds": verdict.get("rounds"),
                    "stopped_reason": verdict.get("stopped_reason"),
                    "critique": _hist[-1].get("critique", "") if _hist else "",
                })
        except Exception as e:
            logger.warning("critic_loop 接入失败（降级跳过）：%s", e)
        wiring_debug["critic_log"] = critic_log

        # === #2 QA 四闸口：路由后/中段/需求/交付前轻量检查，不合格只记不阻塞 ===
        gates_out: Dict = {}
        try:
            from services.qa_gates import QAGates
            qg = QAGates()
            gates_out["after_route"] = qg.gate_after_route({
                "intent": (user_message or "")[:80],
                "route": "->".join(str(x) for x in recommended_ids),
                "needs_clarification": False,
            })
            _mid_arts = [k for k in ("adversarial_log", "emotion_result",
                                     "compass_result") if wiring_debug.get(k)]
            gates_out["midstream"] = qg.gate_midstream({
                "artifacts": _mid_arts,
                "summary": f"recommended_ids={recommended_ids}",
                "drifted": False,
            })
            _joined = "\n".join(r.get("text", "") for r in replies)
            gates_out["requirement"] = qg.gate_requirement({
                "deliverable": _joined,
                "satisfies_intent": bool(replies),
                "coverage": [r.get("style_id") for r in replies],
            }, user_intent=(user_message or "")[:40])
            _empty = [r.get("style_id") for r in replies
                      if not (r.get("text") or "").strip()]
            _short = [r.get("style_id") for r in replies
                      if 0 < len((r.get("text") or "").strip()) < 4]
            gates_out["before_delivery"] = qg.gate_before_delivery({
                "has_vulnerability": any(r.get("safety_leak") for r in replies),
                "todo_markers": sum(
                    1 for r in replies
                    if any(ph in (r.get("text") or "")
                           for ph in ("TODO", "FIXME", "占位"))),
                "missing_files": _empty,
                "opens_cleanly": True,
            })
            # 输出前闸：空/过短回复打 needs_review（只标记，不硬阻塞 mock）
            if _empty or _short:
                for r in replies:
                    if (not (r.get("text") or "").strip()
                            or len((r.get("text") or "").strip()) < 4):
                        r["needs_review"] = True
        except Exception as e:
            logger.warning("qa_gates 接入失败（降级跳过）：%s", e)
        wiring_debug["qa_gates"] = gates_out

        # === P0-3: 三条候选相似度闸——防止"今天好累啊"三条都"辛苦了..."开头 ===
        # 用 difflib.SequenceMatcher 算两两相似度，>0.6 触发重做一次（换意图方向），
        # 重做后仍 >0.6 则保留并记 warning（不死循环）。
        sim_log: List[Dict] = []
        try:
            import difflib as _difflib
            texts = [(r.get("text") or "").strip() for r in replies]
            if len(texts) >= 2 and all(texts):
                # 意图方向映射（safe=安慰共情 / push=推进邀约 / probe=试探提问）
                _intent_hint = {
                    "safe": "以安慰、共情为主，表达理解和陪伴",
                    "push": "以推进关系为主，可邀约或深入话题",
                    "probe": "以试探、提问为主，引导对方多说",
                }
                # 第一轮：两两相似度
                pairs = []
                for i in range(len(texts)):
                    for j in range(i + 1, len(texts)):
                        ratio = _difflib.SequenceMatcher(
                            None, texts[i], texts[j]
                        ).ratio()
                        pairs.append((i, j, ratio))
                        sim_log.append({"pair": [i, j], "ratio": round(ratio, 3)})
                # 找最相似的一对
                pairs.sort(key=lambda x: -x[2])
                worst_i, worst_j, worst_ratio = pairs[0]
                # 辅助信号：开头4字相同（直接针对"三条都'辛苦了...'开头"问题）
                _prefix_hit = False
                for i in range(len(texts)):
                    for j in range(i + 1, len(texts)):
                        if (len(texts[i]) >= 4 and len(texts[j]) >= 4
                                and texts[i][:4] == texts[j][:4]):
                            _prefix_hit = True
                            sim_log.append({
                                "prefix_duplicate": [i, j],
                                "prefix": texts[i][:4],
                            })
                # 如果最相似对 > 0.6 或开头4字重复，重做其中一条
                # （选 style_id 非 safe 的那条，因为 safe 通常是安慰，push/probe 更容易换方向）
                if worst_ratio > 0.6 or _prefix_hit:
                    redo_idx = worst_j if replies[worst_j].get("style_id") != "safe" else worst_i
                    sid = replies[redo_idx].get("style_id", "")
                    hint = _intent_hint.get(sid, "换一个完全不同的表达方式")
                    logger.info(
                        "P0-3 相似度闸：replies[%d]与[%d]相似度%.2f%s，重做[%d](%s)",
                        worst_i, worst_j, worst_ratio,
                        "（开头重复）" if _prefix_hit and worst_ratio <= 0.6 else ">0.6",
                        redo_idx, sid,
                    )
                    # 调 LLM 重做（不可用则跳过，保留原文）
                    if self.llm_gateway is not None:
                        try:
                            redo_user = (
                                f"对方说：{safe_message}\n\n"
                                f"之前生成的回复太雷同了（相似度{worst_ratio:.2f}），"
                                f"请换一个完全不同的角度和措辞。要求：{hint}。"
                                f"直接输出回复内容，不要解释，不要加引号。"
                            )
                            new_text = self.llm_gateway.chat(
                                system_prompt=last_system_prompt,
                                user_prompt=redo_user,
                                complexity=self._pick_complexity(),
                                temperature=0.9,
                                max_tokens=200,
                            )
                            new_text = self.safety.decode((new_text or "").strip())
                            if new_text and new_text.strip():
                                replies[redo_idx]["text"] = new_text.strip()
                                replies[redo_idx]["reply_text"] = new_text.strip()
                                # 重算相似度
                                texts[redo_idx] = new_text.strip()
                                new_ratio = _difflib.SequenceMatcher(
                                    None, texts[worst_i], texts[worst_j]
                                ).ratio()
                                sim_log.append({
                                    "redo_idx": redo_idx,
                                    "new_ratio": round(new_ratio, 3),
                                })
                                logger.info(
                                    "P0-3 重做后相似度：%.2f（原%.2f）",
                                    new_ratio, worst_ratio,
                                )
                                if new_ratio > 0.6:
                                    # 第二轮（最后一次）换更强约束——换开场字、换句式、只留一个意图
                                    logger.info(
                                        "P0-3 第一轮重做仍>0.6（%.2f），进入第二轮强约束重做",
                                        new_ratio,
                                    )
                                    try:
                                        redo_user2 = (
                                            f"对方说：{safe_message}\n\n"
                                            f"已有两条回复几乎一模一样。请写一条明显不同的："
                                            f"换开场字、换句式长短、只表达一个意图（{hint}）。"
                                            f"不要复述对方的话，不要解释，不要加引号。"
                                        )
                                        new_text2 = self.llm_gateway.chat(
                                            system_prompt=last_system_prompt,
                                            user_prompt=redo_user2,
                                            complexity=self._pick_complexity(),
                                            temperature=1.0,
                                            max_tokens=200,
                                        )
                                        new_text2 = self.safety.decode((new_text2 or "").strip())
                                        if new_text2 and new_text2.strip():
                                            replies[redo_idx]["text"] = new_text2.strip()
                                            replies[redo_idx]["reply_text"] = new_text2.strip()
                                            texts[redo_idx] = new_text2.strip()
                                            ratio2 = _difflib.SequenceMatcher(
                                                None, texts[worst_i], texts[worst_j]
                                            ).ratio()
                                            sim_log.append({
                                                "redo2_idx": redo_idx,
                                                "ratio2": round(ratio2, 3),
                                            })
                                            if ratio2 > 0.6:
                                                logger.warning(
                                                    "P0-3 两轮重做仍>0.6（%.2f），标记同源降级",
                                                    ratio2,
                                                )
                                                sim_log.append({"warning": "still_high_after_2"})
                                                for _r in replies:
                                                    _r["similarity_degraded"] = True
                                            else:
                                                logger.info("P0-3 第二轮重做生效：%.2f", ratio2)
                                    except Exception as e2:
                                        logger.warning("P0-3 第二轮重做失败：%s", e2)
                                        sim_log.append({"error2": str(e2)})
                        except Exception as e:
                            logger.warning("P0-3 LLM 重做失败（保留原文）：%s", e)
                            sim_log.append({"error": str(e)})
        except Exception as e:
            logger.warning("P0-3 相似度闸异常（降级跳过）：%s", e)
        wiring_debug["similarity_gate"] = sim_log

        return replies, gates_out

    def _assemble_result(self, ctx: Dict, replies: List[Dict],
                          gen_errors: List[Dict], recommended_ids: List[str],
                          gates_out: Dict):
        """P2-2 段4：交付（五环检查 + 路由回填 + 接线快照收尾 + 结果组装）。"""
        game_state = ctx["game_state"]
        delay_suggestion = ctx["delay_suggestion"]
        wiring_debug = ctx["wiring_debug"]
        emotion_result = ctx.get("emotion_result")
        glide_result = ctx.get("glide_result")
        deception_result = ctx.get("deception_result")
        adversarial_log = ctx.get("adversarial_log")
        compass_result = ctx.get("compass_result")
        # === #3 五环检查：组装 result 前跑一次，缺环写进 result["_gates"] ===
        rings_missing: List = []
        delivery_flag = ""
        try:
            from services.five_ring_gate import FiveRingGate
            fr = FiveRingGate()
            _verdict_ok = all(
                g.get("passed", True) for g in gates_out.values()
            ) if gates_out else True
            fr.check({
                "main_hub": bool(replies),
                "data_source": bool(game_state) or bool(wiring_debug.get("emotion_result")),
                "analysis": bool(wiring_debug.get("adversarial_log"))
                            or bool(wiring_debug.get("compass_result")),
                "expression": bool(replies),
                "verification": _verdict_ok,
            }, task_type="creative")
            rings_missing = fr.missing_rings()
            if not fr.is_closed():
                delivery_flag = "rings_incomplete"  # 仍返回，仅打旗标
        except Exception as e:
            logger.warning("five_ring_gate 接入失败（降级跳过）：%s", e)

        # === #13 路由回填：对抗校验后最终保留的 recommended_ids 记为成功路径 ===
        try:
            from services.route_backfill import RouteBackfill
            rb = RouteBackfill()
            _ids = [str(x) for x in recommended_ids]
            rb.record_path("chat_reply", _ids,
                           success=bool(replies),
                           score=1.0 if replies else 0.0)
            wiring_debug["route_backfill"] = {
                "recorded_path": _ids,
                "preferred_path": rb.preferred_path("chat_reply"),
                "stats": rb.stats("chat_reply"),
            }
        except Exception as e:
            logger.warning("route_backfill 接入失败（降级跳过）：%s", e)

        # #10 转译错误清单附进 wiring_debug
        wiring_debug["generation_errors"] = gen_errors

        # 收集接线快照（各变量在推荐器 try 内定义，用 locals 安全取，缺省留空）
        for _k in ("emotion_result", "glide_result", "deception_result",
                   "adversarial_log", "compass_result"):
            try:
                _v = locals().get(_k)
                if _v:
                    wiring_debug[_k] = _v
            except Exception:
                pass
        wiring_debug["recommended_ids"] = recommended_ids
        wiring_debug["rhythm_coupling"] = ctx.get("rhythm_coupling") or {}

        # R7-G6a / 4.3.1：三分支回复建议挂"后续剧本" + 教程库检索源（全程降级安全）
        try:
            _scene_name = ""
            _pers_type = ""
            if isinstance(game_state, dict):
                _scene_name = str(game_state.get("scene") or game_state.get("scene_name") or "")
                _pers_type = str(game_state.get("persona_type") or game_state.get("personality") or "")
            _attach_followup_and_tutorials(replies, scene=_scene_name, persona_type=_pers_type)
        except Exception as e:  # noqa: BLE001
            logger.debug("followup/tutorial 挂载失败（忽略）: %s", e)

        # 附加拟真延迟建议 + 会话状态（整体返回，不是每条都重复）
        result = _ResultDict({
            "replies": replies,
            "delay_suggestion": delay_suggestion,
            "session_state": self.session_state,
            "human_review_enabled": self.human_review_enabled,
            # 分诊结论提升到顶层：UI/调用方不必再挖 _wiring_debug
            "reply_triage": ctx.get("reply_triage") or {},
            # #38 接线快照（冒烟脚本 dump 用；生产可忽略此字段）
            "_wiring_debug": wiring_debug,
            # 节律耦合读数（频率/幅度/能量/旋钮；ok=False 时只有 reason）
            "rhythm_coupling": ctx.get("rhythm_coupling") or {},
            # === B 组新接：五环缺环 + 交付旗标（只加新字段，旧字段原样保留） ===
            "_gates": {
                "five_ring_missing": rings_missing,
                "delivery_flag": delivery_flag,
                "qa_gates": gates_out,
            },
        })
        return result


    def _recover_generation_failure(self, exc: Exception, style: Dict,
                                     safe_message: str):
        """#8/#10：单条回复生成抛异常时的通道补救 + 错误转译。

        流程：先用 ErrorTranslator 把异常译成「原因+下一步」；再用 ProblemSolver
        按"生成失败"场景穷尽通道补救一次——成功则用新结果，穷尽才如实失败、
        record_workaround 并以转译文案兜底。任一模块不可用只 warning，不炸主链路。

        Returns:
            (reply_text, translated_dict)
        """
        # --- #10 错误转译（原因+下一步，不再裸抛 TypeName: exc） ---
        translated: Dict = {}
        try:
            from services.error_translator import ErrorTranslator
            translated = ErrorTranslator().translate(
                exc, context=f"生成[{style.get('id', '?')}]回复")
        except Exception as e:
            logger.warning("ErrorTranslator 不可用（降级）：%s", e)
            translated = {
                "short_reason": "生成失败",
                "likely_cause": str(exc)[:160] or exc.__class__.__name__,
                "suggested_next_step": "请稍后重试",
                "classification": "unknown",
                "retryable": False,
            }

        # --- #8 ProblemSolver 通道补救 ---
        recovered = {"text": None}
        try:
            from services.problem_solver import ProblemSolver

            def _attempt(channel: Dict) -> bool:
                ch = channel.get("channel", "")
                try:
                    candidate = self._mock_reply(style.get("id", ""), safe_message)
                except Exception:
                    candidate = None
                if candidate and candidate.strip():
                    recovered["text"] = candidate.strip()
                    return True
                # 其余通道：给一条安全兜底话术（最小可用实现 / 如实报告）
                if ch in ("minimal_impl", "honest_report", "manual_steps",
                          "alternative_impl", "equivalent_fallback"):
                    recovered["text"] = "嗯，我知道了。你想聊点什么？"
                    return True
                return False

            solver = ProblemSolver()
            sol = solver.solve(scenario="生成失败", attempt_fn=_attempt)
            translated["problem_solver"] = {
                "resolved": bool(sol.get("resolved")),
                "channel_used": sol.get("channel_used"),
                "attempts": sol.get("attempts"),
                "exhausted": bool(sol.get("exhausted")),
            }
            if sol.get("resolved") and recovered["text"]:
                return recovered["text"], translated
            # 穷尽全部通道仍未打通：如实失败，用转译文案兜底
            reply_text = (
                f"（{translated.get('short_reason', '生成失败')}；"
                f"建议：{translated.get('suggested_next_step', '请重试')}）"
            )
            return reply_text, translated
        except Exception as e:
            logger.warning("ProblemSolver 不可用（降级）：%s", e)
            reply_text = (
                f"（{translated.get('short_reason', '生成失败')}；"
                f"建议：{translated.get('suggested_next_step', '请重试')}）"
            )
            return reply_text, translated

    def _mock_reply(self, style_id: str, user_message: str) -> str:
        """无 LLM 网关时的诚实兜底回复（mock，非真实模型输出）。

        真实 style_id 取自 STRATEGY_LIBRARY：safe/push/probe/detour/retreat/
        pull_away/tease/mirror/mystery/sincere。每条 mock 文案带"（离线示例·非模型生成）"
        后缀，让用户一眼知道这不是真实模型生成。gentle/humorous 旧分支保留兼容。
        """
        sid = (style_id or "").strip().lower()
        if sid == "safe":
            return "嗯嗯，我收到啦。你今天忙不忙？（离线示例·非模型生成）"
        if sid == "push":
            return "听你这么说，我还挺想见你的，周末要不要一起出来坐坐？（离线示例·非模型生成）"
        if sid == "probe":
            return "哦？那你心里是怎么想的呀，跟我说说？（离线示例·非模型生成）"
        if sid == "detour":
            return "说起来，你最近有没有遇到什么好玩的事？（离线示例·非模型生成）"
        if sid == "retreat":
            return "没事，我完全理解你的想法，别有压力。（离线示例·非模型生成）"
        if sid == "pull_away":
            return "哦，好。那你先忙吧。（离线示例·非模型生成）"
        if sid == "tease":
            return "你呀，就会说这种话逗我。（离线示例·非模型生成）"
        if sid == "mirror":
            return "嗯嗯，我也是这么觉得的。（离线示例·非模型生成）"
        if sid == "mystery":
            return "其实吧，我今天遇到件挺有意思的事，先不告诉你。（离线示例·非模型生成）"
        if sid == "sincere":
            return "说真的，我挺在意你的。（离线示例·非模型生成）"
        # 兼容旧测试/旧调用：gentle/humorous
        if sid == "gentle":
            return "我也想你了，你今天过得怎么样？（离线示例·非模型生成）"
        if sid == "humorous":
            return "哈哈，你这话说的，我都不知道怎么回了～（离线示例·非模型生成）"
        return "嗯，我知道了。那你接下来想干嘛？（离线示例·非模型生成）"


# =========================================================================== #
# R7-G6a / 4.3.1：回复建议三分支 → 后续剧本展示 + 教程库检索源接通
# --------------------------------------------------------------------------- #
# 两条纯/带降级的辅助：
#   build_followup_script()  —— 给某条回复建议生成"后续 2 步剧本"（对方这么接→你那么走）；
#   retrieve_tutorial_sources() —— 以当前场景去教程库(tutorial_engine.search_guides)检索
#       相关教程作为"检索源"，全程 try/except，取不到就返回 []，绝不炸主链路。
# =========================================================================== #
def build_followup_script(reply_text: str, persona_type: str = "",
                          scene: str = "") -> dict:
    """为一条回复建议生成「三分支后续剧本」（§4.3.1）。

    每支固定含三键：if_other（她这样接）/ then_you（你这样走）/ goal（这一支要拿到什么）；
    冷淡支额外带 trigger_task="关系降温修复"，供任务系统建单。
    同时保留旧两步视图 script（积极支 + 冷淡支），旧调用方零改动。

    Returns:
        {
          "reply": 原建议,
          "branches": [积极支, 含糊支, 冷淡支],   # 新增：严格三支
          "script":   [积极支, 冷淡支],           # 兼容：旧两步视图
          "scene":    scene,
        }
    """
    ptype = (persona_type or "").strip()
    branches = [
        {
            "kind": "positive",
            "if_other": "积极：接话、追问、或直接答应",
            "then_you": "顺着她接的那句多聊一句，再把话题收成一个具体邀约（时间＋地点＋一件事）。",
            "goal": "把这次互动落成一次确定的见面或下一步",
        },
        {
            "kind": "vague",
            "if_other": "含糊：说“看看吧/再说”、没正面回",
            "then_you": "不逼她表态，接一句轻松的（“行，你先忙，等你有空我再约”），当天不再追。",
            "goal": "不消耗好感，保住下一次开口的窗口",
        },
        {
            "kind": "cold",
            "if_other": "冷淡：只回一个字、不回、或说没空",
            "then_you": "收住，不解释不追问，回一句体面收尾（“好，那我不打扰你了”），转入低频。",
            "goal": "体面撤退，停止推进",
            "trigger_task": "关系降温修复",
        },
    ]
    if "回避" in ptype or "慢热" in ptype:
        branches[2]["then_you"] = ("不追问、不施压，隔半天用一件轻松的小事重新起话头，别连着发。")
    if "焦虑" in ptype:
        branches[0]["then_you"] = ("趁热给一个明确的下一步（具体时间＋地点），减少她的不确定感。")
    return {
        "reply": reply_text,
        "branches": branches,
        "script": [branches[0], branches[2]],
        "scene": scene or "",
    }


def retrieve_tutorial_sources(query: str, k: int = 3) -> list:
    """接通教程库检索源：用 query 去 tutorial_engine 检索 k 条相关教程。

    全程降级：tutorial_engine 不可用 / 无 DB / 抛错 → 返回 []，
    只做检索源接通，不影响回复建议主流程。
    """
    q = (query or "").strip()
    if not q:
        return []
    try:
        from services.tutorial_engine import TutorialEngine  # 延迟导入
    except Exception:
        return []
    try:
        eng = TutorialEngine()
        search = getattr(eng, "search_guides", None)
        if not search:
            return []
        hits = search(q) or []
        out = []
        for h in hits[:k]:
            if isinstance(h, dict):
                out.append({
                    "title": h.get("title") or h.get("summary") or "",
                    "guide_id": h.get("id") or h.get("guide_id") or "",
                })
            elif isinstance(h, str):
                out.append({"title": h, "guide_id": ""})
        return out
    except Exception as e:  # noqa: BLE001 - 检索源失败不阻断
        logger.debug("retrieve_tutorial_sources 降级为空: %s", e)
        return []


def _attach_followup_and_tutorials(replies: list, scene: str = "",
                                   persona_type: str = "") -> None:
    """原地给每条回复建议挂上 followup_script / tutorial_sources（降级安全）。"""
    if not replies:
        return
    try:
        tutorial_q = scene or (replies[0].get("text") if replies else "") or ""
        tutorials = retrieve_tutorial_sources(tutorial_q, k=3)
    except Exception:
        tutorials = []
    for r in replies:
        if not isinstance(r, dict):
            continue
        try:
            text = r.get("text", "") or r.get("message", "")
            script = build_followup_script(text, persona_type, scene)
            r["followup_script"] = script
            # §4.3.1：严格三支（积极/含糊/冷淡）单独存一份，UI 直接消费；
            # followup_script 里的 script 只保留旧两步视图，兼容老调用方。
            r["branches"] = script.get("branches", [])
            # §4.3.1：剧本来源必须标出来。当前是规则模板 v1，
            # 教程库检索分支话术（需求 L472）还没接，别把模板冒充成检索结果。
            r["branch_source"] = "template_v1"
            if tutorials:
                r["tutorial_sources"] = tutorials
        except Exception:
            continue


# 全局单例
_chat_assist = None

def get_chat_assist_service() -> ChatAssistService:
    """获取代聊服务单例。"""
    global _chat_assist
    if _chat_assist is None:
        _chat_assist = ChatAssistService()
    return _chat_assist

# -*- coding: utf-8 -*-
"""狗头军师四机制前置编排器（窄垂直切片，20261030）。

背景（WordBuddy/DeepSeek 审查结论）：
  四机制（承接→三分法→分支→语料兜底）在知识层全部命中
  （skills_archive\\2026-10-18_1200\\恋爱婚姻\\SKILL.md L79 三分法、
   dog-master 实战话术编排器 L23承接/L49分支、auto-expansion.md L20 路由注记），
  但 services\\ 引擎层此前只有零散字符串引用，无执行链。

本模块把四机制串成一条可单测的执行链，接入 chat_assist 出口；
**不动门禁链 / 六维评分 / 策略推荐器**，只在前置阶段产出结构化分析，
注入生成上下文，让 LLM 回复遵循「先承接 → 拆三分 → 走分支 → 兜底语料」。

四机制：
  ① 情绪承接判定：对方消息是否带情绪、是否需要先承接再给方案
  ② 三分法拆解：客观事实（可验证）/ 诠释猜测（对方可能的脑补）/ 情绪（对方情绪词）
     —— 回写记忆（memory 可用时）
  ③ 话术分支生成：积极（延展接住）/ 含糊（不追问，间隔再主动）/ 拒绝（停止方向，确认听到）
     —— 附时机 / 代价 / 后续发展
  ④ 语料按需兜底：pattern_library.match() 命中案例应对；无命中返回通用
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# ===================================================================== #
# 知识层对齐：承接/分支/三分法 的关键词库（与 skills_archive 原文同源）  #
# ===================================================================== #

# ① 情绪承接判定——情绪信号（对方消息中出现即视为需先承接）
EMOTION_SIGNALS: Dict[str, List[str]] = {
    "负面": [
        "难过", "伤心", "委屈", "崩溃", "哭", "烦", "焦虑", "慌",
        "生气", "气死", "愤怒", "失望", "心寒", "寒心", "累", "疲惫",
        "压力", "撑不住", "受不了", "想不开", "无助", "孤独", "失落",
        "害怕", "怕", "担心", "不安", "后悔", "自责", "愧疚",
    ],
    "正面": [
        "开心", "高兴", "兴奋", "激动", "太好了", "哈哈", "嘻嘻",
        "终于", "成功", "中奖", "升职", "夸我", "被表扬",
    ],
    "矛盾": [
        "又", "但是", "可是", "不过", "其实", "虽然", "一边", "纠结",
        "犹豫", "不知道该怎么办", "又气又",
    ],
}

# ② 三分法——客观事实信号（可验证行为）、诠释信号（脑补/猜测）
FACT_SIGNALS = ["他说", "她说", "发了", "没回", "回复", "约了", "去了",
                "看到", "发现", "消息", "电话", "视频", "见面", "迟到",
                "取消", "答应", "拒绝", "转账", "礼物", "朋友圈"]
INTERPRET_SIGNALS = ["我觉得", "我认为", "感觉", "好像", "可能", "应该",
                     "估计", "大概", "是不是", "难道", "肯定", "一定是",
                     "他就是", "她就是", "每次都", "从来都", "总是不"]

# ③ 话术分支——消息类型 → 分支方向（对应实战话术编排器 L49）
BRANCH_RULES: Dict[str, Dict] = {
    "倾诉": {  # 对方正在表达情绪/压力 → 承接为主
        "积极": "接住情绪 → 共情一句话 → 延展一个相关的小话题（给出口）",
        "含糊": "只接情绪不追问细节（不给压力），间隔后再自然转场",
        "拒绝": "不评判不否定（哪怕观点不同），先确认'听到了'再轻轻带过",
        "时机": "尽快回（情绪窗口），不要隔夜",
        "代价": "追问太深会触发防御；只给方案不给承接会显得冷",
    },
    "问询": {  # 对方在问问题/求证 → 给信息 + 带温度
        "积极": "正面回答 + 补一个'为什么/然后呢'引导延展",
        "含糊": "回答后不追问，留白让对方决定要不要继续",
        "拒绝": "不反问（避免像审讯），答完自然收束",
        "时机": "1-2 小时内即可，不需要秒回",
        "代价": "只答不延展=工具人；反问过密=像审讯",
    },
    "冲突": {  # 对方不满/指责/抱怨 → 承接 + 三分法拆解，先不辩解
        "积极": "先承接情绪（'你说的我听到了'）→ 复述事实 → 只澄清客观部分",
        "含糊": "承接情绪 + 不接指控细节（不给把柄），等对方冷却",
        "拒绝": "不反击不翻旧账（Gottman 四骑士红线），确认听到后暂停",
        "时机": "情绪高峰不要立刻辩；冷却 1-3 小时后再谈事实",
        "代价": "辩解=升级；反击=翻旧账；冷处理过久=逃避",
    },
    "分享": {  # 对方分享日常/好事 → 延展接住
        "积极": "接住 + 具体化提问（细节延展），让分享感被放大",
        "含糊": "回应 + 不追问，自然停留在当下",
        "拒绝": "不转移话题到自己身上（别把对方的高光抢走）",
        "时机": "及时回（分享有时效），最晚当天",
        "代价": "敷衍=对方以后不再分享；抢话=反感",
    },
    "沉默": {  # 对方已读不回/冷淡 → 不追责
        "积极": "发一个轻量、无压力的'在忙吗'式开场，不带质问",
        "含糊": "不发消息，等对方先开口（间隔 24h+）",
        "拒绝": "不连发不追问'为什么不回'（会触发回避）",
        "时机": "已读不回后等 24h+ 再轻触",
        "代价": "追问=压力；连发=暴露焦虑",
    },
    "推进": {  # 对方释放兴趣/主动靠近 → 承接 + 温和推进
        "积极": "接住 + 给一个具体化回应（如'下次一起去/那家店'）",
        "含糊": "接住但不承诺具体时间，保持余量",
        "拒绝": "不表现得过度渴望（保持节奏），但不要冷落",
        "时机": "对方主动时尽快回，热窗口不浪费",
        "代价": "过度热情=暴露需求感；冷落=扑灭对方勇气",
    },
}

# 默认消息类型
DEFAULT_MSG_TYPE = "问询"


@dataclass
class EmotionCheck:
    """① 情绪承接判定结果"""
    has_emotion: bool = False
    polarity: str = "neutral"        # negative / positive / mixed / neutral
    signals: List[str] = field(default_factory=list)
    need_soothe_first: bool = False  # 是否需要先承接情绪再给方案
    one_line: str = ""               # 给 LLM 的一句话指令


@dataclass
class ThreeWaySplit:
    """② 三分法拆解结果"""
    facts: List[str] = field(default_factory=list)        # 客观事实（可验证）
    interpretations: List[str] = field(default_factory=list)  # 诠释猜测（对方脑补）
    emotions: List[str] = field(default_factory=list)     # 情绪词
    one_line: str = ""                                     # 给 LLM 的一句话指令


@dataclass
class BranchPlan:
    """③ 话术分支生成结果"""
    msg_type: str = DEFAULT_MSG_TYPE
    active: str = ""        # 积极分支
    vague: str = ""         # 含糊分支
    refuse: str = ""        # 拒绝分支
    timing: str = ""        # 时机
    cost: str = ""          # 代价
    one_line: str = ""      # 给 LLM 的一句话指令


@dataclass
class PatternFallback:
    """④ 语料按需兜底结果"""
    matched: bool = False
    case_id: str = ""
    pattern: str = ""
    attribution: str = ""
    suggested_response: str = ""
    one_line: str = ""


@dataclass
class OrchestratorResult:
    """编排器完整输出"""
    emotion: EmotionCheck = field(default_factory=EmotionCheck)
    three_way: ThreeWaySplit = field(default_factory=ThreeWaySplit)
    branch: BranchPlan = field(default_factory=BranchPlan)
    pattern: PatternFallback = field(default_factory=PatternFallback)
    meta: Dict = field(default_factory=dict)  # 版本/耗时/降级标记

    def to_dict(self) -> Dict:
        d = asdict(self)
        return d

    def to_prompt_block(self) -> str:
        """把四机制结果压成一段注入生成上下文的提示块（窄切片不改门禁）。"""
        lines = ["【前置编排器·狗头军师四机制】"]
        if self.emotion.one_line:
            lines.append(f"承接：{self.emotion.one_line}")
        if self.three_way.one_line:
            lines.append(f"三分法：{self.three_way.one_line}")
        if self.branch.one_line:
            lines.append(f"分支：{self.branch.one_line}")
        if self.pattern.one_line:
            lines.append(f"语料：{self.pattern.one_line}")
        # 分支明细（仅给需要的）
        b = self.branch
        if b.msg_type:
            lines.append(
                f"（当前消息类型：{b.msg_type}；积极→{b.active}；"
                f"含糊→{b.vague}；拒绝→{b.refuse}；时机：{b.timing}；代价：{b.cost}）"
            )
        return "\n".join(lines)


# ===================================================================== #
# 编排器实现                                                             #
# ===================================================================== #
class DogMasterOrchestrator:
    """狗头军师四机制前置编排器（窄垂直切片）。

    用法（接入 chat_assist.generate_replies 出口）：
        orch = DogMasterOrchestrator()
        result = orch.run(user_message, context, contact_profile)
        prompt_extra = result.to_prompt_block()   # 注入生成上下文
    """

    VERSION = "0.1.0"

    def __init__(self, memory_recaller=None):
        # 懒加载：pattern_library 与 memory 都按需注入，便于单测与降级
        self._pattern_matcher = None
        self._memory = memory_recaller

    # ---------- 工具 ----------
    @staticmethod
    def _split_sentences(text: str) -> List[str]:
        return [s.strip() for s in re.split(r"[。！？!?；;\n]", text or "") if s.strip()]

    @staticmethod
    def _contains_any(text: str, words: List[str]) -> List[str]:
        text = text or ""
        return [w for w in words if w in text]

    # ---------- ① 情绪承接判定 ----------
    def check_emotion(self, message: str) -> EmotionCheck:
        msg = message or ""
        neg = self._contains_any(msg, EMOTION_SIGNALS["负面"])
        pos = self._contains_any(msg, EMOTION_SIGNALS["正面"])
        mix = self._contains_any(msg, EMOTION_SIGNALS["矛盾"])
        has = bool(neg or pos or mix)
        if (neg and pos) or mix:
            polarity = "mixed"
        elif neg:
            polarity = "negative"
        elif pos:
            polarity = "positive"
        else:
            polarity = "neutral"
        need_soothe = bool(neg) or (polarity == "mixed")
        # 一句话指令：先承接再给方案（承接 = 让对方感到'内容与情绪都被听见'）
        if need_soothe:
            if polarity == "negative":
                one = "对方带负面情绪，先承接情绪（共情/确认听到），再谈方案，不要直接给建议"
            else:
                one = "对方情绪矛盾，先承接'两者都听到'，再轻拆，不下结论"
        elif polarity == "positive":
            one = "对方情绪正面，接住并放大，不扫兴不抢话"
        else:
            one = "无明显情绪信号，正常回应即可，可带一句温度"
        return EmotionCheck(
            has_emotion=has, polarity=polarity,
            signals=(neg + pos + mix)[:8],
            need_soothe_first=need_soothe, one_line=one,
        )

    # ---------- ② 三分法拆解 ----------
    def three_way_split(self, message: str) -> ThreeWaySplit:
        """把对方消息拆成 事实 / 诠释 / 情绪 三栏。"""
        msg = message or ""
        sents = self._split_sentences(msg)
        facts, interps, emotions = [], [], []
        # 三分法：同一句可同时进多栏（情绪+诠释混合句不丢栏）
        facts, interps, emotions = [], [], []
        for s in sents:
            emo_hits = self._contains_any(s, EMOTION_SIGNALS["负面"]) + \
                       self._contains_any(s, EMOTION_SIGNALS["正面"])
            interp_hits = self._contains_any(s, INTERPRET_SIGNALS)
            fact_hits = self._contains_any(s, FACT_SIGNALS)
            if emo_hits:
                emotions.append(s)
            if interp_hits:
                interps.append(s)
            if fact_hits or (not (emo_hits or interp_hits) and len(s) >= 4):
                facts.append(s)
        # 兜底：空则整句入事实
        if not (facts or interps or emotions) and msg.strip():
            facts.append(msg.strip())
        one = (
            "三分法拆解：先说客观事实（可验证的），不接诠释（对方脑补的部分先不认同也不反驳），"
            "情绪先行承接。"
        )
        return ThreeWaySplit(
            facts=facts[:5], interpretations=interps[:5],
            emotions=emotions[:5], one_line=one,
        )

    # ---------- ③ 话术分支生成 ----------
    def classify_msg_type(self, message: str, emotion: EmotionCheck) -> str:
        msg = message or ""
        if emotion.polarity in ("negative", "mixed"):
            # 负面/矛盾 → 冲突 or 倾诉
            conflict_kw = ["你", "都", "总", "又", "为什么", "凭什么", "不", "滚", "烦"]
            hits = self._contains_any(msg, conflict_kw)
            if len(hits) >= 2 or any(w in msg for w in ["凭什么", "为什么", "又不", "总不"]):
                return "冲突"
            return "倾诉"
        if emotion.polarity == "positive":
            return "分享"
        # 中性：邀约（主动词+问号）→推进；问号→问询；短/无实质→沉默；主动词→推进
        proactive = ["约", "见", "来", "走", "一起", "下次", "想见", "找你", "喝", "吃"]
        is_question = ("?" in msg or "？" in msg or "吗" in msg or "呢" in msg)
        if is_question and self._contains_any(msg, proactive):
            return "推进"   # "周末一起出来走走？" 是邀约不是普通问询
        if is_question:
            return "问询"
        if len(msg.strip()) <= 2:
            return "沉默"
        if self._contains_any(msg, proactive):
            return "推进"
        return DEFAULT_MSG_TYPE

    def build_branch(self, msg_type: str) -> BranchPlan:
        rule = BRANCH_RULES.get(msg_type, BRANCH_RULES[DEFAULT_MSG_TYPE])
        return BranchPlan(
            msg_type=msg_type,
            active=rule["积极"], vague=rule["含糊"], refuse=rule["拒绝"],
            timing=rule["时机"], cost=rule["代价"],
            one_line=(
                f"按'{msg_type}'型分支生成：优先积极分支（{rule['积极']}）；"
                f"拿不准走含糊（{rule['含糊']}）；不要走拒绝（{rule['拒绝']}）。"
            ),
        )

    # ---------- ④ 语料按需兜底 ----------
    def _get_pattern_matcher(self):
        if self._pattern_matcher is None:
            try:
                from services.pattern_library import PatternLibrary
                self._pattern_matcher = PatternLibrary()
            except Exception as e:  # pragma: no cover
                logger.debug("pattern_library 不可用: %s", e)
                self._pattern_matcher = None
        return self._pattern_matcher

    def pattern_fallback(self, context: str) -> PatternFallback:
        matcher = self._get_pattern_matcher()
        if matcher is None:
            return PatternFallback(one_line="语料兜底未启用（pattern_library 不可用）")
        try:
            m = matcher.match(context or "")
            if m and m.get("case_id"):
                return PatternFallback(
                    matched=True,
                    case_id=str(m.get("case_id", "")),
                    pattern=str(m.get("pattern", "")),
                    attribution=str(m.get("attribution", "")),
                    suggested_response=str(m.get("suggested_response", "")),
                    one_line=f"命中案例 {m.get('case_id')}：{m.get('suggested_response', '')}",
                )
        except Exception as e:  # pragma: no cover
            logger.debug("pattern match 失败: %s", e)
        return PatternFallback(one_line="无命中案例，走通用应对")

    # ---------- 记忆回写（可选） ----------
    def _write_memory(self, result: OrchestratorResult, message: str,
                      person_id: str = "global") -> None:
        """把三分法结果回写长期记忆。失败不阻断主链路。

        2026-11-01 修复（P0-3）：原代码调用不存在的
        ``services.memory_service.get_memory_service`` 与 ``MemoryService.add_observation``，
        ImportError 被吞进 debug，导致生产库 long_term_memory 长期只有 1 行。
        真实写侧签名为 ``MemoryService.add_memory(person_id, memory_type, content,
        category, source, importance)``，且 facade 构造时已通过 memory_recaller
        注入 MemoryService 实例——直接复用 self._memory，不再二次 import。
        """
        mem = self._memory
        if mem is None or not hasattr(mem, "add_memory"):
            return
        try:
            content = (
                f"消息={(message or '')[:120]} | "
                f"facts={getattr(result.three_way, 'facts', [])} | "
                f"interpret={getattr(result.three_way, 'interpretations', [])} | "
                f"emotions={getattr(result.three_way, 'emotions', [])}"
            )
            mem.add_memory(
                person_id=str(person_id or "global"),
                memory_type="fact",
                content=content[:500],
                category="analysis",
                source="analysis",
                importance=0.4,
            )
        except Exception as e:  # pragma: no cover
            logger.warning("memory 回写失败（不阻断主链路）: %s", e)

    # ---------- 主入口 ----------
    def run(self, user_message: str, context: str = "",
            contact_profile: Optional[Dict] = None,
            write_memory: bool = True) -> OrchestratorResult:
        result = OrchestratorResult()
        try:
            result.emotion = self.check_emotion(user_message)
            result.three_way = self.three_way_split(user_message)
            msg_type = self.classify_msg_type(user_message, result.emotion)
            result.branch = self.build_branch(msg_type)
            result.pattern = self.pattern_fallback(context or user_message)
            if write_memory:
                pid = "global"
                if isinstance(contact_profile, dict):
                    pid = str(contact_profile.get("person_id")
                              or contact_profile.get("id")
                              or contact_profile.get("wxid")
                              or "global")
                self._write_memory(result, user_message, pid)
        except Exception as e:  # pragma: no cover
            logger.warning("狗头军师编排器异常，降级为空结果: %s", e)
            result.meta["degraded"] = True
            result.meta["error"] = str(e)[:200]
        result.meta["version"] = self.VERSION
        return result


# 单例（与工程其它 service 一致）
_ORCHESTRATOR: Optional[DogMasterOrchestrator] = None


def get_dogmaster_orchestrator() -> DogMasterOrchestrator:
    global _ORCHESTRATOR
    if _ORCHESTRATOR is None:
        _ORCHESTRATOR = DogMasterOrchestrator()
    return _ORCHESTRATOR

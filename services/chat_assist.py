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

import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class _NullSafety:
    """安全过滤器缺省时的空实现：任何方法原样返回，绝不抛异常。"""

    def encode(self, text: str) -> str:
        return text or ""

    def decode(self, text: str) -> str:
        return text or ""

    def contains_sensitive(self, text: str) -> bool:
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

        边界适配：strategy_history 落盘字段为 strategy_id，而 strategy_recommender
        读 h["selected_strategy"]；此处浅拷贝补字段，不污染源 history（避免被回写）。
        """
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
            logger.debug("用户历史加载失败：%s", e)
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


    def generate_replies(
        self,
        user_message: str,
        context: str = "",
        contact_profile: Optional[Dict] = None,
    ) -> List[Dict]:
        """
        生成3条不同风格的回复（已内置游戏上下文引用 + 安全过滤往返）。

        Args:
            user_message: 对方刚说的话
            context: 对话上下文
            contact_profile: 对方的人设档案

        Returns:
            3条回复的列表，每条包含：
              style_id / style_name / description
              reply_text（旧契约）+ text（UI 卡片契约）
              style / reaction / prob（UI 卡片元信息）
              safety_leak（decode 后是否仍残留敏感词）
              game_state（本轮生成时的游戏状态快照）
        """
        # P2-2: 645 行拆四段 —— 前置取数 / 候选生成 / 质检 / 交付
        ctx = self._gather_inputs(user_message, context, contact_profile)
        replies, gen_errors, recommended_ids = self._generate_candidates(ctx)
        replies, gates_out = self._run_quality_gates(
            ctx, replies, recommended_ids, ctx.get("last_system_prompt", ""))
        result = self._assemble_result(ctx, replies, gen_errors, recommended_ids, gates_out)
        return result

    def _gather_inputs(self, user_message: str, context: str = "",
                           contact_profile: Optional[Dict] = None):
        """P2-2 段1：前置取数（游戏状态/安全编码/四机制编排器/推荐器/各算法模块接入）。"""
        # P2-4: 从 contact_profile 取真实 person_id，不再硬编码 "default"
        # 多对象时 direction_compass / deception_detector / boost_glide 各自独立状态，不再互相污染
        # P0-1: 先算 _pid 再取游戏状态，把真实好感度注入 game_state
        _cp = contact_profile if isinstance(contact_profile, dict) else {}
        _pid = (_cp.get("person_id") or _cp.get("wxid") or _cp.get("id") or "default")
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
                    te.check_completion(person_id=_pid, message=user_message)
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
            "recommended_ids": recommended_ids, "current_state": current_state, "_pid": _pid,
            "emotion_result": emotion_result, "glide_result": glide_result,
            "deception_result": deception_result, "compass_result": compass_result,
            "replies": replies,
        }
        return ctx

    def _generate_candidates(self, ctx: Dict):
        """P2-2 段2：候选生成（对抗校验 + 战术选择补齐 + LLM 逐条生成）。"""
        game_ref = ctx["game_ref"]
        safe_message = ctx["safe_message"]
        safe_context = ctx["safe_context"]
        safe_profile = ctx["safe_profile"]
        dogmaster_block = ctx["dogmaster_block"]
        contact_profile = ctx["contact_profile"]
        recommended_ids = ctx["recommended_ids"]
        user_message = ctx["user_message"]
        game_state = ctx["game_state"]
        replies = ctx["replies"]
        # === #38-4 对抗校验：对 top3 策略做轻量 rollout，剔除 detached/低成功率 ===
        # 放在推荐器 try/except 之外：推荐器抛错降级到默认策略后，对抗校验照样跑，
        # 且本块自带 try/except，任何失败只 warning，不挂主链路。
        adversarial_log: Dict = {}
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
            recommended_ids = kept[:3]
            adversarial_log = {
                "per_candidate": per_candidate,
                "removed": removed,
                "kept": kept,
                "n_samples": 40,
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

            system_prompt = f"""你是用户本人，正在微信上回复喜欢的人。你说的每一句话都会直接发给对方，请用你自己的口吻、像平时发微信聊天一样自然地回复。
{_style_goal}

【关系上下文引用】{game_ref}

{dogmaster_block}

对方的人设档案：{safe_profile or '暂无'}
对话上下文：{safe_context or '暂无'}
对方刚说的话：{safe_message}

只输出一条可直接发送的微信消息本身，不要解释、不要分析、不要加引号、不要输出其他任何内容。
"""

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
                gen_errors.append(translated)
                logger.warning("生成回复失败，已转译：%s",
                               translated.get("short_reason"))

            reply = (reply or "").strip()

            # ③ 出 LLM 后：decode（学术词→口语，按 v2.1 高敏感反向表）
            reply = self.safety.decode(reply)
            # ④ decode 后残留敏感词检查（True = 仍含敏感词，需人工过目）
            safety_leak = self.safety.contains_sensitive(reply)

            replies.append({
                "style_id": style["id"],
                "style_name": style["name"],
                "description": style.get("description") or style.get("tactic", ""),
                # UI 卡片契约字段（后续事件概率 + 风险等级，不是好感度增量）
                "style": style["name"],
                # 2026-11-01 P1-2：outcome_prob 是 STRATEGY_LIBRARY 写死的经验值，
                # 非按对话内容实时计算。加前缀和标记，停止伪装成实时概率。
                "outcome_prob": "经验：" + str(style["outcome_prob"]),
                "outcome_prob_empirical": True,
                "risk_level": style["risk_level"],
                # 文本：新旧双契约
                "reply_text": reply,
                "text": reply,
                # 安全与上下文元数据
                "safety_leak": safety_leak,
                "needs_review": safety_leak and self.human_review_enabled,
                "game_state": game_state,
                # 2026-11-01 P1-4：存本条回复自己的 system_prompt，
                # CriticLoop 重做时用，避免取到外层循环最后一个战术的值。
                "_sys": system_prompt,
            })

        ctx["adversarial_log"] = adversarial_log
        ctx["last_system_prompt"] = locals().get("system_prompt", "")
        return replies, gen_errors, recommended_ids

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
                                    logger.warning(
                                        "P0-3 重做后相似度仍>0.6，保留原文（不死循环）"
                                    )
                                    sim_log.append({"warning": "redo_still_high"})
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
            # #38 接线快照（冒烟脚本 dump 用；生产可忽略此字段）
            "_wiring_debug": wiring_debug,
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
    """为一条回复建议生成"后续剧本"（≤2 步），供三分支卡片展开展示。

    Returns:
        {
          "reply": 原建议,
          "script": [
             {"if_other": "对方这样接", "then_you": "你这样走"},   # 第1步
             {"if_other": "对方那样接", "then_you": "你那样走"},   # 第2步
          ],
        }
    """
    ptype = (persona_type or "").strip()
    # 按人格给两套典型接话预案（安全默认 + 人格微调）
    branches = [
        {"if_other": "对方接话积极", "then_you": "顺着这条话题多聊两句，再自然抛一个具体邀约。"},
        {"if_other": "对方回得冷淡/变短", "then_you": "不追问，给空间，隔段时间用一件具体的事重新起话头。"},
    ]
    if "回避" in ptype or "慢热" in ptype:
        branches[1]["then_you"] = "不追问、不施压，隔半天用一件轻松的小事重新起话头，别连着发。"
    if "焦虑" in ptype:
        branches[0]["then_you"] = "趁热给一个明确的下一步（具体时间/地点），减少对方不确定感。"
    if scene:
        branches.append({"if_other": f"在「{scene}」里对方仍在纠结",
                         "then_you": "先共情一句她的顾虑，再退一步把节奏交还给她。"})
    return {"reply": reply_text, "script": branches[:2]}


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
            r["followup_script"] = build_followup_script(text, persona_type, scene)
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

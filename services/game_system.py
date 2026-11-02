"""
LoveAI v2 - 游戏系统模块（地球online恋爱小游戏）
从两个视频挖出来的启发点落地：
- 事件系统：世界里随机发生事件，影响AI的情绪和对话
- 玩家成长线：陌生人→熟人→朋友→亲密→爱人，每个阶段解锁不同内容
- 世界自主运转：AI角色自己生活，不是用户说一句动一下
"""

import os
import json
import random
import logging
import sqlite3
from datetime import datetime, timedelta
from typing import Any

logger = logging.getLogger(__name__)


class GameSystem:
    """游戏系统——地球online恋爱小游戏的核心逻辑。"""

    # 玩家成长阶段
    STAGES = [
        "stranger",      # 陌生人
        "acquaintance",  # 熟人
        "friend",        # 朋友
        "close",         # 亲密
        "lover",         # 爱人
    ]

    STAGE_NAMES = {
        "stranger": "陌生人",
        "acquaintance": "熟人",
        "friend": "朋友",
        "close": "亲密",
        "lover": "爱人",
    }

    # 随机事件池（含关怀类——随机触发，不是定时窗口）
    RANDOM_EVENTS = [
        {
            "id": "bad_mood",
            "name": "心情不好",
            "description": "她今天心情不太好，可能是工作不顺心",
            "emotion_effect": {"anger": -20, "sadness": 15, "happy": -10},
            "dialogue_hint": "她说话可能带点情绪，有点不耐烦",
        },
        {
            "id": "anniversary",
            "name": "纪念日",
            "description": "今天是你们认识的纪念日",
            "emotion_effect": {"happy": 30, "love": 20},
            "dialogue_hint": "她可能会主动提起纪念日，很期待",
        },
        {
            "id": "received_flowers",
            "name": "收到花",
            "description": "她今天收到了一束花，不知道是谁送的",
            "emotion_effect": {"happy": 15, "surprise": 10, "curiosity": 10},
            "dialogue_hint": "她可能会跟你分享这件事，看你的反应",
        },
        {
            "id": "sick",
            "name": "生病了",
            "description": "她今天有点不舒服，可能感冒了",
            "emotion_effect": {"sadness": 10, "weak": 20},
            "dialogue_hint": "她可能会有点脆弱，需要关心",
        },
        {
            "id": "good_news",
            "name": "好消息",
            "description": "她今天遇到了一件开心的事",
            "emotion_effect": {"happy": 25, "excitement": 20},
            "dialogue_hint": "她很兴奋，想跟你分享",
        },
        {
            "id": "miss_you",
            "name": "想你了",
            "description": "她今天特别想你",
            "emotion_effect": {"love": 25, "longing": 20},
            "dialogue_hint": "她可能会主动找你，说想你了",
        },
        # 关怀类事件——随机冒出来，不是定时到点
        {
            "id": "morning_greet",
            "name": "早安问候",
            "description": "她早上主动跟你说早安",
            "emotion_effect": {"happy": 10, "love": 5},
            "dialogue_hint": "她主动发了早安，语气软软的",
        },
        {
            "id": "work_reminder",
            "name": "吃饭提醒",
            "description": "她中午提醒你记得吃饭",
            "emotion_effect": {"happy": 5, "care": 10},
            "dialogue_hint": "她问你吃饭了没，叫你别光顾着忙",
        },
        {
            "id": "goodnight",
            "name": "晚安问候",
            "description": "她睡前跟你说晚安",
            "emotion_effect": {"love": 15, "longing": 10},
            "dialogue_hint": "她说晚安，还带点亲昵",
        },
        {
            "id": "random_care",
            "name": "突然关心",
            "description": "她突然问你在干嘛，说想你了",
            "emotion_effect": {"love": 10, "happy": 5},
            "dialogue_hint": "她没头没脑发了一句关心的话",
        },
    ]

    def __init__(self):
        self.person_id: str | None = None
        self.current_stage = "stranger"
        self.affinity = 0  # 好感度 0-100
        self.intimacy = 0  # 亲密度 0-100
        self.trust = 0     # 信任度 0-100
        self.current_event = None
        self.event_expire = None
        self.last_active = datetime.now()
        self.daily_events_used = []

    def get_stage(self) -> str:
        """获取当前玩家成长阶段。"""
        if self.affinity < 10:
            return "stranger"
        elif self.affinity < 30:
            return "acquaintance"
        elif self.affinity < 50:
            return "friend"
        elif self.affinity < 75:
            return "close"
        else:
            return "lover"

    def get_stage_name(self) -> str:
        """获取当前阶段的中文名。"""
        return self.STAGE_NAMES.get(self.get_stage(), "未知")

    def add_affinity(self, amount: int):
        """增加好感度。"""
        self.affinity = max(0, min(100, self.affinity + amount))
        old_stage = self.current_stage
        self.current_stage = self.get_stage()
        if self.current_stage != old_stage:
            logger.info("🎉 阶段升级：%s → %s", 
                       self.STAGE_NAMES.get(old_stage), 
                       self.STAGE_NAMES.get(self.current_stage))

    def add_intimacy(self, amount: int):
        """增加亲密度。"""
        self.intimacy = max(0, min(100, self.intimacy + amount))

    def add_trust(self, amount: int):
        """增加信任度。"""
        self.trust = max(0, min(100, self.trust + amount))

    def trigger_random_event(self) -> dict | None:
        """触发一个随机事件。"""
        # 检查是否已经有事件在生效
        if self.current_event and self.event_expire and datetime.now() < self.event_expire:
            return self.current_event

        # 随机选一个事件
        event = random.choice(self.RANDOM_EVENTS)
        self.current_event = event
        self.event_expire = datetime.now() + timedelta(hours=random.randint(2, 8))
        
        logger.info("🎲 触发随机事件：%s", event["name"])
        return event

    def get_current_event(self) -> dict | None:
        """获取当前生效的事件。"""
        if self.current_event and self.event_expire and datetime.now() < self.event_expire:
            return self.current_event
        return None

    def get_dialogue_context(self) -> str:
        """获取当前对话上下文（给LLM用）。"""
        context_parts = []
        
        # 阶段信息
        context_parts.append(f"当前关系阶段：{self.get_stage_name()}")
        context_parts.append(f"好感度：{self.affinity}/100")
        context_parts.append(f"亲密度：{self.intimacy}/100")
        
        # 当前事件
        event = self.get_current_event()
        if event:
            context_parts.append(f"\n当前事件：{event['name']}")
            context_parts.append(f"事件描述：{event['description']}")
            context_parts.append(f"对话提示：{event['dialogue_hint']}")
        
        return "\n".join(context_parts)

    def record_interaction(self, user_message: str, ai_reply: str):
        """记录一次互动，更新好感度等指标（内存累加 + DB 增量回写，保持两处一致）。"""
        self.last_active = datetime.now()

        # 记录加之前的内存值，用于计算“实际生效”的增量（接近 100 被钳制后增量可能为 0）
        before_aff = float(self.affinity)
        before_int = float(self.intimacy)
        before_trust = float(self.trust)

        # 简单的好感度计算：用户发消息就加一点
        self.add_affinity(random.randint(1, 3))

        # 如果是亲密话题，加亲密度
        intimate_keywords = ["想你", "爱你", "抱抱", "亲亲", "宝贝", "亲爱的"]
        if any(kw in user_message for kw in intimate_keywords):
            self.add_intimacy(random.randint(2, 5))

        # 如果是信任相关的话题，加信任度
        trust_keywords = ["相信", "告诉你", "秘密", "心里话"]
        if any(kw in user_message for kw in trust_keywords):
            self.add_trust(random.randint(2, 5))

        # F-R2-2：把实际生效的增量回写 current_affection（短事务，DB += delta），
        # 避免聊几十句内存 90+/100 而 DB total_score 仍停在旧值、prompt 注入分数与真实不符。
        try:
            self._writeback_affection_delta(
                self.affinity - before_aff,
                self.intimacy - before_int,
                self.trust - before_trust,
            )
        except Exception as e:
            logger.debug("game_system.record_interaction 回写 DB 好感度失败（仅内存生效）：%s", e)

    def _writeback_affection_delta(self, da: float, di: float, dt: float) -> None:
        """把 record_interaction 的内存增量按 person_id 增量回写 current_affection。

        增量语义：DB.total_score += da；scores_json.intimacy / trust 分别 += di / dt（钳制 0-100）。
        注意：current_affection 表无独立 intimacy/trust 列，二者存于 scores_json 内。
        短事务（BEGIN IMMEDIATE）+ busy_timeout，避免 GUI 占用库时锁冲突。
        任何失败静默降级（仅内存生效），绝不影响主对话流程。
        """
        if not da and not di and not dt:
            return
        pid = self.person_id
        if not pid:
            return
        path = _resolve_db_path()
        conn = sqlite3.connect(path, timeout=5.0)
        try:
            conn.execute("PRAGMA busy_timeout = 5000")
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT total_score, scores_json FROM current_affection WHERE person_id = :pid",
                {"pid": pid},
            ).fetchone()
            if not row:
                conn.rollback()
                return
            new_total = max(0.0, min(100.0, float(row[0] or 0) + float(da)))
            try:
                scores = json.loads(row[1] or "{}")
                if not isinstance(scores, dict):
                    scores = {}
            except (json.JSONDecodeError, TypeError):
                scores = {}
            if di:
                scores["intimacy"] = max(
                    0.0, min(100.0, float(scores.get("intimacy", 0) or 0) + float(di)))
            if dt:
                scores["trust"] = max(
                    0.0, min(100.0, float(scores.get("trust", 0) or 0) + float(dt)))
            conn.execute(
                "UPDATE current_affection SET total_score = :t, scores_json = :sj, "
                "updated_at = datetime('now') WHERE person_id = :pid",
                {"t": new_total, "sj": json.dumps(scores, ensure_ascii=False), "pid": pid},
            )
            # W5-4（P1）：回写同步写一条 affection_events 审计行（同一事务，随 commit 落库），
            # 消除"62.1→68.1 回写无事件"的审计断链。字段对齐 affection_engine._log_event。
            _old_total = float(row[0] or 0)
            conn.execute(
                "INSERT INTO affection_events "
                "(person_id, changed_at, dim, delta, reason, total_before, total_after, "
                " stage_before, stage_after, event_type) "
                "VALUES (:pid, datetime('now'), '__total__', :delta, :reason, "
                " :tb, :ta, :sb, :sa, 'interaction_writeback')",
                {
                    "pid": pid,
                    "delta": round(float(da), 2),
                    "reason": (
                        f"互动回写 affinity{float(da):+.1f}"
                        f"/intimacy{float(di):+.1f}/trust{float(dt):+.1f}"
                    )[:300],
                    "tb": round(_old_total, 1),
                    "ta": round(float(new_total), 1),
                    "sb": max(0, min(9, int(_old_total // 10))),
                    "sa": max(0, min(9, int(float(new_total) // 10))),
                },
            )
            conn.commit()
            logger.debug(
                "game_system 回写好感度：pid=%s da=%s di=%s dt=%s total=%.1f",
                pid, da, di, dt, new_total,
            )
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def load_from_db(self, db_path: str | None = None) -> bool:
        """从 DB 加载当前激活人物的真实好感度（P1 桥接修复）。

        读取 settings.active_person_id → current_affection.total_score / scores_json，
        把内存里的 affinity / intimacy / trust 从"硬编码 0"换成真实分数。
        任何异常都静默降级（保持默认 0/stranger），绝不让主程序崩。

        Returns:
            True = 成功加载到真实分数；False = 没读到（保持默认值）。
        """
        try:
            path = db_path or _resolve_db_path()
            conn = sqlite3.connect(path)
            conn.row_factory = sqlite3.Row
            try:
                cur = conn.execute(
                    "SELECT value FROM settings WHERE key = 'active_person_id'"
                )
                row = cur.fetchone()
                if not row or not row["value"]:
                    logger.debug("game_system.load_from_db：无 active_person_id，保持默认")
                    return False
                pid = row["value"]
                cur = conn.execute(
                    "SELECT total_score, scores_json FROM current_affection WHERE person_id = :pid",
                    {"pid": pid},
                )
                row = cur.fetchone()
                if not row:
                    logger.debug("game_system.load_from_db：current_affection 无 pid=%s，保持默认", pid)
                    return False
                total = float(row["total_score"] or 0)
                scores = {}
                try:
                    scores = json.loads(row["scores_json"] or "{}")
                except (json.JSONDecodeError, TypeError):
                    scores = {}
                self.person_id = pid
                self.affinity = max(0.0, min(100.0, total))
                try:
                    self.intimacy = max(0.0, min(100.0, float(scores.get("intimacy", 0) or 0)))
                except (TypeError, ValueError):
                    pass
                try:
                    self.trust = max(0.0, min(100.0, float(scores.get("trust", 0) or 0)))
                except (TypeError, ValueError):
                    pass
                self.current_stage = self.get_stage()
                logger.info(
                    "game_system 已从 DB 加载好感度：person=%s total=%.1f stage=%s",
                    pid, total, self.current_stage,
                )
                return True
            finally:
                conn.close()
        except Exception as e:
            logger.debug("game_system.load_from_db 失败（保持默认 0/stranger）：%s", e)
            return False

    def get_status_summary(self) -> dict:
        """获取状态摘要。"""
        return {
            "stage": self.get_stage(),
            "stage_name": self.get_stage_name(),
            "affinity": self.affinity,
            "intimacy": self.intimacy,
            "trust": self.trust,
            "current_event": self.current_event["name"] if self.current_event else None,
            "last_active": self.last_active.isoformat(),
        }


def _resolve_db_path() -> str:
    """解析生产库路径（复用 chat_retention 的模式，避免硬编码 F:\\ 路径）。"""
    try:
        from services import runtime_paths as _rp
        candidate = os.path.join(_rp.writable_data_dir(), "loveai.db")
        if os.path.exists(candidate):
            return candidate
    except Exception:
        pass
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(here, "data", "loveai.db")


# 全局单例
_game_system = None


def get_game_system() -> GameSystem:
    """获取游戏系统单例（首次初始化时自动从 DB 加载当前激活人物的真实好感度）。"""
    global _game_system
    if _game_system is None:
        _game_system = GameSystem()
        try:
            _game_system.load_from_db()
        except Exception as _e:
            logger.debug("game_system 首次加载 DB 好感度失败（保持默认 0/stranger）：%s", _e)
    return _game_system


def reset_game_system() -> None:
    """重置单例（测试/切人用），下次 get_game_system() 会重新从 DB 加载。"""
    global _game_system
    _game_system = None

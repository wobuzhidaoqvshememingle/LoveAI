"""
LoveAI v2.0 - P1 需求 C41：实时语气反馈引擎

对方消息到达的同时（不是事后分析），立即：
  1) 推入 per-person 环形缓冲；
  2) 跑情感分析（label / intensity_100）；
  3) 跑情绪趋势追踪（stable / gradual / sudden）；
  4) 生成一张反馈卡片 feedback dict；
  5) 通过注入的 on_feedback 回调同步抛给 UI / 悬浮球层（本模块不碰 UI、不 import PySide6）。

只新建本文件，不修改任何已有模块。
"""
import logging
import threading
import time
from collections import defaultdict, deque
from typing import Callable, Deque, Dict, List, Optional

logger = logging.getLogger(__name__)

# ---- 复用已有情感分析资产（不直接实现规则，避免双份逻辑漂移） ------------------ #
try:
    from services.emotion_analyzer import EmotionAnalyzer, get_default_analyzer
except ImportError:  # 兜底：直接以脚本方式运行时
    from emotion_analyzer import EmotionAnalyzer, get_default_analyzer  # type: ignore

# 反馈卡片 severity 合法值
_SEVERITIES = ("info", "warning", "critical")

# label -> 中文语气（给 UI 直接展示）
_TONE_MAP = {
    "happy": "热情",
    "love": "热情",
    "excited": "激动",
    "angry": "生气",
    "sad": "委屈",
    "cold": "冷淡",
    "neutral": "平静",
    "confused": "平静",
}


class RealtimeFeedbackEngine:
    """实时反馈引擎：单条消息进来 = 即时分析 + 即时弹卡（通过回调）。

    线程安全：所有缓冲读写都在 self._lock 内完成，可被监控线程与 UI 线程并发调用。
    """

    MSG_BUFFER_MAXLEN = 10      # per-person 最近消息环形缓冲
    FEEDBACK_BUFFER_MAXLEN = 20  # per-person 最近反馈卡片环形缓冲

    def __init__(self,
                 emotion_analyzer: Optional[EmotionAnalyzer] = None,
                 on_feedback: Optional[Callable[[dict], None]] = None):
        """
        Args:
            emotion_analyzer: 情感分析器实例；None 时用 get_default_analyzer()。
            on_feedback: 反馈回调 fn(feedback_dict) -> None，由 UI/悬浮球层注入；
                         本模块绝不直接弹 UI。回调崩溃会被吞掉，不影响引擎。
        """
        self.analyzer: EmotionAnalyzer = emotion_analyzer or get_default_analyzer()
        self._on_feedback = on_feedback
        self._lock = threading.RLock()
        # contact_id -> deque[{"content": str, "direction": str}]
        self._msg_buffers: Dict[str, Deque[dict]] = defaultdict(
            lambda: deque(maxlen=self.MSG_BUFFER_MAXLEN))
        # contact_id -> deque[feedback_dict]
        self._fb_buffers: Dict[str, Deque[dict]] = defaultdict(
            lambda: deque(maxlen=self.FEEDBACK_BUFFER_MAXLEN))
        logger.info(
            "RealtimeFeedbackEngine 初始化完成 (回调已注入=%s)",
            bool(self._on_feedback))

    # ------------------------------------------------------------------ #
    # 回调注入（构造时注入为主；也支持运行中替换）
    # ------------------------------------------------------------------ #
    def set_on_feedback(self, callback: Optional[Callable[[dict], None]]) -> None:
        """运行中注入 / 替换 UI 回调。"""
        with self._lock:
            self._on_feedback = callback

    # ------------------------------------------------------------------ #
    # 核心入口：对方消息到达的同时，立即给反馈
    # ------------------------------------------------------------------ #
    def on_incoming_message(self,
                            contact_id: str,
                            text: str,
                            direction: str = "received") -> dict:
        """一条消息到达 → 立即分析 + 立即回调弹卡 + 返回 feedback dict。

        任何一步出错都不向上抛（空串/脏数据也不崩），保证实时监控链路稳定。
        """
        text = text or ""
        with self._lock:
            # 1) 推入缓冲
            self._msg_buffers[contact_id].append(
                {"content": text, "direction": direction})
            buffer_snapshot = list(self._msg_buffers[contact_id])

            # 2-3) 情感分析 + 0-100 强度
            try:
                analysis = self.analyzer.analyze(text) or {}
            except Exception as e:  # noqa: BLE001
                logger.warning("analyze 失败，回退中性: %s", e)
                analysis = {"label": "neutral"}
            label = analysis.get("label", "neutral")

            try:
                inten_resp = self.analyzer.intensity_100(text) or {}
                intensity_100 = int(inten_resp.get("intensity_100", 25))
            except Exception as e:  # noqa: BLE001
                logger.warning("intensity_100 失败，回退 25: %s", e)
                intensity_100 = 25

            # 4) 情绪趋势（analyzer 原版 + 类别翻转兜底）
            trend = self._compute_trend(contact_id, buffer_snapshot, intensity_100, label)

            # 5-6) 反馈卡片
            feedback = self._build_feedback(
                contact_id=contact_id,
                text=text,
                label=label,
                intensity_100=intensity_100,
                trend=trend,
            )

            # 历史环形缓冲
            self._fb_buffers[contact_id].append(feedback)

            # 7) 同步回调 UI（崩了不影响引擎）
            cb = self._on_feedback
        if cb is not None:
            try:
                cb(feedback)
            except Exception as e:  # noqa: BLE001
                logger.warning("on_feedback 回调抛异常，已吞掉: %s", e)

        return feedback

    # ------------------------------------------------------------------ #
    # 趋势：先跑 analyzer.track_emotion_trend，再做"类别翻转"兜底
    # ------------------------------------------------------------------ #
    def _compute_trend(self,
                       contact_id: str,
                       buffer_snapshot: List[dict],
                       current_i100: int,
                       label: str) -> str:
        """返回 "stable" | "gradual" | "sudden"。

        analyzer 原版只看 0-100 数值差（SUDDEN_DELTA=60）；
        但"连续 5 条嗯(10分) → 突然一句愤怒质问(43分)"这种类别级翻转，
        数值差只有 33，原版判 stable——这正是 C41 要抓的"聊着就突变"。
        因此兜底：此前均值 <=25 且当前强度高出此前均值 >=30，判 sudden。
        """
        try:
            trend_result = self.analyzer.track_emotion_trend(
                contact_id, buffer_snapshot) or {}
        except Exception as e:  # noqa: BLE001
            logger.warning("track_emotion_trend 失败，回退 stable: %s", e)
            trend_result = {}
        trend = trend_result.get("trend", "stable")

        if trend != "sudden" and len(buffer_snapshot) >= 2:
            prior = buffer_snapshot[:-1]
            try:
                prior_scores = [
                    int((self.analyzer.intensity_100(
                        m.get("content", "") if isinstance(m, dict) else str(m)) or {})
                        .get("intensity_100", 25))
                    for m in prior
                ]
            except Exception:  # noqa: BLE001
                prior_scores = []
            if prior_scores:
                prior_mean = sum(prior_scores) / len(prior_scores)
                if prior_mean <= 25 and (current_i100 - prior_mean) >= 30:
                    logger.info(
                        "情绪类别翻转判为 sudden: prior_mean=%.0f current=%d label=%s",
                        prior_mean, current_i100, label)
                    trend = "sudden"
        return trend

    # ------------------------------------------------------------------ #
    # 反馈卡片构建（规则集中在这里，UI 层只管渲染）
    # ------------------------------------------------------------------ #
    def _build_feedback(self,
                        contact_id: str,
                        text: str,
                        label: str,
                        intensity_100: int,
                        trend: str) -> dict:
        tone = _TONE_MAP.get(label, "平静")

        # ---- action_hint / severity 规则（按优先级从高到低匹配） ---- #
        if label == "angry" or trend == "sudden":
            severity = "critical"
            action_hint = "对方情绪突变/在生气，先服软给台阶，别讲道理"
        elif label == "cold" and intensity_100 < 40:
            severity = "warning"
            action_hint = "对方这条偏冷淡，别急着连发，缓一缓或换话题"
        elif label == "sad":
            severity = "warning"
            action_hint = "对方在难过，先共情倾听，别给建议"
        elif label in ("happy", "love", "excited") and intensity_100 > 60:
            severity = "info"
            action_hint = "对方情绪高，可以顺势推进/暧昧一下"
        else:
            severity = "info"
            action_hint = "正常交流，按当前节奏来"

        # ---- 未说出口的需求（复用 analyzer 已有推断能力） ---- #
        try:
            unspoken_need = self.analyzer.infer_unspoken_need(
                label, {"in_fight": label == "angry" or trend == "sudden"}) or ""
        except Exception as e:  # noqa: BLE001
            logger.warning("infer_unspoken_need 失败: %s", e)
            unspoken_need = ""

        return {
            "contact_id": contact_id,
            "text_snippet": (text or "")[:30],
            "label": label,
            "intensity_100": intensity_100,
            "tone": tone,
            "action_hint": action_hint,
            "severity": severity,
            "trend": trend,
            "unspoken_need": unspoken_need,
            "ts": float(time.time()),
        }

    # ------------------------------------------------------------------ #
    # 查询 / 重置
    # ------------------------------------------------------------------ #
    def get_recent_feedback(self, contact_id: str) -> List[dict]:
        """返回该 contact 最近的反馈卡片（按时间正序的列表拷贝）。"""
        with self._lock:
            return list(self._fb_buffers.get(contact_id, []))

    def reset(self, contact_id: Optional[str] = None) -> None:
        """清空缓冲；contact_id 为 None 时清空所有人。"""
        with self._lock:
            if contact_id is None:
                self._msg_buffers.clear()
                self._fb_buffers.clear()
            else:
                self._msg_buffers.pop(contact_id, None)
                self._fb_buffers.pop(contact_id, None)
        logger.info("RealtimeFeedbackEngine.reset(%s)", contact_id)


# ------------------------------------------------------------------ #
# 单例
# ------------------------------------------------------------------ #
_engine: Optional[RealtimeFeedbackEngine] = None
_engine_lock = threading.Lock()


def get_realtime_feedback_engine() -> RealtimeFeedbackEngine:
    """全局单例（线程安全，双重检查锁）。"""
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = RealtimeFeedbackEngine()
    return _engine

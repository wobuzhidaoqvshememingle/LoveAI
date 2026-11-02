"""
LoveAI v2 - 聊天记录自动整理器

每次聊完一段对话，自动总结聊了什么，提取关键事项，自动更新状态。
这就是"事件驱动更新状态"的实现方式——不是定时更新，而是AI自动分析聊天记录，发现重要事件才更新。
"""

import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class ChatHistorySummarizer:
    """聊天记录自动整理器。"""

    def summarize_conversation(
        self,
        messages: List[Dict],
        current_state: Optional[Dict] = None,
    ) -> Dict:
        """
        总结一段对话，提取关键事项，计算状态变化。

        Args:
            messages: 对话消息列表
                [
                    {"role": "user", "content": "...", "timestamp": "..."},
                    {"role": "opponent", "content": "...", "timestamp": "..."},
                ]
            current_state: 当前状态（慢变量）

        Returns:
            {
                "summary": 对话摘要，
                "key_events": 关键事件列表，
                "state_changes": 建议的状态变化，
                "north_star_update": 北极星指标变化，
            }
        """
        state = current_state or {}
        summary_parts = []
        key_events = []
        state_changes = {}

        # === 1. 统计对话基本信息 ===
        user_msgs = [m for m in messages if m.get("role") == "user"]
        opponent_msgs = [m for m in messages if m.get("role") == "opponent"]

        summary_parts.append(f"共{len(messages)}条消息（你发{len(user_msgs)}条，对方发{len(opponent_msgs)}条）")

        # === 2. 检测关键事件 ===

        # 2.1 对方主动发起对话
        if messages and messages[0].get("role") == "opponent":
            key_events.append({
                "type": "opponent_initiated",
                "description": "对方主动发起了对话",
                "impact": "positive",
            })
            state_changes["north_star_delta"] = 0.05  # 对方主动 → 北极星+5%

        # 2.2 对方回复速度快
        # （简化版：如果对方消息数量和用户差不多，说明对方投入度不低）
        if len(opponent_msgs) >= len(user_msgs) * 0.8:
            key_events.append({
                "type": "balanced_investment",
                "description": "对方投入度和你差不多",
                "impact": "positive",
            })
            state_changes["affinity_delta"] = 1

        # 2.3 对方消息变长（更投入）
        if opponent_msgs:
            avg_len = sum(len(m.get("content", "")) for m in opponent_msgs) / len(opponent_msgs)
            if avg_len > 30:
                key_events.append({
                    "type": "opponent_engaged",
                    "description": "对方回复内容比较长，说明很投入",
                    "impact": "positive",
                })
                state_changes["affinity_delta"] = state_changes.get("affinity_delta", 0) + 1

        # 2.4 对方说"好累/好烦/不开心" → 求安慰事件
        for msg in opponent_msgs:
            content = msg.get("content", "")
            if any(kw in content for kw in ["好累", "好烦", "气死", "不开心", "难过", "委屈"]):
                key_events.append({
                    "type": "opponent_stressed",
                    "description": "对方表达了压力/负面情绪",
                    "impact": "neutral",
                })
                # 对方压力大 → 适合后撤/以退为进
                state_changes["direction_hint"] = "retreat"
                break

        # 2.5 对方很热情 → 升温信号
        for msg in opponent_msgs:
            content = msg.get("content", "")
            if any(kw in content for kw in ["想你", "喜欢你", "爱你", "好想你"]):
                key_events.append({
                    "type": "opponent_warm",
                    "description": "对方表达了好感/热情",
                    "impact": "positive",
                })
                state_changes["affinity_delta"] = state_changes.get("affinity_delta", 0) + 3
                state_changes["direction_hint"] = "advance"
                break

        # 2.6 对方很冷淡 → 预警信号
        for msg in opponent_msgs:
            content = msg.get("content", "").strip()
            if content in ["哦", "嗯", "哈哈", "好吧"] or len(content) <= 2:
                key_events.append({
                    "type": "opponent_cold",
                    "description": "对方回复很简短/冷淡",
                    "impact": "negative",
                })
                state_changes["affinity_delta"] = state_changes.get("affinity_delta", 0) - 2
                state_changes["direction_hint"] = "stabilize"
                break

        # 2.7 聊到未来规划 → 关系升级信号
        for msg in messages:
            content = msg.get("content", "")
            if any(kw in content for kw in ["以后", "未来", "下次", "周末", "见面"]):
                key_events.append({
                    "type": "future_planning",
                    "description": "聊到了未来计划/见面安排",
                    "impact": "positive",
                })
                state_changes["intimacy_delta"] = 1
                break

        # === 3. 生成对话摘要 ===
        if key_events:
            summary_parts.append(f"检测到{len(key_events)}个关键事件")
        else:
            summary_parts.append("普通日常聊天，没有特别事件")

        # === 4. 计算北极星指标变化 ===
        # 北极星：对方"主动参与解决"为主信号
        north_star = state.get("north_star", 0.5)
        north_star_change = state_changes.get("north_star_delta", 0)
        new_north_star = max(0.0, min(1.0, north_star + north_star_change))

        return {
            "summary": "；".join(summary_parts),
            "key_events": key_events,
            "state_changes": state_changes,
            "north_star_before": north_star,
            "north_star_after": new_north_star,
            "north_star_delta": north_star_change,
        }


# 单例
_summarizer = None

def get_chat_summarizer() -> ChatHistorySummarizer:
    global _summarizer
    if _summarizer is None:
        _summarizer = ChatHistorySummarizer()
    return _summarizer

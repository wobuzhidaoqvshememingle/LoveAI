# -*- coding: utf-8 -*-
"""
行为层（Behavior Layer）— G15-P1-1
从聊天记录挖客观行为数据，按天聚合。
不做任何主观推断，只记录事实。

核心指标：
1. 主动性：每天第一句话是谁发的（received=对方主动 / sent=我主动）
2. 时间分布：深夜消息占比、周末占比
3. 行动信号：对方发的消息里命中多少行动关键词
4. 承诺信号：对方发的消息里命中多少承诺关键词
5. 回复速度：我发→对方回的中位间隔
6. 持续天数：连续聊了几天

设计原则：
- 纯规则，不需要 LLM
- 按天聚合，存 behavior_daily 表
- 给持续层（P1-2）和意义层（P2）提供数据底座
"""
from __future__ import annotations

import sqlite3
import logging
from datetime import datetime, date, timedelta
from collections import defaultdict
from typing import Any

logger = logging.getLogger(__name__)

# 行动信号关键词（对方发的消息里出现这些 = 行动倾向/亲密信号）
ACTION_WORDS = [
    # 线下行动
    "我过来", "我去找你", "我过去", "来找你", "过去找你",
    "周末一起", "一起吃饭", "一起去", "约你", "出来玩",
    "我给你买", "给你带", "我送你", "接你",
    # 亲密表达
    "我想你了", "我好想你", "想你了", "好想你",
    "晚安宝贝", "早安老公", "晚安老公", "早安宝贝",
    "亲亲", "抱抱", "贴贴",
]

# 承诺关键词（对方说要做的事）
PROMISE_WORDS = [
    "我下次", "我改天", "我明天", "我周末", "我有空",
    "等我", "我会", "我保证", "一定", "下次一定",
    "我答应", "我承诺",
]

# 深夜时段定义
NIGHT_START = 22  # 22:00 以后算深夜
NIGHT_END = 6     # 到 06:00


class BehaviorLayer:
    """行为层：从聊天记录挖客观行为数据"""

    def __init__(self, db_path: str = "data/loveai.db"):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        """建 behavior_daily 表"""
        conn = self._get_conn()
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS behavior_daily (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id TEXT NOT NULL,
                date TEXT NOT NULL,
                -- 主动性
                first_message_by TEXT,          -- 'received' / 'sent' / NULL（当天没聊）
                person_initiated INTEGER DEFAULT 0,  -- 1=对方主动开头
                -- 消息量
                total_msgs INTEGER DEFAULT 0,
                person_msgs INTEGER DEFAULT 0,
                my_msgs INTEGER DEFAULT 0,
                -- 时间分布
                night_msgs INTEGER DEFAULT 0,   -- 对方发的深夜消息数
                weekend_msgs INTEGER DEFAULT 0, -- 对方发的周末消息数
                -- 信号
                action_signals INTEGER DEFAULT 0,  -- 对方发的行动信号命中数
                promise_signals INTEGER DEFAULT 0, -- 对方发的承诺信号命中数
                -- 回复速度（秒）
                median_reply_secs REAL,         -- 我发→对方回的中位间隔
                -- 元数据
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(person_id, date)
            )
        """)
        conn.commit()
        conn.close()
        logger.info("behavior_daily 表已就绪")

    def analyze_day(self, person_id: str, target_date: date) -> dict[str, Any]:
        """分析某一天的行为数据"""
        conn = self._get_conn()
        c = conn.cursor()

        day_str = target_date.isoformat()
        next_day = (target_date + timedelta(days=1)).isoformat()

        c.execute("""
            SELECT direction, content, created_at
            FROM chat_messages
            WHERE person_id = ?
              AND created_at >= ?
              AND created_at < ?
            ORDER BY created_at
        """, (person_id, day_str, next_day))

        rows = c.fetchall()
        conn.close()

        if not rows:
            return {
                "person_id": person_id,
                "date": day_str,
                "has_chat": False,
            }

        messages = []
        for r in rows:
            dt = datetime.strptime(r["created_at"], "%Y-%m-%d %H:%M:%S")
            messages.append({
                "dir": r["direction"],
                "content": r["content"] or "",
                "dt": dt,
            })

        # 1. 第一句话是谁发的
        first_by = messages[0]["dir"]
        person_initiated = 1 if first_by == "received" else 0

        # 2. 消息量
        person_msgs = sum(1 for m in messages if m["dir"] == "received")
        my_msgs = sum(1 for m in messages if m["dir"] == "sent")
        total = len(messages)

        # 3. 时间分布（只算对方发的）
        night_count = 0
        weekend_count = 0
        for m in messages:
            if m["dir"] != "received":
                continue
            h = m["dt"].hour
            if h >= NIGHT_START or h < NIGHT_END:
                night_count += 1
            if m["dt"].weekday() >= 5:  # 周六=5, 周日=6
                weekend_count += 1

        # 4. 行动信号 + 承诺信号（只算对方发的）
        action_count = 0
        promise_count = 0
        for m in messages:
            if m["dir"] != "received":
                continue
            for w in ACTION_WORDS:
                if w in m["content"]:
                    action_count += 1
                    break
            for w in PROMISE_WORDS:
                if w in m["content"]:
                    promise_count += 1
                    break

        # 5. 回复速度（我发→对方回的中位间隔）
        reply_times = []
        for i in range(1, len(messages)):
            if messages[i-1]["dir"] == "sent" and messages[i]["dir"] == "received":
                delta = (messages[i]["dt"] - messages[i-1]["dt"]).total_seconds()
                if delta < 3600:  # 1小时内才算有效
                    reply_times.append(delta)

        median_reply = None
        if reply_times:
            reply_times.sort()
            median_reply = reply_times[len(reply_times) // 2]

        return {
            "person_id": person_id,
            "date": day_str,
            "has_chat": True,
            "first_message_by": first_by,
            "person_initiated": person_initiated,
            "total_msgs": total,
            "person_msgs": person_msgs,
            "my_msgs": my_msgs,
            "night_msgs": night_count,
            "weekend_msgs": weekend_count,
            "action_signals": action_count,
            "promise_signals": promise_count,
            "median_reply_secs": median_reply,
        }

    def save_day(self, data: dict[str, Any]) -> None:
        """保存单日分析结果到 behavior_daily"""
        if not data.get("has_chat"):
            return

        conn = self._get_conn()
        c = conn.cursor()
        c.execute("""
            INSERT OR REPLACE INTO behavior_daily (
                person_id, date, first_message_by, person_initiated,
                total_msgs, person_msgs, my_msgs,
                night_msgs, weekend_msgs,
                action_signals, promise_signals,
                median_reply_secs
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["person_id"], data["date"],
            data.get("first_message_by"), data.get("person_initiated", 0),
            data.get("total_msgs", 0), data.get("person_msgs", 0), data.get("my_msgs", 0),
            data.get("night_msgs", 0), data.get("weekend_msgs", 0),
            data.get("action_signals", 0), data.get("promise_signals", 0),
            data.get("median_reply_secs"),
        ))
        conn.commit()
        conn.close()

    def backfill_person(self, person_id: str) -> int:
        """回填一个人的全部历史数据"""
        conn = self._get_conn()
        c = conn.cursor()

        # 找最早和最晚日期
        c.execute("""
            SELECT MIN(date(created_at)) as min_date, MAX(date(created_at)) as max_date
            FROM chat_messages WHERE person_id = ?
        """, (person_id,))
        row = c.fetchone()
        conn.close()

        if not row or not row["min_date"]:
            logger.warning("person %s 无聊天记录", person_id)
            return 0

        start = datetime.strptime(row["min_date"], "%Y-%m-%d").date()
        end = datetime.strptime(row["max_date"], "%Y-%m-%d").date()

        days = 0
        current = start
        while current <= end:
            data = self.analyze_day(person_id, current)
            if data.get("has_chat"):
                self.save_day(data)
                days += 1
            current += timedelta(days=1)

        logger.info("person %s 回填完成：%d 天有聊天记录", person_id, days)
        return days

    def get_summary(self, person_id: str, days: int = 30) -> dict[str, Any]:
        """获取最近 N 天的行为汇总"""
        conn = self._get_conn()
        c = conn.cursor()

        # 最近 N 天
        c.execute("""
            SELECT * FROM behavior_daily
            WHERE person_id = ?
            ORDER BY date DESC
            LIMIT ?
        """, (person_id, days))

        rows = c.fetchall()
        conn.close()

        if not rows:
            return {"error": "无行为数据"}

        total_days = len(rows)
        person_initiated_days = sum(1 for r in rows if r["person_initiated"] == 1)
        total_person_msgs = sum(r["person_msgs"] for r in rows)
        total_my_msgs = sum(r["my_msgs"] for r in rows)
        total_night = sum(r["night_msgs"] for r in rows)
        total_actions = sum(r["action_signals"] for r in rows)
        total_promises = sum(r["promise_signals"] for r in rows)

        # 回复速度（取有值的平均）
        reply_vals = [r["median_reply_secs"] for r in rows if r["median_reply_secs"] is not None]
        avg_reply = sum(reply_vals) / len(reply_vals) if reply_vals else None

        return {
            "person_id": person_id,
            "window_days": total_days,
            # 主动性
            "person_initiated_rate": person_initiated_days / total_days if total_days else 0,
            "person_initiated_days": person_initiated_days,
            # 消息量
            "total_person_msgs": total_person_msgs,
            "total_my_msgs": total_my_msgs,
            # 时间分布
            "night_ratio": total_night / total_person_msgs if total_person_msgs else 0,
            # 信号
            "action_signals": total_actions,
            "promise_signals": total_promises,
            # 回复速度
            "avg_reply_secs": avg_reply,
        }

    def get_trend(self, person_id: str, days: int = 30) -> dict[str, Any]:
        """
        P1-2 持续层：趋势分析
        把最近 N 天分成前后两半，对比指标变化，判断上升/下降/平稳。
        """
        conn = self._get_conn()
        c = conn.cursor()

        c.execute("""
            SELECT * FROM behavior_daily
            WHERE person_id = ?
            ORDER BY date DESC
            LIMIT ?
        """, (person_id, days))

        rows = c.fetchall()
        conn.close()

        if len(rows) < 10:
            return {"error": "数据不足，至少需要 10 天"}

        # rows 是 DESC 的（最新在前），分成前后两半
        half = len(rows) // 2
        recent = rows[:half]   # 最近一半（更新）
        older = rows[half:]    # 较早一半（更旧）

        def _half_stats(half_rows):
            """算半段的统计指标"""
            n = len(half_rows)
            return {
                "person_initiated_rate": sum(1 for r in half_rows if r["person_initiated"] == 1) / n if n else 0,
                "person_msgs_per_day": sum(r["person_msgs"] for r in half_rows) / n if n else 0,
                "action_signals_per_day": sum(r["action_signals"] for r in half_rows) / n if n else 0,
                "promise_signals_per_day": sum(r["promise_signals"] for r in half_rows) / n if n else 0,
                "night_ratio": sum(r["night_msgs"] for r in half_rows) / sum(r["person_msgs"] for r in half_rows) if sum(r["person_msgs"] for r in half_rows) else 0,
            }

        recent_stats = _half_stats(recent)
        older_stats = _half_stats(older)

        # 算变化率
        def _trend(old, new):
            if old == 0:
                return "new" if new > 0 else "flat"
            change = (new - old) / old
            if change > 0.15:
                return "up"
            elif change < -0.15:
                return "down"
            else:
                return "flat"

        return {
            "person_id": person_id,
            "window_days": len(rows),
            "half_size": half,
            # 前半段（旧）
            "older": older_stats,
            # 后半段（新）
            "recent": recent_stats,
            # 趋势判断
            "trends": {
                "person_initiated_rate": _trend(older_stats["person_initiated_rate"], recent_stats["person_initiated_rate"]),
                "person_msgs_per_day": _trend(older_stats["person_msgs_per_day"], recent_stats["person_msgs_per_day"]),
                "action_signals_per_day": _trend(older_stats["action_signals_per_day"], recent_stats["action_signals_per_day"]),
                "promise_signals_per_day": _trend(older_stats["promise_signals_per_day"], recent_stats["promise_signals_per_day"]),
                "night_ratio": _trend(older_stats["night_ratio"], recent_stats["night_ratio"]),
            },
        }


if __name__ == "__main__":
    # 测试：回填主对象
    bl = BehaviorLayer(db_path=r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db")
    days = bl.backfill_person("0d3d74cd")
    print(f"回填完成：{days} 天")

    # 看最近 30 天汇总
    summary = bl.get_summary("0d3d74cd", days=30)
    print("\n=== 最近 30 天行为汇总 ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")

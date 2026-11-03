# -*- coding: utf-8 -*-
"""
LoveAI v4.0 - AffectionEngineV4 单元测试

覆盖：
  - compute_hardcoded_metrics 纯函数（8+ 用例）
      · initiate_rate
      · question_ratio
      · night_active_ratio
      · repair_attempt_count
      · future_ref_count
      · reply_delay_trend / msg_length_trend 方向
      · 空消息列表不崩
      · 单条消息不崩
  - analyze() hardcode_only 降级路径
      · prompt 文件不存在 + llm_gateway=None → mode == "hardcode_only"
      · baseline / recent500 / comparison 结构齐全
  - to_legacy_scores_dict 形状兼容
"""
import os
import sys
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from models.database import Database  # noqa: E402
from services.affection_engine_v4 import (  # noqa: E402
    AffectionEngineV4,
    compute_hardcoded_metrics,
)


def _msg(content: str, dt: datetime, is_from_user: bool,
         msg_type: str = "text") -> dict:
    return {
        "content": content,
        "ts": dt.strftime("%Y-%m-%d %H:%M:%S"),
        "is_from_user": is_from_user,
        "msg_type": msg_type,
    }


def _make_person(db, pid):
    db.execute("INSERT INTO persons(id, nickname) VALUES(:p, :n)",
               {"p": pid, "n": pid})


def _insert_msg(db, pid, direction, content, dt, msg_type="text"):
    db.execute(
        "INSERT INTO chat_messages(person_id, direction, content, msg_type, created_at) "
        "VALUES(:p, :d, :c, :t, :ts)",
        {"p": pid, "d": direction, "c": content, "t": msg_type,
         "ts": dt.strftime("%Y-%m-%d %H:%M:%S")},
    )


class TestHardcodedMetrics(unittest.TestCase):
    # ------------------------------------------------------------------ #
    def test_01_empty_list_no_crash(self):
        out = compute_hardcoded_metrics([])
        self.assertEqual(out["total_messages"], 0)
        self.assertEqual(out["time_span_days"], 0)
        self.assertIn(out["reply_delay_trend"], ("rising", "stable", "falling"))
        self.assertIn(out["msg_length_trend"], ("rising", "stable", "falling"))

    # ------------------------------------------------------------------ #
    def test_02_single_message_no_crash(self):
        d0 = datetime(2026, 11, 1, 10, 0, 0)
        out = compute_hardcoded_metrics([_msg("你好", d0, False)])
        self.assertEqual(out["total_messages"], 1)
        self.assertGreaterEqual(out["time_span_days"], 1)

    # ------------------------------------------------------------------ #
    def test_03_initiate_rate(self):
        d0 = datetime(2026, 11, 1, 10, 0, 0)
        msgs = [
            _msg("在吗", d0, True),                       # 轮次1：我先开口
            _msg("在的", d0 + timedelta(minutes=2), False),
            # gap 60min → 新轮次
            _msg("下班了吗", d0 + timedelta(minutes=62), False),  # 轮次2：对方先开口
            _msg("刚下", d0 + timedelta(minutes=65), True),
        ]
        out = compute_hardcoded_metrics(msgs)
        # 2 turns, 1 对方发起
        self.assertAlmostEqual(out["initiate_rate"], 0.5, places=2)

    # ------------------------------------------------------------------ #
    def test_04_question_ratio(self):
        d0 = datetime(2026, 11, 1, 10, 0, 0)
        msgs = [
            _msg("今天吃了吗", d0, False),
            _msg("周末一起去吗？", d0 + timedelta(minutes=5), False),
            _msg("今天好开心", d0 + timedelta(minutes=10), False),  # 无问句
        ]
        out = compute_hardcoded_metrics(msgs)
        # 3 条对方消息，2 条含问句
        self.assertAlmostEqual(out["question_ratio"], 2.0 / 3.0, places=2)

    # ------------------------------------------------------------------ #
    def test_05_night_active_ratio(self):
        d0 = datetime(2026, 11, 1, 15, 0, 0)
        msgs = [
            _msg("白天消息", d0, False),
            _msg("深夜消息", d0.replace(hour=23, minute=30), False),
            _msg("凌晨消息", d0.replace(month=11, day=2, hour=2, minute=15), False),
        ]
        out = compute_hardcoded_metrics(msgs)
        # 3 条带时间的，2 条在 23-06
        self.assertAlmostEqual(out["night_active_ratio"], 2.0 / 3.0, places=2)

    # ------------------------------------------------------------------ #
    def test_06_repair_attempt_count(self):
        d0 = datetime(2026, 11, 1, 10, 0, 0)
        msgs = [
            _msg("对不起我错了", d0, False),
            _msg("别生气了好不好", d0 + timedelta(minutes=1), False),
            _msg("今天吃什么", d0 + timedelta(minutes=2), False),
        ]
        out = compute_hardcoded_metrics(msgs)
        self.assertEqual(out["repair_attempt_count"], 2)

    # ------------------------------------------------------------------ #
    def test_07_future_ref_count(self):
        d0 = datetime(2026, 11, 1, 10, 0, 0)
        msgs = [
            _msg("以后我们一起去海边吧", d0, False),
            _msg("周末我要加班", d0 + timedelta(minutes=5), False),
            _msg("今天天气不错", d0 + timedelta(minutes=10), False),
        ]
        out = compute_hardcoded_metrics(msgs)
        # "以后" + "周末" = 2
        self.assertEqual(out["future_ref_count"], 2)

    # ------------------------------------------------------------------ #
    def test_08_reply_delay_trend_slowing(self):
        # 前半段秒回，后半段很久才回 → rising（变慢）
        base = datetime(2026, 11, 1, 10, 0, 0)
        msgs = []
        # 前半段：我发 → 对方 30s 后回
        for i in range(4):
            t = base + timedelta(hours=i)
            msgs.append(_msg("早", t, True))
            msgs.append(_msg("早呀", t + timedelta(seconds=30), False))
        # 后半段：我发 → 对方 2h 后才回
        for i in range(4):
            t = base + timedelta(hours=10 + i)
            msgs.append(_msg("在", t, True))
            msgs.append(_msg("嗯", t + timedelta(hours=2), False))
        out = compute_hardcoded_metrics(msgs)
        self.assertEqual(out["reply_delay_trend"], "rising")

    # ------------------------------------------------------------------ #
    def test_09_msg_length_trend_growing(self):
        base = datetime(2026, 11, 1, 10, 0, 0)
        msgs = []
        # 前半段：对方发短消息
        for i in range(4):
            msgs.append(_msg("哦", base + timedelta(hours=i), False))
        # 后半段：对方发长消息
        for i in range(4):
            long_text = "今天发生了好多事情啊，我慢慢跟你说一遍好不好，特别有意思的那种" * 2
            msgs.append(_msg(long_text, base + timedelta(hours=10 + i), False))
        out = compute_hardcoded_metrics(msgs)
        self.assertEqual(out["msg_length_trend"], "rising")

    # ------------------------------------------------------------------ #
    def test_10_boundary_and_complaint(self):
        d0 = datetime(2026, 11, 1, 10, 0, 0)
        msgs = [
            _msg("你必须现在回我", d0, False),
            _msg("你从来不主动找我", d0 + timedelta(minutes=2), False),
            _msg("今天吃什么", d0 + timedelta(minutes=5), False),
        ]
        out = compute_hardcoded_metrics(msgs)
        self.assertEqual(out["boundary_violation_count"], 1)
        self.assertGreater(out["complaint_ratio"], 0.0)


class TestHardcodeOnlyAnalyze(unittest.TestCase):
    """prompt 缺失 + llm_gateway=None → 走 hardcode_only 降级"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="loveai_aff_v4_")
        self.db = Database(os.path.join(self.tmpdir, "test.db"))
        self.db.init_tables()
        # 故意把 prompt_path 指到一个不存在的位置
        self.engine = AffectionEngineV4(self.db, llm_gateway=None)
        self.engine.prompt_path = os.path.join(self.tmpdir, "no_such_prompt.txt")

    def tearDown(self):
        try:
            self.db.engine.dispose()
        except Exception:
            pass
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_20_hardcode_only_structure(self):
        _make_person(self.db, "p1")
        base = datetime(2026, 11, 1, 10, 0, 0)
        for i in range(10):
            _insert_msg(self.db, "p1", "sent", f"我的消息{i}",
                        base + timedelta(hours=i))
            _insert_msg(self.db, "p1", "received", f"回复你{i}呀",
                        base + timedelta(hours=i, minutes=2))

        result = self.engine.analyze("p1")
        # 顶层结构
        self.assertIn("baseline", result)
        self.assertIn("recent500", result)
        self.assertIn("comparison", result)
        self.assertEqual(result["mode"], "hardcode_only")

        # baseline / recent500 schema 齐全
        for side in ("baseline", "recent500"):
            s = result[side]
            for k in ("psych_affection", "behavior_investment", "trend",
                      "health", "attachment_type", "seriousness", "priority",
                      "protection_risks", "top_positive_signals",
                      "top_negative_signals", "one_line_summary", "confidence",
                      "deviation_notes"):
                self.assertIn(k, s, f"{side} 缺字段 {k}")
            self.assertGreaterEqual(s["psych_affection"], 0)
            self.assertLessEqual(s["psych_affection"], 100)
            self.assertGreaterEqual(s["behavior_investment"], 0)
            self.assertLessEqual(s["behavior_investment"], 100)

        # comparison
        comp = result["comparison"]
        self.assertIn(comp["trend"], ("rising", "stable", "falling"))
        self.assertIn("delta", comp)

        # deviation_notes 里要有"prompt缺失"
        joined = " ".join(result["baseline"]["deviation_notes"])
        self.assertIn("prompt", joined)

    def test_21_legacy_compat_dict(self):
        _make_person(self.db, "p2")
        base = datetime(2026, 11, 1, 10, 0, 0)
        for i in range(5):
            _insert_msg(self.db, "p2", "received", f"想你{i}了",
                        base + timedelta(hours=i))
        result = self.engine.analyze("p2")
        legacy = AffectionEngineV4.to_legacy_scores_dict(result)
        # v3 的 18 维都在
        expected_dims = [
            "physical_attraction", "chat_resonance", "humor", "thoughtfulness",
            "trust", "respect", "common_interest", "emotional_value",
            "future_alignment", "family", "spending", "lifestyle",
            "independence", "security", "growth", "romance",
            "emotional_stability", "intimacy",
        ]
        for d in expected_dims:
            self.assertIn(d, legacy, f"legacy 缺维度 {d}")
            self.assertGreaterEqual(legacy[d], 0)
            self.assertLessEqual(legacy[d], 100)
        self.assertIn("health", legacy)


if __name__ == "__main__":
    unittest.main()

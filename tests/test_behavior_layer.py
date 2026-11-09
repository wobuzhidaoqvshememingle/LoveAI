# -*- coding: utf-8 -*-
"""G15 行为层 / 意义层校准单测（2026-11-09 补，此前零测试覆盖）。

覆盖：
- BehaviorLayer.analyze_day：消息量/首条方向/行动信号/深夜计数/回复速度/无聊天日
- BehaviorLayer.save_day + get_summary：落库与窗口汇总
- BehaviorLayer.get_trend：数据不足返回 error
- BehaviorCalibrator.calibrate：无数据分支、低行为 vs 高好感度 → 校准下调
"""
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.behavior_layer import BehaviorLayer
from services.behavior_calibrator import BehaviorCalibrator


def _open_db(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(
        "CREATE TABLE IF NOT EXISTS chat_messages ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, person_id TEXT, direction TEXT, "
        "content TEXT, created_at TEXT)"
    )
    conn.commit()
    return conn


def _insert(conn: sqlite3.Connection, rows: list) -> None:
    conn.executemany(
        "INSERT INTO chat_messages (person_id, direction, content, created_at) "
        "VALUES (?,?,?,?)",
        rows,
    )
    conn.commit()


class TestBehaviorLayer(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="bl_test_")
        self.db = os.path.join(self.tmpdir, "t.db")
        conn = _open_db(self.db)
        _insert(conn, [
            ("p1", "received", "我想你了", "2026-03-01 09:00:00"),
            ("p1", "sent", "我也想你", "2026-03-01 09:05:00"),
            ("p1", "received", "我过来找你", "2026-03-01 09:20:00"),
            ("p1", "sent", "好呀", "2026-03-01 09:30:00"),
            ("p1", "received", "周末一起去吃饭", "2026-03-01 23:10:00"),
            ("p1", "sent", "好", "2026-03-01 23:40:00"),
            ("p1", "received", "我保证下次一定", "2026-03-02 10:00:00"),
            ("p2", "received", "别人的消息", "2026-03-01 09:00:00"),
        ])
        conn.close()
        self.bl = BehaviorLayer(db_path=self.db)

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_analyze_day_counts(self):
        d = self.bl.analyze_day("p1", date(2026, 3, 1))
        self.assertTrue(d["has_chat"])
        self.assertEqual(d["total_msgs"], 6)
        self.assertEqual(d["person_msgs"], 3)
        self.assertEqual(d["my_msgs"], 3)
        self.assertEqual(d["first_message_by"], "received")
        self.assertEqual(d["person_initiated"], 1)
        # 我想你了 / 我过来找你 / 周末一起去吃饭 均命中行动信号
        self.assertEqual(d["action_signals"], 3)
        self.assertEqual(d["night_msgs"], 1)  # 23:10 深夜
        self.assertIsNotNone(d["median_reply_secs"])
        self.assertEqual(d["median_reply_secs"], 900.0)  # 09:05 → 09:20

    def test_analyze_day_person_isolation(self):
        d = self.bl.analyze_day("p2", date(2026, 3, 1))
        self.assertEqual(d["total_msgs"], 1)

    def test_analyze_day_no_chat(self):
        d = self.bl.analyze_day("p1", date(2026, 3, 5))
        self.assertFalse(d["has_chat"])

    def test_save_and_summary(self):
        self.bl.save_day(self.bl.analyze_day("p1", date(2026, 3, 1)))
        self.bl.save_day(self.bl.analyze_day("p1", date(2026, 3, 2)))
        s = self.bl.get_summary("p1", days=30)
        self.assertEqual(s["window_days"], 2)
        # 两天首条消息均为对方发起（received），主动天数为 2
        self.assertEqual(s["person_initiated_days"], 2)
        self.assertEqual(s["action_signals"], 3)

    def test_summary_no_data(self):
        s = self.bl.get_summary("nobody", days=30)
        self.assertIn("error", s)

    def test_trend_insufficient(self):
        self.bl.save_day(self.bl.analyze_day("p1", date(2026, 3, 1)))
        t = self.bl.get_trend("p1", days=30)
        self.assertIn("error", t)


class TestBehaviorCalibrator(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="bc_test_")
        self.db = os.path.join(self.tmpdir, "t.db")
        conn = _open_db(self.db)
        conn.close()
        self.bc = BehaviorCalibrator(db_path=self.db)

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_calibrate_no_data(self):
        r = self.bc.calibrate("nobody", affection_score=70)
        self.assertEqual(r["verdict"], "no_data")
        self.assertEqual(r["confidence_adjustment"], 1.0)
        self.assertEqual(r["evidence"], ["无行为数据"])

    def test_calibrate_downgrades_on_low_behavior(self):
        # 行为证据很弱（我方先开口、几乎无行动/承诺信号），语言层却给 75 分 → 应下调
        conn = _open_db(self.db)
        _insert(conn, [
            ("p1", "sent", "在吗", "2026-03-01 09:00:00"),
            ("p1", "received", "嗯", "2026-03-01 09:10:00"),
            ("p1", "sent", "晚安", "2026-03-02 23:00:00"),
            ("p1", "received", "晚安", "2026-03-02 23:05:00"),
        ])
        conn.close()
        bl = BehaviorLayer(db_path=self.db)
        bl.save_day(bl.analyze_day("p1", date(2026, 3, 1)))
        bl.save_day(bl.analyze_day("p1", date(2026, 3, 2)))
        r = self.bc.calibrate("p1", affection_score=75)
        self.assertNotEqual(r["verdict"], "no_data")
        self.assertEqual(r["verdict"], "inconsistent")
        self.assertLessEqual(r["adjusted_score"], 75)
        self.assertGreaterEqual(len(r["contradictions"]), 2)


if __name__ == "__main__":
    unittest.main()

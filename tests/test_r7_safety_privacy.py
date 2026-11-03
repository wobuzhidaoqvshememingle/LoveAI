# -*- coding: utf-8 -*-
"""R7 组 G6b：安全/隐私/数据接通 11 条落地单测。

只测 services.r7_safety_privacy 的纯逻辑（不连生产 DB、不启 Qt、不碰冻结区）。
用内存 SQLite 模拟 db 句柄（fetch_one/fetch_all/execute）。
"""
import os
import json
import sqlite3
import tempfile
import unittest

import services.r7_safety_privacy as r7


class _FakeDB:
    """内存 SQLite 模拟 db 句柄（execute 用参数化，dict 命名参数）。"""

    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            "CREATE TABLE prediction_records (id INTEGER PRIMARY KEY AUTOINCREMENT,"
            " person_id TEXT, turn_ref TEXT, trigger_input TEXT, predicted_json TEXT,"
            " actual_json TEXT, status TEXT DEFAULT 'pending', emotion_hit INTEGER,"
            " direction_hit INTEGER, action_hit INTEGER, validity_score REAL,"
            " created_at TEXT, settled_at TEXT)")
        self.conn.execute(
            "CREATE TABLE relationship_events (person_id TEXT, event_type TEXT,"
            " title TEXT, note TEXT, event_at TEXT, source TEXT)")
        self.conn.execute(
            "CREATE TABLE user_ability (user_id TEXT PRIMARY KEY, profile_json TEXT,"
            " updated_at TEXT)")
        self.conn.execute(
            "CREATE TABLE chat_messages (id INTEGER PRIMARY KEY AUTOINCREMENT,"
            " person_id TEXT, wxid TEXT, direction TEXT, content TEXT,"
            " created_at TEXT, emotion TEXT)")
        for t in r7.WIPE_TABLES:
            try:
                self.conn.execute(f"CREATE TABLE {t} (id INTEGER PRIMARY KEY AUTOINCREMENT,"
                                  " person_id TEXT, content TEXT)")
            except Exception:
                pass
        self.conn.commit()

    def execute(self, sql, params=None):
        params = params or {}
        # 把 :name 命名参数转成 sqlite 占位
        sql2 = sql
        for k, v in params.items():
            sql2 = sql2.replace(f":{k}", "?")
        cur = self.conn.execute(sql2, tuple(params.values()))
        self.conn.commit()
        return cur

    def fetch_one(self, sql, params=None):
        params = params or {}
        sql2 = sql
        for k, v in params.items():
            sql2 = sql2.replace(f":{k}", "?")
        cur = self.conn.execute(sql2, tuple(params.values()))
        row = cur.fetchone()
        return dict(row) if row else None

    def fetch_all(self, sql, params=None):
        params = params or {}
        sql2 = sql
        for k, v in params.items():
            sql2 = sql2.replace(f":{k}", "?")
        cur = self.conn.execute(sql2, tuple(params.values()))
        return [dict(r) for r in cur.fetchall()]


class TestPredictionTerm(unittest.TestCase):
    def test_rewrite(self):
        self.assertEqual(r7.rewrite_prediction_term("预测成功率 80%"), "预测有效度 80%")
        self.assertIn("预测有效度", r7.rewrite_prediction_term("本轮预测成功率较高"))


class TestUnifiedImporter(unittest.TestCase):
    def test_qq_txt_inline(self):
        imp = r7.UnifiedChatImporter()
        raw = "我: 今天吃了吗\n她: 吃了\n我: 那周末约？"
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(raw)
            path = f.name
        try:
            res = imp.parse(path, "qq_txt")
            self.assertTrue(res["ok"])
            self.assertEqual(res["count"], 3)
            self.assertEqual(res["messages"][0]["direction"], "sent")
            self.assertEqual(res["messages"][1]["direction"], "received")
        finally:
            os.unlink(path)

    def test_generic_json(self):
        imp = r7.UnifiedChatImporter()
        data = [{"speaker": "me", "content": "hi", "time": "2026-11-01 10:00"},
                {"speaker": "other", "content": "你好", "time": "2026-11-01 10:01"}]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
            path = f.name
        try:
            res = imp.parse(path, "generic_json")
            self.assertTrue(res["ok"])
            self.assertEqual(res["count"], 2)
        finally:
            os.unlink(path)

    def test_missing_file(self):
        res = r7.UnifiedChatImporter().parse("no_such_file_xyz.txt")
        self.assertFalse(res["ok"])


class TestManualEvent(unittest.TestCase):
    def test_record(self):
        db = _FakeDB()
        res = r7.record_manual_event(db, "p1", "first_date", "第一次约会", "在咖啡馆")
        self.assertTrue(res["ok"])
        rows = db.fetch_all("SELECT * FROM relationship_events")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["event_type"], "first_date")

    def test_bad_type(self):
        db = _FakeDB()
        res = r7.record_manual_event(db, "p1", "not_a_type", "x")
        self.assertFalse(res["ok"])


class TestSelfAssessment(unittest.TestCase):
    def test_record(self):
        db = _FakeDB()
        answers = {"social_skill": 4, "time_energy": 2, "red_line_pace": 3}
        res = r7.record_self_assessment(db, "u1", answers)
        self.assertTrue(res["ok"])
        self.assertEqual(res["grouped"]["ability"]["social_skill"], 4)
        self.assertEqual(res["grouped"]["resource"]["time_energy"], 2)
        self.assertEqual(res["grouped"]["bottomline"]["red_line_pace"], 3)

    def test_clamp(self):
        db = _FakeDB()
        res = r7.record_self_assessment(db, "u1", {"social_skill": 99})
        self.assertEqual(res["profile"]["social_skill"], 5)


class TestReviewAutoSettle(unittest.TestCase):
    def test_no_pending(self):
        db = _FakeDB()
        res = r7.auto_settle_on_incoming(db, "p1", "今天天气不错")
        self.assertFalse(res["settled"])  # 无 pending 记录

    def test_dashboard_empty(self):
        db = _FakeDB()
        res = r7.get_review_dashboard(db, "p1")
        self.assertTrue(res["ok"])
        self.assertEqual(res["validity"]["n"], 0)
        self.assertEqual(res["term"], "预测有效度")


class TestSensitiveChain(unittest.TestCase):
    def test_scrub_restore(self):
        chain = r7.SensitiveWordChain(["私密", "暗号"])
        text = "这是我们的私密暗号内容"
        scrubbed, restore = chain.scrub_outgoing(text)
        self.assertNotIn("私密", scrubbed)
        self.assertNotIn("暗号", scrubbed)
        back = r7.SensitiveWordChain.restore_incoming(scrubbed, restore)
        self.assertEqual(back, text)

    def test_has_sensitive(self):
        chain = r7.SensitiveWordChain(["私密"])
        self.assertTrue(chain.has_sensitive("这里有私密"))
        self.assertFalse(chain.has_sensitive("普通内容"))


class TestFirstNotice(unittest.TestCase):
    def test_should_show(self):
        cfg = {}
        getter = lambda k, d=False: cfg.get(k, d)
        self.assertTrue(r7.should_show_first_notice(getter))
        cfg[r7.FIRST_NOTICE_KEY] = True
        self.assertFalse(r7.should_show_first_notice(getter))


class TestWipe(unittest.TestCase):
    def test_prepare_and_execute_guard(self):
        db = _FakeDB()
        db.execute("INSERT INTO chat_messages (person_id, content) VALUES (:p,:c)",
                   {"p": "p1", "c": "hello"})
        with tempfile.TemporaryDirectory() as td:
            fake_db = os.path.join(td, "loveai.db")
            shim = sqlite3.connect(fake_db)
            shim.close()
            prep = r7.prepare_wipe_backup(fake_db, td)
            self.assertTrue(prep["ok"])
            # 令牌不匹配 → 拒绝
            bad = r7.execute_wipe(db, "wrongtoken", prep["confirm_token"])
            self.assertFalse(bad["ok"])
            n = db.fetch_one("SELECT COUNT(*) AS c FROM chat_messages")["c"]
            self.assertEqual(n, 1)  # 未删除
            # 令牌匹配 → 执行
            ok = r7.execute_wipe(db, prep["confirm_token"], prep["confirm_token"])
            self.assertTrue(ok["ok"])
            n2 = db.fetch_one("SELECT COUNT(*) AS c FROM chat_messages")["c"]
            self.assertEqual(n2, 0)


class TestDualWechatMerge(unittest.TestCase):
    def test_merge_dedup(self):
        db = _FakeDB()
        db.execute("INSERT INTO chat_messages (person_id, wxid, direction, content, created_at)"
                   " VALUES (:p,:w,:d,:c,:t)",
                   {"p": "p1", "w": "wxidA", "d": "sent", "c": "在吗", "t": "2026-11-01 10:00"})
        db.execute("INSERT INTO chat_messages (person_id, wxid, direction, content, created_at)"
                   " VALUES (:p,:w,:d,:c,:t)",
                   {"p": "p1", "w": "wxidB", "d": "received", "c": "在吗", "t": "2026-11-01 10:00"})
        res = r7.merge_dual_wechat_timeline(db, "p1", "wxidA", "wxidB")
        self.assertTrue(res["ok"])
        self.assertEqual(res["raw_rows"], 2)
        self.assertEqual(res["merged_rows"], 1)  # 同时间同内容去重
        self.assertGreaterEqual(res["duplicates_dropped"], 1)

    def test_same_wxid_rejected(self):
        db = _FakeDB()
        res = r7.merge_dual_wechat_timeline(db, "p1", "wx", "wx")
        self.assertFalse(res["ok"])


class TestMonthlyPdf(unittest.TestCase):
    def test_pdf_generated(self):
        stats = {"dashboard": {"persons": 3}, "message_stats": {"count": 100},
                 "task_stats": {"done": 5}, "usage_stats": {"days": 30}}
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "report.pdf")
            res = r7.render_monthly_report_pdf(stats, out)
            self.assertTrue(res["ok"])
            self.assertTrue(os.path.isfile(out))
            with open(out, "rb") as f:
                head = f.read(8)
            self.assertEqual(head, b"%PDF-1.4")


if __name__ == "__main__":
    unittest.main()

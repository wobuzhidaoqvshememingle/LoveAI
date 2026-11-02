# -*- coding: utf-8 -*-
"""
LoveAI v2.0 - 感受反应链（affect_definer + memory_service 改造）单元测试

覆盖：
  1. 关键词 → tag 映射（八类标签各取一句中文样例）
  2. 强词/弱词强度分级（强词 >=7，弱词 3~6）
  3. FEEDBACK_CHAIN 阈值与好感度增量（angry -5 / happy +3 / sad -2 …）
  4. 短期连锁状态：record_reaction / current_reaction 三轮后自然过期
  5. memory_service 写入时三列落库 + reflective 层自动写入 + ST 上下文注入
  6. 加权遗忘衰减数学：高情绪/负面记忆 importance 掉得比普通慢
"""
import os
import sys
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from models.database import Database  # noqa: E402
from services.affect_definer import (  # noqa: E402
    AffectReading,
    FEEDBACK_CHAIN,
    current_reaction,
    define_affect,
    match_feedback,
    record_reaction,
)
from services.memory_service import MemoryService, VALID_LAYERS  # noqa: E402


class TestAffectDefine(unittest.TestCase):
    """关键词词典 → tag / 强度 / 反馈表。"""

    # ------------------------------------------------------------------ #
    # 1) 关键词 → tag
    # ------------------------------------------------------------------ #
    def test_keyword_to_tag(self) -> None:
        cases = {
            "气死我了！我受够你了！": "angry",
            "好难过，忍不住想哭": "sad",
            "今天太开心了！": "happy",
            "最近压力好大，好焦虑": "anxious",
            "有你在真好，很安心": "safe",
            "太失望了，果然看错人了": "disappointed",
            "真的假的？！万万没想到": "surprised",
            "你几点下班？": "neutral",
        }
        for text, want_tag in cases.items():
            r = define_affect(text)
            self.assertEqual(r.tag, want_tag,
                             f"「{text}」应判为 {want_tag}，实际 {r.tag}")

    def test_neutral_intensity_low(self) -> None:
        r = define_affect("吃饭了吗")
        self.assertEqual(r.tag, "neutral")
        self.assertLessEqual(r.intensity, 2)

    # ------------------------------------------------------------------ #
    # 2) 强词 / 弱词强度
    # ------------------------------------------------------------------ #
    def test_strong_word_high_intensity(self) -> None:
        r = define_affect("我真是受够你了！")
        self.assertEqual(r.tag, "angry")
        self.assertGreaterEqual(r.intensity, 7)

    def test_weak_word_low_intensity(self) -> None:
        r = define_affect("我有点难过")
        self.assertEqual(r.tag, "sad")
        self.assertGreaterEqual(r.intensity, 3)
        self.assertLessEqual(r.intensity, 6)

    def test_intensity_clamped_1_10(self) -> None:
        r = define_affect("气死我了气死我了受够了火大滚开烦死了")
        self.assertGreaterEqual(r.intensity, 1)
        self.assertLessEqual(r.intensity, 10)

    def test_attribution_mentions_hits(self) -> None:
        r = define_affect("气死我了！")
        self.assertIn("气死我了", r.attribution)

    # ------------------------------------------------------------------ #
    # 3) FEEDBACK_CHAIN 好感度增量
    # ------------------------------------------------------------------ #
    def test_feedback_angry_delta(self) -> None:
        r = define_affect("气死我了！我受够你了！")  # angry 强词 >=7
        fb = match_feedback(r)
        self.assertIsNotNone(fb)
        self.assertEqual(fb["affection_delta"], -5)
        self.assertEqual(fb["tone"], "colder")
        self.assertEqual(fb["reply_length"], "shorter")

    def test_feedback_happy_delta(self) -> None:
        r = define_affect("今天太开心了，好幸福！")
        fb = match_feedback(r)
        self.assertIsNotNone(fb)
        self.assertEqual(fb["affection_delta"], 3)
        self.assertEqual(fb["tone"], "livelier")
        self.assertTrue(fb["share"])

    def test_feedback_sad_delta_and_seek_comfort(self) -> None:
        r = define_affect("好难过，忍不住想哭，心碎了")  # sad 强词 >=6
        fb = match_feedback(r)
        self.assertIsNotNone(fb)
        self.assertEqual(fb["affection_delta"], -2)
        self.assertEqual(fb["tone"], "gentle")
        self.assertTrue(fb["seek_comfort"])

    def test_feedback_below_threshold_no_fire(self) -> None:
        """弱词 sad（强度3~5，<6 阈值）不应触发反馈。"""
        r = define_affect("有点难过")
        self.assertEqual(r.tag, "sad")
        self.assertLess(r.intensity, 6)
        self.assertIsNone(match_feedback(r))

    def test_feedback_anxious_confirm(self) -> None:
        r = define_affect("好焦虑，压力好大，失眠了")
        fb = match_feedback(r)
        self.assertIsNotNone(fb)
        self.assertEqual(fb["tone"], "cautious")
        self.assertTrue(fb["confirm"])

    def test_feedback_disappointed_delta(self) -> None:
        r = define_affect("太失望了，心寒")
        fb = match_feedback(r)
        self.assertIsNotNone(fb)
        self.assertEqual(fb["affection_delta"], -3)
        self.assertEqual(fb["tone"], "colder")

    def test_feedback_chain_contract_shape(self) -> None:
        """每个反馈条目必须带齐约定的动作字段。"""
        keys = {"affection_delta", "tone", "reply_length",
                "seek_comfort", "share", "confirm", "open_up",
                "affects_next_n_turns"}
        for tag, rule in FEEDBACK_CHAIN.items():
            for k in keys:
                self.assertIn(k, rule, f"FEEDBACK_CHAIN[{tag}] 缺字段 {k}")


class TestReactionChainState(unittest.TestCase):
    """短期连锁状态：record_reaction / current_reaction 三轮过期。"""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="loveai_affect_state_")
        self.state_path = Path(self.tmpdir) / "affect_reactions.json"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_three_turns_then_expires(self) -> None:
        reading = define_affect("气死我了！我受够你了！")
        record_reaction("p1", reading, state_path=self.state_path)

        # 前 3 轮都应套用 angry 反应
        for i in range(3):
            eff = current_reaction("p1", state_path=self.state_path)
            self.assertTrue(eff["active"], f"第{i+1}轮应仍生效")
            self.assertEqual(eff["affection_delta"], -5)
            self.assertEqual(eff["tone"], "colder")
            self.assertEqual(eff["reply_length"], "shorter")

        # 第 4 轮自然过期
        eff = current_reaction("p1", state_path=self.state_path)
        self.assertFalse(eff["active"])
        self.assertEqual(eff["affection_delta"], 0)
        self.assertIsNone(eff["tone"])

    def test_no_threshold_no_state(self) -> None:
        """未跨阈值的记录不应留下连锁状态。"""
        reading = define_affect("有点难过")  # 弱词 sad <6
        eff = record_reaction("p2", reading, state_path=self.state_path)
        self.assertFalse(eff["active"])
        again = current_reaction("p2", state_path=self.state_path)
        self.assertFalse(again["active"])

    def test_new_reaction_overrides_old(self) -> None:
        """新反应覆盖旧反应，重新计轮。"""
        record_reaction("p3", define_affect("气死我了！受够了！"),
                        state_path=self.state_path)
        current_reaction("p3", state_path=self.state_path)  # 消耗 1 轮
        record_reaction("p3", define_affect("今天太开心了好幸福！"),
                        state_path=self.state_path)  # 覆盖为 happy
        eff = current_reaction("p3", state_path=self.state_path)
        self.assertTrue(eff["active"])
        self.assertEqual(eff["tag"], "happy")
        self.assertEqual(eff["affection_delta"], 3)


class TestMemoryServiceAffect(unittest.TestCase):
    """memory_service 改造：三列落库 / reflective 自动写入 / 加权衰减。"""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="loveai_memory_affect_")
        self.db = Database(os.path.join(self.tmpdir, "mem.db"))
        self.db.init_tables()
        self.mem = MemoryService(self.db, config=None, rag=None, signals=None)

    def tearDown(self) -> None:
        try:
            self.db.engine.dispose()
        except Exception:
            pass
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    # ------------------------------------------------------------------ #
    # 5) 三列写入 + reflective 自动沉淀
    # ------------------------------------------------------------------ #
    def test_add_memory_writes_affect_columns(self) -> None:
        r = self.mem.add_fact("p1", "我真是受够你了，气死我了！")
        self.assertTrue(r["added"])
        row = self.db.fetch_one(
            "SELECT affect_tag, affect_intensity, affect_reason "
            "FROM long_term_memory WHERE id=:i", {"i": r["id"]})
        self.assertEqual(row["affect_tag"], "angry")
        self.assertGreaterEqual(row["affect_intensity"], 7)
        self.assertIn("气死", row["affect_reason"])

    def test_reflective_layer_auto_written(self) -> None:
        """affect_intensity>=7 时自动再写一条 reflective 层反思记忆。"""
        self.mem.add_fact("p1", "我受够你了！气死我了！")
        rows = self.db.fetch_all(
            "SELECT layer, memory_type, content FROM long_term_memory "
            "WHERE person_id='p1' AND layer='reflective'")
        self.assertEqual(len(rows), 1)  # 直写 _insert_layer，不会递归
        self.assertEqual(rows[0]["memory_type"], "conclusion")
        self.assertIn("感受定格在angry", rows[0]["content"])
        self.assertIn("心里给这个人记了一笔", rows[0]["content"])

    def test_no_reflective_when_below_threshold(self) -> None:
        """低强度记忆不应产生 reflective 行。"""
        self.mem.add_fact("p1", "她喜欢吃火锅")
        rows = self.db.fetch_all(
            "SELECT COUNT(*) AS c FROM long_term_memory "
            "WHERE person_id='p1' AND layer='reflective'")
        self.assertEqual(rows[0]["c"], 0)

    def test_reflective_in_st_context(self) -> None:
        """ST 上下文：reflective 块注入在 authors_note 之后、world_info 之前。"""
        self.mem.set_authors_note("p1", "风格备忘")
        self.mem.add_fact("p1", "我受够你了！气死我了！")
        self.mem.set_world_info("p1", "设定键", "长期设定内容")
        ctx = self.mem.get_st_memory_context("p1")

        i_note = ctx.index("【作者备忘")
        i_ref = ctx.index("【内心反射 / Reflective】")
        i_wi = ctx.index("【世界观设定")
        self.assertLess(i_note, i_ref)
        self.assertLess(i_ref, i_wi)

    def test_reflective_in_valid_layers(self) -> None:
        self.assertIn("reflective", VALID_LAYERS)

    # ------------------------------------------------------------------ #
    # 6) 加权衰减数学
    # ------------------------------------------------------------------ #
    def _age(self, memory_id: int, days: int = 100) -> None:
        old = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        self.db.execute(
            "UPDATE long_term_memory SET last_accessed=:t WHERE id=:i",
            {"t": old, "i": memory_id})

    def test_weighted_decay_math(self) -> None:
        """连续指数衰减：普通 fact τ=30d；高情绪 τ×2=60d（负面标签不再单独分档）。"""
        r_norm = self.mem.add_fact("p1", "她喜欢吃火锅", importance=0.9)
        r_happy = self.mem.add_fact("p1", "今天太开心了，好幸福！", importance=0.9)
        r_angry = self.mem.add_fact("p1", "我受够你了！气死我了！", importance=0.9)

        # 确认三条记忆的情绪判定落库
        tag_happy = self.db.fetch_one(
            "SELECT affect_tag, affect_intensity FROM long_term_memory WHERE id=:i",
            {"i": r_happy["id"]})
        tag_angry = self.db.fetch_one(
            "SELECT affect_tag, affect_intensity FROM long_term_memory WHERE id=:i",
            {"i": r_angry["id"]})
        self.assertEqual(tag_happy["affect_tag"], "happy")
        self.assertGreaterEqual(tag_happy["affect_intensity"], 7)
        self.assertEqual(tag_angry["affect_tag"], "angry")
        self.assertGreaterEqual(tag_angry["affect_intensity"], 7)

        for rid in (r_norm["id"], r_happy["id"], r_angry["id"]):
            self._age(rid, days=100)

        self.mem.apply_decay("p1")

        def imp_of(mid: int) -> float:
            row = self.db.fetch_one(
                "SELECT importance FROM long_term_memory WHERE id=:i",
                {"i": mid})
            return float(row["importance"])

        got_norm = imp_of(r_norm["id"])
        got_happy = imp_of(r_happy["id"])
        got_angry = imp_of(r_angry["id"])

        # 新公式 importance *= exp(-Δt/τ)；Δt 从库内实测（julianday('now') 为 UTC，
        # 插入时间为本地时间，直接量库内真实 Δt，避免时区差）
        import math
        def dt_of(mid: int) -> float:
            return float(self.db.fetch_one(
                "SELECT julianday('now') - julianday(last_accessed) AS dt "
                "FROM long_term_memory WHERE id=:i", {"i": mid})["dt"])

        dt_norm = dt_of(r_norm["id"])
        expect_norm = 0.9 * math.exp(-dt_norm / 30.0)          # fact τ=30d
        expect_happy = 0.9 * math.exp(-dt_norm / 60.0)         # 高情绪 τ×2=60d
        self.assertAlmostEqual(got_norm, expect_norm, places=4)
        self.assertAlmostEqual(got_happy, expect_happy, places=4)
        self.assertAlmostEqual(got_angry, expect_happy, places=4)
        # 高情绪记忆掉得比普通慢
        self.assertGreater(got_happy, got_norm)
        # 三条均 importance=0.9>=0.8（pinned），不被自动软删
        for rid in (r_norm["id"], r_happy["id"], r_angry["id"]):
            row = self.db.fetch_one(
                "SELECT is_active FROM long_term_memory WHERE id=:i", {"i": rid})
            self.assertEqual(row["is_active"], 1)

    def test_weighted_decay_still_forgets_low_importance(self) -> None:
        """衰减后 importance<0.1 仍彻底遗忘（语义不变）。"""
        r = self.mem.add_fact("p1", "她喜欢吃火锅", importance=0.12)
        self._age(r["id"], days=100)  # fact τ=30d：0.12*exp(-100/30)≈0.0043<0.1
        self.mem.apply_decay("p1")
        row = self.db.fetch_one(
            "SELECT is_active FROM long_term_memory WHERE id=:i", {"i": r["id"]})
        self.assertEqual(row["is_active"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

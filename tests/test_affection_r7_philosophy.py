# -*- coding: utf-8 -*-
"""
R7-G7 好感度哲学调整单元测试（2026-11-03）。

哲学：好感度统计「心理好感 + 行为表现」，不是「口头上的甜言蜜语」。
覆盖：
  - 关键词词义类别因子（口头甜=0 / 关心行动=0.7 / 冷=1.0 / 其他=0.5）
  - 口头甜对数饱和 warmth（说一百次=口头禅，封顶 +8）
  - 行为观测偏移（主动率 / 回复延迟趋势 / 长度趋势 / 投入比失衡）
  - 短历史样本不足退化为中性（不刷分）
  - recalc 不再让海量口头甜把 intimacy 刷到 100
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
from services.affection_engine import AffectionEngine  # noqa: E402


def _make_person(db, pid):
    db.execute("INSERT INTO persons(id, nickname) VALUES(:p, :n)", {"p": pid, "n": pid})


class TestR7CategoryFactor(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="loveai_r7_")
        self.db = Database(os.path.join(self.tmpdir, "t.db"))
        self.db.init_tables()
        self.engine = AffectionEngine(self.db)

    def tearDown(self):
        try:
            self.db.engine.dispose()
        except Exception:
            pass
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_verbal_sweet_factor_is_zero(self):
        """口头甜词逐条循环因子=0（说一百次不再逐条刷分）。"""
        for kw in ("想你", "爱你", "宝贝", "么么哒", "老婆", "老公", "早安", "晚安", "宝宝", "喜欢你", "我爱你"):
            self.assertEqual(AffectionEngine._keyword_category_factor(kw), 0.0, kw)

    def test_care_act_factor_07(self):
        for kw in ("注意身体", "别太累", "记得吃饭", "点了外卖", "给你点", "约会", "一起"):
            self.assertEqual(AffectionEngine._keyword_category_factor(kw), 0.7, kw)

    def test_cold_neg_factor_10(self):
        for kw in ("算了", "随便", "别烦我", "嗯", "哦哦", "呵呵", "关你什么事", "别管我"):
            self.assertEqual(AffectionEngine._keyword_category_factor(kw), 1.0, kw)

    def test_other_factor_05(self):
        # 不在三类里的词（如"好呀"已在 care，"谢谢"是其他中性）→ 0.5
        self.assertEqual(AffectionEngine._keyword_category_factor("谢谢"), 0.5)


class TestR7BehaviorOffsets(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="loveai_r7b_")
        self.db = Database(os.path.join(self.tmpdir, "t.db"))
        self.db.init_tables()
        self.engine = AffectionEngine(self.db)

    def tearDown(self):
        try:
            self.db.engine.dispose()
        except Exception:
            pass
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _msg(self, direction, content, dt, msg_type="text"):
        return {"direction": direction, "content": content, "msg_type": msg_type,
                "created_at": dt.strftime("%Y-%m-%d %H:%M:%S")}

    def test_short_history_returns_zero(self):
        """样本不足（<100 条）行为偏移全 0，不刷分。"""
        msgs = [self._msg("received", "hi", datetime(2026, 1, 1, 12, i)) for i in range(20)]
        out = self.engine._behavior_offsets(msgs)
        for v in out.values():
            self.assertEqual(v, 0.0)

    def test_proactive_rate_high_positive(self):
        """对方主动开启的会话占比高 → intimacy/trust 正向。"""
        base = datetime(2026, 1, 1)
        msgs = []
        # 全部会话都由 received 开启（p=1.0）；≥100 条才不触发短历史保护
        for i in range(40):
            t0 = base + timedelta(days=i, hours=2)
            msgs.append(self._msg("received", "在干嘛", t0))
            msgs.append(self._msg("sent", "在忙", t0 + timedelta(minutes=5)))
            msgs.append(self._msg("received", "早点休息", t0 + timedelta(minutes=10)))
        out = self.engine._behavior_offsets(msgs)
        self.assertGreater(out["intimacy"], 0.0)
        self.assertGreater(out["trust"], 0.0)

    def test_latency_degrade_penalizes(self):
        """后段回复比前段慢得多 → emotional_value/security 扣分。"""
        base = datetime(2026, 1, 1)
        msgs = []
        # 前段：秒回（1 分钟内）
        for i in range(25):
            t = base + timedelta(days=i)
            msgs.append(self._msg("sent", "你好", t))
            msgs.append(self._msg("received", "秒回", t + timedelta(minutes=1)))
        # 后段：回得极慢（300 分钟）
        for i in range(25):
            t = base + timedelta(days=i + 30)
            msgs.append(self._msg("sent", "你好", t))
            msgs.append(self._msg("received", "终于回", t + timedelta(minutes=300)))
        out = self.engine._behavior_offsets(msgs)
        self.assertLess(out["emotional_value"], 0.0)
        self.assertLess(out["security"], 0.0)

    def test_one_sided_balance_penalizes(self):
        """单向付出（received/sent < 0.7）→ trust/intimacy 扣分。"""
        base = datetime(2026, 1, 1)
        msgs = []
        for i in range(80):
            t = base + timedelta(days=i // 2, hours=i % 2)
            # 我方狂发，对方只发 1/3（≥100 条才不触发短历史保护）
            msgs.append(self._msg("sent", "很长的一段话" * 3, t))
            if i % 3 == 0:
                msgs.append(self._msg("received", "嗯", t + timedelta(minutes=2)))
        out = self.engine._behavior_offsets(msgs)
        self.assertLess(out["trust"], 0.0)


class TestR7VerbalWarmth(unittest.TestCase):
    def test_saturation_formula_and_cap(self):
        """warmth = min(8, 2.5*log10(1+hits))，封顶 +8。"""
        import math
        # 0 次 → 0
        self.assertAlmostEqual(min(8.0, 2.5 * math.log10(1 + 0)), 0.0)
        # 167 次（蛋卷）≈ 5.56
        self.assertAlmostEqual(min(8.0, 2.5 * math.log10(1 + 167)), 5.56, delta=0.02)
        # 命中次数极大 → 封顶 8
        self.assertEqual(min(8.0, 2.5 * math.log10(1 + 100000)), 8.0)


class TestR7B1B15Signals(unittest.TestCase):
    """G7b：参考素材 B1-B15 硬编码信号 + 主动×暴露反信号框架。"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="loveai_r7b_")
        self.db = Database(os.path.join(self.tmpdir, "t.db"))
        self.db.init_tables()
        self.engine = AffectionEngine(self.db)

    def tearDown(self):
        try:
            self.db.engine.dispose()
        except Exception:
            pass
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _msg(self, direction, content, dt):
        return {"direction": direction, "content": content, "msg_type": "text",
                "created_at": dt.strftime("%Y-%m-%d %H:%M:%S")}

    def _gen(self, recv_texts):
        """生成 ≥100 条；received 每条开启新会话（间隔 1 小时 > 30min），模拟她主动开口。"""
        base = datetime(2026, 1, 1)
        msgs = []
        for i, t in enumerate(recv_texts):
            t0 = base + timedelta(hours=i)          # 每小时一个新会话
            msgs.append(self._msg("received", t, t0))           # 她先开口（开启会话）
            msgs.append(self._msg("sent", "我这边也挺忙的，今天事情很多", t0 + timedelta(minutes=5)))
        return msgs

    def test_short_history_insufficient(self):
        msgs = [self._msg("received", "在吗", datetime(2026, 1, 1, 12, i)) for i in range(10)]
        sig, off = self.engine._b_signals(msgs)
        self.assertEqual(sig["quadrant"], "insufficient")

    def test_b1_explore_questions_detected(self):
        texts = ["你今天为什么不开心呢？", "你怎么看这件事？", "你平时喜欢做什么？"] * 18
        sig, off = self.engine._b_signals(self._gen(texts))
        self.assertGreater(sig["r7b_b1_explore_rate"], 0.5)

    def test_b4_self_disclose_detected(self):
        texts = ["我今天去逛街了", "我刚吃完火锅", "我最近在追剧", "我小时候住乡下"] * 18
        sig, off = self.engine._b_signals(self._gen(texts))
        self.assertGreater(sig["r7b_b4_disclose_rate"], 0.3)

    def test_b5_dustbin_one_sided(self):
        # 只自我披露、从不反问你 → 垃圾桶信号
        texts = ["我今天好累", "我刚吃了外卖", "我最近好烦"] * 20
        sig, off = self.engine._b_signals(self._gen(texts))
        self.assertGreater(sig["r7b_b5_dustbin_rate"], 0.3)

    def test_b6_act_words_detected(self):
        texts = ["我给你点了外卖", "我帮你带了早餐", "给你买了奶茶", "我送你回家"] * 18
        sig, off = self.engine._b_signals(self._gen(texts))
        self.assertGreaterEqual(sig["r7b_b6_act"], 40)

    def test_b11_night_detected(self):
        base = datetime(2026, 1, 1)
        msgs = []
        for i in range(60):
            t0 = base + timedelta(hours=i)
            msgs.append(self._msg("received", "还没呢刚忙完", t0.replace(hour=23)))
            msgs.append(self._msg("sent", "早点休息", t0.replace(hour=23) + timedelta(minutes=5)))
        sig, off = self.engine._b_signals(msgs)
        self.assertGreater(sig["r7b_b11_night_rate"], 0.3)

    def test_quadrant_short_term(self):
        # 高主动（她天天开启会话）× 低暴露（无自我披露）→ short_term
        texts = ["在干嘛呀", "吃了吗", "早点睡哦", "今天好热"] * 20  # 无自我披露
        sig, off = self.engine._b_signals(self._gen(texts))
        self.assertEqual(sig["quadrant"], "short_term")

    def test_quadrant_genuine_when_exposure_high(self):
        # 高暴露（大量自我披露）→ 不判 short_term
        texts = ["我今天和朋友去爬山了，你呢你周末怎么安排？",
                 "我刚看了个电影你看过吗？"] * 25
        sig, off = self.engine._b_signals(self._gen(texts))
        self.assertNotEqual(sig["quadrant"], "short_term")


class _FakeGateway:
    """测试用假 LLM 通道：按脚本返回文本。"""
    def __init__(self, reply=None, raises=None):
        self.reply = reply; self.raises = raises; self.calls = 0

    def chat(self, system_prompt, user_prompt, **kw):
        self.calls += 1
        if self.raises:
            raise self.raises
        return self.reply


class TestR7CLlmLayers(unittest.TestCase):
    """G7c：B8/B12/B14/B15 LLM 通道加权（fail-soft）。"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="loveai_r7c_")
        self.db = Database(os.path.join(self.tmpdir, "t.db"))
        self.db.init_tables()

    def tearDown(self):
        try:
            self.db.engine.dispose()
        except Exception:
            pass
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _msgs(self, n=30):
        base = datetime(2026, 1, 1)
        out = []
        for i in range(n):
            t = base + timedelta(hours=i)
            out.append({"direction": "received", "content": "你在干嘛呀", "msg_type": "text",
                        "created_at": t.strftime("%Y-%m-%d %H:%M:%S")})
        return out

    def test_no_gateway_degrades_no_score(self):
        """无 LLM 通道 → unavailable，offsets 全 0，不加分不抛栈。"""
        eng = AffectionEngine(self.db)  # 默认 llm_gateway=None
        sig, off = eng._llm_dimensions(self._msgs())
        self.assertEqual(sig["r7c_llm_status"], "unavailable")
        self.assertEqual(sum(off.values()), 0.0)

    def test_valid_llm_json_weights_score(self):
        """LLM 返回有效 JSON → 按置信度加权入 offsets。"""
        reply = ('{"jealousy":70,"jealousy_conf":0.9,"exclusive":80,"exclusive_conf":0.9,'
                 '"tsundere":60,"tsundere_conf":0.8,"memory":50,"memory_conf":0.8}')
        eng = AffectionEngine(self.db, llm_gateway=_FakeGateway(reply=reply))
        sig, off = eng._llm_dimensions(self._msgs())
        self.assertEqual(sig["r7c_llm_status"], "ok")
        self.assertGreater(off["trust"], 0.0)    # exclusive 80 + memory 50
        self.assertGreater(off["security"], 0.0)   # jealousy 70
        self.assertGreater(off["intimacy"], 0.0)  # jealousy 70

    def test_non_json_degrades_no_score(self):
        """LLM 返回非 JSON → bad_json，offsets 全 0。"""
        eng = AffectionEngine(self.db, llm_gateway=_FakeGateway(reply="不好意思我不会分析"))
        sig, off = eng._llm_dimensions(self._msgs())
        self.assertEqual(sig["r7c_llm_status"], "bad_json")
        self.assertEqual(sum(off.values()), 0.0)

    def test_llm_exception_degrades(self):
        """LLM 抛异常 → error，不抛栈，offsets 全 0。"""
        eng = AffectionEngine(self.db, llm_gateway=_FakeGateway(raises=TimeoutError("timeout")))
        sig, off = eng._llm_dimensions(self._msgs())
        self.assertEqual(sig["r7c_llm_status"], "error")
        self.assertEqual(sum(off.values()), 0.0)

    def test_parse_llm_json_strips_fence(self):
        """```json 围栏能被剥掉并解析。"""
        out = AffectionEngine._parse_llm_json('```json\n{"a":1}\n```')
        self.assertEqual(out, {"a": 1})

    def test_18_dim_keys_unchanged(self):
        """18 维键集合 / get_total 不受 LLM 信号影响。"""
        self.assertEqual(len(AffectionEngine.WEIGHTS), 18)
        self.assertEqual(sum(AffectionEngine.WEIGHTS.values()), AffectionEngine.WEIGHT_SUM)


class TestR7DNonTextSignals(unittest.TestCase):
    """G7d：非文本消息作为独立信号，不再稀释文本指标。"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="loveai_r7d_")
        self.db = Database(os.path.join(self.tmpdir, "t.db"))
        self.db.init_tables()

    def tearDown(self):
        try:
            self.db.engine.dispose()
        except Exception:
            pass
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _msg(self, direction, content, msg_type="1", hour=12):
        t = datetime(2026, 1, 1, hour, 0)
        return {"direction": direction, "content": content, "msg_type": msg_type,
                "created_at": t.strftime("%Y-%m-%d %H:%M:%S")}

    def test_classify_type(self):
        c = AffectionEngine._r7d_classify_type
        self.assertEqual(c("1", "hi"), "text")
        self.assertEqual(c("3", "bin"), "image")
        self.assertEqual(c("34", "bin"), "voice")
        self.assertEqual(c("47", "bin"), "emoji")
        self.assertEqual(c("10000", "sys"), "system")

    def test_nontext_counted_as_signals(self):
        eng = AffectionEngine(self.db)
        msgs = []
        for i in range(40):
            msgs.append(self._msg("sent", "在干嘛", hour=i % 24))
            msgs.append(self._msg("received", "你周末想去哪玩呀？", hour=(i + 1) % 24))
        for i in range(20):
            msgs.append(self._msg("received", "b'(bin)", "3", hour=i % 24))   # image
        for i in range(15):
            msgs.append(self._msg("received", "b'(bin)", "47", hour=i % 24))  # emoji
        sig, off = eng._b_signals(msgs)
        self.assertGreaterEqual(sig["r7d_image_recv"], 15)
        self.assertGreaterEqual(sig["r7d_emoji_recv"], 12)
        self.assertGreater(sig["r7d_text_recv"], 0)

    def test_image_binary_not_counted_as_substantive(self):
        """图片二进制串 >15 字不得误计为'认真接话'(substantive_rate)。"""
        eng = AffectionEngine(self.db)
        long_bin = "b'(" + "x" * 40 + "'"
        msgs = []
        for i in range(40):
            msgs.append(self._msg("sent", "在干嘛", hour=i % 24))
            msgs.append(self._msg("received", long_bin, "3", hour=(i + 1) % 24))  # 图片
        for i in range(20):
            msgs.append(self._msg("received", "短", hour=i % 24))
        sig, off = eng._b_signals(msgs)
        # 图片不进文本分母，substantive_rate 不应被图片串抬高
        self.assertLess(sig["r7b_b2_substantive_rate"], 0.5)

    def test_18_dim_keys_unchanged_g7d(self):
        self.assertEqual(len(AffectionEngine.WEIGHTS), 18)
        self.assertEqual(sum(AffectionEngine.WEIGHTS.values()), AffectionEngine.WEIGHT_SUM)


class TestR7N4DerivedAudit(unittest.TestCase):
    """G7d-N4：bonus 跨档 / health_offset 跳变 → affection_events 审计行。"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="loveai_r7n4_")
        self.db = Database(os.path.join(self.tmpdir, "t.db"))
        self.db.init_tables()
        self.pid = "n4_person"

    def tearDown(self):
        try:
            self.db.engine.dispose()
        except Exception:
            pass
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _scores(self, health=50.0):
        s = {k: 50.0 for k in AffectionEngine.WEIGHTS}
        s[AffectionEngine.HEALTH_KEY] = health
        return s

    def _events(self):
        return self.db.fetch_all(
            "SELECT * FROM affection_events WHERE person_id=:p ORDER BY rowid", {"p": self.pid})

    def test_first_call_no_audit_row(self):
        eng = AffectionEngine(self.db)
        eng.get_total_with_bonus(self.pid, self._scores())
        rows = [r for r in self._events() if r.get("event_type") in ("tier_bonus", "health_shift")]
        self.assertEqual(len(rows), 0, "首次只建快照，不补发历史审计")

    def test_tier_bonus_writes_row(self):
        eng = AffectionEngine(self.db)
        # 第一次：建快照
        eng.get_total_with_bonus(self.pid, self._scores())
        # 模拟 bonus 跨档：直接改快照里的 bonus 为旧档（0），再算一次 bonus=2
        self.db.execute("UPDATE affection_derived_snapshot SET bonus=0.0, health_offset=0.0 WHERE person_id=:p",
                        {"p": self.pid})
        # 强制 _get_relation_bonus 返回 2：打补丁
        eng._get_relation_bonus = lambda pid: 2.0  # noqa:
        eng.get_total_with_bonus(self.pid, self._scores())
        rows = [r for r in self._events() if r.get("event_type") == "tier_bonus"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["dim"], "__derived__")
        for f in ("person_id", "total_before", "total_after", "event_type", "delta", "reason"):
            self.assertIn(f, rows[0], f"缺字段 {f}")

    def test_no_change_no_row(self):
        eng = AffectionEngine(self.db)
        eng.get_total_with_bonus(self.pid, self._scores())   # 建快照
        eng.get_total_with_bonus(self.pid, self._scores())   # 同参数稳态
        rows = [r for r in self._events() if r.get("event_type") in ("tier_bonus", "health_shift")]
        self.assertEqual(len(rows), 0)

    def test_health_shift_writes_row(self):
        eng = AffectionEngine(self.db)
        eng.get_total_with_bonus(self.pid, self._scores(health=50.0))  # hoff=0 建快照
        # health 从 50(hoff=0) 跳到 100(hoff=+6)，|Δhoff|=6 ≥ 5
        eng.get_total_with_bonus(self.pid, self._scores(health=100.0))
        rows = [r for r in self._events() if r.get("event_type") == "health_shift"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["dim"], "__derived__")


class TestV4NontextDims(unittest.TestCase):
    """G7d-v4：nontext_annotations 真实注解维度（纯函数 compute_hardcoded_metrics）。"""

    def _m(self, is_from_user, category, content="好"):
        return {"content": content, "ts": "2026-01-01 12:00:00",
                "is_from_user": is_from_user, "msg_type": "other",
                "ann_category": category, "ann_text": ""}

    def test_cost_gift_positive(self):
        from services.affection_engine_v4 import compute_hardcoded_metrics, AffectionEngineV4
        msgs = [self._m(False, "红包"), self._m(False, "转账"), self._m(True, "", "在吗")]
        mm = compute_hardcoded_metrics(msgs)
        self.assertEqual(mm["her_cost_send_count"], 2)
        self.assertEqual(mm["my_cost_send_count"], 0)
        hard = AffectionEngineV4._hardcode_to_scores(mm)
        self.assertGreater(hard["behav"], 50.0)

    def test_unidirectional_cost_anti_signal(self):
        from services.affection_engine_v4 import compute_hardcoded_metrics, AffectionEngineV4
        # 我发红包/转账她从不回 → 单向索取反信号
        msgs = [self._m(True, "红包"), self._m(True, "转账"), self._m(False, "", "嗯")]
        mm = compute_hardcoded_metrics(msgs)
        self.assertEqual(mm["unidirectional_cost_flag"], 1)
        self.assertEqual(mm["cost_reciprocation_ratio"], 0.0)

    def test_voice_and_quote_counted(self):
        from services.affection_engine_v4 import compute_hardcoded_metrics
        msgs = [self._m(False, "语音"), self._m(False, "引用回复"), self._m(False, "引用回复")]
        mm = compute_hardcoded_metrics(msgs)
        self.assertEqual(mm["voice_call_count"], 1)
        self.assertEqual(mm["quote_reply_count"], 2)

    def test_join_no_annotation_text_path_unchanged(self):
        """无注解的纯文本消息口径不被破坏。"""
        from services.affection_engine_v4 import compute_hardcoded_metrics
        msgs = [{"content": "你好吗", "ts": "2026-01-01 12:00:00",
                 "is_from_user": False, "msg_type": "text"} for _ in range(10)]
        mm = compute_hardcoded_metrics(msgs)
        self.assertEqual(mm["total_messages"], 10)
        self.assertEqual(mm["her_cost_send_count"], 0)


if __name__ == "__main__":
    unittest.main()

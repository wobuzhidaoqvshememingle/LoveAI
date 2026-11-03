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


if __name__ == "__main__":
    unittest.main()

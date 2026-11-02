# -*- coding: utf-8 -*-
"""
test_no_contact_timer.py — 断联计时器单元测试
覆盖：各阶段天数判定、里程碑触发、边界（0天/未来日期/超90天）
"""
import unittest
from no_contact_timer import evaluate, STAGES


class TestNoContact(unittest.TestCase):

    def test_day_3_stabilize(self):
        """正常用例：断联3天 → 冷静期/stabilize"""
        r = evaluate("2026-10-24", today="2026-10-27")
        self.assertEqual(r.days, 3)
        self.assertIn("冷静", r.stage_name)
        self.assertEqual(r.stage_days_left, 27)  # 30-3

    def test_day_14_milestone(self):
        """正常用例：断联14天 → 触发反弹里程碑"""
        r = evaluate("2026-10-13", today="2026-10-27")
        self.assertEqual(r.days, 14)
        self.assertIn("反弹", r.milestone)

    def test_day_45_routines(self):
        """正常用例：断联45天 → 恢复期/routines"""
        r = evaluate("2026-09-12", today="2026-10-27")
        self.assertEqual(r.days, 45)
        self.assertIn("恢复", r.stage_name)

    def test_day_70_reconnection_window(self):
        """正常用例：断联70天 → 重建期，建议含复联测试"""
        r = evaluate("2026-08-18", today="2026-10-27")
        self.assertEqual(r.days, 70)
        self.assertIn("复联", r.next_action)

    def test_day_95_completed(self):
        """边界：断联>90天 → 已完成周期"""
        r = evaluate("2026-07-24", today="2026-10-27")
        self.assertGreater(r.days, 90)
        self.assertIn("完成", r.stage_name)

    def test_day_0_today(self):
        """边界：今天刚分手 → days=0"""
        r = evaluate("2026-10-27", today="2026-10-27")
        self.assertEqual(r.days, 0)
        self.assertIn("冷静", r.stage_name)

    def test_future_date_clamped(self):
        """边界：最后联系日期在未来 → days钳到0"""
        r = evaluate("2026-11-01", today="2026-10-27")
        self.assertEqual(r.days, 0)

    def test_stage_boundary_day_30_to_31(self):
        """边界：第30天=stabilize尾，第31天=routines头"""
        r30 = evaluate("2026-09-27", today="2026-10-27")
        r31 = evaluate("2026-09-26", today="2026-10-27")
        self.assertEqual(r30.days, 30)
        self.assertEqual(r31.days, 31)
        self.assertIn("冷静", r30.stage_name)
        self.assertIn("恢复", r31.stage_name)

    def test_cooldown_decreases_over_time(self):
        """冲动冷静时长随阶段递增：早期20min，后期更长"""
        early = evaluate("2026-10-24", today="2026-10-27")
        late = evaluate("2026-08-18", today="2026-10-27")
        self.assertLess(early.urge_cooldown_min, late.urge_cooldown_min)


if __name__ == "__main__":
    unittest.main(verbosity=2)

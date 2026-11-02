# -*- coding: utf-8 -*-
"""
test_four_color_signal_density.py — 四色信号密度单元测试
覆盖：绿/黄/红/朋友区主导、空输入、单条消息、极端词
"""
import unittest
from four_color_signal_density import color_one_message, density


class TestFourColor(unittest.TestCase):

    def test_green_dominant(self):
        """正常用例：主动开启+邀约+表情 → green主导"""
        msgs = [
            "在吗在吗，你在干嘛呀~",
            "哈哈哈我今天路过你说的那家店了",
            "周末要不要一起吃饭呀？",
            "你呢？周末有啥安排",
        ]
        d = density(msgs)
        self.assertEqual(d.dominant, "green")
        self.assertGreater(d.green, 0.8)

    def test_red_dominant(self):
        """正常用例：短句+冷词 → red主导"""
        msgs = ["哦", "嗯", "呵呵，再说吧", "忙", "随便"]
        d = density(msgs)
        self.assertEqual(d.dominant, "red")
        self.assertGreater(d.red, 0.8)

    def test_friendzone_lock(self):
        """朋友区硬锁定：即使混杂绿色，朋友区出现即主导"""
        msgs = [
            "你是个好人，我一直把你当哥哥",
            "哈哈今天好开心",
        ]
        d = density(msgs)
        self.assertEqual(d.dominant, "friendzone")
        self.assertGreater(d.friendzone, 0.0)

    def test_yellow_polite(self):
        """正常用例：礼貌回应 → yellow"""
        msgs = ["好的，收到", "谢谢啦", "不错，挺好的"]
        d = density(msgs)
        self.assertEqual(d.dominant, "yellow")

    def test_empty_messages(self):
        """边界：空消息列表 → neutral/0密度，不崩溃"""
        d = density([])
        self.assertEqual(d.green, 0.0)
        self.assertEqual(d.red, 0.0)
        self.assertIn(d.dominant, ("neutral", "green", "yellow", "red"))

    def test_single_message_green(self):
        """边界：单条绿色消息"""
        c = color_one_message("在干嘛呀~ 周末一起吃饭吗")
        self.assertEqual(c, "green")

    def test_single_message_short_is_red(self):
        """边界：单字回复算红"""
        c = color_one_message("哦")
        self.assertEqual(c, "red")

    def test_ratio_sum_approx_one(self):
        """密度比四色加起来≈1"""
        msgs = ["在吗", "好的", "哦", "哈哈周末吃饭呀"]
        d = density(msgs)
        total = sum(d.ratio.values())
        self.assertAlmostEqual(total, 1.0, places=1, msg=f"ratio和应≈1，实际{total}")


if __name__ == "__main__":
    unittest.main(verbosity=2)

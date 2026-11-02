# -*- coding: utf-8 -*-
"""
test_draft_killer.py — 草稿破坏法单元测试
覆盖：AI套话被删、输出与原文不同、短文本不崩、空文本不崩、确定性seed
"""
import unittest
from draft_killer import ruin_it, detect_ai_tells, AI_FLANNERY


class TestDraftKiller(unittest.TestCase):

    def test_ai_flannery_removed(self):
        """正常用例：AI套话必须被删除"""
        draft = "非常感谢你今天分享。我完全理解你的感受，这真的很不容易。希望对你有帮助。"
        out = ruin_it(draft, seed=1)
        for phrase in AI_FLANNERY:
            self.assertNotIn(phrase, out, f"破坏后仍含AI套话: {phrase}")

    def test_output_differs_from_input(self):
        """正常用例：破坏后文本应与原文不同"""
        draft = "非常感谢你今天分享这么多，我认为我们可以找一个时间交流。"
        out = ruin_it(draft, seed=2)
        self.assertNotEqual(out.strip(), draft.strip())

    def test_detect_ai_tells_flags_flannery(self):
        """检测函数能识别AI特征"""
        tells = detect_ai_tells("我完全理解你的感受，这真的很不容易。")
        self.assertTrue(any("套话" in t for t in tells), f"应检测到套话，实际{tells}")

    def test_short_text_survives(self):
        """边界：短文本不崩溃，不为空"""
        out = ruin_it("好呀，周末见。", seed=3)
        self.assertGreater(len(out), 0)
        self.assertIn("周末", out)

    def test_empty_text(self):
        """边界：空输入不崩"""
        out = ruin_it("", seed=4)
        self.assertIsInstance(out, str)

    def test_seed_deterministic(self):
        """同seed两次破坏结果一致"""
        draft = "非常感谢，我认为我们应该进一步交流，希望能够彼此了解。"
        o1 = ruin_it(draft, seed=42)
        o2 = ruin_it(draft, seed=42)
        self.assertEqual(o1, o2, "同seed应输出一致")

    def test_output_not_longer_than_input(self):
        """边界：长AI草稿破坏后不应比原文更长（砍句+删套话）"""
        long_draft = "非常感谢你今天分享这么多内容。我完全理解你的感受，这真的很不容易。" * 3
        out = ruin_it(long_draft, seed=5)
        self.assertLessEqual(len(out), len(long_draft) + 10,
                             f"破坏后不应显著变长：原文{len(long_draft)} 破坏后{len(out)}")

    def test_formal_words_replaced(self):
        """书面词被替换：非常→挺、然而→不过"""
        out = ruin_it("非常好，然而我认为可以", seed=6)
        self.assertNotIn("非常", out)
        self.assertNotIn("然而", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)

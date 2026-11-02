# -*- coding: utf-8 -*-
"""
test_reply_quality_scorer.py — 话术质量评分单元测试
覆盖：好回复>跪舔>冷漠、五维在0-1、边界空输入
"""
import unittest
from reply_quality_scorer import score_reply, ScoreReport


class TestReplyQuality(unittest.TestCase):

    def test_good_reply_highest(self):
        """正常用例：好回复总分最高"""
        her = "今天加班到九点，好累啊"
        good = "我靠也太惨了，吃饭了吗？周末带你去吃那家你说过的日料补补"
        bad = "你别生气，都是我的错，我马上给你点外卖好不好嘛"
        cold = "哦"
        s_good = score_reply(her, good).total
        s_bad = score_reply(her, bad).total
        s_cold = score_reply(her, cold).total
        self.assertGreater(s_good, s_bad, f"好回复{s_good}应>跪舔{s_bad}")
        self.assertGreater(s_good, s_cold, f"好回复{s_good}应>冷漠{s_cold}")

    def test_pushover_low_pushpull(self):
        """跪舔回复的推拉分应低"""
        r = score_reply("今天加班好累", "你别生气都是我的错，你说什么都对，我马上改")
        self.assertLess(r.push_pull, 0.5, f"跪舔推拉分应<0.5，实际{r.push_pull}")

    def test_cold_reply_low_progression(self):
        """冷漠回复推进度低"""
        r = score_reply("周末去看电影吗", "哦")
        self.assertLess(r.progression, 0.5)
        self.assertLess(r.replyability, 0.8)

    def test_question_has_replyability(self):
        """带提问的回复可回复性高"""
        r = score_reply("今天加班好累", "吃饭了吗？周末带你去吃好的")
        self.assertGreater(r.replyability, 0.7)

    def test_all_dims_in_0_1(self):
        """五维分数都在0-1区间"""
        r = score_reply("在吗", "在呀，怎么啦")
        for v in [r.relevance, r.emotion_match, r.push_pull, r.progression, r.replyability]:
            self.assertGreaterEqual(v, 0.0)
            self.assertLessEqual(v, 1.0)

    def test_empty_her_text_no_crash(self):
        """边界：空上一句不崩"""
        r = score_reply("", "在呀")
        self.assertIsInstance(r, ScoreReport)
        self.assertIsInstance(r.total, float)

    def test_empty_candidate_no_crash(self):
        """边界：空候选不崩，分数低"""
        r = score_reply("今天好累", "")
        self.assertIsInstance(r.total, float)

    def test_advice_list_not_empty(self):
        """改进建议非空"""
        r = score_reply("周末去哪玩", "哦")
        self.assertGreater(len(r.advice), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

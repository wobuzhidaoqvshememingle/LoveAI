# -*- coding: utf-8 -*-
"""
test_ioi_iod_detector.py — ioi_iod_detector 正式单元测试
覆盖：正常高兴趣/低兴趣/中性、边界（空历史、无ts、单字、超长回复）
"""
import unittest
from ioi_iod_detector import detect_signals, IOIReport


class TestIOIDetector(unittest.TestCase):

    def test_high_interest_label_is_ioi(self):
        """正常用例：高兴趣对话 → label=ioi, ioi_score>0.5"""
        hist = [
            {"speaker": "me", "text": "今天加班好累", "ts": 1000.0},
            {"speaker": "other", "text": "啊？又加班到这么晚呀，吃饭了吗~", "ts": 1005.0},
            {"speaker": "me", "text": "还没吃", "ts": 1010.0},
            {"speaker": "other", "text": "那你快去吃呀！你一般加班都吃什么呀？", "ts": 1015.0},
        ]
        r = detect_signals(hist)
        self.assertEqual(r.label, "ioi")
        self.assertGreater(r.ioi_score, 0.5, f"ioi_score应>0.5，实际{r.ioi_score}")
        self.assertLess(r.iod_score, 0.2, f"iod_score应<0.2，实际{r.iod_score}")

    def test_low_interest_label_is_iod(self):
        """正常用例：冷淡对话 → label=iod, iod_score>0.5"""
        hist = [
            {"speaker": "me", "text": "周末打算去哪玩", "ts": 2000.0},
            {"speaker": "other", "text": "哦", "ts": 5000.0},
            {"speaker": "me", "text": "那要不要一起吃饭", "ts": 6000.0},
            {"speaker": "other", "text": "呵呵", "ts": 20000.0},
        ]
        r = detect_signals(hist)
        self.assertEqual(r.label, "iod")
        self.assertGreater(r.iod_score, 0.5)
        self.assertLess(r.ioi_score, 0.2)

    def test_neutral_case(self):
        """正常用例：中性寒暄 → label=neutral"""
        hist = [
            {"speaker": "me", "text": "今天天气不错", "ts": 3000.0},
            {"speaker": "other", "text": "是啊，适合出去走走", "ts": 3300.0},
        ]
        r = detect_signals(hist)
        self.assertEqual(r.label, "neutral")

    def test_empty_history_no_crash(self):
        """边界：空历史不崩溃，返回neutral"""
        r = detect_signals([])
        self.assertEqual(r.label, "neutral")
        self.assertEqual(r.ioi_score, 0.0)
        self.assertEqual(r.iod_score, 0.0)

    def test_no_timestamps_no_crash(self):
        """边界：ts全为None，不崩，仍能按文本判断"""
        hist = [
            {"speaker": "me", "text": "在干嘛", "ts": None},
            {"speaker": "other", "text": "在加班呢~ 你呢？", "ts": None},
        ]
        r = detect_signals(hist)
        self.assertIsInstance(r, IOIReport)
        self.assertEqual(r.avg_latency_s, 0.0)

    def test_single_char_reply_is_iod(self):
        """边界：单字回复应触发IOD扣分"""
        hist = [
            {"speaker": "me", "text": "你觉得我这件衣服好看吗", "ts": 1.0},
            {"speaker": "other", "text": "哦", "ts": 100.0},
        ]
        r = detect_signals(hist)
        iod_reasons = [s.reason for s in r.signals if s.label == "iod"]
        self.assertTrue(any("单字" in x for x in iod_reasons),
                        f"应检测到单字敷衍信号，实际{iod_reasons}")

    def test_extra_long_reply_counts_as_ioi(self):
        """边界：超长自我披露长回复应算IOI"""
        long_text = "我今天上班真的超级不顺心，先是地铁迟到被主管说了一顿，然后午饭又吃到了凉的，下午开会还被点名，" * 3
        hist = [
            {"speaker": "me", "text": "今天怎么样", "ts": 1.0},
            {"speaker": "other", "text": long_text, "ts": 60.0},
        ]
        r = detect_signals(hist)
        ioi_reasons = [s.reason for s in r.signals if s.label == "ioi"]
        self.assertTrue(any("较长" in x or "自我披露" in x for x in ioi_reasons),
                        f"长回复应触发IOI，实际{ioi_reasons}")


if __name__ == "__main__":
    unittest.main(verbosity=2)

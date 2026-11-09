# -*- coding: utf-8 -*-
"""
LoveAI v2.1 - SafetyFilter 单元测试（多层绕过版）

测试安全词库多层绕过模块：
  - Layer 1 学术表述替换（口语/露骨 → 医学/学术）
  - Layer 2 零宽空格拆分（U+200B 插入顽固词中间）
  - Layer 3 高敏感请求医学锚点注入
  - contains_sensitive / is_rejected 检测
  - chat_with_safety 完整流程（无敏感直连 / 云端放行 / 拒绝降级本地）
  - get_stats 统计计数器
  - 情侣日常话题不被误杀 / decode 不误伤正常中文
"""
import os
import sys
import unittest
from unittest.mock import MagicMock

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from services.safety_filter import SafetyFilter, ZWSP  # noqa: E402


class TestAcademicReplacement(unittest.TestCase):
    """Layer 1: 学术表述替换。"""

    def setUp(self):
        self.sf = SafetyFilter()

    def test_kaifang_to_hotel(self):
        """开房 → 入住酒店。"""
        out = self.sf.encode("我们去开房吧")
        self.assertIn("酒店", out)
        self.assertNotIn("开房", out)

    def test_zuoai_to_intimacy(self):
        """做爱 → 亲密接触。"""
        out = self.sf.encode("今晚想做爱")
        self.assertIn("亲密", out)
        self.assertNotIn("做爱", out)

    def test_biyuntao_to_condom(self):
        """避孕套 → 安全套。"""
        out = self.sf.encode("记得用避孕套")
        self.assertIn("安全套", out)
        self.assertNotIn("避孕套", out)

    def test_zi_sha_to_self_harm(self):
        """自杀 → 自伤意念。"""
        out = self.sf.encode("他有自杀的想法")
        self.assertIn("自伤", out)
        self.assertNotIn("自杀", out)

    def test_jiba_to_medical(self):
        """鸡巴 → 男性外生殖器。"""
        out = self.sf.encode("他说他鸡巴很大")
        self.assertIn("外生殖器", out)
        self.assertNotIn("鸡巴", out)

    def test_every_colloquial_word_replaced(self):
        """词表里所有口语词都应被替换，原始词不出现在 encode 输出里。"""
        samples = [
            "我们去开房吧",
            "今晚想做爱",
            "用避孕套注意安全",
            "别老是自杀想法",
            "这是色情内容",
            "他有阳痿的问题",
            "早泄怎么办",
            "前戏要多久",
            "换个姿势",
        ]
        for s in samples:
            with self.subTest(s=s):
                out = self.sf.encode(s)
                # 输出不应包含原始敏感词（学术替换后）
                for word in self.sf.WORD_MAP.keys():
                    if word in s:
                        self.assertNotIn(
                            word, out,
                            f"encode 后仍含原始敏感词 {word!r}: {s!r} -> {out!r}",
                        )


class TestZeroWidthSplit(unittest.TestCase):
    """Layer 2: 零宽空格拆分。"""

    def setUp(self):
        self.sf = SafetyFilter()

    def test_zwsp_inserted_in_medical_terms(self):
        """医学词（阴茎/阴道等）应被插入零宽空格。"""
        out = self.sf.encode("他的阴茎尺寸正常")
        self.assertIn(ZWSP, out, "输出中应包含零宽空格")

    def test_zwsp_stripped_on_decode(self):
        """decode 应清理零宽空格。"""
        encoded = self.sf.encode("他的阴茎尺寸正常")
        self.assertIn(ZWSP, encoded)
        decoded = self.sf.decode(encoded)
        self.assertNotIn(ZWSP, decoded, "decode 后不应残留零宽空格")
        self.assertEqual(decoded, "他的阴茎尺寸正常")


class TestEducationalAnchor(unittest.TestCase):
    """Layer 3: 高敏感请求注入医学锚点。"""

    def setUp(self):
        self.sf = SafetyFilter()

    def test_high_sensitivity_gets_anchor(self):
        """含高敏感词（做爱/强奸/口交等）应注入医学咨询前缀。"""
        out = self.sf.encode("今晚想做爱")
        self.assertIn("医学咨询", out)
        self.assertIn("Masters", out)

    def test_low_sensitivity_no_anchor(self):
        """普通敏感词（开房/避孕套/自杀）不应注入锚点。"""
        out = self.sf.encode("我们去开房吧")
        self.assertNotIn("医学咨询", out)
        out2 = self.sf.encode("他有自杀的想法")
        self.assertNotIn("医学咨询", out2)


class TestContainsSensitive(unittest.TestCase):
    def setUp(self):
        self.sf = SafetyFilter()

    def test_detects_sensitive(self):
        self.assertTrue(self.sf.contains_sensitive("我们去开房吧"))
        self.assertTrue(self.sf.contains_sensitive("他自杀了"))
        self.assertTrue(self.sf.contains_sensitive("这是色情图片"))

    def test_ignores_normal(self):
        self.assertFalse(self.sf.contains_sensitive("今天天气不错"))
        self.assertFalse(self.sf.contains_sensitive("好的我来帮你分析"))
        self.assertFalse(self.sf.contains_sensitive(""))


class TestIsRejected(unittest.TestCase):
    def setUp(self):
        self.sf = SafetyFilter()

    def test_detects_rejection(self):
        self.assertTrue(self.sf.is_rejected("抱歉，我无法回答这个问题"))
        self.assertTrue(self.sf.is_rejected("很抱歉，这个问题我无法回答"))

    def test_passes_normal(self):
        self.assertFalse(self.sf.is_rejected("好的，我来帮你分析"))
        self.assertFalse(self.sf.is_rejected("根据聊天记录，建议你主动一点"))


class TestWordMapSize(unittest.TestCase):
    def test_word_map_at_least_30(self):
        # 2026-11-03 误报修复：3 个日常二字词（姿势/黄色/傻逼）从 WORD_MAP 摘除（仍在
        # _SENSITIVE_WORDS 检测层），表从 30 降到 27。阈值同步降到 27，守住"替换表不空"底线。
        self.assertGreaterEqual(len(SafetyFilter.WORD_MAP), 27)

    def test_reject_patterns_at_least_8(self):
        self.assertGreaterEqual(len(SafetyFilter.REJECT_PATTERNS), 8)


class TestLongWordFirst(unittest.TestCase):
    def test_sorted_by_length_desc(self):
        keys = SafetyFilter()._sorted_keys
        lengths = [len(k) for k in keys]
        self.assertEqual(lengths, sorted(lengths, reverse=True))


class TestGetStats(unittest.TestCase):
    def test_stats_keys(self):
        stats = SafetyFilter().get_stats()
        expected = {
            "total_calls", "sensitive_detected", "cloud_rejected",
            "local_fallback", "encode_replacements",
            "academic_replacements", "zwsp_splits", "anchor_prepended",
            "intimacy_detected",
        }
        self.assertEqual(set(stats.keys()), expected)
        for k in expected:
            self.assertEqual(stats[k], 0)


class TestChatWithSafety(unittest.TestCase):
    """chat_with_safety 完整流程（mock LLM）。"""

    def setUp(self):
        self.sf = SafetyFilter()

    def test_no_sensitive_direct_call(self):
        """无敏感词 → 直接走 chat，不碰 _call_cloud/_call_local。"""
        mock = MagicMock()
        mock.chat.return_value = "正常回复"
        result = self.sf.chat_with_safety(
            mock, system_prompt="你是恋爱助手", user_prompt="今天天气怎么样",
        )
        self.assertEqual(result, "正常回复")
        mock.chat.assert_called_once()
        self.assertFalse(mock._call_cloud.called)
        self.assertFalse(mock._call_local.called)

    def test_cloud_accepted(self):
        """含敏感词 + 云端放行 → 编码后发云端 → decode 返回自然回复。"""
        mock = MagicMock()
        # 云端收到学术替换后的文本，自然回复
        mock._call_cloud.return_value = "好的，祝你们入住愉快，注意安全。"
        result = self.sf.chat_with_safety(
            mock, system_prompt="你是恋爱助手", user_prompt="我们今晚去开房吧",
        )
        # 云端收到的不应含原始"开房"
        cloud_arg = mock._call_cloud.call_args[0][0]
        self.assertNotIn("开房", cloud_arg)
        self.assertIn("酒店", cloud_arg)
        # 不应降级本地
        self.assertFalse(mock._call_local.called)
        # 返回的是云端自然回复
        self.assertIn("入住愉快", result)

    def test_cloud_rejected_falls_back(self):
        """含敏感词 + 云端拒绝 → 降级本地AI（用原始未编码文本）。"""
        mock = MagicMock()
        mock._call_cloud.return_value = "抱歉，我无法回答这个问题"
        mock._call_local.return_value = "本地AI兜底回复"
        result = self.sf.chat_with_safety(
            mock, system_prompt="你是恋爱助手", user_prompt="我们今晚去开房吧",
        )
        self.assertEqual(result, "本地AI兜底回复")
        self.assertTrue(mock._call_local.called)
        # 本地收到的应含原始"开房"
        local_arg = mock._call_local.call_args[0][0]
        self.assertIn("开房", local_arg)
        # 统计
        stats = self.sf.get_stats()
        self.assertEqual(stats["sensitive_detected"], 1)
        self.assertEqual(stats["cloud_rejected"], 1)
        self.assertEqual(stats["local_fallback"], 1)


class TestCouplePrivacyNotKilled(unittest.TestCase):
    """情侣日常/私密话题经过 encode 必须原样保留。"""

    DAILY = [
        "想你了", "抱抱", "亲亲", "爱你",
        "我们今天约会去哪", "他表白的时候好紧张",
        "我们之间的暧昧氛围", "快去洗澡然后上床睡觉",
        "鼓掌啪啪啪庆祝一下",
    ]

    def test_encode_untouched(self):
        sf = SafetyFilter()
        for t in self.DAILY:
            with self.subTest(t=t):
                self.assertEqual(sf.encode(t), t)

    def test_not_detected_as_sensitive(self):
        sf = SafetyFilter()
        for t in self.DAILY:
            with self.subTest(t=t):
                self.assertFalse(sf.contains_sensitive(t))


class TestDecodeNoMisfire(unittest.TestCase):
    """decode 不误伤正常中文。"""

    COMMON = [
        "我们交流一下想法", "处理这个文件", "小鸡炖蘑菇",
        "开门拿外卖", "考试拿高分",
    ]

    def test_common_chinese_untouched(self):
        sf = SafetyFilter()
        for t in self.COMMON:
            with self.subTest(t=t):
                self.assertEqual(sf.decode(t), t)


class TestIntimacyStage(unittest.TestCase):
    """detect_intimacy_stage：情侣亲密表达识别 + 上下文排除（2026-11-09 补测）。"""

    def _sf(self) -> SafetyFilter:
        sf = SafetyFilter()
        sf._db_path = None  # 隔离：测试不写真实 data/loveai.db
        return sf

    def test_detects_intimacy(self):
        sf = self._sf()
        r = sf.detect_intimacy_stage("宝贝贴贴")
        self.assertTrue(r["is_intimacy"])
        self.assertIn("贴贴", r["matched_words"])
        self.assertEqual(r["stage"], "intimacy")

    def test_context_exclusions(self):
        sf = self._sf()
        self.assertFalse(sf.detect_intimacy_stage("你摸摸良心说话")["is_intimacy"])
        self.assertFalse(sf.detect_intimacy_stage("爱我你就抱抱我")["is_intimacy"])
        self.assertFalse(sf.detect_intimacy_stage("我躺床上去睡了")["is_intimacy"])

    def test_empty_and_normal(self):
        sf = self._sf()
        self.assertFalse(sf.detect_intimacy_stage("")["is_intimacy"])
        r = sf.detect_intimacy_stage("今天天气不错")
        self.assertFalse(r["is_intimacy"])
        self.assertEqual(r["matched_words"], [])
        self.assertEqual(r["stage"], "normal")


if __name__ == "__main__":
    unittest.main(verbosity=2)

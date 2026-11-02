# -*- coding: utf-8 -*-
"""狗头军师四机制前置编排器单测（窄垂直切片）。

验证四机制执行链：
  ① 情绪承接判定（负面/正面/矛盾/中性）
  ② 三分法拆解（事实/诠释/情绪）
  ③ 话术分支生成（消息类型分类 + 积极/含糊/拒绝 + 时机/代价）
  ④ 语料按需兜底（pattern_library 命中/未命中）
  + chat_assist 接入后的 prompt 块注入
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.dogmaster_orchestrator import (
    DogMasterOrchestrator,
    get_dogmaster_orchestrator,
    BRANCH_RULES,
)


class TestEmotionCheck(unittest.TestCase):
    """① 情绪承接判定"""

    def setUp(self):
        self.orch = DogMasterOrchestrator()

    def test_negative_emotion_requires_soothe(self):
        r = self.orch.check_emotion("我今天真的好难过，觉得自己什么都做不好")
        self.assertTrue(r.has_emotion)
        self.assertEqual(r.polarity, "negative")
        self.assertTrue(r.need_soothe_first)
        self.assertIn("承接", r.one_line)

    def test_positive_emotion(self):
        r = self.orch.check_emotion("哈哈我升职了！太开心了！")
        self.assertEqual(r.polarity, "positive")
        self.assertFalse(r.need_soothe_first)

    def test_mixed_emotion(self):
        r = self.orch.check_emotion("有点开心但又很担心，不知道该怎么办")
        self.assertEqual(r.polarity, "mixed")
        self.assertTrue(r.need_soothe_first)

    def test_neutral(self):
        r = self.orch.check_emotion("晚上吃什么")
        self.assertEqual(r.polarity, "neutral")
        self.assertFalse(r.need_soothe_first)


class TestThreeWaySplit(unittest.TestCase):
    """② 三分法拆解"""

    def setUp(self):
        self.orch = DogMasterOrchestrator()

    def test_fact_interpret_emotion_split(self):
        msg = "他说今天加班不来了。我觉得他肯定是在躲我，好难过。"
        r = self.orch.three_way_split(msg)
        self.assertTrue(any("加班" in f for f in r.facts), f"facts={r.facts}")
        self.assertTrue(any("躲我" in i for i in r.interpretations), f"interps={r.interpretations}")
        self.assertTrue(any("难过" in e for e in r.emotions), f"emotions={r.emotions}")

    def test_empty_fallback(self):
        r = self.orch.three_way_split("")
        self.assertEqual((r.facts, r.interpretations, r.emotions), ([], [], []))


class TestBranchPlan(unittest.TestCase):
    """③ 话术分支生成"""

    def setUp(self):
        self.orch = DogMasterOrchestrator()

    def test_classify_conflict(self):
        r = self.orch.check_emotion("你为什么又不回我消息？")
        t = self.orch.classify_msg_type("你为什么又不回我消息？", r)
        self.assertEqual(t, "冲突")

    def test_classify_vent(self):
        r = self.orch.check_emotion("我今天真的好累，感觉撑不住了")
        t = self.orch.classify_msg_type("我今天真的好累，感觉撑不住了", r)
        self.assertEqual(t, "倾诉")

    def test_classify_share(self):
        r = self.orch.check_emotion("我中奖啦！哈哈哈哈")
        t = self.orch.classify_msg_type("我中奖啦！哈哈哈哈", r)
        self.assertEqual(t, "分享")

    def test_classify_question(self):
        r = self.orch.check_emotion("你周末有空吗？")
        t = self.orch.classify_msg_type("你周末有空吗？", r)
        self.assertEqual(t, "问询")

    def test_classify_silence(self):
        r = self.orch.check_emotion("嗯")
        t = self.orch.classify_msg_type("嗯", r)
        self.assertEqual(t, "沉默")

    def test_classify_proactive(self):
        r = self.orch.check_emotion("周末一起出来走走？")
        t = self.orch.classify_msg_type("周末一起出来走走？", r)
        self.assertEqual(t, "推进")

    def test_branch_has_all_fields(self):
        b = self.orch.build_branch("冲突")
        self.assertTrue(b.active and b.vague and b.refuse)
        self.assertTrue(b.timing and b.cost)
        # 冲突型不能含"翻旧账"作为积极分支
        self.assertNotIn("翻旧账", b.active)

    def test_all_msg_types_have_rules(self):
        # 所有分类结果都必须有对应分支规则
        for t in BRANCH_RULES:
            b = self.orch.build_branch(t)
            self.assertTrue(b.active and b.vague and b.refuse, f"{t} 缺分支")
            self.assertTrue(b.timing and b.cost, f"{t} 缺时机/代价")


class TestPatternFallback(unittest.TestCase):
    """④ 语料按需兜底"""

    def setUp(self):
        self.orch = DogMasterOrchestrator()

    def test_pattern_library_available(self):
        # pattern_library 是纯本地案例库，无外部依赖，应可加载
        matcher = self.orch._get_pattern_matcher()
        self.assertIsNotNone(matcher, "pattern_library 应可加载")

    def test_fallback_never_raises(self):
        r = self.orch.pattern_fallback("")
        # PatternFallback 有 one_line 字段
        self.assertTrue(hasattr(r, "one_line"))


class TestRunChain(unittest.TestCase):
    """完整执行链 run() + prompt 注入块"""

    def setUp(self):
        self.orch = get_dogmaster_orchestrator()

    def test_run_full_pipeline(self):
        r = self.orch.run(
            user_message="你为什么总是不回我消息？我真的好难过",
            context="昨天约他吃饭被拒绝了",
            write_memory=False,
        )
        self.assertTrue(r.emotion.has_emotion)
        self.assertEqual(r.emotion.polarity, "negative")
        self.assertEqual(r.branch.msg_type, "冲突")
        self.assertEqual(r.meta.get("version"), "0.1.0")

    def test_prompt_block_nonempty_when_emotion(self):
        r = self.orch.run("我好委屈，你为什么这样对我", write_memory=False)
        block = r.to_prompt_block()
        self.assertIn("承接", block)
        self.assertIn("三分法", block)
        self.assertIn("分支", block)

    def test_run_never_raises_on_garbage(self):
        # 空消息/极短/无意义输入不应抛异常
        for bad in ["", " ", "啊", "123", "？？？", None]:
            try:
                r = self.orch.run(bad or "", write_memory=False)
                self.assertTrue(hasattr(r, "emotion"))
            except Exception as e:  # pragma: no cover
                self.fail(f"输入 {bad!r} 抛异常: {e}")


class TestChatAssistIntegration(unittest.TestCase):
    """chat_assist 接入验证：prompt 里出现编排器块"""

    def test_generate_replies_prompt_contains_dogmaster(self):
        # 直接调用 chat_assist，验证系统 prompt 注入（用 mock 网关捕获 prompt）
        from services.chat_assist import ChatAssistService

        captured = {}

        class _FakeGateway:
            def chat(self, system_prompt=None, user_prompt=None, **kw):
                captured["system_prompt"] = system_prompt or ""
                return "嗯，我在的。你愿意跟我说说发生什么了吗？"

        svc = ChatAssistService(llm_gateway=_FakeGateway(), human_review_enabled=False)
        svc.set_auto_suggest(False)
        replies = svc.generate_replies(
            user_message="我今天真的好难过，感觉你不在乎我了",
            context="昨天没回消息",
            contact_profile={"name": "test"},
        )
        self.assertTrue(replies, "应生成至少一条回复")
        sp = captured.get("system_prompt", "")
        self.assertIn("【前置编排器·狗头军师四机制】", sp, "system_prompt 应包含编排器块")
        self.assertIn("承接", sp)


if __name__ == "__main__":
    unittest.main(verbosity=2)

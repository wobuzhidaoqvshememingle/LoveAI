# -*- coding: utf-8 -*-
"""回复分诊（20261129 加固）：借鉴 API 自动回复产品的「先判断再回复」。

覆盖：
1. 提问/邀约/情绪披露 → high / must；
2. 「嗯/好/谢谢」→ optional（可回可不回），短回，不硬拉话题；
3. 纯问号/表情/符号不再一刀切 skip：？？？=question、👍=low_ack、
   ❤️=affection、！！！/……=symbol_only；只有空文本 skip；
4. 收尾（晚安/拜拜）→ optional，短回，不继续推进；但收尾+明确情绪/邀约
   不再压过情绪/邀约；
5. 上下文补强：难受披露后的「嗯」升为 must；「晚安」仍是 optional；
   只扫 [对方] 发言，不扫 [我]/风格块/长期记忆；
6. 不做 20-30% 配额：连续高信号全部 high，连续低信号全部 optional；
7. 开关默认关 → prompt 不出现分诊块；
8. 开关开 + 白名单命中 → prompt 出现分诊块；
9. 开关开 + 白名单不命中 → prompt 不出现分诊块；
10. 真闸门：skip 时 generate_replies 返回 0 条候选，且不调模型；
11. 顶层 reply_triage 暴露，UI 不必挖 _wiring_debug；
12. 嵌套 ConfigService/dict 与扁平 dict 两种配置结构都能读到；
13. 开关/白名单类型防御：字符串 "false"/"0" 不得当开，白名单不做子串匹配，
    非法类型不抛 TypeError；
14. 常见裸子串误判回归：哪怕/我正忙着呢/明天/大约/积累/压力测试/麻烦你了。

边界：分诊只决定这一轮候选的投入程度；长度/语气仍由节律与候选风格负责，
不触发发送、定时、批量。
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from services.chat_assist import ChatAssistService  # noqa: E402
from services.config_service import ConfigService  # noqa: E402
from app.facade.profile_ops import (  # noqa: E402
    _extract_partner_dialogue,
    generate_reply_candidates,
)
from services.reply_triage import (  # noqa: E402
    build_triage_block,
    partner_context_text,
    triage_message,
)

_TRIAGE_HEADER = "【本轮回复分诊】"


class _FakeGateway:
    """记录 chat() 收到的 system_prompt，返回固定候选。"""

    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self.calls: list[str] = []

    def chat(self, system_prompt="", user_prompt="", complexity="l1",
             temperature=0.8, max_tokens=200, allow_rule_fallback=True, **kw):
        self.calls.append(system_prompt or "")
        return "好呀，那周末见。"


_NESTED_ON = {
    "chat": {
        "candidate_triage": {
            "enabled": True,
            "whitelist": ["p1"],
        }
    }
}
_NESTED_MISS = {
    "chat": {
        "candidate_triage": {
            "enabled": True,
            "whitelist": ["p2"],
        }
    }
}


class TestReplyTriageUnit(unittest.TestCase):
    def test_question_and_invitation_is_must(self):
        r = triage_message("你周末有空吗？要不要一起吃饭")
        self.assertEqual(r["priority"], "high")
        self.assertEqual(r["reply_policy"], "must")
        self.assertEqual(r["timing"], "now")
        self.assertTrue(r["should_reply"])
        self.assertIn("question", r["signals"])
        self.assertIn("invitation", r["signals"])
        self.assertEqual(r["suggested_length"], "normal")

    def test_low_ack_is_optional_not_skip(self):
        r = triage_message("嗯")
        self.assertEqual(r["priority"], "low")
        self.assertEqual(r["reply_policy"], "optional")
        self.assertEqual(r["timing"], "later")
        self.assertTrue(r["should_reply"])
        self.assertIn("low_ack", r["signals"])
        self.assertEqual(r["suggested_length"], "short")
        self.assertIn("可回可不回", r["reason"])

    def test_question_marks_are_must_not_skip(self):
        r = triage_message("？？？")
        self.assertEqual(r["priority"], "high")
        self.assertEqual(r["reply_policy"], "must")
        self.assertEqual(r["timing"], "now")
        self.assertTrue(r["should_reply"])
        self.assertIn("question", r["signals"])
        self.assertNotIn("no_text", r["signals"])

    def test_low_ack_emoji_are_optional_not_skip(self):
        for text in ("👍", "👌", "🙏", "😂😂😂"):
            with self.subTest(text=text):
                r = triage_message(text)
                self.assertEqual(r["reply_policy"], "optional")
                self.assertEqual(r["timing"], "later")
                self.assertTrue(r["should_reply"])
                self.assertIn("low_ack", r["signals"])
                self.assertNotIn("no_text", r["signals"])

    def test_heart_and_symbols_are_not_skip(self):
        heart = triage_message("❤️")
        self.assertIn(heart["reply_policy"], ("optional", "must"))
        self.assertIn("affection", heart["signals"])
        self.assertNotIn("no_text", heart["signals"])
        for text in ("！！！", "……"):
            with self.subTest(text=text):
                r = triage_message(text)
                self.assertEqual(r["reply_policy"], "optional")
                self.assertIn("symbol_only", r["signals"])
                self.assertNotIn("no_text", r["signals"])

    def test_pure_emoji_is_not_skip(self):
        r = triage_message("😂😂😂")
        self.assertEqual(r["reply_policy"], "optional")
        self.assertTrue(r["should_reply"])
        self.assertIn("low_ack", r["signals"])
        self.assertNotIn("no_text", r["signals"])

    def test_closing_is_optional_not_push(self):
        r = triage_message("晚安，先睡了")
        self.assertEqual(r["priority"], "low")
        self.assertEqual(r["reply_policy"], "optional")
        self.assertEqual(r["timing"], "later")
        self.assertTrue(r["should_reply"])
        self.assertIn("closing", r["signals"])
        self.assertEqual(r["suggested_length"], "short")
        self.assertIn("收尾", r["reason"])

    def test_go_rest_is_closing(self):
        r = triage_message("我先去休息了")
        self.assertEqual(r["reply_policy"], "optional")
        self.assertEqual(r["timing"], "later")
        self.assertIn("closing", r["signals"])

    def test_emotion_is_must_and_warm(self):
        r = triage_message("今天被领导骂了，好难受")
        self.assertEqual(r["priority"], "high")
        self.assertEqual(r["reply_policy"], "must")
        self.assertIn("emotion", r["signals"])
        self.assertEqual(r["suggested_tone"], "warm")

    def test_low_ack_after_distress_context_becomes_must(self):
        r = triage_message("嗯", context_text="我今天被领导骂了，好难受")
        self.assertEqual(r["reply_policy"], "must")
        self.assertIn("context_emotion", r["signals"])
        self.assertIn("上文", r["reason"])

    def test_closing_after_distress_context_stays_optional(self):
        r = triage_message("晚安", context_text="我今天被领导骂了，好难受")
        self.assertEqual(r["reply_policy"], "optional")
        self.assertIn("closing", r["signals"])
        self.assertIn("context_emotion", r["signals"])

    def test_single_invitation_is_must(self):
        r = triage_message("周末一起吃饭")
        self.assertEqual(r["priority"], "high")
        self.assertEqual(r["reply_policy"], "must")
        self.assertEqual(r["timing"], "now")
        self.assertIn("invitation", r["signals"])
        self.assertIn("需要明确回应", r["reason"])

    def test_goodnight_with_explicit_distress_is_must_and_reason_is_emotion(self):
        r = triage_message("晚安，今天好难受")
        self.assertEqual(r["reply_policy"], "must")
        self.assertIn("emotion", r["signals"])
        self.assertNotIn("收尾", r["reason"])

    def test_goodnight_with_invitation_is_must_and_reason_is_invitation(self):
        r = triage_message("晚安，明天一起吃饭吗？")
        self.assertEqual(r["reply_policy"], "must")
        self.assertIn("invitation", r["signals"])
        self.assertNotIn("收尾", r["reason"])

    def test_common_substrings_do_not_false_positive(self):
        cases = {
            "我正忙着呢": (),
            "哪怕再累也要坚持": (),
            "今天积累了不少经验": (),
            "这个项目压力测试通过了": (),
            "麻烦你了": (),
            "我大约六点到": (),
            "周末我加班": (),
        }
        for text, forbidden in cases.items():
            with self.subTest(text=text):
                r = triage_message(text)
                self.assertEqual(r["reply_policy"], "optional")
                for signal in forbidden:
                    self.assertNotIn(signal, r["signals"])
                self.assertNotIn("closing", r["signals"])
                self.assertNotIn("question", r["signals"])
                self.assertNotIn("emotion", r["signals"])

    def test_tomorrow_report_is_not_invitation(self):
        r = triage_message("我明天要交报告")
        self.assertEqual(r["reply_policy"], "optional")
        self.assertNotIn("invitation", r["signals"])
        self.assertIn("self_disclosure", r["signals"])

    def test_past_meal_or_exit_is_not_invitation(self):
        for text in ("我吃饭了", "我出来了", "看电影了", "我有空"):
            with self.subTest(text=text):
                r = triage_message(text)
                self.assertNotIn("invitation", r["signals"])
                self.assertEqual(r["reply_policy"], "optional")

    def test_busy_day_and_installed_software_are_not_closing(self):
        for text in ("我忙了一天", "我下了个软件", "我先睡了个午觉"):
            with self.subTest(text=text):
                r = triage_message(text)
                self.assertNotIn("closing", r["signals"])
                self.assertEqual(r["reply_policy"], "optional")

    def test_context_uses_partner_label_only(self):
        # [我] 的难受不能算到对方头上；[对方] 最近一句没有难受 → 不改判。
        r = triage_message(
            "嗯", context_text="[我] 好难受\n[对方] 今天加班到很晚")
        self.assertEqual(r["reply_policy"], "optional")
        self.assertNotIn("context_emotion", r["signals"])
        # [对方] 自己说难受 → 短确认升级。
        r2 = triage_message(
            "嗯", context_text="[我] 好难受\n[对方] 我今天被领导骂了，好难受")
        self.assertEqual(r2["reply_policy"], "must")
        self.assertIn("context_emotion", r2["signals"])

    def test_partner_context_parser_and_profile_extractor(self):
        ctx = (
            "【最近聊天记录】\n"
            "[我] 今天被领导骂了，好难受\n"
            "[对方] 我在呢\n"
            "\n【表达风格】\n用户平时说话短，爱用表情。\n"
            "\n【长期记忆】\n最近工作压力很大，经常失眠。\n"
        )
        self.assertEqual(partner_context_text(ctx).strip(), "我在呢")
        self.assertEqual(_extract_partner_dialogue(ctx).strip(), "我在呢")
        # 没有标签的整段 context 不做分诊，避免误扫风格/记忆块。
        self.assertEqual(_extract_partner_dialogue("最近工作压力很大"), "")

    def test_must_is_never_later(self):
        # 明确情绪 + 收尾：must 现在回，不能出现 must+later 的矛盾态。
        r = triage_message("晚安，今天好难受")
        self.assertEqual(r["reply_policy"], "must")
        self.assertEqual(r["timing"], "now")
        # 低确认 + 上文难受：must 现在回。
        r2 = triage_message("嗯", context_text="我今天被领导骂了，好难受")
        self.assertEqual(r2["reply_policy"], "must")
        self.assertEqual(r2["timing"], "now")

    def test_no_quota_20_30(self):
        high = [triage_message("你周末有空吗？") for _ in range(10)]
        low = [triage_message("嗯") for _ in range(10)]
        self.assertTrue(all(x["reply_policy"] == "must" for x in high))
        self.assertTrue(all(x["reply_policy"] == "optional" for x in low))

    def test_must_block_keeps_three_candidate_boundary(self):
        block = build_triage_block(triage_message("你周末有空吗？"))
        self.assertIn(_TRIAGE_HEADER, block)
        self.assertIn("策略：must", block)
        self.assertIn("仍然只生成3条候选", block)
        self.assertIn("不触发发送", block)

    def test_skip_block_does_not_say_generate_three(self):
        block = build_triage_block(triage_message(" "))
        self.assertIn(_TRIAGE_HEADER, block)
        self.assertIn("策略：skip", block)
        self.assertIn("本轮默认不生成候选", block)
        self.assertNotIn("仍然只生成3条候选", block)

    def test_optional_block_says_can_reply_or_not(self):
        block = build_triage_block(triage_message("嗯"))
        self.assertIn("策略：optional", block)
        self.assertIn("可回可不回", block)
        self.assertIn("仍然只生成3条候选", block)

    def test_empty_result_builds_empty_block(self):
        self.assertEqual(build_triage_block({}), "")


class TestReplyTriageWiring(unittest.TestCase):
    def test_default_off_precheck_empty(self):
        gw = _FakeGateway({})
        svc = ChatAssistService(llm_gateway=gw)
        self.assertEqual(
            svc.precheck_reply_triage("你周末有空吗？", context="",
                                      contact_profile={"person_id": "p1"}),
            {})

    def test_enabled_flat_config_precheck_must(self):
        gw = _FakeGateway({
            "chat.candidate_triage.enabled": True,
            "chat.candidate_triage.whitelist": ["p1"],
        })
        svc = ChatAssistService(llm_gateway=gw)
        r = svc.precheck_reply_triage("你周末有空吗？", context="",
                                      contact_profile={"person_id": "p1"})
        self.assertEqual(r["reply_policy"], "must")
        block, _ = svc._build_reply_triage("你周末有空吗？", {}, "p1")
        self.assertIn(_TRIAGE_HEADER, block)

    def test_enabled_nested_config_precheck_must(self):
        """真实 ConfigService 是嵌套结构，不能只测扁平 dict。"""
        gw = _FakeGateway(_NESTED_ON)
        svc = ChatAssistService(llm_gateway=gw)
        r = svc.precheck_reply_triage("你周末有空吗？", context="",
                                      contact_profile={"person_id": "p1"})
        self.assertEqual(r["reply_policy"], "must")

    def test_real_config_service_nested_precheck_must(self):
        """用真实 ConfigService + 临时 config.json 验证点分隔 get 能取到嵌套值。"""
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(_NESTED_ON, f, ensure_ascii=False)
            cfg = ConfigService(path)
            gw = _FakeGateway(cfg)
            svc = ChatAssistService(llm_gateway=gw)
            r = svc.precheck_reply_triage(
                "你周末有空吗？", context="", contact_profile={"person_id": "p1"})
            self.assertEqual(r["reply_policy"], "must")

    def test_enabled_but_whitelist_miss_precheck_empty(self):
        gw = _FakeGateway(_NESTED_MISS)
        svc = ChatAssistService(llm_gateway=gw)
        self.assertEqual(
            svc.precheck_reply_triage("你周末有空吗？", context="",
                                      contact_profile={"person_id": "p1"}),
            {})

    def test_whitelist_uses_explicit_person_id_without_profile_key(self):
        """contact_profile 只有昵称、没有 person_id 时，显式 person_id 仍能命中白名单。"""
        gw = _FakeGateway(_NESTED_ON)
        svc = ChatAssistService(llm_gateway=gw)
        r = svc.precheck_reply_triage(
            "你周末有空吗？", context="", contact_profile={"name": "小A"},
            person_id="p1")
        self.assertEqual(r["reply_policy"], "must")

    def test_triage_context_uses_partner_only_not_full_memory(self):
        gw = _FakeGateway(_NESTED_ON)
        svc = ChatAssistService(llm_gateway=gw)
        # 完整 context 里的长期记忆有“压力很大”，但对方最近一句只是“我在呢”；
        # triage_context 剥掉记忆后，不能把记忆当成对方情绪。
        r = svc.precheck_reply_triage(
            "嗯",
            context="【长期记忆】最近工作压力很大，经常失眠。",
            contact_profile={"person_id": "p1"},
            triage_context="我在呢",
        )
        self.assertEqual(r["reply_policy"], "optional")
        self.assertNotIn("context_emotion", r["signals"])
        # 对方自己说了难受，triage_context 才升级。
        r2 = svc.precheck_reply_triage(
            "嗯",
            context="【长期记忆】最近工作压力很大，经常失眠。",
            contact_profile={"person_id": "p1"},
            triage_context="我今天被领导骂了，好难受",
        )
        self.assertEqual(r2["reply_policy"], "must")
        self.assertIn("context_emotion", r2["signals"])

    def test_string_false_and_zero_do_not_enable_triage(self):
        for raw in ("false", "0", "no", "off", ""):
            with self.subTest(raw=raw):
                gw = _FakeGateway({
                    "chat.candidate_triage.enabled": raw,
                    "chat.candidate_triage.whitelist": ["p1"],
                })
                svc = ChatAssistService(llm_gateway=gw)
                self.assertEqual(
                    svc.precheck_reply_triage(
                        "你周末有空吗？", context="",
                        contact_profile={"person_id": "p1"}),
                    {})

    def test_whitelist_string_is_not_substring_match(self):
        gw = _FakeGateway({
            "chat.candidate_triage.enabled": True,
            "chat.candidate_triage.whitelist": "p1",
        })
        svc = ChatAssistService(llm_gateway=gw)
        self.assertEqual(
            svc.precheck_reply_triage(
                "你周末有空吗？", context="",
                contact_profile={"person_id": "p"}),
            {})

    def test_invalid_whitelist_type_fails_closed_without_typeerror(self):
        gw = _FakeGateway({
            "chat.candidate_triage.enabled": True,
            "chat.candidate_triage.whitelist": 5,
        })
        svc = ChatAssistService(llm_gateway=gw)
        self.assertEqual(
            svc.precheck_reply_triage(
                "你周末有空吗？", context="",
                contact_profile={"person_id": "p1"}),
            {})

    def test_skip_generate_replies_returns_zero_and_skips_llm(self):
        gw = _FakeGateway(_NESTED_ON)
        svc = ChatAssistService(llm_gateway=gw)
        result = svc.generate_replies(
            " ", context="", contact_profile={"person_id": "p1"})
        self.assertEqual(result["replies"], [])
        self.assertEqual(result["reply_triage"]["reply_policy"], "skip")
        self.assertEqual(len(gw.calls), 0)
        self.assertEqual(result["_wiring_debug"]["reply_triage"]["reply_policy"], "skip")

    def test_optional_message_does_not_skip(self):
        gw = _FakeGateway(_NESTED_ON)
        svc = ChatAssistService(llm_gateway=gw)
        r = svc.precheck_reply_triage("嗯", context="",
                                      contact_profile={"person_id": "p1"})
        self.assertEqual(r["reply_policy"], "optional")
        self.assertNotEqual(r["reply_policy"], "skip")

    def test_enabled_low_ack_after_distress_is_must(self):
        gw = _FakeGateway(_NESTED_ON)
        svc = ChatAssistService(llm_gateway=gw)
        r = svc.precheck_reply_triage(
            "嗯", context="我今天被领导骂了，好难受",
            contact_profile={"person_id": "p1"})
        self.assertEqual(r["reply_policy"], "must")
        self.assertIn("context_emotion", r["signals"])


class _FakeFacade:
    """只实现 profile_ops 代聊契约所需的两个方法，不碰 Qt/DB。"""

    def __init__(self, overlay):
        self._overlay = overlay

    def _chat_assist_to_overlay(self, chat_text, person_id=""):
        return self._overlay

    def _normalize_predicted_for_ui(self, predicted):
        return predicted


class TestReplyTriageUiContract(unittest.TestCase):
    def test_status_label_shows_later_even_for_must(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from app.widgets.main_window import _format_triage_status_label
        except Exception as e:  # pragma: no cover - Qt unavailable
            self.skipTest(f"Qt unavailable: {e}")
        self.assertEqual(
            _format_triage_status_label("must", "later"),
            "分诊：值得回（可晚点回）",
        )
        self.assertEqual(
            _format_triage_status_label("optional", "later"),
            "分诊：可回可不回（可晚点回）",
        )
        self.assertEqual(
            _format_triage_status_label("skip", "none"),
            "分诊：建议不回",
        )

    def test_skip_is_ok_empty_not_service_error(self):
        overlay = {
            "replies": [],
            "game_state": {},
            "delay_suggestion": {},
            "reply_triage": {
                "reply_policy": "skip",
                "reason": "没有可回的文字信号",
            },
            "no_reply": True,
            "skip_reason": "没有可回的文字信号",
        }
        r = generate_reply_candidates(_FakeFacade(overlay), "😂😂😂", "p1")
        self.assertTrue(r["ok"])
        self.assertEqual(r["data"]["replies"], [])
        self.assertTrue(r["data"]["no_reply"])
        self.assertEqual(r["data"]["reply_triage"]["reply_policy"], "skip")
        self.assertIn("没有可回的文字信号", r["data"]["skip_reason"])

    def test_empty_without_triage_is_still_service_error(self):
        overlay = {"replies": [], "reply_triage": {}}
        r = generate_reply_candidates(_FakeFacade(overlay), "在吗", "p1")
        self.assertFalse(r["ok"])
        self.assertIn("代聊服务暂不可用", r["error"])


if __name__ == "__main__":
    unittest.main()

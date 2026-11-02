# -*- coding: utf-8 -*-
"""P0#5 回归：候选回复 system prompt 角色框架必须是「用户本人在微信回复」。

背景（WorkBuddy_DeepSeek审查报告_20261031.md P0#5）：
旧版 system prompt 以「你是一个恋爱助手/顾问，正在帮用户生成回复」开头，
导致 0.5B/1.5B 小模型输出的是「顾问在分析」的语气（通篇"你"在描述自己的一天、
复读对方原话、甚至吐出【游戏状态】），而不是「用户本人会直接发到微信上的那条消息」。
需求日志 2039/2084-2087：代聊产物要「用户点选一条 → 直接复制进微信输入框」，
即输出本身必须就是那条微信消息。
"""
from services.chat_assist import ChatAssistService


class _StubGateway:
    """捕获每次 chat() 的 system_prompt，并返回一条肯定长度的占位回复。"""

    def __init__(self):
        self.prompts = []

    def chat(self, system_prompt="", user_prompt="", complexity="l1",
             temperature=0.8, max_tokens=200, **kw):
        self.prompts.append(system_prompt or "")
        return "那你辛苦了，下班早点休息，别太往心里去。"


def _run_generate():
    gw = _StubGateway()
    svc = ChatAssistService(llm_gateway=gw)
    svc.generate_replies("刚下班，好累啊，今天被领导骂了")
    return gw


def test_system_prompt_frames_user_not_advisor():
    """system prompt 必须把模型设定为「用户本人」，不能再是恋爱助手/顾问。"""
    gw = _run_generate()
    assert gw.prompts, "stub gateway 未被调用——generate_replies 没走 LLM 路径"
    for p in gw.prompts:
        assert "你是用户本人" in p, (
            "system prompt 未把模型设定为用户本人：\n" + p[:300])
        assert "恋爱助手" not in p, (
            "system prompt 仍残留旧角色「恋爱助手」：\n" + p[:300])
        assert "恋爱顾问" not in p, (
            "system prompt 仍残留旧角色「恋爱顾问」：\n" + p[:300])


def test_system_prompt_demands_direct_sendable_message():
    """system prompt 必须约束输出=一条可直接发送的微信消息，禁止解释/引号。"""
    gw = _run_generate()
    assert gw.prompts
    for p in gw.prompts:
        assert "不要解释" in p, "缺少「不要解释」输出约束：\n" + p[:300]
        assert "不要加引号" in p, "缺少「不要加引号」输出约束：\n" + p[:300]

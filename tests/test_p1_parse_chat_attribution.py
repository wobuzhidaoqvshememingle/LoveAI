# -*- coding: utf-8 -*-
"""P1#1 回归：聊天记录解析必须兼容 [我]/[对方]/[user]/[assistant] 前缀。

背景（审查报告 P1#1）：只认 `我:`/`对方:` 前缀；微信导出/剪贴常见的 `[我]xxx`
格式全部落到默认方向 received → 自己发的话被当对方发的写入记忆，张冠李戴。
"""
from app.service_facade import ServiceFacade


def _parse(text):
    svc = ServiceFacade.__new__(ServiceFacade)
    return svc._parse_chat_to_messages(text)


def test_bracket_prefixes_attribution():
    msgs = _parse("[我]在干嘛\n[对方]刚下班好累")
    assert msgs[0]["direction"] == "sent", \
        f"[我] 行被错记为对方：{msgs[0]}"
    assert msgs[0]["content"] == "在干嘛"
    assert msgs[1]["direction"] == "received", \
        f"[对方] 行方向错：{msgs[1]}"
    assert msgs[1]["content"] == "刚下班好累"


def test_user_assistant_prefixes_attribution():
    msgs = _parse("[user]周末有空吗\n[assistant]周日要加班")
    assert msgs[0]["direction"] == "sent", f"[user] 应归我：{msgs[0]}"
    assert msgs[1]["direction"] == "received", f"[assistant] 应归对方：{msgs[1]}"


def test_colon_prefixes_still_work():
    msgs = _parse("我:吃饭了吗\n对方:吃了")
    assert msgs[0]["direction"] == "sent"
    assert msgs[0]["content"] == "吃饭了吗"
    assert msgs[1]["direction"] == "received"
    assert msgs[1]["content"] == "吃了"

# -*- coding: utf-8 -*-
"""P0#4 回归：critic 输出质量闸必须拦住三类坏候选——

(a) 拒答/道歉式元话术（"作为AI助手我无法..."）
(b) 复读上文（候选几乎就是把对方原话重复一遍）
(c) system prompt 泄漏（把【游戏状态】/好感度/角色设定吐出来）

坏候选必须被 critic 判为 critic_failed，并在 critique 里点名问题类别。
"""
from services.chat_assist import ChatAssistService


class _StubGateway:
    """无论被调几次，固定返回同一条坏输出——模拟小模型反复犯同一个错。"""

    def __init__(self, bad_output: str):
        self._bad = bad_output
        self.calls = 0

    def chat(self, system_prompt="", user_prompt="", complexity="l1",
             temperature=0.8, max_tokens=200, **kw):
        self.calls += 1
        return self._bad


def _run(bad_output: str):
    gw = _StubGateway(bad_output)
    svc = ChatAssistService(llm_gateway=gw)
    result = svc.generate_replies("刚下班，好累啊，今天被领导骂了")
    return result


def test_refusal_is_caught():
    """(a) 拒答元话术必须被闸住。"""
    bad = "作为一个AI助手，我无法替你回复，抱歉。"
    result = _run(bad)
    replies = result["replies"]
    assert replies
    assert all(r.get("quality") == "critic_failed" for r in replies), \
        "拒答式输出未被 critic 打回：%s" % [(r.get("text"), r.get("quality")) for r in replies]
    critiques = " ".join(c.get("critique", "") for c in result["_wiring_debug"]["critic_log"])
    assert ("拒答" in critiques) or ("道歉" in critiques), \
        "critique 未点名拒答/道歉：%s" % critiques


def test_echo_is_caught():
    """(b) 复读对方原话必须被闸住。"""
    bad = "[对方] 失误，我刚下班，好累啊，今天被领导骂了。"
    result = _run(bad)
    replies = result["replies"]
    assert replies
    assert all(r.get("quality") == "critic_failed" for r in replies), \
        "复读输出未被 critic 打回：%s" % [(r.get("text"), r.get("quality")) for r in replies]
    critiques = " ".join(c.get("critique", "") for c in result["_wiring_debug"]["critic_log"])
    assert "复读" in critiques, "critique 未点名复读：%s" % critiques


def test_prompt_leak_is_caught():
    """(c) system prompt/游戏状态泄漏必须被闸住。"""
    bad = "【游戏状态】当前关系阶段：陌生人 好感度：0/100"
    result = _run(bad)
    replies = result["replies"]
    assert replies
    assert all(r.get("quality") == "critic_failed" for r in replies), \
        "泄漏输出未被 critic 打回：%s" % [(r.get("text"), r.get("quality")) for r in replies]
    critiques = " ".join(c.get("critique", "") for c in result["_wiring_debug"]["critic_log"])
    assert ("泄漏" in critiques) or ("提示词" in critiques), \
        "critique 未点名提示词泄漏：%s" % critiques

# -*- coding: utf-8 -*-
"""ProblemSolver 问题解决补足闭环单元测试（纯逻辑，无网络）。"""
import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from services.problem_solver import ProblemSolver  # noqa: E402


def test_registered_scenarios_have_at_least_three_channels():
    s = ProblemSolver()
    assert s.CHANNELS, "通道库为空"
    for scenario, channels in s.CHANNELS.items():
        assert len(channels) >= 3, f"场景[{scenario}]通道不足3条"


def test_succeeds_on_third_channel_and_records_workaround():
    s = ProblemSolver()
    calls = []

    def attempt(ch):
        calls.append(ch["channel"])
        return len(calls) == 3

    r = s.solve("链接失效", attempt)
    assert r["resolved"] is True
    assert r["channel_used"] == calls[-1]
    assert r["attempts"] == 3
    assert r["exhausted"] is False
    # 打通后固化回写
    assert len(s.workarounds) == 1
    assert s.workarounds[0]["scenario"] == "链接失效"
    assert s.workarounds[0]["channel"] == r["channel_used"]


def test_exhaust_all_channels_before_declaring_failure():
    """铁律：穷尽 ≥3 通道才允许报「做不到」。"""
    s = ProblemSolver()
    r = s.solve("数据缺失", lambda ch: False)
    assert r["resolved"] is False
    assert r["exhausted"] is True
    assert r["attempts"] >= 3
    assert r["channel_used"] is None
    assert len(r["log"]) == r["attempts"]
    assert "做不到" in r["message"]


def test_exception_in_attempt_counts_as_failure_not_crash():
    s = ProblemSolver()
    state = {"n": 0}

    def attempt(ch):
        state["n"] += 1
        if state["n"] == 1:
            raise RuntimeError("boom")
        return True

    r = s.solve("工具报错", attempt)
    assert r["resolved"] is True
    assert r["attempts"] == 2
    assert r["log"][0]["ok"] is False
    assert "boom" in r["log"][0]["detail"]


def test_on_success_callback_called_with_channel():
    s = ProblemSolver()
    got = []
    first = s.CHANNELS["找不到工具"][0]["channel"]
    s.solve("找不到工具", lambda ch: True, on_success=lambda ch: got.append(ch["channel"]))
    assert got == [first]


def test_unknown_scenario_gets_default_channels():
    s = ProblemSolver()
    r = s.solve("火星任务", lambda ch: False)
    assert r["attempts"] >= 3
    assert r["exhausted"] is True
    assert r["resolved"] is False

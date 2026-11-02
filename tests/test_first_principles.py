# -*- coding: utf-8 -*-
"""FirstPrinciplesGate 第一性原理总闸单元测试（纯逻辑，无网络）。"""
import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from services.first_principles import FirstPrinciplesGate  # noqa: E402


def test_ask_returns_three_questions():
    g = FirstPrinciplesGate()
    q = g.ask("重构 wechat 模块")
    assert q == {
        "essence": "本质是什么？",
        "premise": "用户说的前提成立吗？",
        "root_solution": "从最基本事实怎么重新推？",
    }


def test_light_task_default_pass():
    """轻量任务默认放行：没写答案也不 block。"""
    g = FirstPrinciplesGate()
    r = g.evaluate({})
    assert r["blocked"] is False
    assert r["failed"] == []


def test_premise_contradiction_blocks_even_in_light_mode():
    g = FirstPrinciplesGate()
    r = g.evaluate({
        "essence": "省 token",
        "premise": "这个前提不成立，是我猜错了",
        "root_solution": "重推",
    })
    assert r["blocked"] is True
    assert "premise" in r["failed"]
    assert "先别往下走" in r["advice"]


def test_heavy_task_requires_written_answers():
    g = FirstPrinciplesGate()
    r = g.evaluate({"essence": "", "premise": "成立", "root_solution": ""}, heavy=True)
    assert r["blocked"] is True
    assert set(r["failed"]) == {"essence", "root_solution"}
    assert "写下来" in r["advice"]


def test_heavy_task_passes_when_all_written():
    g = FirstPrinciplesGate()
    r = g.evaluate({
        "essence": "省 token",
        "premise": "成立，用户确实要降本",
        "root_solution": "用最小模型 + 本地缓存",
    }, heavy=True)
    assert r["blocked"] is False
    assert r["failed"] == []

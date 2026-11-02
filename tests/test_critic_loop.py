# -*- coding: utf-8 -*-
"""CriticLoop 打回重做闭环单元测试（纯逻辑）。"""
import os
import sys

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.critic_loop import (  # noqa: E402
    STOP_MAX_ROUNDS,
    STOP_NO_REDO,
    STOP_PASSED,
    CriticLoop,
)


def test_passes_first_round():
    v = CriticLoop().run("draft", lambda c: {"passed": True, "critique": "ok"})
    assert v["passed"] is True
    assert v["stopped_reason"] == STOP_PASSED
    assert v["rounds"] == 1
    assert v["final"] == "draft"


def test_redo_until_pass_via_revised():
    def q(c):
        if c != "fixed":
            return {"passed": False, "critique": "还不对", "revised": "fixed"}
        return {"passed": True, "critique": "ok"}

    v = CriticLoop().run("draft", q, max_rounds=3)
    assert v["passed"] is True
    assert v["final"] == "fixed"
    assert v["rounds"] == 2
    assert v["history"][0]["passed"] is False
    assert "还不对" in v["history"][0]["critique"]


def test_redo_via_revise_fn():
    def q(c):
        if c == "v2":
            return {"passed": True, "critique": "good"}
        return {"passed": False, "critique": "needs v2"}

    v = CriticLoop().run("v1", q, max_rounds=3, revise_fn=lambda c, cr: "v2")
    assert v["passed"] is True
    assert v["final"] == "v2"
    assert v["rounds"] == 2


def test_max_rounds_honest_fail_not_wrapped_as_pass():
    def q(c):
        return {"passed": False, "critique": "永远不行", "revised": c}

    v = CriticLoop().run("stuck", q, max_rounds=3)
    assert v["passed"] is False
    assert v["stopped_reason"] == STOP_MAX_ROUNDS
    assert v["rounds"] == 3
    assert v["final"] == "stuck"


def test_no_redo_mechanism_honest():
    def q(c):
        return {"passed": False, "critique": "改不动了"}

    v = CriticLoop().run("x", q, max_rounds=3)
    assert v["passed"] is False
    assert v["stopped_reason"] == STOP_NO_REDO
    assert v["rounds"] == 1


def test_history_records_each_round():
    def q(c):
        return {"passed": False, "critique": "c", "revised": c}

    v = CriticLoop().run("x", q, max_rounds=2)
    assert len(v["history"]) == 2
    assert [h["round"] for h in v["history"]] == [1, 2]
    assert all(h["passed"] is False for h in v["history"])


def test_max_rounds_below_one_raises():
    with pytest.raises(ValueError):
        CriticLoop().run("x", lambda c: {"passed": True}, max_rounds=0)


def test_quality_fn_must_return_dict():
    with pytest.raises(TypeError):
        CriticLoop().run("x", lambda c: "nope")

# -*- coding: utf-8 -*-
"""FiveRingGate 五环闭环单元测试（纯逻辑）。"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.five_ring_gate import (  # noqa: E402
    ALL_RINGS,
    RING_ANALYSIS,
    RING_DATA_SOURCE,
    RING_EXPRESSION,
    RING_MAIN_HUB,
    RING_VERIFICATION,
    FiveRingGate,
)


def test_required_for_dynamic_decision():
    req = FiveRingGate.required_for("dynamic_decision")
    assert RING_MAIN_HUB in req
    assert RING_DATA_SOURCE in req
    assert RING_VERIFICATION in req


def test_required_for_unknown_type_falls_back():
    req = FiveRingGate.required_for("no_such_type")
    assert req == [RING_MAIN_HUB]


def test_closed_when_required_rings_present():
    g = FiveRingGate()
    g.check(
        {
            "main_hub": True,
            "data_source": "db",
            "verification": "复算通过",
        },
        task_type="dynamic_decision",
    )
    assert g.is_closed() is True
    assert g.missing_rings() == []


def test_missing_data_source_not_closed():
    g = FiveRingGate()
    g.check({"main_hub": True, "verification": "ok"}, task_type="dynamic_decision")
    assert g.is_closed() is False
    assert "data_source" in g.missing_rings()


def test_optional_ring_missing_does_not_block():
    # dynamic_decision 不要求 analysis/expression，缺它们不影响闭环
    g = FiveRingGate()
    g.check(
        {"main_hub": True, "data_source": "x", "verification": "y"},
        task_type="dynamic_decision",
    )
    assert g.is_closed() is True


def test_truthy_evidence_counts_present():
    g = FiveRingGate()
    res = g.check(
        {
            "main_hub": "命中",
            "data_source": None,
            "analysis": [],
            "expression": 0,
            "verification": "v",
        }
    )
    assert res["main_hub"]["present"] is True
    assert res["data_source"]["present"] is False
    assert res["analysis"]["present"] is False
    assert res["expression"]["present"] is False
    assert res["verification"]["present"] is True


def test_all_reported_missing():
    g = FiveRingGate()
    g.check({"main_hub": True})
    missing = set(g.all_reported_missing())
    assert missing == {"data_source", "analysis", "expression", "verification"}


def test_present_rings():
    g = FiveRingGate()
    g.check({"main_hub": True, "verification": "v"})
    assert set(g.present_rings()) == {"main_hub", "verification"}


def test_all_rings_constant_has_five():
    assert len(ALL_RINGS) == 5

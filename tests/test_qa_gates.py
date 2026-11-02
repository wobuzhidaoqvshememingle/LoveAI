# -*- coding: utf-8 -*-
"""QAGates 四闸口单元测试（纯逻辑）。"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.qa_gates import QAGates  # noqa: E402


def test_after_route_pass():
    r = QAGates().gate_after_route({"intent": "买显卡", "route": "比价"})
    assert r["passed"] is True
    assert r["gate"] == "after_route"
    assert r["severity"] == "pass"
    assert r["issues"] == []


def test_after_route_missing_intent_and_route():
    r = QAGates().gate_after_route({})
    assert r["passed"] is False
    assert any("intent" in i for i in r["issues"])
    assert any("route" in i for i in r["issues"])
    assert r["severity"] == "返工"


def test_after_route_needs_clarify_but_routed():
    r = QAGates().gate_after_route(
        {"intent": "x", "route": "y", "needs_clarification": True}
    )
    assert r["passed"] is False
    assert any("先问用户" in i for i in r["issues"])


def test_midstream_pass():
    r = QAGates().gate_midstream({"artifacts": ["a.py"], "summary": "done"})
    assert r["passed"] is True
    assert r["severity"] == "pass"


def test_midstream_drifted_is_rework():
    r = QAGates().gate_midstream(
        {"artifacts": ["a"], "summary": "s", "drifted": True}
    )
    assert r["passed"] is False
    assert r["severity"] == "返工"


def test_midstream_empty_artifacts_is_doubt():
    r = QAGates().gate_midstream({"artifacts": [], "summary": "s"})
    assert r["passed"] is False
    assert r["severity"] == "存疑"


def test_requirement_pass():
    r = QAGates().gate_requirement(
        {"deliverable": "买显卡方案", "satisfies_intent": True, "coverage": ["价格"]},
        "买显卡",
    )
    assert r["passed"] is True


def test_requirement_false_positive_is_rework():
    r = QAGates().gate_requirement(
        {"deliverable": "随便写的", "satisfies_intent": False}, "买显卡"
    )
    assert r["passed"] is False
    assert r["severity"] == "返工"
    assert any("假阳性" in i for i in r["issues"])


def test_requirement_tests_green_only_is_doubt():
    r = QAGates().gate_requirement(
        {"deliverable": "内容", "satisfies_intent": True, "tests_green_only": True},
        "买显卡",
    )
    assert r["passed"] is False
    assert r["severity"] == "存疑"


def test_before_delivery_pass():
    r = QAGates().gate_before_delivery({"opens_cleanly": True})
    assert r["passed"] is True
    assert r["severity"] == "pass"


def test_before_delivery_vulnerability_is_rework():
    r = QAGates().gate_before_delivery(
        {"has_vulnerability": True, "todo_markers": 2}
    )
    assert r["passed"] is False
    assert r["severity"] == "返工"


def test_before_delivery_todo_and_missing_is_doubt():
    r = QAGates().gate_before_delivery(
        {"todo_markers": 1, "missing_files": ["a.py"]}
    )
    assert r["passed"] is False
    assert r["severity"] == "存疑"


def test_result_shape_keys():
    r = QAGates().gate_after_route({})
    assert set(r.keys()) == {"passed", "gate", "issues", "severity"}

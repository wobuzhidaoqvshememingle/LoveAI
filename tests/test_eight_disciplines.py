# -*- coding: utf-8 -*-
"""DisciplineCheck 八荣八耻可调用检查单元测试（纯逻辑，无网络）。"""
import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from services.eight_disciplines import DisciplineCheck  # noqa: E402


def test_all_clear_context_passes_all_eight():
    c = DisciplineCheck()
    ctx = {
        "interface_checked": True,
        "clarified": True,
        "business_confirmed": True,
        "reuse_checked": True,
        "tests_passed": True,
        "architecture_followed": True,
        "impact_analyzed": True,
    }
    res = c.check(ctx)
    assert len(res) == 8
    assert [r["id"] for r in res] == [1, 2, 3, 4, 5, 6, 7, 8]
    assert all(not r["violated"] for r in res)
    report = c.report()
    assert "通过 8/8" in report
    assert "全部通过" in report


def test_empty_context_violates_except_discipline_7():
    c = DisciplineCheck()
    res = c.check({})
    violated_ids = sorted(r["id"] for r in res if r["violated"])
    # 第7条通过：没有未核实断言，也没有假装
    assert violated_ids == [1, 2, 3, 4, 5, 6, 8]


def test_honest_marker_satisfies_discipline_7():
    c = DisciplineCheck()
    res = c.check({
        "honest_markers": ["未核实", "证据不足"],
        "unverified_claims": ["接口返回码"],
    })
    d7 = [r for r in res if r["id"] == 7][0]
    assert d7["violated"] is False
    assert "未核实" in d7["evidence"]


def test_unverified_claim_without_marker_violates_7():
    c = DisciplineCheck()
    res = c.check({"unverified_claims": ["用户偏好字段"]})
    d7 = [r for r in res if r["id"] == 7][0]
    assert d7["violated"] is True
    assert "未核实" in d7["fix"]


def test_report_lists_violations_and_fixes():
    c = DisciplineCheck()
    c.check({"tests_passed": True})
    report = c.report()
    # 只有第5条 + 第7条通过
    assert "通过 2/8" in report
    assert "违反项" in report
    # 第5条已通过，不应出现在违反清单里
    assert "跑真实测试" not in report
    # 修复建议逐条列出
    assert "补做" in report

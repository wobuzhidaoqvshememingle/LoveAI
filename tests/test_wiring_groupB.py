# -*- coding: utf-8 -*-
"""B 组接线验收测试（2026-10-30）。

证明 services/chat_assist.py 已把 6 个新模块接进 generate_replies 主链路：
  ① qa_gates / five_ring_gate / critic_loop 结果进了 result["_gates"] / result["_wiring_debug"]
  ② 生成失败时 ProblemSolver 被调用、ErrorTranslator 产出「原因+下一步」文案
  ③ route_backfill.record_path 记录了本轮成功路径

无 llm_gateway → 确定性 mock；无网、无 GUI。
任一被接模块自身失败都只 warning 降级，主链路不挂——本测试同时验证降级鲁棒性。
"""
from __future__ import annotations

import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.chat_assist import ChatAssistService  # noqa: E402


def _make_service() -> ChatAssistService:
    """无 llm_gateway → 确定性 mock，无网无 GUI。"""
    return ChatAssistService()


# --------------------------------------------------------------------------- #
# ① qa_gates / five_ring / critic 结果进 result._gates / _wiring_debug
# --------------------------------------------------------------------------- #
def test_gates_and_critic_results_land_in_result():
    svc = _make_service()
    result = svc.generate_replies("你在干嘛呢？", context="你们是情侣")

    # 返回仍是 dict（_ResultDict），旧契约字段一个都不能少
    assert isinstance(result, dict)
    replies = result["replies"]
    assert len(replies) == 3
    for r in replies:
        for k in ("style_id", "style_name", "text", "reply_text",
                  "safety_leak", "game_state"):
            assert k in r, f"旧契约字段被删改: {k}"

    # _gates：五环缺环 + 交付旗标 + 四闸口结果
    gates = result["_gates"]
    assert "five_ring_missing" in gates
    assert "delivery_flag" in gates
    qa = gates["qa_gates"]
    for g in ("after_route", "midstream", "requirement", "before_delivery"):
        assert g in qa, f"QA 闸口缺失: {g}"
        assert "passed" in qa[g]
        assert "issues" in qa[g]

    # critic_loop 结果进 wiring_debug
    wd = result["_wiring_debug"]
    assert "critic_log" in wd and len(wd["critic_log"]) == 3
    for c in wd["critic_log"]:
        assert "passed" in c
        assert "stopped_reason" in c
    # mock 回复都是合规短文案，质检应通过
    assert all(c["passed"] for c in wd["critic_log"])
    # 每条回复带上 quality 字段（新增，不改旧字段）
    assert all("quality" in r for r in replies)

    # _ResultDict 兼容旧 list 契约：直接遍历 result 拿到的是 replies
    assert [x["style_id"] for x in result] == [r["style_id"] for r in replies]


# --------------------------------------------------------------------------- #
# ② 生成失败 → ProblemSolver 被调用 + ErrorTranslator 产出「原因+下一步」
# --------------------------------------------------------------------------- #
def test_failure_invokes_problem_solver_and_error_translator(monkeypatch):
    import services.problem_solver as ps_mod

    solve_calls = {"n": 0}
    orig_solve = ps_mod.ProblemSolver.solve

    def spy_solve(self, scenario, attempt_fn, on_success=None):
        solve_calls["n"] += 1
        return orig_solve(self, scenario, attempt_fn, on_success)

    monkeypatch.setattr(ps_mod.ProblemSolver, "solve", spy_solve)

    svc = _make_service()

    def _boom(*_a, **_k):
        raise RuntimeError("simulated gateway down")

    monkeypatch.setattr(svc, "_mock_reply", _boom)

    result = svc.generate_replies("你在干嘛？")
    wd = result["_wiring_debug"]

    # ProblemSolver 被调用（每条失败回复至少跑一次通道补救）
    assert solve_calls["n"] >= 1

    # ErrorTranslator 产出「原因 + 下一步建议」，不再裸抛 TypeName: exc
    errs = wd["generation_errors"]
    assert len(errs) == 3
    for e in errs:
        assert e.get("short_reason"), "缺 short_reason（原因）"
        assert e.get("suggested_next_step"), "缺 suggested_next_step（下一步建议）"
        assert e.get("likely_cause")
        assert "problem_solver" in e
        # 通道补救成功，用新结果兜底（不是空壳）
        assert e["problem_solver"]["resolved"] is True

    # 补救后仍产出可用回复
    for r in result["replies"]:
        assert r["text"].strip(), "补救后回复不应为空"


# --------------------------------------------------------------------------- #
# ③ route_backfill.record_path 记录本轮成功路径
# --------------------------------------------------------------------------- #
def test_route_backfill_records_path(monkeypatch):
    import services.route_backfill as rb_mod

    recorded: dict = {}
    orig_record = rb_mod.RouteBackfill.record_path

    def spy_record(self, task_type, path, success, score=0.0):
        recorded["task_type"] = task_type
        recorded["path"] = list(path)
        recorded["success"] = success
        recorded["score"] = score
        return orig_record(self, task_type, path, success, score)

    monkeypatch.setattr(rb_mod.RouteBackfill, "record_path", spy_record)

    svc = _make_service()
    result = svc.generate_replies("在吗？")
    wd = result["_wiring_debug"]

    assert recorded.get("task_type") == "chat_reply"
    assert recorded.get("path") == list(wd["recommended_ids"])
    assert recorded.get("success") is True

    # 统计附进 wiring_debug
    rb = wd["route_backfill"]
    assert rb["recorded_path"] == recorded["path"]
    assert "preferred_path" in rb
    assert "stats" in rb

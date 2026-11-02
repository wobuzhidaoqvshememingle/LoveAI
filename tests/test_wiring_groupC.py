# -*- coding: utf-8 -*-
"""Group C 接线验收测试。

覆盖：
1. fault_router._err_text 升级后仍能检出 "locked" / "context window exceeded"
   关键词，且输出含「原因/下一步」人类可读语义；classify_fault 行为不变；
2. TaskStateMachine 经 wiring_hooks 落盘后，新实例 resume 能拿回四栏状态；
3. MemoryDistiller 经 wiring_hooks 记录 3 次相似 op 后 check_trigger() 命中；
4. KnowledgeGraph 经 wiring_hooks add 概念 + 建边后 stats 有边。

全部用 tmp_path 落盘，不碰工程真实 .state/。
"""
import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import pytest

from services import fault_router
from services import wiring_hooks
from services.fault_router import FaultLevel, classify_fault


# --------------------------------------------------------------------------- #
# 1) _err_text 升级 + 关键词兼容
# --------------------------------------------------------------------------- #
def test_err_text_preserves_keywords_and_adds_human_readable():
    import sqlite3

    locked = sqlite3.OperationalError("database is locked")
    txt = fault_router._err_text(locked)

    # 原始信息必须还在（关键词靠它检出）
    assert "OperationalError" in txt
    assert "database is locked" in txt
    low = txt.lower()
    assert "locked" in low                     # 第 90 行 P2 判定依赖

    # 升级后要带「原因 / 下一步」语义
    assert "原因" in txt
    assert "下一步" in txt

    # context window exceeded 关键词同样要能检出（第 108 行 P1 判定依赖）
    ctx_err = Exception("This request exceeds context window exceeded limit")
    txt2 = fault_router._err_text(ctx_err)
    assert "context window exceeded" in txt2.lower()
    assert "原因" in txt2 and "下一步" in txt2


def test_classify_fault_behavior_unchanged_after_upgrade():
    import sqlite3
    # 回归：locked 仍 P2，context window exceeded 仍 P1
    assert classify_fault(sqlite3.OperationalError("database is locked")) \
        is FaultLevel.P2_MANUAL
    assert classify_fault(
        Exception("hit context window exceeded please shorten")) \
        is FaultLevel.P1_DEGRADE_SWITCH
    # 兜底：translate 不可用时退回原始 f-string 不炸
    fault_router._translator = None
    fault_router._translator_tried = True
    try:
        out = fault_router._err_text(RuntimeError("boom"))
        assert out == "RuntimeError: boom"
    finally:
        fault_router._translator = None
        fault_router._translator_tried = False


# --------------------------------------------------------------------------- #
# 2) TaskStateMachine：落盘 + 断档恢复
# --------------------------------------------------------------------------- #
def test_task_state_checkpoint_and_resume(tmp_path):
    p = tmp_path / "runtime_task_state.json"

    wiring_hooks.task_begin(goal="部署桌宠", todo=["打包", "签名"], path=p)
    wiring_hooks.task_event(evidence="打包脚本跑通", path=p)

    # 模拟进程断档：用全新实例读同一文件
    from services.task_state_machine import TaskStateMachine
    fresh = TaskStateMachine(p)
    state = fresh.resume()

    assert state["goal"] == "部署桌宠"
    assert state["todo"] == ["打包", "签名"]
    assert "打包脚本跑通" in state["evidence"]
    assert os.path.exists(p)                 # 状态真的落盘了


# --------------------------------------------------------------------------- #
# 3) MemoryDistiller：3 次相似操作触发提议
# --------------------------------------------------------------------------- #
def test_memory_distiller_triggers_after_three_similar_ops(tmp_path):
    p = tmp_path / "distiller.json"
    ctx = "策略A/well"
    for _ in range(3):
        wiring_hooks.record_operation("strategy_choice", ctx, path=p)

    d = wiring_hooks._get_distiller(p)
    assert d is not None
    candidates = d.check_trigger()
    assert len(candidates) >= 1
    assert candidates[0]["op_key"] == "strategy_choice"
    assert candidates[0]["count"] == 3
    assert os.path.exists(p)                 # 计数状态落盘


# --------------------------------------------------------------------------- #
# 4) KnowledgeGraph：入图 + 建边
# --------------------------------------------------------------------------- #
def test_knowledge_graph_add_concept_and_edge(tmp_path):
    p = tmp_path / "kg.json"
    wiring_hooks.add_knowledge("依恋理论",
                               related=["安全型依恋", "回避型应对"],
                               path=p)
    stats = wiring_hooks.knowledge_stats(p)
    assert stats["nodes"] >= 3                # 主概念 + 两个关联概念都建了点
    assert stats["edges"] >= 2               # 主概念→两个关联概念两条边
    assert os.path.exists(p)

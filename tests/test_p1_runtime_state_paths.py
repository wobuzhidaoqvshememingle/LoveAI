# -*- coding: utf-8 -*-
"""P1#9 回归：4 个状态文件模块默认落盘必须走 runtime_paths.writable_data_dir()。

背景（审查报告 P1#9）：
- strategy_history 把文件写到 __file__ 根/data（冻结包只读 _MEIPASS，PermissionError）；
- affect_definer 同上，写到 __file__/.state；
- route_backfill / task_state_machine 用 CWD 相对路径 .state/，冻结态 CWD 不可写。
测试：monkeypatch writable_data_dir 到临时目录后，无参构造必须落在该目录下。
"""
from pathlib import Path

from services import runtime_paths
from services import affect_definer, route_backfill, strategy_history, task_state_machine


def test_strategy_history_default_under_runtime(monkeypatch, tmp_path):
    fake = tmp_path / "rt"
    monkeypatch.setattr(runtime_paths, "writable_data_dir", lambda: str(fake))
    sh = strategy_history.StrategyHistory()
    assert Path(sh.HISTORY_FILE).parent == fake, \
        f"默认历史文件未落到 writable_data_dir：{sh.HISTORY_FILE}"


def test_route_backfill_default_under_runtime(monkeypatch, tmp_path):
    fake = tmp_path / "rt"
    monkeypatch.setattr(runtime_paths, "writable_data_dir", lambda: str(fake))
    rb = route_backfill.RouteBackfill()
    assert rb.path == fake / ".state" / "route_backfill.json", \
        f"默认回填文件未落到 writable_data_dir/.state：{rb.path}"


def test_task_state_machine_default_under_runtime(monkeypatch, tmp_path):
    fake = tmp_path / "rt"
    monkeypatch.setattr(runtime_paths, "writable_data_dir", lambda: str(fake))
    sm = task_state_machine.TaskStateMachine()
    assert sm.path == fake / ".state" / "runtime_task_state.json", \
        f"默认状态文件未落到 writable_data_dir/.state：{sm.path}"


def test_affect_definer_default_under_runtime(monkeypatch, tmp_path):
    fake = tmp_path / "rt"
    monkeypatch.setattr(runtime_paths, "writable_data_dir", lambda: str(fake))
    affect_definer._save_state({"persons": {}})
    p = affect_definer._default_state_path()
    assert p == fake / ".state" / "affect_reactions.json", \
        f"反应链状态文件未落到 writable_data_dir/.state：{p}"
    assert p.exists(), "默认路径下文件应已真实写入（冻结态不能 PermissionError）"

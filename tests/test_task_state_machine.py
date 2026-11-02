# -*- coding: utf-8 -*-
"""TaskStateMachine 单测：四栏落盘 + 断档恢复 + 原子写。

全部用 tmp_path 落盘，不污染项目真实 .state。
"""
import json
import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from services.task_state_machine import TaskStateMachine


def test_checkpoint_overwrites_goal_and_todo(tmp_path):
    sm = TaskStateMachine(tmp_path / "st.json")
    snap = sm.checkpoint(goal="训练学生模型", todo=["取数据", "蒸馏", "评测"])
    assert snap["goal"] == "训练学生模型"
    assert snap["todo"] == ["取数据", "蒸馏", "评测"]

    # 下一步：todo 覆盖成剩余项
    snap2 = sm.checkpoint(todo=["蒸馏", "评测"])
    assert snap2["todo"] == ["蒸馏", "评测"]
    assert snap2["goal"] == "训练学生模型"  # goal 没动


def test_evidence_and_decisions_are_appended(tmp_path):
    sm = TaskStateMachine(tmp_path / "st.json")
    sm.checkpoint(goal="g", evidence="已验证 A 有效")
    sm.checkpoint(evidence=["又验证 B", "再验证 C"], decisions="选小模型因为显存 4G")
    state = sm.resume()
    assert state["evidence"] == ["已验证 A 有效", "又验证 B", "再验证 C"]
    assert state["decisions"] == ["选小模型因为显存 4G"]


def test_resume_after_restart_reads_back(tmp_path):
    p = tmp_path / "st.json"
    sm1 = TaskStateMachine(p)
    sm1.checkpoint(goal="部署桌宠", todo=["打包", "签名"], evidence="打包脚本已跑通")

    # 模拟进程重启：新实例读同一个文件
    sm2 = TaskStateMachine(p)
    state = sm2.resume()
    assert state["goal"] == "部署桌宠"
    assert state["todo"] == ["打包", "签名"]
    assert state["evidence"] == ["打包脚本已跑通"]


def test_file_is_valid_json_and_atomic_write(tmp_path):
    p = tmp_path / "deep" / "st.json"  # 父目录不存在也要能自动建
    sm = TaskStateMachine(p)
    sm.checkpoint(goal="x", todo=[1, 2, 3])
    raw = json.loads(p.read_text(encoding="utf-8"))
    assert raw["goal"] == "x"
    assert raw["todo"] == [1, 2, 3]
    # 写一半的临时文件不应残留
    leftovers = [f for f in os.listdir(p.parent) if f.startswith(p.name + ".")]
    assert leftovers == []


def test_corrupted_file_falls_back_to_empty_state(tmp_path):
    p = tmp_path / "st.json"
    p.write_text("{ this is not json ", encoding="utf-8")
    sm = TaskStateMachine(p)
    state = sm.resume()
    assert state["goal"] is None
    assert state["todo"] == []
    # 恢复后继续 checkpoint 仍可用
    sm.checkpoint(goal="recovered")
    assert sm.resume()["goal"] == "recovered"


def test_resume_on_missing_file_returns_empty(tmp_path):
    sm = TaskStateMachine(tmp_path / "never.json")
    state = sm.resume()
    assert state["goal"] is None
    assert state["evidence"] == []

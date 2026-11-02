# -*- coding: utf-8 -*-
"""运行时任务状态机（TaskStateMachine）。

背景：``.state/task-state.md`` 是人工日志，进程断档/压缩后无法靠它恢复"刚才
做到哪、下一步干嘛"。本模块把运行时状态落成 JSON，四栏固定字段：

- ``goal``       本次任务目标（覆盖式更新）；
- ``todo``       待办列表（覆盖式更新，写剩余待办即可）；
- ``evidence``   已验证结论（追加式，越攒越多）；
- ``decisions``  决策记录（追加式，每步为什么这么走）。

铁律：
- 凡 ≥3 步的任务必须用它做 checkpoint；
- 压缩 / 断档 / 进程重启后第一步是 ``resume()`` 读回状态，不靠记忆续跑；
- 写盘用"临时文件 + os.replace"原子替换，进程崩在写一半也不会留下半截 JSON。
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Union

def _default_path(filename: str = "runtime_task_state.json") -> Path:
    """P1#9：默认落盘到 writable_data_dir()/.state/（旧 CWD 相对路径在冻结/安装目录写不进去）。"""
    try:
        from services import runtime_paths
        return Path(runtime_paths.writable_data_dir()) / ".state" / filename
    except Exception:
        return Path(".state") / filename


# 默认落盘位置；测试一律用 tmp_path 覆盖，不碰真实运行态文件
DEFAULT_STATE_PATH = str(_default_path())

_GOAL = "goal"
_TODO = "todo"
_EVIDENCE = "evidence"
_DECISIONS = "decisions"
_LISTS = (_EVIDENCE, _DECISIONS)


class TaskStateMachine:
    """JSON 持久化的运行时任务状态机（线程安全）。"""

    def __init__(self, path: Optional[Union[str, Path]] = None) -> None:
        self.path = Path(path) if path is not None else _default_path()
        self._lock = threading.Lock()
        self._state: Dict[str, Any] = {
            _GOAL: None,
            _TODO: [],
            _EVIDENCE: [],
            _DECISIONS: [],
            "updated_at": None,
        }
        # 启动时若已有状态（上一进程留下的），先读回来
        if self.path.exists():
            self._load()

    # ------------------------------------------------------------------ #
    # 写
    # ------------------------------------------------------------------ #
    def checkpoint(self, **fields: Any) -> Dict[str, Any]:
        """每完成一个关键节点落盘。

        可传任意四栏子集：
        - ``goal`` / ``todo``：覆盖式；
        - ``evidence`` / ``decisions``：追加式（传 list 逐项追加，传单值追加一条）。

        返回落盘后的完整状态快照。
        """
        with self._lock:
            for key, value in fields.items():
                if value is None:
                    continue
                if key in _LISTS:
                    if isinstance(value, (list, tuple)):
                        self._state[key].extend(value)
                    else:
                        self._state[key].append(value)
                elif key in (_GOAL, _TODO):
                    self._state[key] = list(value) if isinstance(value, (list, tuple)) else value
                else:
                    # 未知字段也收，但不参与四栏语义
                    self._state[key] = value
            self._state["updated_at"] = time.time()
            self._save_locked()
            return dict(self._state)

    # ------------------------------------------------------------------ #
    # 读
    # ------------------------------------------------------------------ #
    def resume(self) -> Dict[str, Any]:
        """进程重启 / 断档后读回"做到哪、下一步干嘛"。

        返回四栏快照：``goal``、剩余 ``todo``、已攒 ``evidence``、``decisions``。
        文件损坏时静默回空状态，绝不把恢复动作搞成第二个事故。
        """
        with self._lock:
            self._load_locked()
            return dict(self._state)

    # ------------------------------------------------------------------ #
    # 持久化内部
    # ------------------------------------------------------------------ #
    def _load(self) -> None:
        with self._lock:
            self._load_locked()

    def _load_locked(self) -> None:
        try:
            raw = self.path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (OSError, json.JSONDecodeError, ValueError):
            return
        if not isinstance(data, dict):
            return
        for key in (_GOAL, _TODO, _EVIDENCE, _DECISIONS):
            if key in data:
                self._state[key] = data[key]
        self._state["updated_at"] = data.get("updated_at")

    def _save_locked(self) -> None:
        """原子写：同目录临时文件 -> flush/fsync -> os.replace。"""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            prefix=self.path.name + ".", dir=str(self.path.parent)
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self._state, fh, ensure_ascii=False, indent=2)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_name, self.path)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

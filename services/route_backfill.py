# -*- coding: utf-8 -*-
"""路由结果回填学习（RouteBackfill）。

背景：旧回填只回"预测校准"，不回"路由偏好"——同一种任务每次都在试同样的烂路。
本模块把每类任务实际走过的路径与成败记成 JSON：

- ``record_path(task_type, path, success, score)``：交付后必须回填；
- ``preferred_path(task_type)``：同类任务下次优先走成功率最高的路，
  成功率打平时走最短路径。

铁律：省 token 的正确姿势是"省重复"（已经验证过的好路别再试错），
不是"省必要环节"（不能为了短就砍掉必经步骤）。
原子写盘，与 TaskStateMachine 同款"临时文件 + os.replace"。
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

def _default_path(filename: str = "route_backfill.json") -> Path:
    """P1#9：默认落盘到 writable_data_dir()/.state/（冻结包/安装目录只读，旧 CWD 相对路径写不进去）。"""
    try:
        from services import runtime_paths
        return Path(runtime_paths.writable_data_dir()) / ".state" / filename
    except Exception:
        return Path(".state") / filename


DEFAULT_BACKFILL_PATH = str(_default_path())

_PATH_SEP = " -> "


class RouteBackfill:
    """按任务类型记录路径成败，并给出下次优先路径。"""

    def __init__(self, path: Optional[Union[str, Path]] = None) -> None:
        self.path = Path(path) if path is not None else _default_path()
        self._lock = threading.Lock()
        # {task_type: {path_key: {"count": int, "success": int, "score_sum": float}}}
        self._data: Dict[str, Dict[str, Dict[str, float]]] = {}
        if self.path.exists():
            self._load()

    # ------------------------------------------------------------------ #
    def record_path(self, task_type: str, path: List[str], success: bool,
                    score: float = 0.0) -> None:
        """交付后必回填：记录这类任务走了哪条路、成没成。

        - ``path``：环节列表，如 ``["本地小模型", "云端API", "人工兜底"]``；
        - ``success``：整条路最终是否交付成功；
        - ``score``：可选质量分（0~1），成功时计入平均分，失败时不计。
        """
        if not isinstance(task_type, str) or not task_type:
            raise ValueError("task_type 必须是非空字符串")
        if not isinstance(path, (list, tuple)) or not path:
            raise ValueError("path 必须是非空环节列表")
        key = self._key(path)
        with self._lock:
            bucket = self._data.setdefault(task_type, {})
            rec = bucket.setdefault(key, {"count": 0, "success": 0, "score_sum": 0.0})
            rec["count"] += 1
            if success:
                rec["success"] += 1
                rec["score_sum"] += float(score)
            self._save_locked()

    # ------------------------------------------------------------------ #
    def preferred_path(self, task_type: str) -> List[str]:
        """同类任务下次优先走的路。

        规则：按 success_rate = success/count 降序；成功率打平取环节最短的。
        该类型没记录过时返回空 list（调用方自己兜初始策略）。
        """
        with self._lock:
            bucket = self._data.get(task_type) or {}
            best_key: Optional[str] = None
            best_rate = -1.0
            best_len = 10 ** 9
            for key, rec in bucket.items():
                count = int(rec.get("count", 0))
                if count <= 0:
                    continue
                rate = int(rec.get("success", 0)) / count
                plen = len(key.split(_PATH_SEP))
                if (rate > best_rate + 1e-9
                        or (abs(rate - best_rate) <= 1e-9 and plen < best_len)):
                    best_key, best_rate, best_len = key, rate, plen
            if best_key is None:
                return []
            return best_key.split(_PATH_SEP)

    # ------------------------------------------------------------------ #
    def stats(self, task_type: Optional[str] = None) -> Dict[str, Any]:
        """暴露每条路径的 success_rate / count，便于观测与人工复核。"""
        with self._lock:
            out: Dict[str, Any] = {}
            types = [task_type] if task_type else list(self._data.keys())
            for t in types:
                bucket = self._data.get(t) or {}
                rows = []
                for key, rec in bucket.items():
                    count = int(rec.get("count", 0))
                    success = int(rec.get("success", 0))
                    rows.append({
                        "path": key.split(_PATH_SEP),
                        "count": count,
                        "success": success,
                        "success_rate": (success / count) if count else 0.0,
                        "avg_score": (rec.get("score_sum", 0.0) / success) if success else 0.0,
                    })
                rows.sort(key=lambda r: (-r["success_rate"], len(r["path"])))
                out[t] = rows
            return out

    # ------------------------------------------------------------------ #
    @staticmethod
    def _key(path: List[str]) -> str:
        return _PATH_SEP.join(str(p) for p in path)

    def _load(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, ValueError):
            return
        if isinstance(data, dict):
            self._data = data

    def _save_locked(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            prefix=self.path.name + ".", dir=str(self.path.parent)
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self._data, fh, ensure_ascii=False, indent=2)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_name, self.path)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

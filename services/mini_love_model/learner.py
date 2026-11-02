# -*- coding: utf-8 -*-
"""轻量学习闭环：tabular Q-learning。

设计原则：
  - 状态由上层拼好字符串（如 "attachment=anxious|hour=evening"），本模块不做特征工程，
    就是 dict key。
  - Q 表纯 JSON 落盘，CPU 毫秒级，不依赖 torch / numpy 之外的任何东西（其实连 numpy 都不用）。
  - 更新公式：Q(s,a) <- Q(s,a) + alpha * (r + gamma * max_a' Q(s',a') - Q(s,a))
    s' 从 outcome.context.get("next_state_key") 取；缺失或 terminal 时 max=0。
  - epsilon-greedy 探索；每次 record 后 epsilon *= decay，慢慢退到 min_eps。
"""
from __future__ import annotations

import random
import threading
import time
from typing import Optional

from .io_utils import save_json, load_json, model_path
from .types import ACTIONS, OutcomeRecord


POLICY_FILENAME = "policy.json"


class Learner:
    def __init__(
        self,
        model_dir: str = None,
        alpha: float = 0.2,
        gamma: float = 0.9,
        epsilon: float = 0.2,
    ) -> None:
        self.model_dir = model_dir
        self.alpha = float(alpha)
        self.gamma = float(gamma)
        self.epsilon = float(epsilon)

        # Q: {state_key: {action: q_value}}
        self.Q: dict = {}
        self.n_updates: int = 0
        self.last_update_ts: float = 0.0

        self._policy_path = model_path(POLICY_FILENAME, self.model_dir)
        self._load()

        # A-08: 防抖落盘——高频 record 不再每次同步写盘，2 秒内合并为一次写
        self._dirty: bool = False
        self._save_timer: Optional[threading.Timer] = None
        self._save_lock = threading.Lock()
        self._SAVE_INTERVAL: float = 2.0

    # ------------------------------------------------------------------ IO
    def _load(self) -> None:
        data = load_json(self._policy_path, default=None)
        if not isinstance(data, dict):
            return
        q = data.get("Q")
        if isinstance(q, dict):
            # 仅保留已知 action 的项，防御旧数据
            self.Q = {
                str(s): {a: float(v) for a, v in acts.items() if a in ACTIONS}
                for s, acts in q.items()
                if isinstance(acts, dict)
            }
        self.epsilon = float(data.get("epsilon", self.epsilon))
        self.n_updates = int(data.get("n_updates", 0))
        self.last_update_ts = float(data.get("last_update_ts", 0.0))

    def _save(self) -> None:
        with self._save_lock:
            payload = {
                "Q": self.Q,
                "epsilon": self.epsilon,
                "n_updates": self.n_updates,
                "last_update_ts": self.last_update_ts,
            }
            save_json(self._policy_path, payload)
            self._dirty = False

    # ------------------------------------------------------- 防抖落盘 (A-08)
    def _mark_dirty(self) -> None:
        """record() 只置脏 + 调度一次防抖写盘，不阻塞学习循环。"""
        self._dirty = True
        if self._save_timer is not None:
            self._save_timer.cancel()
        t = threading.Timer(self._SAVE_INTERVAL, self._save)
        t.daemon = True
        self._save_timer = t
        t.start()

    def force_save(self) -> None:
        """立即落盘（程序退出 / 关键节点调用）。"""
        if self._save_timer is not None:
            self._save_timer.cancel()
            self._save_timer = None
        if self._dirty:
            self._save()

    # ------------------------------------------------------------- helpers
    def _ensure_state(self, state_key: str) -> dict:
        """新 state 自动建一个 {action: 0.0} 的子 dict。"""
        row = self.Q.get(state_key)
        if row is None:
            row = {a: 0.0 for a in ACTIONS}
            self.Q[state_key] = row
        else:
            # 补齐新增的 action
            for a in ACTIONS:
                if a not in row:
                    row[a] = 0.0
        return row

    def _max_q(self, state_key: Optional[str]) -> float:
        if not state_key:
            return 0.0
        row = self.Q.get(state_key)
        if not row:
            return 0.0
        return max(row.values()) if row else 0.0

    # ------------------------------------------------------------- public
    def record(self, outcome: OutcomeRecord) -> None:
        s = outcome.state_key
        a = outcome.action
        r = float(outcome.reward)
        if a not in ACTIONS:
            # 未知 action 直接忽略，避免污染表
            return

        row = self._ensure_state(s)
        old_q = float(row.get(a, 0.0))

        next_s = None
        if isinstance(outcome.context, dict):
            next_s = outcome.context.get("next_state_key")
        # 空字符串视为 terminal
        if next_s == "":
            next_s = None

        max_next = self._max_q(next_s)
        target = r + self.gamma * max_next
        new_q = old_q + self.alpha * (target - old_q)
        row[a] = new_q

        self.n_updates += 1
        self.last_update_ts = float(outcome.timestamp) if outcome.timestamp else time.time()

        self.decay_epsilon()
        self._mark_dirty()

    def best_action(self, state_key: str, explore: bool = True) -> str:
        if explore and random.random() < self.epsilon:
            return random.choice(ACTIONS)

        row = self._ensure_state(state_key)
        # argmax，按 ACTIONS 顺序打破平局，保证可复现
        best_a = ACTIONS[0]
        best_v = row.get(best_a, 0.0)
        for a in ACTIONS[1:]:
            v = row.get(a, 0.0)
            if v > best_v:
                best_v = v
                best_a = a
        return best_a

    def q_value(self, state_key: str, action: str) -> float:
        row = self.Q.get(state_key)
        if not row:
            return 0.0
        return float(row.get(action, 0.0))

    def stats(self) -> dict:
        all_q = [v for row in self.Q.values() for v in row.values()]
        avg_q = sum(all_q) / len(all_q) if all_q else 0.0
        return {
            "n_states": len(self.Q),
            "n_updates": self.n_updates,
            "avg_q": avg_q,
            "epsilon": self.epsilon,
            "last_update_ts": self.last_update_ts,
        }

    def decay_epsilon(self, min_eps: float = 0.05, decay: float = 0.999) -> None:
        new_eps = self.epsilon * decay
        if new_eps < min_eps:
            new_eps = min_eps
        self.epsilon = new_eps

"""
P1 需求 C38：多模型竞速（天下武功唯快不破）。

同时向多个不同配置的 gateway.chat() 候选发起调用，谁先返回合法结果就用谁，
其余尽力取消、结果丢弃。全线程安全、单例、绝不因单个候选崩溃拖垮整体。

不绕过 LLMGateway 的 L1/L2/L3 路由与降级，而是在外层并行发起多个不同
complexity / temperature / max_tokens 的 chat 调用，取最快成功者。
"""
from __future__ import annotations

import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)

# 判定为"失败文本"的关键字（出现在返回串里就视为该候选失败）
_FAIL_MARKERS = ("生成失败", "error")

_DEFAULT_SYSTEM_PROMPT = (
    "你是一名经验丰富的恋爱顾问，语气温暖、直接、不油腻，"
    "根据用户给出的情境给出简短可执行的建议。"
)

_DEFAULT_CANDIDATES = [
    {
        "name": "local_fast",
        "kwargs": {"complexity": "l1", "max_tokens": 120, "temperature": 0.3},
    },
    {
        "name": "cloud_balanced",
        "kwargs": {"complexity": "l2", "max_tokens": 300, "temperature": 0.7},
    },
    {
        "name": "cloud_thinking",
        "kwargs": {"complexity": "l3", "max_tokens": 500, "temperature": 0.9},
    },
]


def _is_valid_text(text: Any) -> bool:
    """返回 True 表示该结果是可接受的胜者文本。"""
    if not isinstance(text, str):
        return False
    s = text.strip()
    if not s:
        return False
    low = s.lower()
    for marker in _FAIL_MARKERS:
        if marker in low or marker in s:
            return False
    return True


class ModelRacer:
    """多模型竞速调度器。"""

    def __init__(self, gateway=None, candidates: Optional[list] = None):
        """
        Args:
            gateway: 可选的 LLMGateway 实例；为 None 时调用方必须在 race() 时传入。
            candidates: 竞速候选列表，每项 {"name": str, "kwargs": dict}。
                        None 时使用内置默认三档候选。
        """
        self._gateway = gateway
        self._candidates = list(candidates) if candidates else [dict(c) for c in _DEFAULT_CANDIDATES]
        self._lock = threading.Lock()
        logger.debug("ModelRacer initialized with %d candidates", len(self._candidates))

    # ------------------------------------------------------------------ #
    # 内部：跑单个候选，吞掉所有异常，统一产出 attempt dict
    # ------------------------------------------------------------------ #
    def _run_one(
        self,
        candidate: dict,
        gateway,
        system_prompt: str,
        user_prompt: str,
        base_kwargs: dict,
        on_token: Optional[Callable[[str], None]],
    ) -> dict:
        name = candidate.get("name", "unnamed")
        cand_kwargs = dict(candidate.get("kwargs") or {})
        call_kwargs = dict(base_kwargs)
        call_kwargs.update(cand_kwargs)
        t0 = time.monotonic()
        attempt: dict = {"name": name, "ok": False, "elapsed": 0.0}
        try:
            text = gateway.chat(system_prompt=system_prompt, user_prompt=user_prompt, **call_kwargs)
            elapsed = time.monotonic() - t0
            attempt["elapsed"] = round(elapsed, 4)
            if _is_valid_text(text):
                attempt["ok"] = True
                attempt["text"] = text
                if on_token is not None:
                    try:
                        on_token(text)
                    except Exception as cb_err:  # noqa: BLE001
                        logger.warning("on_token callback failed for %s: %s", name, cb_err)
            else:
                attempt["error"] = f"invalid or empty response: {text!r:.120}"
        except Exception as e:  # noqa: BLE001
            attempt["elapsed"] = round(time.monotonic() - t0, 4)
            attempt["error"] = f"{type(e).__name__}: {e}"
            logger.warning("model race candidate %s failed: %s", name, attempt["error"])
        return attempt

    # ------------------------------------------------------------------ #
    # 核心竞速
    # ------------------------------------------------------------------ #
    def race(
        self,
        system_prompt: str,
        user_prompt: str,
        gateway=None,
        timeout: float = 15.0,
        on_token: Optional[Callable[[str], None]] = None,
    ) -> dict:
        """
        并行对每个候选发起一次 gateway.chat，取最快成功的那个。

        Returns:
            {"text": str, "winner": Optional[str], "elapsed_sec": float,
             "attempts": [{"name","ok","elapsed","error"可选}]}
            全部失败/超时时：{"text": "", "winner": None,
                              "error": "all candidates failed/timeout",
                              "elapsed_sec": float, "attempts": [...]}
        """
        gw = gateway if gateway is not None else self._gateway
        if gw is None:
            return {
                "text": "",
                "winner": None,
                "error": "no gateway provided",
                "elapsed_sec": 0.0,
                "attempts": [],
            }

        candidates = self._candidates
        if not candidates:
            return {
                "text": "",
                "winner": None,
                "error": "no candidates configured",
                "elapsed_sec": 0.0,
                "attempts": [],
            }

        base_kwargs: dict = {}
        t_start = time.monotonic()
        attempts: list = []
        winner_attempt: Optional[dict] = None

        # 线程池里每一个 future 跑一个候选；_run_one 内部已吞异常，future.result() 不会再炸。
        executor = ThreadPoolExecutor(max_workers=max(1, len(candidates)))
        future_map = {
            executor.submit(self._run_one, cand, gw, system_prompt, user_prompt, base_kwargs, on_token): cand
            for cand in candidates
        }

        try:
            pending = set(future_map.keys())
            while pending:
                remaining = timeout - (time.monotonic() - t_start)
                if remaining <= 0:
                    # 总超时到，把还在跑的标记成 timeout，不再等
                    for fut in pending:
                        fut.cancel()
                        cand = future_map[fut]
                        attempts.append({
                            "name": cand.get("name", "unnamed"),
                            "ok": False,
                            "elapsed": round(time.monotonic() - t_start, 4),
                            "error": "timeout (global deadline reached)",
                        })
                    pending = set()
                    break

                done, pending = wait(pending, timeout=remaining, return_when=FIRST_COMPLETED)
                if not done:
                    # wait 返回空说明剩余时间已耗尽但没等到任何 future
                    for fut in pending:
                        fut.cancel()
                        cand = future_map[fut]
                        attempts.append({
                            "name": cand.get("name", "unnamed"),
                            "ok": False,
                            "elapsed": round(time.monotonic() - t_start, 4),
                            "error": "timeout (wait returned no done futures)",
                        })
                    pending = set()
                    break

                # 先把本轮 done 的结果都收进 attempts
                for fut in done:
                    try:
                        res = fut.result()
                    except Exception as e:  # noqa: BLE001  双保险，理论上 _run_one 已吞
                        cand = future_map[fut]
                        res = {
                            "name": cand.get("name", "unnamed"),
                            "ok": False,
                            "elapsed": round(time.monotonic() - t_start, 4),
                            "error": f"future crashed: {type(e).__name__}: {e}",
                        }
                    attempts.append(res)
                    if res.get("ok") and winner_attempt is None:
                        winner_attempt = res

                if winner_attempt is not None:
                    # 已经拿到胜者：尽力取消其余 future，不再等
                    for fut in pending:
                        fut.cancel()
                    pending = set()
                    break
        finally:
            # 不等仍在飞的线程（daemon 线程自然结束；结果丢弃）
            executor.shutdown(wait=False, cancel_futures=True)

        elapsed_total = round(time.monotonic() - t_start, 4)

        if winner_attempt is not None:
            return {
                "text": winner_attempt.get("text", ""),
                "winner": winner_attempt.get("name"),
                "elapsed_sec": elapsed_total,
                "attempts": attempts,
            }

        # 全部失败：回退用最后一个候选的返回文本（哪怕它是失败文本），没有就空串
        fallback_text = ""
        last_err = "all candidates failed/timeout"
        if attempts:
            # 找最近一个非空 text 的尝试当兜底
            for a in reversed(attempts):
                if a.get("text"):
                    fallback_text = a["text"]
                    break
            last_err_detail = attempts[-1].get("error", "")
            if last_err_detail:
                last_err = f"all candidates failed/timeout (last: {last_err_detail})"

        return {
            "text": fallback_text,
            "winner": None,
            "error": last_err,
            "elapsed_sec": elapsed_total,
            "attempts": attempts,
        }

    # ------------------------------------------------------------------ #
    # 便捷封装
    # ------------------------------------------------------------------ #
    def race_simple(self, user_prompt: str, gateway=None, timeout: float = 15.0) -> str:
        """用默认恋爱顾问 system_prompt 跑一次竞速，直接返回胜者文本。失败返回空串。"""
        result = self.race(
            system_prompt=_DEFAULT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            gateway=gateway,
            timeout=timeout,
        )
        return result.get("text", "") if result.get("winner") else ""


# --------------------------------------------------------------------------- #
# 单例
# --------------------------------------------------------------------------- #
_singleton: Optional[ModelRacer] = None
_singleton_lock = threading.Lock()


def get_model_racer() -> ModelRacer:
    """返回全局唯一的 ModelRacer 实例（线程安全懒加载）。"""
    global _singleton
    if _singleton is None:
        with _singleton_lock:
            if _singleton is None:
                _singleton = ModelRacer()
    return _singleton

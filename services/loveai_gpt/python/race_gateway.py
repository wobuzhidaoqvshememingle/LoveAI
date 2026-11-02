# -*- coding: utf-8 -*-
"""
race_gateway.py — 多模型竞速
L1（本地纯C）和 L2（ollama 本地）并行生成，谁快用谁，超时 5 秒放弃。
输出：更快的那个答案 + 谁赢的 + 耗时。
"""
from __future__ import annotations
import os, time, threading
from typing import Optional


def _call_l1(prompt: str) -> str:
    cmd = os.environ.get("L1_CMD")
    if not cmd:
        return "[L1 模拟] 这是本地纯C的回答"
    import subprocess
    try:
        r = subprocess.run(cmd, input=prompt, capture_output=True,
                          text=True, encoding="utf-8", timeout=5)
        return r.stdout.strip()
    except Exception as e:
        return f"[L1 失败: {e}]"


def _call_ollama(prompt: str, model: str = "qwen:0.5b") -> str:
    """本地 ollama。"""
    try:
        import requests
        r = requests.post("http://127.0.0.1:11434/api/generate",
                         json={"model": model, "prompt": prompt, "stream": False},
                         timeout=5)
        return r.json().get("response", "")
    except Exception as e:
        return f"[ollama 失败: {e}]"


def race(prompt: str, timeout: float = 5.0) -> dict:
    """
    L1 和 L2 竞速，谁先返回用谁。
    """
    result = {"winner": None, "answer": None, "elapsed": None, "timed_out": False}
    box = {}

    def worker(name, fn):
        t0 = time.time()
        box[name] = fn(prompt)
        box[name + "_time"] = time.time() - t0

    t1 = threading.Thread(target=worker, args=("L1", _call_l1), daemon=True)
    t2 = threading.Thread(target=worker, args=("L2", _call_ollama), daemon=True)
    t1.start(); t2.start()
    t1.join(timeout=timeout)
    # 找先完成的
    deadline = time.time() + timeout
    while time.time() < deadline:
        if "L1" in box and "L2" in box:
            break
        t1.join(timeout=0.1)
    if "L1" in box and "L2" in box:
        if box["L1_time"] <= box["L2_time"]:
            result.update(winner="L1", answer=box["L1"], elapsed=box["L1_time"])
        else:
            result.update(winner="L2", answer=box["L2"], elapsed=box["L2_time"])
    elif "L1" in box:
        result.update(winner="L1", answer=box["L1"], elapsed=box["L1_time"])
    elif "L2" in box:
        result.update(winner="L2", answer=box["L2"], elapsed=box["L2_time"])
    else:
        result["timed_out"] = True
        result["answer"] = "[双路超时] 走 L3 兜底"
    return result


if __name__ == "__main__":
    import json
    print(json.dumps(race("她回消息慢是什么意思"), ensure_ascii=False, indent=2))

# -*- coding: utf-8 -*-
"""
screen_distill.py — 录屏蒸馏框架
用户手动操作一遍"回消息"流程，记录键鼠事件+帧差异，
输出操作步骤 json（点哪、打什么字、等多久），供之后自动回放。
默认关，用户手动开始/停止。
"""
from __future__ import annotations
import os, json, time, threading
from pathlib import Path

STEPS_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "recordings"
STEPS_DIR.mkdir(parents=True, exist_ok=True)

_recording = False
_steps = []
_start_ts = 0


def record_session():
    """开始录屏会话（异步）。用户手动 stop_recording 结束。"""
    global _recording, _steps, _start_ts
    _recording = True
    _steps = []
    _start_ts = time.time()
    print("[录屏蒸馏] 已开始，请手动操作... Ctrl+C 结束")
    return {"status": "recording", "start_ts": _start_ts}


def add_step(action: str, detail: dict):
    """记录一步操作。"""
    if not _recording:
        return
    _steps.append({"t": round(time.time() - _start_ts, 2),
                    "action": action, "detail": detail})


def stop_recording() -> str:
    """结束录屏，保存 steps json。"""
    global _recording
    if not _recording:
        return ""
    _recording = False
    fn = STEPS_DIR / f"session_{int(_start_ts)}.json"
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(_steps, f, ensure_ascii=False, indent=2)
    print(f"[录屏蒸馏] 已保存 {len(_steps)} 步 → {fn}")
    return str(fn)


def replay_steps(path: str):
    """回放录制的步骤（dry-run 打印，不真执行键鼠，等 pyautogui 装好再开）。"""
    with open(path, encoding="utf-8") as f:
        steps = json.load(f)
    print(f"[回放] {len(steps)} 步:")
    for i, s in enumerate(steps):
        print(f"  {i+1}. t={s['t']}s {s['action']} {s['detail']}")
    return steps


if __name__ == "__main__":
    # 演示：手动录 3 步
    record_session()
    time.sleep(0.1)
    add_step("click", {"x": 500, "y": 600, "target": "input_box"})
    time.sleep(0.3)
    add_step("type", {"text": "在吗", "delay": 0.2})
    time.sleep(0.5)
    add_step("click", {"x": 600, "y": 700, "target": "send_btn"})
    fn = stop_recording()
    print("\n--- 回放演示 ---")
    replay_steps(fn)

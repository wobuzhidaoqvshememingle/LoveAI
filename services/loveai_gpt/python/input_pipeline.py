# -*- coding: utf-8 -*-
"""
input_pipeline.py — 键鼠远程输入管线
rdp_server 的被控端模拟真实输入。pyautogui 未装时降级为打印日志（dry-run）。
接口：send_key(char) / send_click(x,y) / send_type(text)
"""
from __future__ import annotations
import time

try:
    import pyautogui
    pyautogui.FAILSAFE = True
    _HAS_PYAUTOGUI = True
except ImportError:
    pyautogui = None
    _HAS_PYAUTOGUI = False


def send_click(x: int, y: int, clicks: int = 1, delay: float = 0.1):
    """点击屏幕坐标。"""
    if _HAS_PYAUTOGUI:
        pyautogui.click(x=x, y=y, clicks=clicks)
        time.sleep(delay)
        return {"ok": True, "via": "pyautogui", "x": x, "y": y}
    else:
        print(f"[dry-run] click ({x},{y})")
        return {"ok": True, "via": "dry-run", "x": x, "y": y}


def send_key(char: str, delay: float = 0.05):
    """按一个键。"""
    if _HAS_PYAUTOGUI:
        pyautogui.press(char)
        time.sleep(delay)
        return {"ok": True, "key": char}
    else:
        print(f"[dry-run] press {char}")
        return {"ok": True, "key": char, "via": "dry-run"}


def send_type(text: str, interval: float = 0.05):
    """输入一段文字。"""
    if _HAS_PYAUTOGUI:
        pyautogui.typewrite(text, interval=interval)
        return {"ok": True, "text": text, "len": len(text)}
    else:
        print(f"[dry-run] type: {text}")
        return {"ok": True, "text": text, "len": len(text), "via": "dry-run"}


def move_to(x: int, y: int):
    if _HAS_PYAUTOGUI:
        pyautogui.moveTo(x, y, duration=0.2)
    else:
        print(f"[dry-run] move ({x},{y})")


if __name__ == "__main__":
    print("pyautogui:", "available" if _HAS_PYAUTOGUI else "NOT installed, dry-run mode")
    send_click(100, 100)
    send_type("测试你好")

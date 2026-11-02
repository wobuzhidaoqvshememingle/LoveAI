# -*- coding: utf-8 -*-
"""P0#7 回归：填入微信前必须校验/激活微信窗口，校验失败绝不盲发 Ctrl+V。

背景（审查报告 P0#7）：旧 _simulate_ctrl_v 直接对当前前台窗口发 Ctrl+V，
没有 SetForegroundWindow、没有标题/输入框校验；且模拟失败仍 return True。
亲密话术可能被粘进浏览器、Word、别的聊天窗口或群。
"""
import ctypes
from unittest.mock import MagicMock

import pytest

from services.wechat_service import WeChatService


def _bare_service():
    """绕过 __init__，只取一个可打补丁的实例。"""
    svc = WeChatService.__new__(WeChatService)
    svc._mode = "off"
    svc._adapter = None
    svc.pywechat_available = False
    svc._detector = None
    return svc


def test_fill_text_aborts_when_wechat_not_foreground(monkeypatch):
    """前台校验失败时：复制完剪贴板后必须返回 False，且不模拟 Ctrl+V。"""
    svc = _bare_service()
    monkeypatch.setattr(svc, "get_window_info", lambda: {"x": 0, "y": 0})
    monkeypatch.setattr(svc, "_bring_wechat_to_foreground", lambda: False)
    v_called = []
    monkeypatch.setattr(svc, "_simulate_ctrl_v", lambda: v_called.append(1) or True)
    monkeypatch.setattr("pyperclip.copy", lambda t: None)

    ok = svc.fill_text("测试话术")

    assert ok is False, "微信窗口不在前台/校验失败时 fill_text 必须返回 False"
    assert v_called == [], "校验失败后仍模拟了 Ctrl+V（可能粘进别的窗口）"


def test_bring_to_foreground_returns_false_without_wechat(monkeypatch):
    """找不到微信主窗口时，_bring_wechat_to_foreground 必须返回 False。"""
    svc = _bare_service()
    fake_user32 = MagicMock()
    fake_user32.FindWindowW.return_value = 0  # 所有类名都找不到
    monkeypatch.setattr(ctypes.windll, "user32", fake_user32)

    assert svc._bring_wechat_to_foreground() is False


def test_bring_to_foreground_activates_wechat_window(monkeypatch):
    """找到微信窗口且成功置前时，返回 True（路径覆盖）。"""
    svc = _bare_service()
    fake_user32 = MagicMock()
    fake_user32.FindWindowW.side_effect = lambda cls, _: 1234 if cls == "WeChatMainWndForPC" else 0
    fake_user32.GetForegroundWindow.return_value = 1234
    fake_user32.GetWindowThreadProcessId.return_value = 0
    fake_user32.GetWindowTextW.return_value = 0  # 空标题：按 hwnd 相等判定
    fake_user32.IsHungAppWindow.return_value = False  # P0-4：fake 窗口不被判为 hung
    monkeypatch.setattr(ctypes.windll, "user32", fake_user32)
    fake_kernel32 = MagicMock()
    fake_kernel32.GetCurrentThreadId.return_value = 999
    monkeypatch.setattr(ctypes.windll, "kernel32", fake_kernel32)

    assert svc._bring_wechat_to_foreground() is True
    assert fake_user32.SetForegroundWindow.called

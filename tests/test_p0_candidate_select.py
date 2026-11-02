# -*- coding: utf-8 -*-
"""P0#6 回归：三选一必须真选中——用户选第 2/3 条，填入微信的必须是那一条。

背景（审查报告 P0#6）：main_window.py 原 _on_fill_wechat 恒取 cands[0]，
三个候选框 read-only 且无选中态变量；引导文案写「选中一条点填入微信」，
实现里不存在这个动作。需求日志 2086：「用户点击选择其中一条 → 自动复制进微信输入框」。
"""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from unittest.mock import MagicMock

import pytest
pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

_app = QApplication.instance() or QApplication([])


def _make_window():
    facade = MagicMock()
    facade.services = {}
    facade.get_active_person.return_value = {
        "ok": True, "data": {"person": None, "active_person_id": None}}
    facade.list_persons.return_value = {
        "ok": True, "data": {"persons": [], "active_person_id": None}}
    facade.get_affection.return_value = {"ok": True, "data": {"total": 0}}
    from app.widgets.main_window import MainWindow
    win = MainWindow(facade)
    return win, facade


def test_fill_uses_selected_candidate(monkeypatch):
    """用户选第 2 条后点「填入微信」，fill_text 收到的必须是第 2 条。"""
    from app.widgets import main_window as mw
    win, facade = _make_window()

    win._reply_candidates_cache = ["第一条（稳妥）", "第二条（试探）", "第三条（推进）"]
    win._current_person_id = "person_x"
    win._person_combo.addItem("x", "person_x")
    win._person_combo.setCurrentIndex(0)

    wechat_stub = MagicMock()
    wechat_stub.fill_text.return_value = True
    facade.services = {"wechat": wechat_stub}

    monkeypatch.setattr(mw.QMessageBox, "information", staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(mw.QMessageBox, "warning", staticmethod(lambda *a, **k: None))

    # 模拟用户点选第 2 条（索引 1）
    assert hasattr(win, "_select_candidate"), "缺少 _select_candidate 选中逻辑"
    win._select_candidate(1)

    win._on_fill_wechat()

    assert wechat_stub.fill_text.called, "没有调用 wechat.fill_text"
    sent = wechat_stub.fill_text.call_args[0][0]
    assert sent == "第二条（试探）", f"三选一失效，填进去的是：{sent!r}"


def test_fill_uses_third_candidate(monkeypatch):
    """用户选第 3 条（索引 2）同样生效。"""
    from app.widgets import main_window as mw
    win, facade = _make_window()

    win._reply_candidates_cache = ["A", "B", "C"]
    win._current_person_id = "person_x"
    win._person_combo.addItem("x", "person_x")
    win._person_combo.setCurrentIndex(0)

    wechat_stub = MagicMock()
    wechat_stub.fill_text.return_value = True
    facade.services = {"wechat": wechat_stub}

    monkeypatch.setattr(mw.QMessageBox, "information", staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(mw.QMessageBox, "warning", staticmethod(lambda *a, **k: None))

    win._select_candidate(2)
    win._on_fill_wechat()

    sent = wechat_stub.fill_text.call_args[0][0]
    assert sent == "C", f"三选一失效，填进去的是：{sent!r}"

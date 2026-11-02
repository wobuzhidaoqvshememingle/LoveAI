# -*- coding: utf-8 -*-
"""P0#3 回归：全新用户必须有「新建对象」入口、档案页必须有「保存」按钮。

背景（审查报告 P0#3）：ServiceFacade.create_person() 全项目零 UI 调用；
空库首启下拉框为空 → 提示「请先选择（或新建）对象」→ 无路可走。
需求日志 2039/2084-2087：代聊前提是「先有对象」，主流程第一步必须能建对象。
"""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import json
from unittest.mock import MagicMock

import pytest
PySide6 = pytest.importorskip("PySide6")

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


def test_create_person_button_wired(monkeypatch):
    """主窗口必须有「新建对象」按钮，且点击能走到 facade.create_person。"""
    from app.widgets import main_window as mw
    win, facade = _make_window()

    # 按钮存在
    assert hasattr(win, "_create_person_btn"), "主窗口缺少 _create_person_btn 按钮"
    # 弹窗自动返回昵称「测试对象」，QMessageBox 不弹
    monkeypatch.setattr(mw.QInputDialog, "getText",
                        staticmethod(lambda *a, **k: ("测试对象", True)))
    monkeypatch.setattr(mw.QMessageBox, "information", staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(mw.QMessageBox, "warning", staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(mw.QMessageBox, "critical", staticmethod(lambda *a, **k: None))
    facade.create_person.return_value = {"ok": True, "data": {"id": "person_test1"}}
    facade.get_person.return_value = {"ok": True, "data": {"id": "person_test1", "nickname": "测试对象"}}

    win._on_create_person_clicked()

    assert facade.create_person.called, "点击新建对象没有调用 facade.create_person"
    arg = facade.create_person.call_args[0][0]
    assert "测试对象" in arg, f"create_person 入参缺少昵称：{arg}"


def test_save_profile_button_wired(monkeypatch):
    """档案页必须有「保存」按钮，且点击能把表单写回 facade.update_person。"""
    from app.widgets import main_window as mw
    win, facade = _make_window()

    assert hasattr(win, "_save_profile_btn"), "档案页缺少 _save_profile_btn 保存按钮"
    win._current_person_id = "person_test1"
    win._profile_fields["nickname"].setText("小红")
    win._profile_fields["occupation"].setText("设计师")
    monkeypatch.setattr(mw.QMessageBox, "information", staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(mw.QMessageBox, "warning", staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(mw.QMessageBox, "critical", staticmethod(lambda *a, **k: None))
    facade.update_person.return_value = {"ok": True, "data": {"id": "person_test1"}}

    win._on_save_profile_clicked()

    assert facade.update_person.called, "点击保存档案没有调用 facade.update_person"
    pid, arg = facade.update_person.call_args[0][0], facade.update_person.call_args[0][1]
    assert pid == "person_test1"
    payload = json.loads(arg)
    assert payload.get("nickname") == "小红", f"保存入参缺少表单值：{arg}"

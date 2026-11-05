# -*- coding: utf-8 -*-
"""机制2（wxid→展示名映射）+ 机制3（fill_text 适配器分支 P0-1 校验旁路修复）单元测试。

覆盖：
  1) _resolve_wxid_to_name：
     - persons.wxid 列命中 → 返回 wechat_nickname
     - wxids JSON 数组命中 → 返回 wechat_nickname
     - aliases JSON 数组命中 → 返回 wechat_nickname
     - 未命中 → 兜底返回原输入
     - 非标识符普通昵称 → 原样返回
     - DB 异常 → 不崩，返回原输入
  2) import_chat_history 搜索段使用映射后的名字（mock 搜索框 type_keys）
  3) fill_text 适配器分支：
     - 目标不匹配 → adapter.send_message 不被调用，回退剪贴板流程
     - 目标匹配   → adapter.send_message 被调用并返回 True
     - target_nickname 为空 → 跳过校验，照旧调用 send_message
"""
from __future__ import annotations

import os
import sys
import types
from unittest import mock

import pytest

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from services.wechat_service import WeChatService  # noqa: E402


# --------------------------------------------------------------------------- #
# 工具：构造一个轻量 WeChatService 实例（绕过 __init__ 的副作用）
# --------------------------------------------------------------------------- #
def _make_service() -> WeChatService:
    svc = WeChatService.__new__(WeChatService)
    # __init__ 里会用到的少量属性，测试按需再覆盖
    svc.signals = mock.MagicMock()
    svc.config = mock.MagicMock()
    svc.config.get = lambda key, default=None: default
    svc.pywechat_available = False
    svc._mode = "degraded"
    svc._adapter = None
    svc.current_person = None
    svc.monitor_interval = 1.5
    svc.last_msg_hash = set()
    return svc


def _fake_sqlite_rows(rows):
    """造一个假 sqlite3.connect 返回的 connection，其 execute() 返回可迭代 rows。"""
    conn = mock.MagicMock()
    cur = mock.MagicMock()
    cur.fetchall.return_value = rows
    conn.execute.return_value = cur
    return conn


# --------------------------------------------------------------------------- #
# 1) _resolve_wxid_to_name
# --------------------------------------------------------------------------- #
class TestResolveWxidToName:
    def test_wxid_column_hit_returns_wechat_nickname(self):
        """persons.wxid 列命中 → 优先返回 wechat_nickname。"""
        svc = _make_service()
        rows = [("蛋卷", "蛋卷", "[]", "wxid_ke3ghgo2z1ok22", "[]")]
        with mock.patch("sqlite3.connect", return_value=_fake_sqlite_rows(rows)):
            out = svc._resolve_wxid_to_name("wxid_ke3ghgo2z1ok22")
        assert out == "蛋卷"

    def test_wxid_column_hit_falls_back_to_nickname(self):
        """wechat_nickname 为空时回退到 nickname。"""
        svc = _make_service()
        rows = [("", "小晚", "[]", "wxid_abc123", "[]")]
        with mock.patch("sqlite3.connect", return_value=_fake_sqlite_rows(rows)):
            out = svc._resolve_wxid_to_name("wxid_abc123")
        assert out == "小晚"

    def test_wxids_json_array_hit(self):
        """wxids JSON 数组包含输入 → 命中并返回展示名。"""
        svc = _make_service()
        rows = [("张三", "张三", "[]", None, '["wxid_fromwxids", "wxid_other"]')]
        with mock.patch("sqlite3.connect", return_value=_fake_sqlite_rows(rows)):
            out = svc._resolve_wxid_to_name("wxid_fromwxids")
        assert out == "张三"

    def test_aliases_json_array_hit(self):
        """aliases JSON 数组包含输入 → 命中并返回展示名。"""
        svc = _make_service()
        rows = [("蛋卷", "蛋卷", '["测试别名", "卷卷"]', None, "[]")]
        with mock.patch("sqlite3.connect", return_value=_fake_sqlite_rows(rows)):
            out = svc._resolve_wxid_to_name("卷卷")
        assert out == "蛋卷"

    def test_no_match_returns_original_input(self):
        """未命中任何行 → 兜底返回原输入（哪怕它是 wxid_ 开头）。"""
        svc = _make_service()
        rows = [("蛋卷", "蛋卷", "[]", None, "[]")]
        with mock.patch("sqlite3.connect", return_value=_fake_sqlite_rows(rows)):
            out = svc._resolve_wxid_to_name("wxid_unknown999")
        assert out == "wxid_unknown999"

    def test_plain_nickname_passed_through(self):
        """普通昵称（不是任何标识符）→ 原样返回，不改写。"""
        svc = _make_service()
        rows = [("蛋卷", "蛋卷", "[]", None, "[]")]
        with mock.patch("sqlite3.connect", return_value=_fake_sqlite_rows(rows)):
            out = svc._resolve_wxid_to_name("蛋卷")
        assert out == "蛋卷"

    def test_db_exception_graceful(self):
        """DB 抛异常 → 不崩，返回原输入。"""
        svc = _make_service()
        with mock.patch("sqlite3.connect", side_effect=RuntimeError("db down")):
            out = svc._resolve_wxid_to_name("wxid_xxx")
        assert out == "wxid_xxx"

    def test_empty_input(self):
        svc = _make_service()
        assert svc._resolve_wxid_to_name("") == ""
        assert svc._resolve_wxid_to_name(None) in ("", None)

    def test_resolved_name_candidate_is_empty_returns_original(self):
        """persons 行命中但 wechat_nickname/nickname/aliases 全空 → 返回原输入。"""
        svc = _make_service()
        rows = [("", "", "[]", "wxid_bare", "[]")]
        with mock.patch("sqlite3.connect", return_value=_fake_sqlite_rows(rows)):
            out = svc._resolve_wxid_to_name("wxid_bare")
        assert out == "wxid_bare"


# --------------------------------------------------------------------------- #
# 2) import_chat_history 搜索段使用映射后的名字
# --------------------------------------------------------------------------- #
class TestImportChatHistorySearchUsesResolvedName:
    def test_type_keys_receives_resolved_name(self):
        """import_chat_history 在搜索框 type_keys 时使用 _resolve_wxid_to_name 的返回值。"""
        svc = _make_service()
        svc.pywechat_available = True
        # 1) 窗口存在
        svc.get_window_info = lambda: {"hwnd": 123}
        # 2) 解析函数返回哨兵值
        svc._resolve_wxid_to_name = lambda name: "已解析·蛋卷"
        # 3) 让循环立刻退出：pull_messages 返回空
        fake_messages = mock.MagicMock()
        fake_messages.pull_messages.return_value = []

        # 4) mock 搜索框 type_keys，捕获调用
        type_keys_calls = []
        search_box = mock.MagicMock()
        def _type_keys(keys, with_spaces=False):
            type_keys_calls.append(keys)
        search_box.type_keys.side_effect = _type_keys
        search_box.exists.return_value = True

        wx_win = mock.MagicMock()
        wx_win.child_window.return_value = search_box

        # 预造 fake pyweixin 模块，让 from pyweixin import Messages 能取到
        fake_pwx = types.ModuleType("pyweixin")
        fake_pwx.Messages = fake_messages  # type: ignore

        # 关键：Application(backend="uia").connect(...) 是链式调用，
        # app = Application(...).connect(...) —— connect() 的返回值才是后续 window() 的宿主。
        app = mock.MagicMock()
        app.window.return_value = wx_win
        application_mock = mock.MagicMock()
        application_mock.return_value.connect.return_value = app
        fake_pwa = types.ModuleType("pywinauto")
        fake_pwa.Application = application_mock  # type: ignore

        with mock.patch.dict(sys.modules, {
            "pywinauto": fake_pwa,
            "pyweixin": fake_pwx,
        }), mock.patch("time.sleep", return_value=None):
            result = svc.import_chat_history("wxid_ke3ghgo2z1ok22", limit=0)

        # type_keys 应被调用至少一次，且其中一次用了解析后的名字
        assert len(type_keys_calls) >= 1
        # 注：pull_messages 返回空导致最终 ok=False 属预期（搜索段已执行，本测试只断言搜索名）
        assert "已解析·蛋卷" in type_keys_calls


# --------------------------------------------------------------------------- #
# 3) fill_text 适配器分支 P0-1 校验旁路修复
# --------------------------------------------------------------------------- #
class TestFillTextAdapterBranch:
    def _setup_adapter(self, verify_result: bool):
        svc = _make_service()
        svc._mode = "adapter"
        adapter = mock.MagicMock()
        adapter.send_message.return_value = True
        svc._adapter = adapter
        svc.get_window_info = lambda: {"hwnd": 1}
        svc._verify_target_chat = mock.MagicMock(return_value=verify_result)
        return svc, adapter

    def test_verify_fail_send_message_not_called(self):
        """目标不匹配 → adapter.send_message 不被调用（P0-1 拒绝盲发）。"""
        svc, adapter = self._setup_adapter(verify_result=False)
        # 让后续剪贴板流程也失败，避免真的写系统剪贴板
        with mock.patch("pyperclip.copy", side_effect=RuntimeError("no clipboard")):
            result = svc.fill_text("亲密话术", target_nickname="蛋卷")
        adapter.send_message.assert_not_called()
        # 校验函数被调用了
        svc._verify_target_chat.assert_called_once_with("蛋卷")
        # 回退到剪贴板流程，pyperclip 失败 → 返回 False
        assert result is False

    def test_verify_pass_send_message_called(self):
        """目标匹配 → adapter.send_message 被调用并返回 True。"""
        svc, adapter = self._setup_adapter(verify_result=True)
        result = svc.fill_text("亲密话术", target_nickname="蛋卷")
        adapter.send_message.assert_called_once_with("亲密话术")
        svc._verify_target_chat.assert_called_once_with("蛋卷")
        assert result is True

    def test_empty_target_skips_verification(self):
        """target_nickname 为空 → 跳过校验，直接调用 send_message（向后兼容）。"""
        svc, adapter = self._setup_adapter(verify_result=True)
        result = svc.fill_text("亲密话术", target_nickname="")
        svc._verify_target_chat.assert_not_called()
        adapter.send_message.assert_called_once_with("亲密话术")
        assert result is True

    def test_blank_target_skips_verification(self):
        """target_nickname 为纯空格 → 视为空，跳过校验。"""
        svc, adapter = self._setup_adapter(verify_result=True)
        result = svc.fill_text("亲密话术", target_nickname="   ")
        svc._verify_target_chat.assert_not_called()
        adapter.send_message.assert_called_once_with("亲密话术")
        assert result is True

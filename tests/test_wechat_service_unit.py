# -*- coding: utf-8 -*-
"""wechat_service 静态方法单元测试（P1 无测试模块补测）。

WeChatService 主类依赖 pywechat127 / UIA / 微信窗口，无法在 CI 里测；
这里只测纯静态工具方法：
  - _pick：从 dict/对象按候选键取值
  - _make_msg_key：消息去重指纹
  - 模块降级标志：未装 pywechat127 时 _PYWECHAT_AVAILABLE 不影响 import
"""
from __future__ import annotations

import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import pytest  # noqa: E402

from services.wechat_service import WeChatService, _PYWECHAT_AVAILABLE  # noqa: E402


class TestPick:
    def test_dict_first_key(self):
        item = {"nickname": "Alice", "remark": "A"}
        assert WeChatService._pick(item, ("nickname", "remark")) == "Alice"

    def test_dict_fallback_key(self):
        item = {"remark": "A"}
        assert WeChatService._pick(item, ("nickname", "remark")) == "A"

    def test_dict_none_when_all_empty(self):
        item = {"nickname": "", "remark": None}
        assert WeChatService._pick(item, ("nickname", "remark")) is None

    def test_object_attr(self):
        class Obj:
            nickname = "Bob"
        assert WeChatService._pick(Obj(), ("nickname",)) == "Bob"

    def test_object_attr_fallback(self):
        class Obj:
            remark = "B"
        assert WeChatService._pick(Obj(), ("nickname", "remark")) == "B"

    def test_none_input(self):
        assert WeChatService._pick(None, ("a", "b")) is None


class TestMakeMsgKey:
    def test_deterministic(self):
        msg = {"person": "Alice", "direction": "received", "timestamp": 123, "content": "hi"}
        k1 = WeChatService._make_msg_key(msg)
        k2 = WeChatService._make_msg_key(dict(msg))
        assert k1 == k2
        assert len(k1) == 32  # md5 hex

    def test_different_content_differs(self):
        m1 = {"person": "A", "direction": "received", "timestamp": 1, "content": "你好"}
        m2 = {"person": "A", "direction": "received", "timestamp": 1, "content": "在吗"}
        assert WeChatService._make_msg_key(m1) != WeChatService._make_msg_key(m2)

    def test_missing_fields_tolerated(self):
        # 不崩
        k = WeChatService._make_msg_key({})
        assert isinstance(k, str) and len(k) == 32


class TestImportSafety:
    def test_flag_is_bool(self):
        assert isinstance(_PYWECHAT_AVAILABLE, bool)

    def test_module_importable_without_pywechat(self):
        # 本测试能 import 成功本身就证明降级路径可用
        import services.wechat_service as ws
        assert hasattr(ws, "WeChatService")

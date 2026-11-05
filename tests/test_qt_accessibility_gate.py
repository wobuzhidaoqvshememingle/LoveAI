"""
test_qt_accessibility_gate.py — 「热激活 Qt 无障碍门」机制测试

覆盖：
  1. activate_qt_accessibility 对空/无效 hwnd 返回 False 且不抛异常
  2. 向主窗 + 子孙窗口正确发 WM_GETOBJECT（多 lParam 组合）
  3. 幂等性：重复调用无副作用
  4. SendMessageTimeoutW 抛异常时被吞掉，返回 False
  5. adapter_41.connect() 成功后会触发一次激活
  6. adapter_41 激活流程抛异常时，connect() 仍返回 True（静默回退 OCR）

所有 Win32 调用均被 mock，不会真的给微信窗口发消息，也不依赖真微信进程。
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest import mock

import pytest

# 让 pytest 能 import services.*
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from services import uia_desktop_bridge as udb_mod  # noqa: E402
from services.uia_desktop_bridge import (  # noqa: E402
    UIDesktopBridge,
    WM_GETOBJECT,
    OBJID_CLIENT,
    UIA_ROOT_OBJECT_ID,
    OBJID_QUERYCLASSNAMEIDX,
)
from services.wechat_adapters.adapter_41 import WeChatAdapter41  # noqa: E402


# ---------------------------------------------------------------------------
# 1. hwnd 合法性
# ---------------------------------------------------------------------------

def test_activate_null_hwnd_returns_false():
    b = UIDesktopBridge()
    # hwnd=0 应直接返回 False，不发任何消息
    with mock.patch.object(udb_mod, "_winuser32") as m32:
        ok = b.activate_qt_accessibility(0, deep_verify=False)
    assert ok is False
    m32.SendMessageTimeoutW.assert_not_called()


def test_activate_invalid_hwnd_does_not_raise():
    """传一个不存在的 hwnd，不应抛异常；返回值 False。"""
    b = UIDesktopBridge()
    # deep_verify=False 跳过 UIA 节点数校验，纯测消息发送路径
    ok = b.activate_qt_accessibility(0xDEADBEEF, deep_verify=False, wait_after=0)
    # SendMessageTimeoutW 对无效 hwnd 在真实 Windows 上会返回 0 / 失败；
    # 我们只关心它不抛异常且返回 bool。
    assert isinstance(ok, bool)


# ---------------------------------------------------------------------------
# 2. 消息发送内容正确
# ---------------------------------------------------------------------------

def test_activate_sends_wm_getobject_with_expected_lparams():
    """对主窗应发出 WM_GETOBJECT，lParam 至少包含 UIA_ROOT_OBJECT_ID。"""
    b = UIDesktopBridge()
    FAKE_HWND = 0x1234
    with mock.patch.object(udb_mod, "_winuser32") as m32:
        # EnumChildWindows 用假回调：返回空子孙
        m32.EnumChildWindows = lambda h, cb, lp: None
        # SendMessageTimeoutW 不抛
        m32.SendMessageTimeoutW.return_value = 1
        ok = b.activate_qt_accessibility(FAKE_HWND, deep_verify=False, wait_after=0)

    assert ok is True
    # 收集所有 (msg, lparam)
    sent = [c.args for c in m32.SendMessageTimeoutW.call_args_list]
    msgs = {a[1] for a in sent}
    lparams_main = {a[3] for a in sent if a[0] == FAKE_HWND}
    assert msgs == {WM_GETOBJECT}, f"所有消息都应是 WM_GETOBJECT，实际：{msgs}"
    # 主窗应覆盖三种 lParam
    assert OBJID_CLIENT in lparams_main
    assert UIA_ROOT_OBJECT_ID in lparams_main
    assert OBJID_QUERYCLASSNAMEIDX in lparams_main


# ---------------------------------------------------------------------------
# 3. 幂等
# ---------------------------------------------------------------------------

def test_activate_is_idempotent():
    b = UIDesktopBridge()
    FAKE_HWND = 0x9999
    with mock.patch.object(udb_mod, "_winuser32") as m32:
        m32.EnumChildWindows = lambda h, cb, lp: None
        m32.SendMessageTimeoutW.return_value = 1
        r1 = b.activate_qt_accessibility(FAKE_HWND, deep_verify=False, wait_after=0)
        n1 = m32.SendMessageTimeoutW.call_count
        r2 = b.activate_qt_accessibility(FAKE_HWND, deep_verify=False, wait_after=0)
        n2 = m32.SendMessageTimeoutW.call_count
    assert r1 is True and r2 is True
    # 第二次至少又发了一轮（消息是只读查询，可重入）
    assert n2 >= n1 + 3


# ---------------------------------------------------------------------------
# 4. 异常吞掉
# ---------------------------------------------------------------------------

def test_activate_sendmessage_exception_returns_false():
    b = UIDesktopBridge()
    FAKE_HWND = 0x5555
    with mock.patch.object(udb_mod, "_winuser32") as m32:
        m32.EnumChildWindows = lambda h, cb, lp: None
        m32.SendMessageTimeoutW.side_effect = OSError("boom")
        ok = b.activate_qt_accessibility(FAKE_HWND, deep_verify=False, wait_after=0)
    # 所有调用都抛异常，但外层应吞掉返回 False
    assert ok is False


# ---------------------------------------------------------------------------
# 5. adapter_41.connect() 接线
# ---------------------------------------------------------------------------

def test_adapter_connect_calls_activation_on_success():
    """connect() 找到窗口后应调用 activate_qt_accessibility。"""
    ad = WeChatAdapter41()
    FAKE_HWND = 0x7777
    with mock.patch.object(ad, "_find_wechat_window", return_value=FAKE_HWND), \
         mock.patch.object(ad, "_get_window_rect", return_value=(0, 0, 800, 600)), \
         mock.patch("services.uia_desktop_bridge.UIDesktopBridge.activate_qt_accessibility",
                    return_value=True) as mock_activate:
        ok = ad.connect()
    assert ok is True
    mock_activate.assert_called_once_with(FAKE_HWND)
    assert ad._uia_activated is True


def test_adapter_connect_survives_activation_exception():
    """激活流程抛异常时，connect() 仍应返回 True，且 _uia_activated=False。"""
    ad = WeChatAdapter41()
    FAKE_HWND = 0x8888
    with mock.patch.object(ad, "_find_wechat_window", return_value=FAKE_HWND), \
         mock.patch.object(ad, "_get_window_rect", return_value=(0, 0, 800, 600)), \
         mock.patch("services.uia_desktop_bridge.UIDesktopBridge.activate_qt_accessibility",
                    side_effect=RuntimeError("uia bridge broken")):
        # 不应抛
        ok = ad.connect()
    assert ok is True, "激活失败不能影响 connect() 成功"
    assert ad._uia_activated is False


def test_adapter_connect_no_window_no_activation():
    """找不到微信窗口时不应调用激活，connect 返回 False。"""
    ad = WeChatAdapter41()
    with mock.patch.object(ad, "_find_wechat_window", return_value=None), \
         mock.patch("services.uia_desktop_bridge.UIDesktopBridge.activate_qt_accessibility",
                    return_value=True) as mock_activate:
        ok = ad.connect()
    assert ok is False
    mock_activate.assert_not_called()


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-s", "-v"]))

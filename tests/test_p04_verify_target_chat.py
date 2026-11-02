"""P0-4 单元测试：_verify_target_chat 校验逻辑 + fill_text 调用方透传集成。
不连真微信、不连 UIA，全部 mock。直接用 venv python 跑：
    .venv\Scripts\python.exe tests\test_p04_verify_target_chat.py
"""
import logging
import os
import sys
import unittest
from unittest import mock

# 让 tests 目录下的脚本能 import services.wechat_service
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from services.wechat_service import WeChatService  # noqa: E402

logging.basicConfig(level=logging.CRITICAL)  # 测试时静默 logger


def _make_svc(actual_person: str, raise_on_read: bool = False) -> WeChatService:
    """绕过 __init__，直接造一个 WeChatService 实例，只塞测试需要的属性。"""
    svc = WeChatService.__new__(WeChatService)
    svc.current_person = actual_person
    def _fake_get_current():
        if raise_on_read:
            raise RuntimeError("simulated UIA failure")
        return actual_person
    svc.get_current_chat_person = _fake_get_current  # type: ignore
    return svc


class TestVerifyTargetChat(unittest.TestCase):

    def test_empty_target_skips_check(self):
        """target_nickname 为空 → 向后兼容，直接放行。"""
        svc = _make_svc(actual_person="")
        self.assertTrue(svc._verify_target_chat(""))
        self.assertTrue(svc._verify_target_chat("   "))
        self.assertTrue(svc._verify_target_chat())

    def test_exact_match_allows(self):
        svc = _make_svc(actual_person="小芳")
        self.assertTrue(svc._verify_target_chat("小芳"))

    def test_partial_match_allows(self):
        """备注名带后缀 / 昵称前后空格时容忍互相包含。"""
        svc = _make_svc(actual_person="小芳💕")
        self.assertTrue(svc._verify_target_chat("小芳"))
        svc2 = _make_svc(actual_person="小芳")
        self.assertTrue(svc2._verify_target_chat("小芳💕"))

    def test_mismatch_refuses(self):
        svc = _make_svc(actual_person="前女友")
        self.assertFalse(svc._verify_target_chat("现女友"))

    def test_empty_actual_refuses_when_target_given(self):
        """degraded 模式读不到当前会话 + 调用方指定了目标 → 必须拒绝（防社死）。"""
        svc = _make_svc(actual_person="")
        self.assertFalse(svc._verify_target_chat("小芳"))

    def test_read_exception_refuses(self):
        svc = _make_svc(actual_person="小芳", raise_on_read=True)
        self.assertFalse(svc._verify_target_chat("小芳"))


class TestFillTextIntegration(unittest.TestCase):
    """调用方透传 target_nickname 后，fill_text 真的会在校验失败时拒绝 Ctrl+V。"""

    def _svc_for_filltext(self, actual_person: str):
        svc = _make_svc(actual_person)
        # 让 fill_text 走到 ctypes 降级路径
        svc._mode = "degraded"
        svc._adapter = None
        svc.pywechat_available = False
        svc.get_window_info = lambda: {"x": 0, "y": 0, "width": 100, "height": 100}  # type: ignore
        svc._bring_wechat_to_foreground = lambda: True  # type: ignore
        svc._simulate_ctrl_v = mock.Mock(return_value=True)  # type: ignore
        return svc

    def test_mismatch_blocks_ctrl_v(self):
        """当前微信打开的是'前女友'，调用方说要发给'现女友' → 拒绝粘贴。"""
        svc = self._svc_for_filltext(actual_person="前女友")
        with mock.patch.dict("sys.modules", {"pyperclip": mock.MagicMock()}):
            ok = svc.fill_text("亲密话术", target_nickname="现女友")
        self.assertFalse(ok)
        svc._simulate_ctrl_v.assert_not_called()  # 关键：Ctrl+V 没发

    def test_match_allows_ctrl_v(self):
        """当前微信打开的就是'小芳'，调用方目标也是'小芳' → 允许粘贴。"""
        svc = self._svc_for_filltext(actual_person="小芳")
        with mock.patch.dict("sys.modules", {"pyperclip": mock.MagicMock()}):
            ok = svc.fill_text("亲密话术", target_nickname="小芳")
        self.assertTrue(ok)
        svc._simulate_ctrl_v.assert_called_once()

    def test_empty_target_backward_compat(self):
        """调用方不传 target_nickname → 跳过校验，维持旧行为（兼容老调用方）。"""
        svc = self._svc_for_filltext(actual_person="前女友")
        with mock.patch.dict("sys.modules", {"pyperclip": mock.MagicMock()}):
            ok = svc.fill_text("亲密话术")  # 不传 target_nickname
        self.assertTrue(ok)
        svc._simulate_ctrl_v.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""
test_uia_desktop_bridge.py — UIDesktopBridge 冒烟测试

以 notepad.exe 为靶子：
  1. 启动记事本
  2. snapshot 拿控件树
  3. find 编辑区
  4. type_text 输入中文
  5. get_text 读回并断言
  6. 关闭（kill）
所有动作包 try/finally，保证 notepad 被回收。
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

# 让 pytest 能 import services.uia_desktop_bridge
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from services.uia_desktop_bridge import UIDesktopBridge  # noqa: E402


TARGET_TEXT = "你好LoveAI UIA测试123"


def test_notepad_uia_roundtrip():
    proc = None
    bridge = UIDesktopBridge()
    try:
        # 1. 启动记事本
        proc = subprocess.Popen(["notepad.exe"])
        time.sleep(2.5)  # 等窗口起来

        # 2. snapshot（兼容中文"无标题 - 记事本" / 英文 "Untitled - Notepad"）
        nodes = bridge.snapshot("记事本|Notepad")
        assert nodes, "snapshot 应至少返回根窗口节点"

        # 打印真实节点列表，供报告贴用
        print("\n--- snapshot nodes (top 20) ---")
        for n in nodes[:20]:
            print(f"  ref={n.ref_id} type={n.control_type!r} name={n.name!r} rect={n.rect}")
        print(f"--- total nodes: {len(nodes)} ---")

        # 3. 找 Edit 编辑区
        edit_rid = bridge.find({"control_type": "Edit"})
        print(f"[find] edit ref_id = {edit_rid!r}")
        assert edit_rid is not None, "应能找到 control_type=Edit 的节点"

        # 4. type_text
        ok = bridge.type_text(edit_rid, TARGET_TEXT)
        print(f"[type_text] -> {ok}")
        assert ok, "type_text 应成功"

        time.sleep(0.5)

        # 5. get_text 读回
        readback = bridge.get_text(edit_rid)
        print(f"[get_text]  -> {readback!r}")
        assert "你好LoveAI" in readback, f"读回文本应包含'你好LoveAI'，实际：{readback!r}"

        # 6. verify
        v_ok = bridge.verify(edit_rid, {"control_type": "Edit", "name_contains": "你好LoveAI"})
        print(f"[verify]    -> {v_ok}")
        assert v_ok, "verify 应通过"

    finally:
        # 7. 收尾：kill notepad
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
            except Exception as e:
                print(f"[cleanup] kill notepad failed: {e}")


if __name__ == "__main__":
    # 直接 python 跑
    sys.exit(pytest.main([__file__, "-s", "-v"]))

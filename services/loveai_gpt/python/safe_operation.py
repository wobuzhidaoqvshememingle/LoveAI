# -*- coding: utf-8 -*-
"""
safe_operation.py — 流式观察闭环
每步操作后重新截图确认结果，和预期不符就停，不继续下一步。
流程：点输入框→截图确认激活→打字→截图确认打进去了→点发送→截图确认发出去了。
依赖：wechat_ocr_reader 提供截图+OCR 能力。
"""
from __future__ import annotations
import time
from typing import Callable

try:
    from wechat_ocr_reader import grab_frame, ocr_text
except ImportError:
    grab_frame = None
    ocr_text = None


def safe_operation(steps: list, expect_checks: list,
                   interval: float = 0.5) -> dict:
    """
    顺序执行步骤，每步后截图校验。
    steps: [{"action": callable, "name": "..."}]
    expect_checks: [{"after_step": int, "expect": "文字应包含", "on_fail": "stop/retry"}]
    返回 {success, completed_steps, failed_at, observations}
    """
    observations = []
    for i, step in enumerate(steps):
        # 执行
        try:
            result = step["action"]()
        except Exception as e:
            return {"success": False, "failed_at": i,
                    "error": str(e), "observations": observations}
        time.sleep(interval)
        # 截图观察
        obs = {"step": i, "name": step["name"], "action_result": result}
        if grab_frame:
            try:
                frame = grab_frame()
                obs["frame_size"] = frame.size if frame else None
                if ocr_text:
                    txt = ocr_text(frame)
                    obs["ocr"] = txt[:200]
            except Exception as e:
                obs["observe_error"] = str(e)
        observations.append(obs)
        # 校验预期
        for chk in expect_checks:
            if chk["after_step"] == i:
                expect = chk.get("expect", "")
                got = obs.get("ocr", "")
                if expect and expect not in got:
                    if chk.get("on_fail", "stop") == "stop":
                        return {"success": False, "failed_at": i,
                                "error": f"预期包含'{expect}'，实际'{got[:50]}'",
                                "observations": observations}
    return {"success": True, "completed_steps": len(steps),
            "observations": observations}


if __name__ == "__main__":
    # 演示：mock 两个步骤
    steps = [
        {"name": "点输入框", "action": lambda: "clicked"},
        {"name": "打字", "action": lambda: "typed"},
        {"name": "点发送", "action": lambda: "sent"},
    ]
    expect = [{"after_step": 0, "expect": "输入框已激活", "on_fail": "stop"}]
    r = safe_operation(steps, expect)
    print(r)

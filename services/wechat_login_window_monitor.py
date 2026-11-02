# -*- coding: utf-8 -*-
"""微信登录窗口监视器（只读，不注入）。

轮询微信登录窗口是否出现；一旦「登录窗口出现」的上升沿到来，自动触发一次
**全进程内存 MiniDump** 到 data\\wechat_decrypted\\dump\\。全程只读目标进程内存，
不 DLL 注入、不点按钮、不操作微信 GUI。

设计要点
- 检测可注入：默认检测器复用 services.wechat_key_controller 的窗口枚举
  （find_main_wechat_pid + window_readiness），判定 at_login==True。
  离线测试时可注入假检测器模拟「窗口从无到有」。
- 上升沿触发：检测器从 False 变 True 才触发一次 dump；窗口消失后自动重置，
  下次登录窗再出现会再次触发（不刷屏）。
- 线程安全：start() 起后台线程，stop() 置停止事件；status() 读状态。
"""
from __future__ import annotations

import logging
import os
import threading
import time
from typing import Callable, Optional, Tuple, Any

logger = logging.getLogger(__name__)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DUMP_DIR = os.path.join(PROJECT_ROOT, "data", "wechat_decrypted", "dump")

# 检测器返回：(是否检测到登录窗口, 目标pid)
Detector = Callable[[], Tuple[bool, Optional[int]]]


class WechatLoginWindowMonitor:
    def __init__(self,
                 on_dump: Optional[Callable[[dict], None]] = None,
                 poll_interval: float = 1.0,
                 dump_dir: str = DEFAULT_DUMP_DIR,
                 detector: Optional[Detector] = None,
                 dump_type: int = 0x00000002) -> None:
        """
        :param on_dump: 每次 dump 完成后回调一个结果 dict（可用于 UI/测试观察）。
        :param poll_interval: 轮询间隔秒。
        :param dump_dir: dump 输出目录（本项目内，绝不写微信数据目录）。
        :param detector: 可注入的检测器，默认走真实微信窗口枚举。
        :param dump_type: MiniDump 类型，默认 MiniDumpWithFullMemory(0x2)。
        """
        self.on_dump = on_dump
        self.poll_interval = float(poll_interval)
        self.dump_dir = dump_dir
        self._detector: Detector = detector or self._default_detect
        self.dump_type = dump_type

        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._latched = False  # 本次登录窗是否已触发过 dump（窗口消失后复位）
        self.state: dict[str, Any] = {
            "running": False,
            "trigger_count": 0,
            "last_pid": None,
            "last_dump_path": None,
            "last_dump_ok": None,
            "last_error": None,
            "dump_dir": self.dump_dir,
        }

    # ------------------------------------------------------------------
    # 默认检测器：真实只读枚举微信窗口
    # ------------------------------------------------------------------
    def _default_detect(self) -> Tuple[bool, Optional[int]]:
        try:
            from services.wechat_key_controller import (find_main_wechat_pid,
                                                       window_readiness)
        except Exception as e:  # noqa: BLE001
            self.state["last_error"] = "导入窗口枚举失败: %s" % e
            return False, None
        pid = find_main_wechat_pid()
        if not pid:
            return False, None
        try:
            rd = window_readiness(pid, deep=False)
        except Exception as e:  # noqa: BLE001
            self.state["last_error"] = "window_readiness 失败: %s" % e
            return False, pid
        # at_login 仅在确证为 True 时触发；None(未知) 不臆造触发
        return (rd.get("at_login") is True), pid

    # ------------------------------------------------------------------
    # dump 动作（只读 MiniDump）
    # ------------------------------------------------------------------
    def _capture(self, pid: int) -> None:
        os.makedirs(self.dump_dir, exist_ok=True)
        ts = time.strftime("%Y%m%d_%H%M%S")
        path = os.path.join(self.dump_dir, "weixin_login_pid%d_%s.dmp" % (pid, ts))
        ok = False
        err = None
        try:
            from tools.wechat_memory_dumper import WechatMemoryDumper
            dumper = WechatMemoryDumper()
            ok = dumper.dump_process_memory(pid, path, dump_type=self.dump_type)
            if not ok:
                err = ("MiniDumpWriteDump 返回 False（多为权限不足/进程退出），"
                       "未生成有效 dump")
                # 失败也保留占位目录记录；不删
        except Exception as e:  # noqa: BLE001
            err = "dump 异常: %s" % e
            logger.warning("登录窗 dump 失败 pid=%s: %s", pid, e)

        self.state["last_pid"] = pid
        self.state["last_dump_path"] = path if (ok and os.path.exists(path)) else None
        self.state["last_dump_ok"] = ok
        self.state["last_error"] = err
        result = {"pid": pid, "path": self.state["last_dump_path"],
                  "ok": ok, "error": err, "ts": ts}
        logger.info("登录窗自动抓取: %s", result)
        if self.on_dump:
            try:
                self.on_dump(result)
            except Exception as e:  # noqa: BLE001
                logger.warning("on_dump 回调异常: %s", e)

    # ------------------------------------------------------------------
    # 线程主循环
    # ------------------------------------------------------------------
    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                present, pid = self._detector()
            except Exception as e:  # noqa: BLE001
                self.state["last_error"] = "检测器异常: %s" % e
                present, pid = False, None

            if present and pid and not self._latched:
                self._latched = True
                self.state["trigger_count"] += 1
                self._capture(int(pid))
            elif not present:
                # 窗口消失 -> 复位，下次登录窗再出现可再次触发
                self._latched = False

            self._stop.wait(self.poll_interval)

    # ------------------------------------------------------------------
    # 公共接口
    # ------------------------------------------------------------------
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="wx-login-monitor",
                                        daemon=True)
        self.state["running"] = True
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=timeout)
        self.state["running"] = False

    def status(self) -> dict:
        return dict(self.state)

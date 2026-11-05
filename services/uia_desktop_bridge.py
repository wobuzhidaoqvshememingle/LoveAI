"""
uia_desktop_bridge.py — 通用 Windows UIA 无障碍树桥接层

封装 pywinauto (backend='uia') 的控件树遍历与交互，供 LoveAI 桌宠在
不依赖视觉模型猜坐标的前提下，精准点击/输入 Windows 原生控件。

设计要点：
- 对外暴露扁平 UIANode 列表 + ref_id（短哈希），后续 click/type_text 凭 ref_id 操作
- 内部维护 ref_id -> pywinauto element 的映射缓存；元素失效时自动 re-snapshot 重试一次
- 所有公开方法吞异常返回 False/None，绝不抛到上层
"""

from __future__ import annotations

import ctypes
import hashlib
import logging
import time
from ctypes import wintypes
from dataclasses import dataclass, field
from typing import Optional

from pywinauto import Desktop, ElementNotFoundError

# ---- Win32 常量（热激活 Qt 无障碍门用）------------------------------------
# WM_GETOBJECT = 0x003D；UIA/AT 客户端向窗口发此消息触发无障碍桥初始化。
# 参考: https://learn.microsoft.com/en-us/windows/win32/winauto/wm-getobject
WM_GETOBJECT = 0x003D
OBJID_CLIENT = 0            # MSAA 客户区对象 ID
OBJID_QUERYCLASSNAMEIDX = -4   # 0xFFFFFFFC，用于请求 classname 索引代理
UIA_ROOT_OBJECT_ID = -25    # 0xFFFFFFE7，UIA 根对象 ID（UiaRootObjectId）
SMTO_ABORTIFHUNG = 0x0002   # SendMessageTimeout: 目标挂起则立即返回

# 模块级绑定 user32，便于单测 mock（ctypes.windll 是懒对象，patch 不进去）
_winuser32 = ctypes.windll.user32

logger = logging.getLogger("uia_bridge")
if not logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("[%(asctime)s][%(name)s] %(levelname)s %(message)s"))
    logger.addHandler(_h)
    logger.setLevel(logging.INFO)


@dataclass
class UIANode:
    ref_id: str
    name: str
    control_type: str
    automation_id: str
    rect: tuple  # (left, top, right, bottom)
    handle: int = 0
    children: list = field(default_factory=list)


class UIDesktopBridge:
    """Windows UIA 桌面桥接层。

    典型用法::

        bridge = UIDesktopBridge()
        nodes = bridge.snapshot("记事本")
        rid = bridge.find({"control_type": "Edit"})
        bridge.type_text(rid, "hello")
    """

    # 递归遍历控件树的最大深度，防止卡死在某些自循环控件
    _MAX_DEPTH = 12
    # 单个控件属性读取超时秒数
    _PROP_TIMEOUT = 0.5

    def __init__(self) -> None:
        self._ref_map: dict[str, object] = {}   # ref_id -> pywinauto wrapper element
        self._root_window_title: str = ""       # 最近一次 snapshot 命中的窗口标题
        self._desktop = Desktop(backend="uia")

    # ---------- 内部工具 ----------

    @staticmethod
    def _make_ref_id(window_title: str, control_type: str, name: str, rect: tuple) -> str:
        raw = f"{window_title}|{control_type}|{name}|{rect}"
        return hashlib.md5(raw.encode("utf-8")).hexdigest()[:8]

    def _safe_get(self, el, attr: str, default=None):
        try:
            return getattr(el, attr)() if callable(getattr(el, attr, None)) else getattr(el, attr, default)
        except Exception:
            return default

    def _wrap_element(self, el, window_title: str, depth: int = 0) -> Optional[UIANode]:
        """把 pywinauto 控件包成 UIANode；失败返回 None。"""
        try:
            name = self._safe_get(el, "window_text", "") or ""
            # UIA backend 下 window_text 有时为空，再试 element_info
            try:
                info = el.element_info
                ctype = getattr(info, "control_type", "") or ""
                autoid = getattr(info, "automation_id", "") or ""
                handle = int(getattr(info, "handle", 0) or 0)
                if not name:
                    name = getattr(info, "name", "") or ""
            except Exception:
                ctype, autoid, handle = "", "", 0

            # rect 单独 try，RECT 对象不可 tuple() 化
            try:
                r = el.element_info.rectangle
                rect = (int(r.left), int(r.top), int(r.right), int(r.bottom))
            except Exception:
                rect = (0, 0, 0, 0)

            ref_id = self._make_ref_id(window_title, ctype, name, rect)
            node = UIANode(
                ref_id=ref_id,
                name=name,
                control_type=ctype,
                automation_id=autoid,
                rect=rect,
                handle=handle,
            )
            self._ref_map[ref_id] = el

            if depth < self._MAX_DEPTH:
                try:
                    for child in el.children():
                        try:
                            cn = self._wrap_element(child, window_title, depth + 1)
                            if cn is not None:
                                node.children.append(cn)
                        except Exception:
                            continue
                except Exception:
                    pass
            return node
        except Exception as e:
            logger.debug("wrap_element failed: %s", e)
            return None

    def _flat_collect(self, node: UIANode, out: list) -> None:
        out.append(node)
        for c in node.children:
            self._flat_collect(c, out)

    def _find_window(self, app_name: str):
        """根据窗口标题关键词找顶层窗口。返回 (window_element, title_str)。"""
        if not app_name:
            return self._desktop, ""
        # 兼容中文/英文标题，如 "无标题 - 记事本" / "Untitled - Notepad"
        title_re = f".*{app_name}.*"
        try:
            win = self._desktop.window(title_re=title_re)
            # 触发一次属性读取确保窗口存在
            _ = win.exists(timeout=2.0)
            title = self._safe_get(win, "window_text", app_name) or app_name
            return win, title
        except Exception as e:
            logger.warning("window not found for app_name=%r: %s", app_name, e)
            return None, ""

    @staticmethod
    def _enum_child_windows(parent_hwnd: int) -> list:
        """递归枚举 parent_hwnd 的所有直属/子孙 HWND（不含 parent 自身）。

        失败返回空列表，绝不抛异常。
        """
        out: list = []
        if not parent_hwnd:
            return out
        EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _cb(hwnd, _lparam):
            out.append(int(hwnd))
            return True  # 继续枚举

        try:
            _winuser32.EnumChildWindows(int(parent_hwnd), EnumProc(_cb), 0)
        except Exception as e:
            logger.debug("EnumChildWindows failed hwnd=%s: %s", parent_hwnd, e)
        return out

    # ---------- 公开 API ----------

    def snapshot(self, app_name: str = "") -> list:
        """拿控件树。app_name 为空则从桌面根开始。返回扁平 UIANode 列表（带嵌套 children）。"""
        self._ref_map.clear()
        win, title = self._find_window(app_name)
        if win is None:
            logger.error("snapshot: no window matched app_name=%r", app_name)
            return []
        self._root_window_title = title
        try:
            root_node = self._wrap_element(win, title, depth=0)
            if root_node is None:
                return []
            flat: list = []
            self._flat_collect(root_node, flat)
            logger.info("snapshot: window=%r nodes=%d", title, len(flat))
            return flat
        except Exception as e:
            logger.exception("snapshot failed: %s", e)
            return []

    # ---------- Qt 无障碍门热激活 ----------------------------------------

    def activate_qt_accessibility(self, hwnd: int, *,
                                   deep_verify: bool = True,
                                   min_nodes: int = 8,
                                   wait_after: float = 0.25) -> bool:
        """热激活 Qt 无障碍门（借鉴 wechatauto-replica v1.0.9 原理，不抄源码、不写内存）。

        【核心机制】
        微信 4.x 基于 Qt 5.15.14（窗口类 Qt51514QWindowIcon）。Qt 的 Windows
        UIA provider（QWindowsUiaMainProvider）是**延迟初始化**的：冷启动时
        Weixin.dll 把"读屏标志位"置 0，主窗只暴露一个空壳（UIA 视图下约 6 个
        Win32/HWND Proxy 节点），标题栏通话按钮、表情行、friend 行全找不到。
        当 Windows 检测到 AT（辅助技术）客户端发起握手时，Qt 才会调
        QAccessible::setActive(true)，把外层 HWND Proxy 替换为真实 Qt provider，
        节点根从 Qt51514QWindowIcon/Win32 切成 mmui::MainWindow/Qt，节点数
        膨胀到 70+。

        【映射点（本方法做了什么）】
        走纯用户态消息路径，不注入、不 Hook、不写目标进程内存：
          1. 枚举 hwnd 及其所有子孙窗口（含 MMUIRenderSubWindowHW 自绘子窗）；
          2. 对每个目标窗口用 SendMessageTimeoutW 发 WM_GETOBJECT，lParam 依次
             试 OBJID_CLIENT(0) / UIA_ROOT_OBJECT_ID(-25) / OBJID_QUERYCLASSNAMEIDX(-4)；
          3. 等待 wait_after 秒让 Qt 异步建树；
          4. deep_verify=True 时再用 UIA 取一次 descendants 节点数，>= min_nodes
             才认为"门真的开了"，否则按失败返回 False（调用方继续 OCR 回退）。

        【边界（诚实声明）】
        - 社区实测（Win11 + 微信 4.1.12.26）：单独发 WM_GETOBJECT / ElementFromHandle
          / WinEvent Hook 都**不足以**激活——wechatauto-replica 是靠 RVA 扫描
          Weixin.dll 内 qt.accessibility.core 引用、再写内存标志位才成功的。
          本方法受硬约束（不写进程内存/不注入），对 4.1.12+ 的硬 gate **可能无效**；
          即使无效也绝不影响调用方——返回 False，上层继续走截图+OCR+坐标。
        - 幂等：重复调用无副作用（消息是只读查询性质，发多次不会改状态）。
        - hwnd=0 / 已退出窗口 / 任何异常：返回 False，不抛。
        - 不修改系统级 SPI_SETSCREENREADER（那会影响全系统其他应用），也不注册
          持久 WinEvent Hook（社区实测无效且有副作用）。

        Args:
            hwnd: 微信主窗口句柄。
            deep_verify: 发完消息后是否做一次 UIA 节点计数验证。
            min_nodes: deep_verify 通过所需的最少节点数（冷态空壳约 6，开后 70+）。
            wait_after: 发完消息后等 Qt 异步建树的秒数。

        Returns:
            True  —— 消息已发完且（若 deep_verify）节点数达标；调用方可试 UIA。
            False —— hwnd 无效/消息发送失败/节点数未达标；调用方应继续走 OCR。
        """
        if not hwnd:
            logger.debug("activate_qt_accessibility: hwnd 无效")
            return False
        try:
            targets = [int(hwnd)] + self._enum_child_windows(int(hwnd))
            lparams = [OBJID_CLIENT, UIA_ROOT_OBJECT_ID, OBJID_QUERYCLASSNAMEIDX]
            # 每次发消息的返回值占位（SendMessageTimeoutW 需要）
            any_sent = False
            for h in targets:
                for lp in lparams:
                    try:
                        res = ctypes.c_ulong(0)
                        _winuser32.SendMessageTimeoutW(
                            h, WM_GETOBJECT, 0, lp,
                            SMTO_ABORTIFHUNG, 200, ctypes.byref(res),
                        )
                        any_sent = True
                    except Exception as e:
                        # 单窗口失败不影响其他窗口
                        logger.debug("WM_GETOBJECT hwnd=%s lp=%s failed: %s", h, lp, e)
                        continue
            if not any_sent:
                # 一条消息都没发出去（hwnd 已失效 / user32 异常），视为激活失败
                logger.info("activate_qt_accessibility: no WM_GETOBJECT delivered, hwnd=%d", hwnd)
                return False
            if wait_after > 0:
                time.sleep(wait_after)
            if not deep_verify:
                return True
            # 深度验证：用 UIA 数一次节点
            try:
                win = self._desktop.window(handle=int(hwnd))
                if not win.exists(timeout=0.5):
                    logger.info("activate_qt_accessibility: hwnd=%s 窗口不存在了", hwnd)
                    return False
                desc = win.descendants()
                n = len(desc) if desc is not None else 0
                logger.info("activate_qt_accessibility: hwnd=%d nodes=%d (need>=%d)",
                            hwnd, n, min_nodes)
                return n >= min_nodes
            except Exception as e:
                logger.debug("activate_qt_accessibility deep_verify failed: %s", e)
                return False
        except Exception as e:
            logger.warning("activate_qt_accessibility unexpected: %s", e)
            return False

    def find(self, first_match: dict) -> Optional[str]:
        """按条件找节点，返回 ref_id。first_match 支持 name(模糊包含)、control_type、automation_id。
        若当前缓存为空，自动触发一次 snapshot(空) —— 调用方应先 snapshot 过。"""
        if not self._ref_map:
            self.snapshot(self._root_window_title)
        want_name = (first_match.get("name") or "").lower()
        want_type = first_match.get("control_type") or ""
        want_auto = first_match.get("automation_id") or ""
        for rid, el in self._ref_map.items():
            try:
                info = el.element_info
                ctype = getattr(info, "control_type", "") or ""
                autoid = getattr(info, "automation_id", "") or ""
                nm = (getattr(info, "name", "") or "").lower()
                if want_type and ctype != want_type:
                    continue
                if want_auto and autoid != want_auto:
                    continue
                if want_name and want_name not in nm:
                    continue
                return rid
            except Exception:
                continue
        return None

    def _get_element(self, ref_id: str):
        return self._ref_map.get(ref_id)

    def click(self, ref_id: str) -> bool:
        el = self._get_element(ref_id)
        if el is None:
            logger.warning("click: ref_id=%s not in cache", ref_id)
            return False
        try:
            el.click_input()
            return True
        except ElementNotFoundError:
            logger.info("click: element expired, re-snapshot and retry once")
            self.snapshot(self._root_window_title)
            el2 = self._get_element(ref_id)
            if el2 is None:
                return False
            try:
                el2.click_input()
                return True
            except Exception as e:
                logger.warning("click retry failed: %s", e)
                return False
        except Exception as e:
            logger.warning("click failed: %s", e)
            return False

    def type_text(self, ref_id: str, text: str) -> bool:
        el = self._get_element(ref_id)
        if el is None:
            return False
        try:
            el.set_focus()
            # 优先用 set_edit_text（针对 Edit 控件），失败再退化到 type_keys
            try:
                el.set_edit_text(text)
            except Exception:
                el.type_keys(text, with_spaces=True, set_focus=True)
            return True
        except ElementNotFoundError:
            self.snapshot(self._root_window_title)
            el2 = self._get_element(ref_id)
            if el2 is None:
                return False
            try:
                el2.set_focus()
                try:
                    el2.set_edit_text(text)
                except Exception:
                    el2.type_keys(text, with_spaces=True, set_focus=True)
                return True
            except Exception as e:
                logger.warning("type_text retry failed: %s", e)
                return False
        except Exception as e:
            logger.warning("type_text failed: %s", e)
            return False

    def get_text(self, ref_id: str) -> str:
        el = self._get_element(ref_id)
        if el is None:
            return ""
        try:
            # Edit 控件走 get_value / window_text
            try:
                v = el.get_value()
                if v:
                    return v
            except Exception:
                pass
            return self._safe_get(el, "window_text", "") or ""
        except Exception as e:
            logger.warning("get_text failed: %s", e)
            return ""

    def verify(self, ref_id: str, expected: dict) -> bool:
        """核对节点状态：expected={'name_contains':'...', 'control_type':'Edit'}。"""
        el = self._get_element(ref_id)
        if el is None:
            return False
        try:
            info = el.element_info
            ctype = getattr(info, "control_type", "") or ""
            nm = getattr(info, "name", "") or ""
            if "control_type" in expected and ctype != expected["control_type"]:
                return False
            if "name_contains" in expected and expected["name_contains"] not in nm:
                # Edit 控件 name 可能为空，退而读 value
                try:
                    v = el.get_value() or ""
                except Exception:
                    v = ""
                if expected["name_contains"] not in v:
                    return False
            return True
        except Exception as e:
            logger.warning("verify failed: %s", e)
            return False


if __name__ == "__main__":
    # 手动冒烟：snapshot 当前记事本
    b = UIDesktopBridge()
    ns = b.snapshot("记事本")
    for n in ns[:20]:
        print(n.ref_id, n.control_type, repr(n.name), n.rect)

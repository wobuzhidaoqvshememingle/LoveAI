# -*- coding: utf-8 -*-
"""视觉监控+省token5层策略（本地OCR/L1预处理/增量/批量/本地规则优先）。"""
from __future__ import annotations
import hashlib, logging, threading, time
from collections import OrderedDict

logger = logging.getLogger(__name__)

_SIMPLE_PATTERNS = {"嗯", "哦", "好的", "在", "哈哈", "好"}


def _find_wechat_window() -> tuple[int, object, int, int, int] | None:
    """ctypes FindWindow + GetWindowRect 获取微信窗口 (hwnd, x, y, w, h)。"""
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
        user32.FindWindowW.restype = wintypes.HWND
        user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        user32.GetWindowRect.restype = wintypes.BOOL

        hwnd = user32.FindWindowW(None, "微信")
        if not hwnd:
            hwnd = user32.FindWindowW(None, "Weixin")
        if not hwnd:
            logger.info("[vision] FindWindow 未找到微信窗口（尝试了'微信'/'Weixin'）")
            return None

        r = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
            logger.warning("[vision] GetWindowRect 失败 hwnd=%s", hwnd)
            return None
        geo = (r.left, r.top, r.right - r.left, r.bottom - r.top)
        logger.info("[vision] FindWindow 命中 hwnd=%s geo=%s", hwnd, geo)
        return (hwnd, r.left, r.top, r.right - r.left, r.bottom - r.top)
    except Exception as e:
        logger.warning("[vision] FindWindow 异常: %s", e)
        return None


def _grab_via_printwindow(hwnd: int, w: int, h: int):
    """用 PrintWindow(PW_RENDERFULLCONTENT=0x2) 直接从窗口 DC 抓图，不受 z-order/遮挡影响。
    返回 PIL.Image 或 None。"""
    try:
        import ctypes
        from ctypes import wintypes
        import numpy as np
        from PIL import Image
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32

        hwnd_client = user32.GetDC(hwnd)
        # 创建内存 DC 和位图
        hdc_screen = user32.GetDC(0)
        hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
        hbmp = gdi32.CreateCompatibleBitmap(hdc_screen, w, h)
        gdi32.SelectObject(hdc_mem, hbmp)

        # PW_RENDERFULLCONTENT = 0x2，支持硬件加速窗口（微信4.x用DirectComposition）
        PW_RENDERFULLCONTENT = 0x2
        result = user32.PrintWindow(hwnd, hdc_mem, PW_RENDERFULLCONTENT)

        # 从位图取像素
        class BITMAPINFOHEADER(ctypes.Structure):
            _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                        ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                        ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                        ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                        ("biClrImportant", wintypes.DWORD)]
        class BITMAPINFO(ctypes.Structure):
            _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

        bi = BITMAPINFOHEADER()
        bi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bi.biWidth = w
        bi.biHeight = -h  # 自上而下
        bi.biPlanes = 1
        bi.biBitCount = 32
        bi.biCompression = 0  # BI_RGB
        buf = ctypes.create_string_buffer(w * h * 4)
        gdi32.GetDIBits(hdc_mem, hbmp, 0, h, buf, ctypes.byref(bi), 0)

        # 清理 GDI 资源
        gdi32.DeleteObject(hbmp)
        gdi32.DeleteDC(hdc_mem)
        user32.ReleaseDC(0, hdc_screen)
        user32.ReleaseDC(hwnd, hwnd_client)

        if not result:
            logger.info("[vision] PrintWindow 返回0，尝试ImageGrab兜底")
            return None

        arr = np.frombuffer(buf.raw, dtype=np.uint8).reshape((h, w, 4))
        # BGRA -> RGB
        arr = arr[:, :, [2, 1, 0]]
        img = Image.fromarray(arr, "RGB")

        # 校验：如果整张图平均色接近纯黑或纯白，说明抓失败了
        mean_val = arr.mean()
        if mean_val < 5 or mean_val > 250:
            logger.info("[vision] PrintWindow 抓到的图 mean=%.1f（疑似全黑/全白），回退ImageGrab", mean_val)
            return None
        logger.info("[vision] PrintWindow 成功 w=%d h=%d mean=%.1f", w, h, mean_val)
        return img
    except Exception as e:
        logger.info("[vision] PrintWindow 异常: %s", e)
        return None


class WechatVisionMonitor:
    def __init__(self) -> None:
        self._running = False
        self._cache: OrderedDict = OrderedDict()
        self._cache_size = 500
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start_monitoring(self, interval_seconds: int = 30) -> None:
        """后台线程定时截图→OCR→预处理→增量分析。"""
        self._stop_event.clear()
        self._running = True

        def _loop():
            while not self._stop_event.is_set():
                try:
                    img = self.capture_wechat_window()
                    if img:
                        txt = self.ocr_image(img)
                        if txt:
                            self.incremental_analysis([txt])
                except Exception as e:
                    logger.debug("monitor循环异常: %s", e)
                self._stop_event.wait(interval_seconds)

        self._thread = threading.Thread(target=_loop, daemon=True)
        self._thread.start()

    def stop_monitoring(self) -> None:
        self._running = False
        self._stop_event.set()

    def is_running(self) -> bool:
        return self._running

    def capture_wechat_window(self) -> bytes | None:
        """截取微信窗口画面（优先PrintWindow不依赖遮挡，回退ImageGrab），返回PNG bytes。"""
        found = _find_wechat_window()
        if not found:
            return None
        hwnd, x, y, w, h = found
        if w <= 10 or h <= 10:
            return None

        # 方案1：PrintWindow 直接从窗口 DC 抓，不受遮挡影响
        img = _grab_via_printwindow(hwnd, w, h)

        # 方案2：回退到 ImageGrab（临时把微信提到前台再截）
        if img is None:
            try:
                import ctypes
                from ctypes import wintypes
                user32 = ctypes.windll.user32
                user32.SetForegroundWindow(hwnd)
                time.sleep(0.25)  # 等窗口重绘
                from PIL import ImageGrab
                img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
                logger.info("[vision] ImageGrab兜底成功 %dx%d", w, h)
            except Exception as e:
                logger.info("[vision] ImageGrab兜底失败: %s", e)
                return None

        try:
            import io
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return buf.getvalue()
        except Exception as e:
            logger.debug("PNG编码失败: %s", e)
            return None

    def ocr_image(self, image: bytes) -> str:
        """调用项目已有 services/ocr_service.py（RapidOCR），不消耗云端 token。

        注意：services.ocr_service 顶层只有 OCRService 类（无模块级 ocr_image 函数），
        其 recognize_image() 接收图片路径而非 bytes；本方法先把 PNG bytes 落到临时
        文件再识别，识别后立即清理临时文件。OCR 不可用/异常时返回空串（不炸监控线程）。
        """
        if not image:
            return ""
        import os as _os
        import tempfile
        tmp_path = None
        try:
            # 优先复用 services.collectors.vision 的 OCR 单例（RapidOCR 模型已加载过）
            try:
                from services.collectors.vision import get_ocr
                ocr = get_ocr()
            except Exception:
                from services.ocr_service import OCRService
                ocr = OCRService()
            fd, tmp_path = tempfile.mkstemp(suffix="_wechat_ocr.png")
            try:
                with _os.fdopen(fd, "wb") as f:
                    f.write(image)
            except Exception:
                tmp_path = None
                raise
            result = ocr.recognize_image(tmp_path) or {}
            return result.get("text", "") or ""
        except Exception as e:
            logger.debug("OCR 识别失败: %s", e)
            return ""
        finally:
            if tmp_path:
                try:
                    _os.unlink(tmp_path)
                except OSError:
                    pass

    def local_rule_first(self, message: str) -> dict | None:
        if not message:
            return None
        if message.strip() in _SIMPLE_PATTERNS:
            return {"scene": "simple", "reply_hint": "简单回应即可", "need_cloud": False}
        return None

    def preprocess_with_l1(self, ocr_result: str) -> dict:
        return {"keywords": ocr_result.split()[:5], "complexity": "medium",
                "summary": ocr_result[:50]}

    def dedupe_key(self, content: str) -> str:
        return hashlib.md5(content.encode("utf-8")).hexdigest()

    def incremental_analysis(self, new_messages: list) -> list:
        out = []
        for m in new_messages:
            k = self.dedupe_key(str(m))
            if k in self._cache:
                continue
            self._cache[k] = True
            out.append(m)
        if len(self._cache) > self._cache_size:
            self._cache.popitem(last=False)
        return out

    def batch_analysis(self, messages: list, batch_size: int = 10) -> list:
        return [messages[i:i+batch_size] for i in range(0, len(messages), batch_size)]

    def availability_check(self) -> dict:
        geo = _find_wechat_window()
        if geo:
            return {"available": True, "reason": "微信窗口已找到"}
        return {"available": False, "reason": "未找到微信窗口，请确保微信已打开"}

    def import_chats(self) -> list:
        img = self.capture_wechat_window()
        if not img:
            return []
        txt = self.ocr_image(img)
        return [{"type": "ocr", "text": txt}] if txt else []


class TokenSaver:
    LAYERS = ["本地OCR", "L1预处理", "增量分析", "批量处理", "本地规则优先"]

    def estimate_savings(self, raw_chars: int) -> dict:
        return {"raw_chars": raw_chars, "estimated_saved": int(raw_chars * 0.75),
                "ratio": "75%", "layers": self.LAYERS}


# ===== B类扩展：视觉读取其他方式 =====
class WechatVisionExtra:
    def availability_check(self) -> dict:
        return {"available": False, "reason": "需要UI Automation或截图权限"}
    def record_screen(self, seconds=30): return b""
    def read_ui_automation_tree(self): return {}
    def read_narrator_text(self): return ""
    def grab_notifications(self): return []
    def read_cef_debug(self, port=9222): return {}
    def magnify_and_ocr(self, region): return ""
    def import_chats(self) -> list:
        return self.grab_notifications()

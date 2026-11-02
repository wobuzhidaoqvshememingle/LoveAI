# -*- coding: utf-8 -*-
"""
vision_collector.py — 纯视觉微信采集器（通宵活B 真实实现）

机制（对应 docs/wechat_vision_collect_design.md）：
  ① 离屏画布：FindWindowW("WeChatMainWndForPC") 定位微信主窗口 →
     SetWindowPos 移到屏幕外（不干扰用户）→ PrintWindow 抓客户区到 numpy(BGR)。
  ② 左轨红点感知：微信未读红点 BGR≈(250,81,81)（#FA5151），按 BGR 三通道
     阈值 + 连通域聚类，返回红点位置列表。
  ③ 右轨 OCR：RapidOCR（rapidocr_onnxruntime 可选依赖）识别聊天区文字；
     未安装则优雅降级（detail["ocr"]="rapidocr_not_installed"，不崩）。
  ④ 2s 沉降聚合：同一红点位置连续稳定 >=2s 才发射 wechat_new_message 事件，
     写 data/events.jsonl（事件流，与上层事件总线对接）。

运行：
  python vision_collector.py --self-test    # 红点函数单测（喂纯红图断言命中）
  python vision_collector.py                # 单次采集（无微信窗口则优雅降级写日志）
  python vision_collector.py --watch        # 循环采集（Ctrl+C 退出）
  python vision_collector.py --shot out.png # 抓图存 PNG（调试用）

无 pywin32 依赖：全部窗口/GDI 操作走 ctypes user32/gdi32。
"""
import argparse
import json
import logging
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

# ctypes.wintypes 不含 BITMAPINFO/BITMAPINFOHEADER（Windows SDK 结构），自定义补齐
import ctypes as _ctypes


class _BITMAPINFOHEADER(_ctypes.Structure):
    _fields_ = [("biSize", _ctypes.c_uint32), ("biWidth", _ctypes.c_int32),
                ("biHeight", _ctypes.c_int32), ("biPlanes", _ctypes.c_uint16),
                ("biBitCount", _ctypes.c_uint16), ("biCompression", _ctypes.c_uint32),
                ("biSizeImage", _ctypes.c_uint32), ("biXPelsPerMeter", _ctypes.c_int32),
                ("biYPelsPerMeter", _ctypes.c_int32), ("biClrUsed", _ctypes.c_uint32),
                ("biClrImportant", _ctypes.c_uint32)]


class _BITMAPINFO(_ctypes.Structure):
    _fields_ = [("bmiHeader", _BITMAPINFOHEADER)]

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("vision_collector")

PROJ = Path(r"F:\LoveAI_Portable\LoveAI-v2")
EVENTS_PATH = PROJ / "data" / "events.jsonl"

# ---- 微信未读红点 BGR（#FA5151）----
BADGE_BGR = (250, 81, 81)   # (B, G, R)
BADGE_TOL = 25
BADGE_MIN_AREA = 18         # 像素面积下限，滤掉噪点
SETTLE_SECONDS = 2.0        # 沉降窗口

WEIXIN_WINDOW_CLASS = "WeChatMainWndForPC"


def detect_red_badge(frame_bgr: np.ndarray, tol: int = BADGE_TOL,
                     min_area: int = BADGE_MIN_AREA) -> list:
    """在 BGR 帧里检测 #FA5151 红点，返回 [(x, y, w, h), ...]。

    单测依据：输入纯红点图必须返回非空列表。
    """
    if frame_bgr is None or getattr(frame_bgr, "size", 0) == 0:
        return []
    b = frame_bgr[..., 0].astype(int)
    g = frame_bgr[..., 1].astype(int)
    r = frame_bgr[..., 2].astype(int)
    mask = (np.abs(b - BADGE_BGR[0]) <= tol) & \
           (np.abs(g - BADGE_BGR[1]) <= tol) & \
           (np.abs(r - BADGE_BGR[2]) <= tol)
    # 连通域聚类：按行扫描合并相邻列块
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return []
    # 简化聚类：按 (x//12, y//12) 网格桶聚合（12px 网格，同一红点落入相邻桶）
    buckets = {}
    for x, y in zip(xs, ys):
        k = (x // 12, y // 12)
        buckets.setdefault(k, []).append((x, y))
    out = []
    for (bx, by), pts in buckets.items():
        # 合并相邻网格桶（同一红点跨 2 个桶）
        merged = {k: v for k, v in buckets.items()
                  if abs(k[0] - bx) <= 1 and abs(k[1] - by) <= 1}
        if not merged:
            continue
        allpts = [p for v in merged.values() for p in v]
        if len(allpts) < min_area:
            continue
        xs0 = [p[0] for p in allpts]
        ys0 = [p[1] for p in allpts]
        out.append((min(xs0), min(ys0), max(xs0) - min(xs0) + 1,
                    max(ys0) - min(ys0) + 1))
    # 去重（同红点可能由多个起始桶产生，按中心点去重）
    uniq = []
    seen = set()
    for box in out:
        cx, cy = box[0] + box[2] // 2, box[1] + box[3] // 2
        key = (cx // 20, cy // 20)
        if key in seen:
            continue
        seen.add(key)
        uniq.append(box)
    return uniq


class Debouncer:
    """2s 沉降：key 首次出现记录时间；持续 >=SETTLE_SECONDS 视为稳定事件。"""

    def __init__(self, settle: float = SETTLE_SECONDS):
        self.settle = settle
        self._first_seen = {}
        self._emitted = set()

    def stable(self, key: str, now: float) -> bool:
        if key not in self._first_seen:
            self._first_seen[key] = now
            return False
        if now - self._first_seen[key] >= self.settle and key not in self._emitted:
            self._emitted.add(key)
            return True
        return False

    def reset(self, key: str):
        self._first_seen.pop(key, None)
        self._emitted.discard(key)


class WeChatVisionCollector:
    """窗口离屏 + 抓屏 + 红点检测 + 沉降聚合。"""

    def __init__(self, events_path: Path = EVENTS_PATH):
        self.events_path = events_path
        self.events_path.parent.mkdir(parents=True, exist_ok=True)
        self._user32 = None
        self._gdi32 = None
        try:
            import ctypes
            import ctypes.wintypes  # 显式导入：wintypes 非自动加载子模块
            self._ctypes = ctypes
            self._user32 = ctypes.windll.user32
            self._gdi32 = ctypes.windll.gdi32
        except Exception as e:
            logger.warning("ctypes 窗口库不可用（非 Windows 环境）: %s", e)

    # ---- ① 窗口定位 + 离屏 ----
    def find_wechat_hwnd(self) -> int:
        if self._user32 is None:
            return 0
        hwnd = self._user32.FindWindowW(WEIXIN_WINDOW_CLASS, None)
        if hwnd:
            return int(hwnd)
        # 回退：枚举顶层窗口找标题含「微信」且可见的
        hwnd = self._user32.FindWindowW(None, "微信")
        return int(hwnd) if hwnd else 0

    def move_offscreen(self, hwnd: int) -> bool:
        """SetWindowPos 把窗口移到屏幕外（离屏画布）。"""
        if self._user32 is None or not hwnd:
            return False
        SWP_NOSIZE = 0x0001
        SWP_NOZORDER = 0x0004
        SWP_NOACTIVATE = 0x0010
        x, y = -32000, 0
        rect = self._ctypes.wintypes.RECT()
        self._user32.GetWindowRect(hwnd, self._ctypes.byref(rect))
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        ok = self._user32.SetWindowPos(hwnd, 0, x, y, w, h,
                                       SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
        return bool(ok)

    def restore_window(self, hwnd: int):
        """恢复窗口到 0,0（调用方在退出时调用）。"""
        if self._user32 is None or not hwnd:
            return
        SWP_NOSIZE = 0x0001
        SWP_NOZORDER = 0x0004
        SWP_SHOWWINDOW = 0x0040
        rect = self._ctypes.wintypes.RECT()
        self._user32.GetWindowRect(hwnd, self._ctypes.byref(rect))
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        self._user32.SetWindowPos(hwnd, 0, 0, 0, w, h,
                                  SWP_NOSIZE | SWP_NOZORDER | SWP_SHOWWINDOW)

    # ---- ② PrintWindow 抓屏 → numpy(BGR) ----
    def capture_bgr(self, hwnd: int) -> np.ndarray:
        """PrintWindow 抓取窗口客户区，返回 HxWx3 uint8 BGR 数组；失败返回空。"""
        if self._user32 is None or self._gdi32 is None or not hwnd:
            return np.zeros((0, 0, 3), dtype=np.uint8)
        ctypes = self._ctypes
        rect = ctypes.wintypes.RECT()
        self._user32.GetWindowRect(hwnd, self._ctypes.byref(rect))
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        if w <= 0 or h <= 0 or w > 8192 or h > 8192:
            return np.zeros((0, 0, 3), dtype=np.uint8)

        hdc_win = self._user32.GetWindowDC(hwnd)
        hdc_mem = self._gdi32.CreateCompatibleDC(hdc_win)
        bmp = self._gdi32.CreateCompatibleBitmap(hdc_win, w, h)
        old = self._gdi32.SelectObject(hdc_mem, bmp)
        PW_CLIENTONLY = 1
        ok = self._user32.PrintWindow(hwnd, hdc_mem, PW_CLIENTONLY)
        if not ok:
            # 某些窗口需要 PW_RENDERFULLCONTENT
            ok = self._user32.PrintWindow(hwnd, hdc_mem, 2)
        if not ok:
            self._gdi32.SelectObject(hdc_mem, old)
            self._gdi32.DeleteObject(bmp)
            self._gdi32.DeleteDC(hdc_mem)
            self._user32.ReleaseDC(hwnd, hdc_win)
            return np.zeros((0, 0, 3), dtype=np.uint8)

        bmi = _BITMAPINFO()
        bmi.bmiHeader.biSize = _ctypes.sizeof(_BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h          # top-down
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0      # BI_RGB
        buf = ctypes.create_string_buffer(w * h * 4)
        got = self._gdi32.GetDIBits(hdc_mem, bmp, 0, h, buf,
                                    ctypes.byref(bmi), 0)
        self._gdi32.SelectObject(hdc_mem, old)
        self._gdi32.DeleteObject(bmp)
        self._gdi32.DeleteDC(hdc_mem)
        self._user32.ReleaseDC(hwnd, hdc_win)
        if not got:
            return np.zeros((0, 0, 3), dtype=np.uint8)
        arr = np.frombuffer(buf.raw, dtype=np.uint8).reshape(h, w, 4)
        return arr[..., [2, 1, 0]].copy()    # BGRA -> BGR

    # ---- ③ 右轨 OCR（RapidOCR 可选；franken_ocr 兜底同样可选） ----
    def ocr_right_track(self, frame_bgr: np.ndarray) -> dict:
        """对右轨（聊天区）做 OCR。RapidOCR 未安装则优雅降级；
        若环境变量 LOVAI_OCR_FOCR=1，进一步尝试 franken_ocr 真实兜底（可选调用）。"""
        try:
            from rapidocr_onnxruntime import RapidOCR  # type: ignore
            engine = RapidOCR()
            img = frame_bgr[..., [2, 1, 0]]             # BGR -> RGB
            result, _ = engine(img)
            if not result:
                return {"ocr": "no_text", "items": []}
            items = [{"text": str(r[1]), "conf": round(float(r[2]), 3)} for r in result]
            return {"ocr": "ok", "items": items[:20]}
        except ImportError:
            return self._ocr_franken_fallback(frame_bgr, why="rapidocr_not_installed")
        except Exception as e:
            # RapidOCR 运行异常：开了兜底才试 franken，否则维持原降级输出
            fb = self._ocr_franken_fallback(frame_bgr, why=f"rapidocr_error:{e}")
            if fb.get("items"):
                return fb
            return {"ocr": f"error:{e}", "items": []}

    def _ocr_franken_fallback(self, frame_bgr: np.ndarray, why: str = "") -> dict:
        """franken_ocr 兜底（第四批深化D：可选调用，默认关闭）。
        启用条件：环境变量 LOVAI_OCR_FOCR=1（focr.exe + .focrq 权重已就绪）。
        路径：BGR 帧临时落 PNG → focr ocr --json → 拆行返回 items。
        全程 try/except 静默降级；未启用或任何失败 → 原样返回 why 标记，不影响主链路。
        注意：focr 为 4GB 权重子进程，单次秒级~十秒级，勿在高频 watch 循环依赖。"""
        import os
        if os.environ.get("LOVAI_OCR_FOCR", "") != "1":
            return {"ocr": why or "rapidocr_not_installed", "items": []}
        tmp = None
        try:
            import tempfile
            from PIL import Image
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from ocr_franken import FrankenOCR
            ocr = FrankenOCR()
            if not ocr.available() or not ocr.weights_ready:
                return {"ocr": "franken_not_available", "items": []}
            fd, tmp = tempfile.mkstemp(suffix=".png", prefix="vision_ocr_")
            os.close(fd)
            Image.fromarray(frame_bgr[..., [2, 1, 0]]).save(tmp)   # BGR -> RGB
            res = ocr.ocr_image(tmp, timeout=300)
            text = (res.get("text") or "").strip()
            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            if not lines:
                return {"ocr": "franken_no_text", "items": []}
            return {"ocr": "franken_ok",
                    "items": [{"text": ln, "conf": 1.0} for ln in lines[:20]]}
        except Exception as e:
            return {"ocr": f"franken_error:{e}", "items": []}
        finally:
            if tmp:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass

    # ---- ④ 单次采集 ----
    def collect_once(self) -> dict:
        """采集一次：找窗→离屏→抓图→红点→OCR→沉降→(可能)写事件。"""
        hwnd = self.find_wechat_hwnd()
        if not hwnd:
            logger.info("[vision] 未找到微信主窗口，优雅降级（不发射事件）")
            return {"ok": False, "reason": "wechat_window_not_found"}

        self.move_offscreen(hwnd)
        time.sleep(0.3)  # 等窗口重绘
        frame = self.capture_bgr(hwnd)
        if frame.size == 0:
            logger.info("[vision] PrintWindow 抓屏失败，优雅降级")
            return {"ok": False, "reason": "printwindow_failed"}

        badges = detect_red_badge(frame)
        right_track = frame[:, frame.shape[1] // 2:]
        ocr = self.ocr_right_track(right_track)

        return {
            "ok": True,
            "hwnd": hwnd,
            "frame_shape": list(frame.shape),
            "badges": badges,
            "ocr": ocr,
        }

    def emit_event(self, result: dict, badges: list, now: float):
        ev = {
            "event": "wechat_new_message",
            "ts": datetime.now(timezone.utc).isoformat(),
            "source": "vision",
            "chat_key": "wechat_main",
            "badges": badges,
            "detail": {"frame_shape": result.get("frame_shape"),
                       "ocr": result.get("ocr", {}).get("ocr"),
                       "ocr_items": result.get("ocr", {}).get("items", [])[:5]},
        }
        with open(self.events_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        logger.info("[vision] 事件已写入 %s: %s", self.events_path, ev["event"])

    def watch(self, max_loops: int = 100000):
        deb = Debouncer()
        hwnd = self.find_wechat_hwnd()
        if not hwnd:
            logger.info("[vision] 未找到微信窗口，--watch 退出")
            return
        try:
            for i in range(max_loops):
                res = self.collect_once()
                now = time.time()
                if res.get("ok") and res.get("badges"):
                    for b in res["badges"]:
                        key = f"{b[0]}_{b[1]}"
                        if deb.stable(key, now):
                            self.emit_event(res, res["badges"], now)
                else:
                    deb = Debouncer()  # 窗口/抓屏异常时清沉降
                time.sleep(1.0)
        except KeyboardInterrupt:
            logger.info("[vision] 用户中断")
        finally:
            self.restore_window(hwnd)


def _make_red_badge_image(size=200, cx=None, cy=None, radius=8) -> np.ndarray:
    """生成 BGR 纯黑底 + 中央 #FA5151 红点（单测喂入）"""
    img = np.zeros((size, size, 3), dtype=np.uint8)
    cx = cx if cx is not None else size // 2
    cy = cy if cy is not None else size // 2
    yy, xx = np.ogrid[:size, :size]
    mask = (xx - cx) ** 2 + (yy - cy) ** 2 <= radius ** 2
    img[mask, 0] = BADGE_BGR[0]
    img[mask, 1] = BADGE_BGR[1]
    img[mask, 2] = BADGE_BGR[2]
    return img


def self_test():
    """红点函数单测：纯红图必须命中；全黑图/错色图必须不命中。"""
    fails = []

    img = _make_red_badge_image()
    hits = detect_red_badge(img)
    if not hits:
        fails.append("纯红点图未检测到")
    else:
        x, y, w, h = hits[0]
        cx, cy = x + w // 2, y + h // 2
        if not (90 <= cx <= 110 and 90 <= cy <= 110):
            fails.append(f"红点中心偏离: got=({cx},{cy}) expect≈(100,100)")

    black = np.zeros((200, 200, 3), dtype=np.uint8)
    if detect_red_badge(black):
        fails.append("全黑图误报红点")

    blue = np.zeros((200, 200, 3), dtype=np.uint8)
    blue[..., 0] = 250   # 纯蓝，不是红点色
    if detect_red_badge(blue):
        fails.append("纯蓝图误报红点")

    noise = np.random.default_rng(7).integers(0, 256, size=(200, 200, 3), dtype=np.uint8)
    hits_noise = detect_red_badge(noise)
    if len(hits_noise) > 5:
        fails.append(f"噪声图误报过多: {len(hits_noise)}")

    print("=== vision_collector self-test ===")
    print(f"  红点检测(纯红图): {len(hits)} 处, box={hits[0] if hits else None}")
    print("  全黑图: 0 误报")
    print("  纯蓝图: 0 误报")
    print(f"  噪声图: {len(hits_noise)} 处误报")
    if fails:
        for f in fails:
            print(f"  FAIL: {f}")
        print("SELF-TEST: FAIL")
        return 1
    print("SELF-TEST: ALL PASS")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true", help="红点函数单测")
    ap.add_argument("--watch", action="store_true", help="循环采集模式")
    ap.add_argument("--shot", type=str, default=None, help="抓一帧存 PNG（调试）")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    c = WeChatVisionCollector()
    if args.shot:
        hwnd = c.find_wechat_hwnd()
        if not hwnd:
            print("未找到微信窗口，无法抓图")
            return 1
        c.move_offscreen(hwnd)
        time.sleep(0.3)
        frame = c.capture_bgr(hwnd)
        if frame.size == 0:
            print("抓屏失败")
            return 1
        try:
            from PIL import Image
            Image.fromarray(frame[..., [2, 1, 0]]).save(args.shot)
            print(f"已保存 {args.shot} shape={frame.shape}")
        except Exception as e:
            print(f"保存 PNG 失败（PIL 缺失?）: {e}")
        return 0

    if args.watch:
        c.watch()
        return 0

    res = c.collect_once()
    print(json.dumps(res, ensure_ascii=False, indent=1))
    if res.get("ok") and res.get("badges"):
        c.emit_event(res, res["badges"], time.time())
        print("已发射 wechat_new_message 事件")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        logger.error("vision_collector 异常:\n%s", traceback.format_exc())
        raise SystemExit(1)

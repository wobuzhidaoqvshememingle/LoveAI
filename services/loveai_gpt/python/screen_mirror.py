#!/usr/bin/env python
# screen_mirror.py - 本地屏幕镜像服务（录屏式，跟 OBS 同原理）
# 全屏捕获到内存缓冲区，不针对任何特定窗口句柄
import argparse
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ScreenMirror:
    """全屏录屏式捕获，提供 get_last_frame() 接口"""

    def __init__(self, interval=0.2):
        self.interval = interval  # 200ms 一帧
        self._frame = None
        self._running = False
        self._lock = threading.Lock()
        self._n_frames = 0
        self._t0 = time.time()

    def start(self):
        self._running = True
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        import mss
        import mss.tools
        from PIL import Image
        with mss.mss() as sct:
            monitor = sct.monitors[1]  # 主屏
            while self._running:
                t1 = time.time()
                raw = sct.grab(monitor)
                img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
                with self._lock:
                    self._frame = img
                    self._n_frames += 1
                # 保持节奏
                dt = time.time() - t1
                sleep = max(0.001, self.interval - dt)
                time.sleep(sleep)

    def get_last_frame(self):
        with self._lock:
            return self._frame.copy() if self._frame else None

    def stats(self):
        elapsed = time.time() - self._t0
        fps = self._n_frames / elapsed if elapsed > 0 else 0
        w, h = (0, 0)
        with self._lock:
            if self._frame:
                w, h = self._frame.size
        return {"fps": round(fps, 1), "w": w, "h": h, "frames": self._n_frames}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=10, help="跑多少秒退出")
    args = ap.parse_args()
    sm = ScreenMirror(interval=0.2)
    sm.start()
    print(f"[screen_mirror] 启动录屏服务（全屏，不针对任何窗口）", flush=True)
    t0 = time.time()
    while time.time() - t0 < args.seconds:
        s = sm.stats()
        frame = sm.get_last_frame()
        mem_kb = frame.size[0] * frame.size[1] * 3 // 1024 if frame else 0
        print(f"[screen_mirror] FPS={s['fps']} frame={s['w']}x{s['h']} mem={mem_kb}KB", flush=True)
        time.sleep(1)
    sm._running = False
    print("[screen_mirror] 退出", flush=True)


if __name__ == "__main__":
    main()

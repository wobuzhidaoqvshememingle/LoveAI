#!/usr/bin/env python
# rdp_server.py - 本地远程桌面服务端（mss 捕获屏幕，shared_memory 传帧）
# 跟 ToDesk/向日葵同性质：服务端+客户端+本地传输
import argparse
import io
import time
from multiprocessing import shared_memory
import numpy as np

W, H = 1920, 1080
CHANNEL = "LOVEAI_RDP"


def server_loop(fps_target=5):
    import mss
    from PIL import Image
    # 共享内存：存放 JPEG 字节（压缩后小，传输快）
    # 用 shared_memory 创建一块 2MB 缓冲区
    SHM_BYTES = 2 * 1024 * 1024
    shm = shared_memory.SharedMemory(create=True, size=SHM_BYTES, name=CHANNEL)
    print(f"[rdp_server] 共享内存已创建: {CHANNEL} ({SHM_BYTES} bytes)", flush=True)
    t0 = time.time()
    n = 0
    with mss.mss() as sct:
        mon = sct.monitors[1]
        while True:
            t1 = time.time()
            raw = sct.grab(mon)
            img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=60)
            data = buf.getvalue()
            # 前4字节写长度，后面写JPEG
            import struct
            header = struct.pack("<I", len(data))
            shm.buf[0:4] = header
            shm.buf[4:4 + len(data)] = data
            n += 1
            dt = time.time() - t1
            sleep = max(0.001, 1.0 / fps_target - dt)
            time.sleep(sleep)
            if n % 30 == 0:
                elapsed = time.time() - t0
                print(f"[rdp_server] {n} frames in {elapsed:.1f}s = {n/elapsed:.1f} FPS", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=int, default=5)
    args = ap.parse_args()
    print(f"[rdp_server] 启动（本地 loopback，不联网）", flush=True)
    server_loop(args.fps)


if __name__ == "__main__":
    main()

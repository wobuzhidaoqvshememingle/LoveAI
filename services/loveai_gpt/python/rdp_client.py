#!/usr/bin/env python
# rdp_client.py - LoveAI Remote View 客户端窗口
# 从共享内存读帧显示，窗口句柄保留给 PrintWindow
import argparse
import io
import struct
import time
import tkinter as tk
from multiprocessing import shared_memory
from PIL import Image, ImageTk

CHANNEL = "LOVEAI_RDP"


def client_loop():
    shm = shared_memory.SharedMemory(name=CHANNEL, create=False)
    print(f"[rdp_client] 已连接共享内存 {CHANNEL}", flush=True)
    root = tk.Tk()
    root.title("LoveAI Remote View")
    root.geometry("480x270")
    lbl = tk.Label(root)
    lbl.pack(fill=tk.BOTH, expand=True)
    hwnd = root.winfo_id()
    print(f"[rdp_client] 窗口句柄 hwnd={hwnd}", flush=True)
    n = [0]

    def tick():
        try:
            header = bytes(shm.buf[0:4])
            (length,) = struct.unpack("<I", header)
            if length <= 0 or length > 2 * 1024 * 1024:
                root.after(200, tick); return
            data = bytes(shm.buf[4:4 + length])
            img = Image.open(io.BytesIO(data))
            img = img.resize((480, 270))
            tkimg = ImageTk.PhotoImage(img)
            lbl.config(image=tkimg)
            lbl.image = tkimg
            n[0] += 1
            if n[0] % 30 == 0:
                print(f"[rdp_client] 收到第 {n[0]} 帧", flush=True)
        except Exception as e:
            print(f"[rdp_client] tick 异常: {e}", flush=True)
        root.after(200, tick)

    root.after(100, tick)
    root.mainloop()


def main():
    print("[rdp_client] 启动 LoveAI Remote View", flush=True)
    client_loop()


if __name__ == "__main__":
    main()

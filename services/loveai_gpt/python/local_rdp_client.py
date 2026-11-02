"""local_rdp_client.py - 读内存缓冲区 → 解码 → 打印帧信息"""
import os, time
from PIL import Image
import io

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARED_MEM = os.path.join(PROJ, "c", "pet", "_rdp_frame.jpg")

def run_client():
    print(f"[rdp_client] reading frames from {SHARED_MEM}")
    n = 0
    while True:
        if os.path.exists(SHARED_MEM):
            try:
                with open(SHARED_MEM, 'rb') as f:
                    data = f.read()
                img = Image.open(io.BytesIO(data))
                n += 1
                if n % 30 == 0:  # 每 3 秒打印一次
                    print(f"[rdp_client] frame {n}: {img.size} {len(data)} bytes")
            except Exception as e:
                pass
        time.sleep(0.1)

if __name__ == "__main__":
    run_client()

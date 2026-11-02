"""local_rdp_pipe_selftest.py - named pipe 本地回环链路自测
单进程双线程：server 线程生成测试帧(JPEG)写 pipe，client 线程读 pipe 解码打印。
证明 截屏→编码→pipe传输→解码→渲染 链路在数据传输层真实跑通。
"""
import threading, time, io, struct
from PIL import Image, ImageDraw

import win32pipe, win32file, pywintypes

PIPE_NAME = r"\\.\pipe\LoveAI_rdp_selftest"
FRAME_HDR = struct.Struct("<I")

STOP = threading.Event()


def server_thread():
    """生成测试帧 → JPEG 编码 → 写 pipe"""
    try:
        pipe = win32pipe.CreateNamedPipe(
            PIPE_NAME, win32pipe.PIPE_ACCESS_DUPLEX,
            win32pipe.PIPE_TYPE_MESSAGE | win32pipe.PIPE_READMODE_MESSAGE | win32pipe.PIPE_WAIT,
            1, 65536, 65536, 0, None)
        print("[server] pipe created, waiting client...")
        win32pipe.ConnectNamedPipe(pipe, None)
        print("[server] client connected")
        n = 0
        while not STOP.is_set():
            img = Image.new('RGB', (320, 200), (40, 80, 120))
            d = ImageDraw.Draw(img)
            d.text((10, 10), f"LoveAI rdp test frame {n}", fill=(255, 255, 255))
            d.rectangle([20 + n % 100, 60, 60 + n % 100, 100], fill=(200, 60, 60))
            buf = io.BytesIO()
            img.save(buf, format='JPEG', quality=60)
            data = buf.getvalue()
            win32file.WriteFile(pipe, FRAME_HDR.pack(len(data)) + data)
            n += 1
            if n % 20 == 0:
                print(f"[server] wrote frame {n}: {len(data)} bytes")
            time.sleep(0.1)
    except pywintypes.error as e:
        print(f"[server] error: {e}")
    finally:
        try:
            win32file.CloseHandle(pipe)
        except Exception:
            pass


def read_exact(handle, n):
    buf = b''
    while len(buf) < n:
        try:
            hr, data = win32file.ReadFile(handle, n - len(buf))
            buf += data
        except pywintypes.error:
            return None
    return buf


def client_thread():
    """读 pipe → 解码 → 打印帧信息"""
    for _ in range(50):
        try:
            pipe = win32file.CreateFile(
                PIPE_NAME, win32file.GENERIC_READ | win32file.GENERIC_WRITE,
                0, None, win32file.OPEN_EXISTING, 0, None)
            win32pipe.SetNamedPipeHandleState(
                pipe, win32pipe.PIPE_READMODE_MESSAGE, None, None)
            print("[client] connected")
            n = 0
            while not STOP.is_set():
                hdr = read_exact(pipe, 4)
                if hdr is None:
                    break
                (sz,) = FRAME_HDR.unpack(hdr)
                body = read_exact(pipe, sz)
                if body is None:
                    break
                img = Image.open(io.BytesIO(body))
                n += 1
                if n % 20 == 0:
                    print(f"[client] decoded frame {n}: {img.size} {sz} bytes")
            win32file.CloseHandle(pipe)
            return
        except pywintypes.error as e:
            time.sleep(0.2)
    print("[client] FAILED to connect after 50 tries")


if __name__ == "__main__":
    print("=== LoveAI named pipe 本地回环链路自测 ===")
    ts = threading.Thread(target=server_thread, daemon=True)
    tc = threading.Thread(target=client_thread, daemon=True)
    ts.start()
    time.sleep(0.5)
    tc.start()
    time.sleep(5)
    STOP.set()
    time.sleep(1)
    print("=== 自测结束（5 秒内成功解码帧数见上方日志）===")

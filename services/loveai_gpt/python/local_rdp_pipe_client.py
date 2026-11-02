"""local_rdp_pipe_client.py - named pipe 版本地远程桌面客户端
读 named pipe（\\.\pipe\LoveAI_rdp）→ 解码 → 打印帧信息
对应 UU/向日葵 远程桌面完整流程的 传输→解码→渲染 三段。
"""
import win32pipe, win32file, pywintypes
from PIL import Image
import io, time, struct

PIPE_NAME = r"\\.\pipe\LoveAI_rdp"
FRAME_HDR = struct.Struct("<I")


def read_exact(handle, n):
    buf = b''
    while len(buf) < n:
        try:
            hr, data = win32file.ReadFile(handle, n - len(buf))
            buf += data
        except pywintypes.error:
            return None
    return buf


def run_client():
    print(f"[pipe_client] connecting to {PIPE_NAME}")
    frame_no = 0
    while True:
        try:
            pipe = win32file.CreateFile(
                PIPE_NAME, win32file.GENERIC_READ | win32file.GENERIC_WRITE,
                0, None, win32file.OPEN_EXISTING, 0, None)
            win32pipe.SetNamedPipeHandleState(
                pipe, win32pipe.PIPE_READMODE_MESSAGE, None, None)
            print("[pipe_client] connected")
            while True:
                hdr = read_exact(pipe, 4)
                if hdr is None:
                    break
                (n,) = FRAME_HDR.unpack(hdr)
                body = read_exact(pipe, n)
                if body is None:
                    break
                img = Image.open(io.BytesIO(body))
                frame_no += 1
                if frame_no % 10 == 0:
                    print(f"[pipe_client] frame {frame_no}: {img.size} {n} bytes")
                time.sleep(0.01)
        except pywintypes.error as e:
            print(f"[pipe_client] error: {e}, retrying in 1s")
            time.sleep(1)


if __name__ == "__main__":
    run_client()

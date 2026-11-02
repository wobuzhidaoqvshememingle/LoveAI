"""local_rdp_pipe_server.py - named pipe 版本地远程桌面服务端
截屏微信窗口 → MJPEG 压缩 → 写 named pipe（\\.\pipe\LoveAI_rdp）
对应 UU/向日葵 远程桌面完整流程的 截屏→编码→传输 三段。
"""
import win32gui, win32ui, win32con, win32pipe, win32file, pywintypes
from PIL import Image
import io, os, time, struct

PIPE_NAME = r"\\.\pipe\LoveAI_rdp"
FRAME_HDR = struct.Struct("<I")  # 4字节长度头


def find_wechat():
    return win32gui.FindWindow("WeChatMainWndForPC", None)


def capture_window(hwnd):
    rect = win32gui.GetWindowRect(hwnd)
    w, h = rect[2] - rect[0], rect[3] - rect[1]
    if w <= 0 or h <= 0:
        return None
    hwnd_dc = win32gui.GetWindowDC(hwnd)
    mfc_dc = win32ui.CreateDCFromHandle(hwnd_dc)
    save_dc = mfc_dc.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap()
    bmp.CreateCompatibleBitmap(mfc_dc, w, h)
    save_dc.SelectObject(bmp)
    save_dc.BitBlt((0, 0), (w, h), mfc_dc, (0, 0), win32con.SRCCOPY)
    bmpinfo = bmp.GetInfo()
    bmpstr = bmp.GetBitmapBits(True)
    img = Image.frombuffer('RGB', (bmpinfo['bmWidth'], bmpinfo['bmHeight']),
                           bmpstr, 'raw', 'BGRX', 0, 1)
    win32gui.DeleteObject(bmp.GetHandle())
    save_dc.DeleteDC()
    mfc_dc.DeleteDC()
    win32gui.ReleaseDC(hwnd, hwnd_dc)
    return img


def jpeg_encode(img, quality=60):
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=quality)
    return buf.getvalue()


def serve_frames():
    """创建 named pipe，持续写帧。无客户端连接时阻塞等待（超时后继续）。"""
    print(f"[pipe_server] listening on {PIPE_NAME}")
    frame_no = 0
    while True:
        try:
            pipe = win32pipe.CreateNamedPipe(
                PIPE_NAME, win32pipe.PIPE_ACCESS_DUPLEX,
                win32pipe.PIPE_TYPE_MESSAGE | win32pipe.PIPE_READMODE_MESSAGE | win32pipe.PIPE_WAIT,
                1, 65536, 65536, 0, None)
            print("[pipe_server] waiting for client...")
            win32pipe.ConnectNamedPipe(pipe, None)
            print("[pipe_server] client connected")
            while True:
                hwnd = find_wechat()
                if hwnd:
                    img = capture_window(hwnd)
                    if img:
                        data = jpeg_encode(img)
                        hdr = FRAME_HDR.pack(len(data))
                        win32file.WriteFile(pipe, hdr + data)
                        frame_no += 1
                        if frame_no % 100 == 0:
                            print(f"[pipe_server] frame {frame_no}: {len(data)} bytes")
                time.sleep(0.1)
        except pywintypes.error as e:
            print(f"[pipe_server] connection error: {e}")
            try:
                win32file.CloseHandle(pipe)
            except Exception:
                pass
            time.sleep(1)


if __name__ == "__main__":
    serve_frames()

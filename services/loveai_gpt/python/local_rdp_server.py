"""local_rdp_server.py - 截屏微信窗口 → MJPEG 压缩 → 写内存缓冲区"""
import win32gui, win32ui, win32con
from PIL import Image
import io, time, os

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARED_MEM = os.path.join(PROJ, "c", "pet", "_rdp_frame.jpg")

def find_wechat():
    return win32gui.FindWindow("WeChatMainWndForPC", None)

def capture_wechat():
    hwnd = find_wechat()
    if not hwnd:
        return None
    rect = win32gui.GetWindowRect(hwnd)
    w, h = rect[2]-rect[0], rect[3]-rect[1]

    hwnd_dc = win32gui.GetWindowDC(hwnd)
    mfc_dc = win32ui.CreateDCFromHandle(hwnd_dc)
    save_dc = mfc_dc.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap()
    bmp.CreateCompatibleBitmap(mfc_dc, w, h)
    save_dc.SelectObject(bmp)
    save_dc.BitBlt((0,0), (w,h), mfc_dc, (0,0), win32con.SRCCOPY)

    bmpinfo = bmp.GetInfo()
    bmpstr = bmp.GetBitmapBits(True)
    img = Image.frombuffer('RGB', (bmpinfo['bmWidth'], bmpinfo['bmHeight']), bmpstr, 'raw', 'BGRX', 0, 1)

    win32gui.DeleteObject(bmp.GetHandle())
    save_dc.DeleteDC()
    mfc_dc.DeleteDC()
    win32gui.ReleaseDC(hwnd, hwnd_dc)

    return img

def run_server():
    print(f"[rdp_server] writing frames to {SHARED_MEM}")
    while True:
        img = capture_wechat()
        if img:
            buf = io.BytesIO()
            img.save(buf, format='JPEG', quality=60)
            with open(SHARED_MEM, 'wb') as f:
                f.write(buf.getvalue())
        time.sleep(0.1)  # 10 FPS

if __name__ == "__main__":
    run_server()

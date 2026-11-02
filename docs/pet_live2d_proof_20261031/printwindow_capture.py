import ctypes, ctypes.wintypes
from PIL import Image

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
HWND = 28052124

r = ctypes.wintypes.RECT()
user32.GetWindowRect(HWND, ctypes.byref(r))
w, h = r.right - r.left, r.bottom - r.top
print("window rect:", r.left, r.top, w, h)

hdc_wnd = user32.GetWindowDC(HWND)
hdc_mem = gdi32.CreateCompatibleDC(hdc_wnd)
hbm = gdi32.CreateCompatibleBitmap(hdc_wnd, w, h)
gdi32.SelectObject(hdc_mem, hbm)
result = user32.PrintWindow(HWND, hdc_mem, 2)
print("PrintWindow result:", result)

# 用 GetDIBits 取像素
class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32), ("biHeight", ctypes.c_int32),
                ("biPlanes", ctypes.c_uint16), ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32), ("biYPelsPerMeter", ctypes.c_int32),
                ("biClrUsed", ctypes.c_uint32), ("biClrImportant", ctypes.c_uint32)]
bmi = BITMAPINFOHEADER()
bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
bmi.biWidth = w
bmi.biHeight = -h  # 顶向下
bmi.biPlanes = 1
bmi.biBitCount = 32
bmi.biCompression = 0  # BI_RGB
buf = ctypes.create_string_buffer(w * h * 4)
lines = gdi32.GetDIBits(hdc_mem, hbm, 0, h, buf, ctypes.byref(bmi), 0)
print("GetDIBits lines:", lines)
if lines:
    img = Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1)
    img.save(r"F:\LoveAI_Portable\LoveAI-v2\docs\pet_live2d_proof_20261031\pet_printwindow.png")
    print("saved", img.size)
gdi32.DeleteObject(hbm)
gdi32.DeleteDC(hdc_mem)
user32.ReleaseDC(HWND, hdc_wnd)
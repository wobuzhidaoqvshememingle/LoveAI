import ctypes, ctypes.wintypes
from PIL import ImageGrab

user32 = ctypes.windll.user32
HWND = 28052124
# 从 GetWindowRect 拿真实桌宠窗口 rect
r = ctypes.wintypes.RECT()
user32.GetWindowRect(HWND, ctypes.byref(r))
print("GetWindowRect:", r.left, r.top, r.right, r.bottom)
# 用 PrintWindow 尝试捕获窗口自身内容（含透明窗口）
img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom))
img.save(r"F:\LoveAI_Portable\LoveAI-v2\docs\pet_live2d_proof_20261031\pet_window_capture.png")
print("saved", img.size)
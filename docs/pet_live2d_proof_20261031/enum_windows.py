import ctypes, json, ctypes.wintypes
user32 = ctypes.windll.user32

def get_title(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value

def get_pid(hwnd):
    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value

def get_rect(hwnd):
    r = ctypes.wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return (r.left, r.top, r.right - r.left, r.bottom - r.top)

out = []
@ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
def cb(hwnd, lparam):
    if not user32.IsWindowVisible(hwnd): return True
    t = get_title(hwnd)
    if 'LoveAI' in t or 'loveai' in t.lower():
        out.append({"hwnd": hwnd, "title": t, "pid": get_pid(hwnd), "rect": get_rect(hwnd)})
    return True

user32.EnumWindows(cb, 0)
print(json.dumps(out, ensure_ascii=False))
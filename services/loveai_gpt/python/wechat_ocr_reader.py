#!/usr/bin/env python
# wechat_ocr_reader.py - 从 RDP 客户端窗口用 PrintWindow 抓帧，扫红点+OCR
# 原理：服务端把桌面传到我们自己的客户端窗口，AI 用 PrintWindow 读那个窗口
# 不碰微信窗口句柄、不 UIA 枚举、不 Hook、不注入
import argparse
import ctypes
import struct
import json
import sys
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "services" / "loveai_gpt" / "python"))

CONFIG_PATH = ROOT / "config.json"
EVENT_LOG = ROOT / "services" / "loveai_gpt" / "python" / "events.log.jsonl"

RED_DOT = (250, 81, 81)
RED_TOL = 40

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32


def find_window(name_substr):
    """找窗口句柄（按标题子串）"""
    hwnds = []
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, lp):
        length = user32.GetWindowTextLengthW(hwnd)
        if length:
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if name_substr in buf.value:
                hwnds.append(hwnd)
        return True
    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return hwnds[0] if hwnds else None


def print_window(hwnd):
    """PrintWindow 把窗口内容抓成 PIL Image"""
    import PIL.Image
    import PIL.ImageWin
    # 取窗口尺寸
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w = rect.right - rect.left
    h = rect.bottom - rect.top
    if w <= 0 or h <= 0:
        return None
    hdc = user32.GetDC(hwnd)
    hdc_mem = gdi32.CreateCompatibleDC(hdc)
    hbmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(hdc_mem, hbmp)
    PW_RENDERFULLCONTENT = 0x2
    ok = user32.PrintWindow(hwnd, hdc_mem, PW_RENDERFULLCONTENT)
    # 从 HBITMAP 转 PIL
    bmpinfo = gdi32.GetObjectW(hbmp, 80, None)
    # 简化：用 ImageWin 抓取
    try:
        img = PIL.ImageWin.Image(hdc_mem, (0, 0, w, h))
        img = img.copy()
    except Exception:
        img = None
    gdi32.DeleteObject(hbmp)
    gdi32.DeleteDC(hdc_mem)
    user32.ReleaseDC(hwnd, hdc)
    return img


def load_config():
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_config(cfg):
    CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def emit_event(event_type, payload):
    entry = {"event": event_type, "payload": payload, "ts": int(time.time())}
    EVENT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(EVENT_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"[event_bus] {json.dumps(entry, ensure_ascii=False)}", flush=True)


def has_red_dot(img, region):
    x, y, w, h = region
    crop = img.crop((x, y, x + w, y + h))
    px = crop.load()
    found = 0
    for yy in range(0, h, 2):
        for xx in range(0, w, 2):
            r, g, b = px[xx, yy][:3]
            if (abs(r - RED_DOT[0]) < RED_TOL and
                abs(g - RED_DOT[1]) < RED_TOL and
                abs(b - RED_DOT[2]) < RED_TOL):
                found += 1
                if found >= 5:
                    return True
    return False


def ocr_first_row(img, region):
    try:
        import pytesseract
        x, y, w, h = region
        crop = img.crop((x, y, x + w, y + 80))
        text = pytesseract.image_to_string(crop, lang="chi_sim+eng")
        return text.strip().replace("\n", " ")[:30]
    except Exception as e:
        print(f"[ocr_reader] OCR 失败: {e}", flush=True)
        return ""


def calibrate():
    print("请在客户端窗口画面里框选微信显示的位置（x y w h）：")
    try:
        line = input("x y w h: ").strip()
        parts = [int(p) for p in line.split()]
        if len(parts) != 4:
            print("格式错误", flush=True); return
        cfg = load_config()
        cfg["wechat_region"] = {"x": parts[0], "y": parts[1], "w": parts[2], "h": parts[3]}
        save_config(cfg)
        print(f"已保存 region={parts}", flush=True)
    except Exception as e:
        print(f"输入错误: {e}", flush=True)


def listen():
    cfg = load_config()
    region = cfg.get("wechat_region")
    if not region:
        print("[ocr_reader] 未配置 region，请先 --calibrate", flush=True); return
    hwnd = find_window("LoveAI Remote View")
    if not hwnd:
        print("[ocr_reader] 未找到 RDP 客户端窗口（先跑 rdp_client.py）", flush=True); return
    print(f"[ocr_reader] 客户端窗口 hwnd={hwnd}，开始 PrintWindow 抓帧", flush=True)
    last_sig = None
    while True:
        try:
            frame = print_window(hwnd)
            if frame is None:
                time.sleep(0.5); continue
            print("[ocr_reader] PrintWindow 拿到帧成功", flush=True)
            hit = has_red_dot(frame, (region["x"], region["y"], region["w"], region["h"]))
            print(f"[ocr_reader] 扫到红点={'Y' if hit else 'N'}", flush=True)
            if hit:
                sig = f"{region['x']}_{region['y']}"
                if sig != last_sig:
                    preview = ocr_first_row(frame, (region["x"], region["y"], region["w"], region["h"]))
                    print(f"[ocr_reader] OCR 识别={preview}", flush=True)
                    emit_event("wechat_new_message", {
                        "sender": preview[:15] or "未知",
                        "preview": preview,
                        "source": "rdp_client_printwindow",
                    })
                    last_sig = sig
            else:
                last_sig = None
        except Exception as e:
            print(f"[ocr_reader] tick 异常（静默重试）: {e}", flush=True)
        time.sleep(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--calibrate", action="store_true")
    args = ap.parse_args()
    if args.calibrate:
        calibrate(); return
    cfg = load_config()
    if not cfg.get("enable_safe_wechat_listener", False):
        print("[ocr_reader] 开关关闭（config.json: enable_safe_wechat_listener=true）", flush=True); return
    listen()


if __name__ == "__main__":
    main()

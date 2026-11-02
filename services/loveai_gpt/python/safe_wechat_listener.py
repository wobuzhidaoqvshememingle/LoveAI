#!/usr/bin/env python
# safe_wechat_listener.py - 截屏+OCR 微信新消息监听（零封号风险）
# 原理：只截屏微信窗口区域 + 扫红色像素 + OCR 识别会话行
# 安全红线：不注入DLL、不Hook、不读写微信内存、不UIA枚举微信控件、不自动回复
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config.json"
EVENT_LOG = ROOT / "services" / "loveai_gpt" / "python" / "events.log.jsonl"

# 微信未读红点色值（#FA5151 ≈ RGB(250,81,81)）
RED_DOT = (250, 81, 81)
RED_TOL = 40  # 颜色容差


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
    """在 region=(x,y,w,h) 内扫红色像素，命中返回 True"""
    try:
        from PIL import Image
        x, y, w, h = region
        crop = img.crop((x, y, x + w, y + h))
        px = crop.load()
        found = 0
        for yy in range(0, h, 2):
            for xx in range(0, w, 2):
                r, g, b = px[xx, yy][:3]
                if abs(r - RED_DOT[0]) < RED_TOL and abs(g - RED_DOT[1]) < RED_TOL and abs(b - RED_DOT[2]) < RED_TOL:
                    found += 1
                    if found >= 5:  # 5 个红点像素算命中
                        return True
        return False
    except Exception as e:
        print(f"[safe_listener] red_dot 异常: {e}", flush=True)
        return False


def ocr_first_row(img, region):
    """OCR 识别会话列表第一行（发送人+预览前20字）"""
    try:
        import pytesseract
        x, y, w, h = region
        crop = img.crop((x, y, x + w, y + 80))  # 第一行高度约80px
        text = pytesseract.image_to_string(crop, lang="chi_sim+eng")
        text = text.strip().replace("\n", " ")
        return text[:30] if text else ""
    except Exception as e:
        print(f"[safe_listener] OCR 失败: {e}", flush=True)
        return ""


def calibrate():
    """让用户输入微信窗口区域坐标"""
    print("请输入微信窗口在屏幕上的矩形区域（x y 宽 高）：")
    print("  提示：截图工具里鼠标移到微信窗口左上角看坐标，宽高目测")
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
        print("[safe_listener] 未配置 region，请先 --calibrate", flush=True); return
    print(f"[safe_listener] 启动截屏监听 region={region}（不碰微信进程）", flush=True)
    last_sig = None
    while True:
        try:
            import pyautogui
            img = pyautogui.screenshot()
            if has_red_dot(img, (region["x"], region["y"], region["w"], region["h"])):
                sig = f"{region['x']}_{region['y']}"
                if sig != last_sig:
                    print("[safe_listener] 检测到未读红点", flush=True)
                    preview = ocr_first_row(img, (region["x"], region["y"], region["w"], region["h"]))
                    print(f"[safe_listener] OCR 识别: {preview}", flush=True)
                    emit_event("wechat_new_message", {
                        "sender": preview[:15] or "未知",
                        "preview": preview,
                        "source": "screenshot_ocr",
                    })
                    last_sig = sig
            else:
                last_sig = None  # 红点消失，下次再检测
        except Exception as e:
            print(f"[safe_listener] tick 异常（静默重试）: {e}", flush=True)
        time.sleep(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--calibrate", action="store_true")
    args = ap.parse_args()
    if args.calibrate:
        calibrate(); return
    cfg = load_config()
    if not cfg.get("enable_safe_wechat_listener", False):
        print("[safe_listener] 开关关闭（config.json: enable_safe_wechat_listener=true）", flush=True); return
    listen()


if __name__ == "__main__":
    main()

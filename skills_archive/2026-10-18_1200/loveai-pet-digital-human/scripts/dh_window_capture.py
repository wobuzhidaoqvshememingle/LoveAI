#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
dh_window_capture.py — 能力③：桌宠「真会动」的机械证据（窗口探针 + 间隔抓帧 + 帧间像素差）

只读：找窗口、截图、算差值；不注入、不改任何文件。
（本文件为 2026-10-17 重建版：原 .py 的字节级原件在一次平台同步中被清掉且轨迹中无写入记录，
 按原 .ps1 的判据与退出码语义重写，行为等价、报告字段一致。）

用法（必须用装了 PIL/numpy 的解释器，本机＝LoveAI-v2 的 venv python）：
  "<venv>\\Scripts\\python.exe" dh_window_capture.py [--outdir DIR] [--frames 4] [--interval 1.5] [--title LoveAI] [--min-diff 8]

退出码：
  0 = 拿到证据；2 = 未发现运行中的桌宠窗口；4 = 截图/落盘失败
输出：
  <outdir>\\frame_1..N.png、<outdir>\\capability3_report.txt，stdout 打一行 JSON 摘要（不静默吞错）。
"""
import argparse
import ctypes
import json
import os
import sys
import time
from ctypes import wintypes

DEFAULT_TITLE = "LoveAI"


def die(msg, code, outdir=None):
    payload = {"ok": False, "error": msg, "exit_code": code}
    if outdir and os.path.isdir(outdir):
        try:
            with open(os.path.join(outdir, "FAILED.txt"), "w", encoding="utf-8", newline="") as g:
                g.write(msg + "\n")
        except OSError:
            pass
    print(json.dumps(payload, ensure_ascii=False))
    sys.exit(code)


def find_window(title_substr):
    """返回 (hwnd, title, pid, rect) —— 只认可见窗口；找不到返回 None。"""
    try:
        user32 = ctypes.windll.user32
    except AttributeError:
        die("not running on Windows (ctypes.windll.user32 unavailable)", 4)
    user32.SetProcessDPIAware()

    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _cb(hwnd, _lparam):
        try:
            if not user32.IsWindowVisible(hwnd):
                return True
            n = user32.GetWindowTextLengthW(hwnd)
            if n <= 0:
                return True
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            title = buf.value
            if title_substr.lower() in title.lower():
                pid = wintypes.DWORD(0)
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                rect = wintypes.RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(rect))
                found.append((hwnd, title, pid.value, (rect.left, rect.top, rect.right, rect.bottom)))
        except Exception:
            return True
        return True

    user32.EnumWindows(_cb, 0)
    if not found:
        return None
    # 精确标题（'LoveAI 桌宠'）优先，否则取面积最大的那个
    exact = [f for f in found if f[1].strip() == "LoveAI 桌宠"]
    if exact:
        return exact[0]
    return max(found, key=lambda f: (f[3][2] - f[3][0]) * (f[3][3] - f[3][1]))


def main():
    ap = argparse.ArgumentParser(description="桌宠会动证据：抓 N 帧 + 帧间像素差")
    ap.add_argument("--outdir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "evidence", "capability3"))
    ap.add_argument("--frames", type=int, default=4)
    ap.add_argument("--interval", type=float, default=1.5)
    ap.add_argument("--title", default=DEFAULT_TITLE)
    ap.add_argument("--min-diff", type=int, default=8, help="单通道差值超过该值即算该像素变化")
    args = ap.parse_args()

    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    try:
        from PIL import Image, ImageGrab
        import numpy as np
    except Exception as e:  # 依赖缺失要显式报错，不许静默
        die("missing dependency: %s（请用装了 PIL/numpy 的解释器，本机＝.venv-liveportrait\\Scripts\\python.exe）" % e, 4, outdir)

    win = find_window(args.title)
    if win is None:
        die("未发现运行中的桌宠窗口（标题含 %r）——请先确认桌宠在跑" % args.title, 2, outdir)

    hwnd, title, pid, (l, t, r, b) = win
    w, h = r - l, b - t
    if w <= 0 or h <= 0:
        die("窗口矩形无效: %s" % ((l, t, r, b),), 4, outdir)

    frames, paths = [], []
    for i in range(1, args.frames + 1):
        try:
            img = ImageGrab.grab(bbox=(l, t, r, b), all_screens=True).convert("RGB")
            p = os.path.join(outdir, "frame_%d.png" % i)
            img.save(p)
        except Exception as e:
            die("截图/落盘失败（第 %d 帧）: %s" % (i, e), 4, outdir)
        frames.append(img)
        paths.append(p)
        if i < args.frames:
            time.sleep(args.interval)

    diffs = []
    for a, bb in zip(frames, frames[1:]):
        d = np.abs(np.asarray(a, dtype=np.int16) - np.asarray(bb, dtype=np.int16)).max(axis=2)
        changed_pct = float((d > args.min_diff).sum()) / float(d.size) * 100.0
        diffs.append({"changed_pct": round(changed_pct, 3), "mean_abs": round(float(d.mean()), 3)})

    moving = all(x["changed_pct"] > 0 for x in diffs) and len(diffs) > 0
    report = {
        "ok": True,
        "hwnd": hwnd,
        "title": title,
        "pid": pid,
        "rect": {"left": l, "top": t, "width": w, "height": h},
        "frames": len(frames),
        "interval_sec": args.interval,
        "min_diff_threshold": args.min_diff,
        "diffs": diffs,
        "moving": bool(moving),
        "files": [os.path.basename(x) for x in paths],
    }
    lines = []
    lines.append("pid=%d hwnd=%d %r %dx%d @(%d,%d)" % (pid, hwnd, title, w, h, l, t))
    lines.append("frames=%d interval=%.1fs threshold=%d" % (len(frames), args.interval, args.min_diff))
    for i, d in enumerate(diffs, 1):
        lines.append("frame_%d -> frame_%d : changed_pct=%.3f%% mean_abs=%.3f" % (i, i + 1, d["changed_pct"], d["mean_abs"]))
    lines.append("moving=%s（判据：所有相邻帧对 changed_pct > 0）" % moving)
    with open(os.path.join(outdir, "capability3_report.txt"), "w", encoding="utf-8", newline="") as g:
        g.write("\r\n".join(lines) + "\r\n")

    print(json.dumps(report, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()

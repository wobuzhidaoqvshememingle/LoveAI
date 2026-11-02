# -*- coding: utf-8 -*-
"""
image_b_channel.py — 图像理解 B 通道（参数+形状+OCR→文字情报）
纯文字小模型不用视觉模型，靠 PIL/numpy 算参数+形状+必要时 OCR，把图转成结构化情报。
参考：全能助手 image-param.ps1 + shape-analyze.ps1（v2.1 局部对比自适应）
"""
from __future__ import annotations
import os, json, math
from typing import Optional
try:
    import numpy as np
    from PIL import Image
except ImportError:
    np = None
    Image = None

# ---- 阈值（对齐借鉴清单）----
EDGE_DETAIL_RICH = 30.0   # >30 细节丰富
EDGE_MEDIUM = 12.0        # >12 中等
SKIP_OCR_EDGE = 5.0       # 边缘密度<5 且留白>90% 跳过 OCR
SKIP_OCR_BLANK = 0.90
RED_DOT_ROUNDNESS = 0.75
RED_DOT_MAX_AREA = 0.01    # 红点面积<1%
CONTRAST_THRESHOLD = 15    # 局部对比阈值
GRID_MAX = 160             # 形状分析降采样网格
SAMPLE_STEP = 4            # 参数分析取样步长


def _luminance(r, g, b):
    return 0.299 * r + 0.587 * g + 0.114 * b


def analyze_params(img: "Image.Image") -> dict:
    """通道1：参数分析（零 AI 算力）"""
    w, h = img.size
    small = img.convert("RGB")
    arr = np.array(small)
    # 取样
    step = SAMPLE_STEP
    sub = arr[::step, ::step].astype(np.float32)
    lum = 0.299 * sub[..., 0] + 0.587 * sub[..., 1] + 0.114 * sub[..., 2]
    avg_lum = float(lum.mean())
    std_lum = float(lum.std())
    dark = float((lum < 85).mean())
    mid = float(((lum >= 85) & (lum <= 170)).mean())
    bright = float((lum > 170).mean())
    # 主色板（8级量化）
    q = (sub // 32) * 32
    keys, counts = np.unique(q.reshape(-1, 3), axis=0, return_counts=True)
    order = np.argsort(-counts)[:6]
    palette = []
    bg_key = keys[order[0]]
    bg_pct = counts[order[0]] / counts.sum()
    for i in order:
        r, g, b = keys[i]
        palette.append({"hex": f"#{int(r):02X}{int(g):02X}{int(b):02X}",
                        "pct": round(float(counts[i] / counts.sum()) * 100, 1)})
    # 边缘密度（Sobel 简化：相邻像素差均值）
    gray = lum
    dx = np.abs(np.diff(gray, axis=1)).mean() if gray.shape[1] > 1 else 0
    dy = np.abs(np.diff(gray, axis=0)).mean() if gray.shape[0] > 1 else 0
    edge = float((dx + dy) / 2)
    # 主体占比/留白率（与背景色距离）
    bg = np.array(bg_key, dtype=np.float32) + 16
    dist = np.sqrt(((sub - bg) ** 2).sum(axis=2))
    subject_pct = float((dist > 50).mean())
    blank_pct = float((dist < 25).mean())
    if edge > EDGE_DETAIL_RICH:
        edge_tag = "细节丰富"
    elif edge > EDGE_MEDIUM:
        edge_tag = "中等细节"
    else:
        edge_tag = "大色块简洁"
    return {
        "size": [w, h],
        "aspect": round(w / h, 3) if h else 0,
        "brightness": round(avg_lum, 1),
        "brightness_std": round(std_lum, 1),
        "hist": {"dark": round(dark * 100, 1), "mid": round(mid * 100, 1), "bright": round(bright * 100, 1)},
        "palette": palette,
        "edge_density": round(edge, 2),
        "edge_tag": edge_tag,
        "subject_pct": round(subject_pct * 100, 1),
        "blank_pct": round(blank_pct * 100, 1),
        "bg_hex": f"#{int(bg_key[0]):02X}{int(bg_key[1]):02X}{int(bg_key[2]):02X}",
    }


def analyze_shapes(img: "Image.Image") -> dict:
    """通道2：形状分析（局部对比二值化+BFS连通域）"""
    g = img.convert("L")
    w, h = g.size
    scale = max(w, h) / GRID_MAX
    gw = max(2, int(w / scale))
    gh = max(2, int(h / scale))
    small = g.resize((gw, gh))
    arr = np.array(small).astype(np.float32)
    mean_lum = float(arr.mean())
    # 16x16 块均值
    bw = max(1, gw // 16); bh = max(1, gh // 16)
    regions_found = []
    has_red_dot = False
    text_rows = []
    # 方向自适应：块均值局部对比
    try:
        from scipy.ndimage import uniform_filter
        block_mean = uniform_filter(arr, size=(bh, bw), mode="reflect")
    except Exception:
        # fallback: 简单 box blur
        block_mean = arr.copy()
    if mean_lum >= 128:
        fg_mask = arr < (block_mean - CONTRAST_THRESHOLD)
    else:
        fg_mask = arr > (block_mean + CONTRAST_THRESHOLD)
    fg_pct = float(fg_mask.mean())
    # BFS 连通域（简化版：用 scipy label）
    try:
        from scipy import ndimage
        lab, n = ndimage.label(fg_mask)
        for i in range(1, min(n + 1, 25)):
            ys, xs = np.where(lab == i)
            cnt = len(xs)
            if cnt < 3:
                continue
            x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
            rw = x1 - x0 + 1; rh = y1 - y0 + 1
            area_pct = cnt / (gw * gh)
            # 圆度近似（用外接矩形面积比）
            rect_area = rw * rh
            fill = cnt / rect_area
            # 红判定：颜色通道再算一次
            # 红点：RGB 中 R 远大于 G/B
            color = np.array(img.convert("RGB").resize((gw, gh)))
            mask = lab == i
            if mask.any():
                rs = color[mask, 0].mean()
                gs = color[mask, 1].mean()
                bs = color[mask, 2].mean()
                is_red = (rs > 150) and (rs - gs > 40) and (rs - bs > 40)
            else:
                is_red = False
            if is_red and area_pct < RED_DOT_MAX_AREA and fill > RED_DOT_ROUNDNESS * 0.7:
                has_red_dot = True
            # 文字行判定：y 高度小，x 宽度大
            if rh <= gh * 0.12 and rw >= 3:
                text_rows.append({
                    "y_norm": [round(y0 / gh, 2), round(y1 / gh, 2)],
                    "x_norm": [round(x0 / gw, 2), round(x1 / gw, 2)],
                    "w": rw, "h": rh,
                })
    except ImportError:
        pass
    return {
        "grid": [gw, gh],
        "fg_pct": round(fg_pct * 100, 2),
        "mode": "dark_on_light" if mean_lum >= 128 else "light_on_dark",
        "has_red_dot": has_red_dot,
        "text_rows_count": len(text_rows),
        "text_rows": text_rows[:10],
    }


def analyze_image(img) -> dict:
    """主接口：输入 PIL.Image 或路径，输出结构化情报 dict"""
    if isinstance(img, str):
        if not os.path.exists(img):
            return {"error": f"file not found: {img}"}
        img = Image.open(img)
    if np is None or Image is None:
        return {"error": "PIL/numpy not available"}
    params = analyze_params(img)
    shapes = analyze_shapes(img)
    # 要不要走 OCR？
    need_ocr = not (params["edge_density"] < SKIP_OCR_EDGE and
                     params["blank_pct"] / 100 > SKIP_OCR_BLANK)
    result = {**params, **shapes, "need_ocr": need_ocr,
              "text_roi": [r for r in shapes.get("text_rows", [])]}
    return _to_native(result)


def _to_native(o):
    if isinstance(o, dict):
        return {k: _to_native(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_to_native(v) for v in o]
    if hasattr(o, "item"):
        return o.item()
    return o


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("usage: python image_b_channel.py <image_path>")
        sys.exit(1)
    out = analyze_image(sys.argv[1])
    print(json.dumps(out, ensure_ascii=False, indent=2))

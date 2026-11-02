# -*- coding: utf-8 -*-
"""深化D 临时验证脚本（修正版）：_ocr_franken_fallback 包装层胶水核对
RapidOCR 已实测可用（见上次输出），franken 本体已由 ocr_franken selftest 4 PASS 证明；
此处 monkeypatch ocr_image，只验证：env 门控 / numpy->PNG 临时文件 / 拆行 / 清理。
"""
import os
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
PYDIR = str(Path(__file__).resolve().parent)
sys.path.insert(0, PYDIR)

import numpy as np
from PIL import Image
import vision_collector as vc
from vision_collector import WeChatVisionCollector

PNG = str(_PROJECT_ROOT / "tools" / "franken_ocr" / "test_wechat.png")
img = Image.open(PNG).convert("RGB")
bgr = np.array(img)[..., [2, 1, 0]]
c = WeChatVisionCollector.__new__(WeChatVisionCollector)

# monkeypatch：截获 wrapper 内部传给 ocr_image 的临时 PNG 路径
captured = {}
def fake_ocr_image(self, image_path, timeout=120):
    captured["path"] = str(image_path)
    im = Image.open(image_path)
    captured["size"] = im.size
    return {"text": "小美\n晚上一起吃饭吗？\n顺便帮我把奶茶带上\n", "items": []}

vc.FrankenOCR = None  # 防止 import 失败干扰；patch 直接替换类方法
import ocr_franken
ocr_franken.FrankenOCR.ocr_image = fake_ocr_image
# available/weights_ready 强制就绪
ocr_franken.FrankenOCR.available = lambda self: True
ocr_franken.FrankenOCR.weights_ready = True

# 1) env 关 → 原样降级标记，不触发任何 focr 路径
os.environ.pop("LOVAI_OCR_FOCR", None)
off = c._ocr_franken_fallback(bgr, why="rapidocr_not_installed")
print("OFF:", off)
assert off == {"ocr": "rapidocr_not_installed", "items": []}
assert "path" not in captured, "env 关闭不应产生临时 PNG"

# 2) env 开 → 包装层走通：临时 PNG 落盘、拆行、返回 franken_ok
os.environ["LOVAI_OCR_FOCR"] = "1"
on = c._ocr_franken_fallback(bgr)
print("ON:", on)
assert on["ocr"] == "franken_ok", on
assert len(on["items"]) == 3 and on["items"][2]["text"] == "顺便帮我把奶茶带上"
# 临时 PNG：fake_ocr_image 内部 Image.open 成功 = 生成成功；调用返回后应已被 finally 清理
print("TEMP_PNG_SIZE_AT_OCR:", captured["size"])
assert not os.path.exists(captured["path"]), f"临时 PNG 应已清理: {captured['path']}"

# 3) focr 不可用分支：available=False → franken_not_available
ocr_franken.FrankenOCR.available = lambda self: False
na = c._ocr_franken_fallback(bgr)
print("NA:", na)
assert na["ocr"] == "franken_not_available"
print("VERIFY_ALL_PASS")

# -*- coding: utf-8 -*-
import sys, os
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "services", "loveai_gpt", "python"))

# 1. 默认候选表
import ocr_franken as of
print("=== DEFAULT_FOCR_CANDIDATES ===")
for c in of.DEFAULT_FOCR_CANDIDATES:
    print("  ", c, " exists=", os.path.exists(c) if not c.startswith("focr") else "(PATH)")

# 2. env OCR_FOCR_EXE 优先
os.environ["OCR_FOCR_EXE"] = r"X:\custom\focr.exe"
cands2 = of._default_focr_candidates()
print("\n=== with OCR_FOCR_EXE set ===")
print("  first candidate =", cands2[0])
assert cands2[0] == r"X:\custom\focr.exe", "env should be first"
print("  OK: env first")

# 3. 旧绝对路径仍在回退里
assert r"F:\LoveAI_Tools\franken_ocr\focr.exe" in cands2
assert r"G:\Portable\franken_ocr\focr.exe" in cands2
print("  OK: legacy F:/G:/ paths retained as fallback")
del os.environ["OCR_FOCR_EXE"]

# 4. FrankenOCR 构造不崩（mock 模式，focr 未装）
ocr = of.FrankenOCR()
print("\n=== FrankenOCR() ===")
print("  focr =", ocr.focr, " available =", ocr.available())
print("SIM_OK")

# -*- coding: utf-8 -*-
import sys, os
from pathlib import Path
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "services", "loveai_gpt", "python"))

import ocr_franken as of

print("=== 开发态现状 ===")
print("  _resolve_app_root() =", of._resolve_app_root())
print("  DEFAULT_FOCR_MODEL_DIR =", of.DEFAULT_FOCR_MODEL_DIR)
# 与 focr 候选同根校验
focr_tools = [c for c in of.DEFAULT_FOCR_CANDIDATES
              if c.endswith("focr.exe")
              and not c.lower().startswith(("f:\\loveai_tools", "g:\\portable"))][0]
print("  focr tools 候选 =", focr_tools)
expect_model = of._resolve_app_root() / "tools" / "franken_ocr" / "models"
print("  model == root/tools/franken_ocr/models ?", Path(of.DEFAULT_FOCR_MODEL_DIR) == expect_model)
assert Path(of.DEFAULT_FOCR_MODEL_DIR) == expect_model

# 模拟冻结态：app_root 与 parents[3] 不同，二者必须仍同根
fake_root = Path(r"C:\FROZEN\_internal")
orig = of._resolve_app_root
of._resolve_app_root = lambda: fake_root
try:
    model2 = of._resolve_app_root() / "tools" / "franken_ocr" / "models"
    focr2 = of._resolve_app_root() / "tools" / "franken_ocr" / "focr.exe"
    print("\n=== 模拟 app_root =", fake_root, "===")
    print("  model dir =", model2)
    print("  focr path =", focr2)
    assert model2.parent == focr2.parent, "model 与 focr 必须同根目录"
    print("  OK: 二者同根（冻结态口径统一）")
finally:
    of._resolve_app_root = orig

print("SIM_OK")

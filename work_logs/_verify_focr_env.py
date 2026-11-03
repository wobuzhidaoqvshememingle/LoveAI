# -*- coding: utf-8 -*-
import sys, os, tempfile
from pathlib import Path
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "services", "loveai_gpt", "python"))
import ocr_franken as of

# 造一个"假"但真实存在的 focr.exe（tmp）
tmp = Path(tempfile.mkdtemp())
fake_env_exe = tmp / "focr.exe"
fake_env_exe.write_bytes(b"fake")
PATH_EXE = r"C:\from\path\focr.exe"

orig_which = of.shutil.which
orig_env = os.environ.pop("OCR_FOCR_EXE", None)

def make():
    return of.FrankenOCR.__new__(of.FrankenOCR)

try:
    # 1) env 设了真实假路径 + PATH 有 focr → 返回 env（env 最高优先）
    of.shutil.which = lambda name: PATH_EXE
    os.environ["OCR_FOCR_EXE"] = str(fake_env_exe)
    r1 = make()._find_focr()
    print("case1 env+PATH:", r1)
    assert r1 == str(fake_env_exe), "env 应优先于 PATH"

    # 2) 不设 env + PATH 有 focr → which 命中
    del os.environ["OCR_FOCR_EXE"]
    r2 = make()._find_focr()
    print("case2 no-env+PATH:", r2)
    assert r2 == PATH_EXE, "无 env 时应回退 which"

    # 3) 两者皆无 → 候选表（本机 tools focr 存在）
    of.shutil.which = lambda name: None
    r3 = make()._find_focr()
    print("case3 none:", r3)
    tools_cand = str(of._resolve_app_root() / "tools" / "franken_ocr" / "focr.exe")
    assert r3 == tools_cand, f"应回退候选表 tools: {r3}"
    print("  tools cand =", tools_cand, "exists =", Path(tools_cand).exists())

    print("ALL_OK")
finally:
    of.shutil.which = orig_which
    if orig_env is not None:
        os.environ["OCR_FOCR_EXE"] = orig_env
    else:
        os.environ.pop("OCR_FOCR_EXE", None)

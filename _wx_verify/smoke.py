# -*- coding: utf-8 -*-
import os, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, os.path.join(ROOT, ".venv", "Lib", "site-packages"))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
print("PY", sys.version.split()[0])
try:
    import PySide6
    print("PySide6", PySide6.__version__)
except Exception as e:
    print("PySide6 IMPORT FAIL:", type(e).__name__, e)
try:
    from app.signals import AppSignals
    print("AppSignals import OK")
except Exception as e:
    print("AppSignals IMPORT FAIL:", type(e).__name__, e)
try:
    from services.wechat_auto_importer import WechatAutoImporter
    print("WechatAutoImporter import OK")
except Exception as e:
    print("WechatAutoImporter IMPORT FAIL:", type(e).__name__, e)
try:
    from services.wechat_access_manager import register_all_methods, METHODS_40
    print("register_all_methods import OK, METHODS_40 catalog size =", len(METHODS_40))
except Exception as e:
    print("access_manager IMPORT FAIL:", type(e).__name__, e)

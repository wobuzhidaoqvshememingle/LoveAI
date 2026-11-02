# -*- coding: utf-8 -*-
"""通路6 验证脚本：真实复现 application.py 5.1b 装配，register_all_methods，逐个跑 availability_check。"""
import os, sys, traceback, json

ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, os.path.join(ROOT, ".venv", "Lib", "site-packages"))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

LINE = "=" * 70
def p(*a):
    print(*a)

p(LINE); p("通路6：wechat_auto_importer 多方法装配盘点"); p(LINE)

# ---------- Step1: 与 application.py 5.1b 完全一致地逐个构造服务 ----------
p("\n[Step1] 逐个真实构造 5.1b 的 10 个服务（与 application.py:600-625 同源）")
services = {}
constructors = [
    ("wechat_vision_monitor",      "services.wechat_vision_monitor", "WechatVisionMonitor", ()),
    ("wechat_cache_reader",        "services.wechat_cache_reader", "WechatCacheReader", ()),
    ("wechat_system_reader",       "services.wechat_system_reader", "WechatSystemReader", ()),
    ("wechat_config_parser",       "services.wechat_config_parser", "WechatConfigParser", ()),
    ("wechat_mobile_reader",       "services.wechat_mobile_reader", "WechatMobileReader", ()),
    ("wechat_advanced_reader",    "services.wechat_advanced_reader", "WechatAdvancedReader", ()),
    ("wechat_db_decryptor",        "tools.wechat_db_decryptor", "WechatDbDecryptor", ()),
    ("wechat_memory_dumper",       "tools.wechat_memory_dumper", "WechatMemoryDumper", ()),
]
import importlib
for key, modname, clsname, args in constructors:
    try:
        mod = importlib.import_module(modname)
        cls = getattr(mod, clsname)
        services[key] = cls(*args)
        p("  OK   %-28s <- %s.%s" % (key, modname, clsname))
    except Exception as e:
        p("  FAIL %-28s : %s: %s" % (key, type(e).__name__, e))

# auto_importer（注入真实 extractor/reader 模块，与 application.py 相同）
try:
    from services.wechat_auto_importer import WechatAutoImporter
    from services import wechat_db_reader as _rd
    from services import wechat_key_extractor as _ke
    ai = WechatAutoImporter(key_extractor=_ke, db_reader=_rd)
    services["wechat_auto_importer"] = ai
    p("  OK   %-28s <- WechatAutoImporter(extractor,reader)" % "wechat_auto_importer")
except Exception as e:
    p("  FAIL wechat_auto_importer: %s: %s" % (type(e).__name__, e))
    traceback.print_exc()
    sys.exit(2)

try:
    from services.wechat_access_manager import WechatAccessManager
    services["wechat_access_manager"] = WechatAccessManager()
    p("  OK   %-28s <- WechatAccessManager()" % "wechat_access_manager")
except Exception as e:
    p("  FAIL wechat_access_manager: %s: %s" % (type(e).__name__, e))

# ---------- Step2: register_all_methods 真实调用 ----------
p("\n[Step2] register_all_methods(auto_importer, services) 真实调用")
from services.wechat_access_manager import register_all_methods, METHODS_40
n = register_all_methods(services["wechat_auto_importer"], services)
p("  返回注册数 n = %d" % n)
p("  METHODS_40 目录总量 = %d（目录≠实际注册数）" % len(METHODS_40))
methods = services["wechat_auto_importer"]._methods
p("  auto_importer._methods 实际键数 = %d" % len(methods))
cats = {}
for mid, m in methods.items():
    cats.setdefault(m["category"], []).append(mid)
p("  分类分布: " + json.dumps({k: sorted(v) for k, v in sorted(cats.items())}, ensure_ascii=False))

# ---------- Step3: 逐个真实跑 availability_check ----------
p("\n[Step3] 逐个真实运行 availability_check()（已先读源码确认全部为只读检测，无副作用）")
available, unavailable, skipped = [], [], []
for mid in sorted(methods):
    m = methods[mid]
    inst = m["inst"]
    cat = m["category"]
    fn = getattr(inst, "availability_check", None)
    if fn is None:
        # 契约缺失：真实调用会在 auto_importer 内部走 except 分支
        p("  %-22s cat=%s 契约缺失: 实例无 availability_check() 方法（真实调用必 AttributeError）" % (mid, cat))
        unavailable.append((mid, cat, "contract_missing", type(inst).__name__))
        continue
    try:
        res = fn()
        if not isinstance(res, dict):
            unavailable.append((mid, cat, "bad_shape", "返回非dict: %r" % (res,)))
            p("  %-22s cat=%s 返回形状异常: %r" % (mid, cat, res))
            continue
        ok = bool(res.get("available"))
        reason = str(res.get("reason") or res.get("error") or "")[:120]
        line = "  %-22s cat=%s available=%s reason=%s" % (mid, cat, ok, reason)
        p(line)
        (available if ok else unavailable).append((mid, cat, "ok" if ok else reason, type(inst).__name__))
    except Exception as e:
        p("  %-22s cat=%s 调用异常: %s: %s" % (mid, cat, type(e).__name__, e))
        unavailable.append((mid, cat, "exc:%s" % type(e).__name__, type(inst).__name__))

# ---------- Step4: 汇总 ----------
p("\n[Step4] 汇总")
p("  注册总数 = %d" % len(methods))
p("  真实可用数 = %d : %s" % (len(available), [a[0] for a in available]))
p("  不可用数   = %d : %s" % (len(unavailable), [u[0] for u in unavailable]))
p("  跳过后     = %d : %s" % (len(skipped), [s[0] for s in skipped]))
p("\nDETAIL_UNAVAILABLE:")
for u in unavailable:
    p("   ", u)
p("\n[完成]")

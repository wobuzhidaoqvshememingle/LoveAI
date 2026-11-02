# -*- coding: utf-8 -*-
"""通路3 验证：WeChatRealtimeMonitor polling / watchdog start-stop 生命周期。
reader=None：polling 纯 sleep 增量（不读不写任何库）；watchdog 仅 os.path.getmtime。
"""
import os
import sys
import time
import glob
import importlib.util

MON = r"F:\LoveAI_Portable\LoveAI-v2\services\wechat_realtime_monitor.py"


def log(*a):
    print(*a, flush=True)


spec = importlib.util.spec_from_file_location("wrm", MON)
wrm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wrm)
M = wrm.WeChatRealtimeMonitor
log("import_ok module=services.wechat_realtime_monitor cls=" + M.__name__)

checks = []


def check(name, cond, detail=""):
    checks.append((name, bool(cond)))
    log("[{}] {} {}".format("PASS" if cond else "FAIL", name, detail))


# ---- 1. polling：reader=None，纯时间戳轮询 ----
m = M(reader=None, on_new_messages=None, event_bus=None)
check("ctor_polling", m is not None)
m.start(mode="polling", interval=1)
time.sleep(2.5)
check("polling_running_after_2.5s", m.is_running(), "mode=%s" % m.mode)
m.stop()
time.sleep(0.5)
check("polling_stopped_after_stop", not m.is_running())

# ---- 2. watchdog：空 watch_files ----
m2 = M(reader=None)
m2.start(mode="watchdog", interval=1, watch_files=[])
time.sleep(2.0)
check("watchdog_empty_running", m2.is_running(), "mode=%s" % m2.mode)
m2.stop()
time.sleep(0.3)
check("watchdog_empty_stopped", not m2.is_running())

# ---- 3. watchdog：E 盘消息库只读路径（仅 getmtime，不读内容不写） ----
cands = sorted(glob.glob(
    r"E:\xwechat_files\wxid_01ahr1ba97o722_90eb\db_storage\message\message_*.db"))
watch = cands[:1]
log("watch_file=" + (watch[0] if watch else "<none>"))
if watch:
    before_size = os.path.getsize(watch[0])
    m3 = M(reader=None)
    m3.start(mode="watchdog", interval=1, watch_files=watch)
    time.sleep(2.0)
    check("watchdog_rodb_running", m3.is_running())
    m3.stop()
    time.sleep(0.3)
    check("watchdog_rodb_stopped", not m3.is_running())
    after_size = os.path.getsize(watch[0])
    check("watchdog_rodb_untouched", before_size == after_size,
          "size_before=%d size_after=%d" % (before_size, after_size))
else:
    check("watchdog_rodb_running", False, "no db found")

failed = [n for n, c in checks if not c]
log("SUMMARY total=%d fail=%d failed=%s" % (len(checks), len(failed), failed))
log("DONE")

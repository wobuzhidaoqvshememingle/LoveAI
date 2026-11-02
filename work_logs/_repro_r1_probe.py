# -*- coding: utf-8 -*-
"""
Repro for F1a: application.py _run_startup_probe treats report["items"] as a dict
(calls .items()) but services/startup_probe.py builds items as a list of dicts.

This script replicates the exact logic from application.py around line 1259-1262
against a sample report that mimics the real startup_probe output, and prints:
  - BEFORE: the AttributeError swallowed by the outer try/except (bug)
  - AFTER : the corrected list iteration yielding concrete degraded/fail names
"""
import sys
import traceback

# --- sample report mimicking services/startup_probe.py:probe_all_services() output ---
report = {
    "summary": {
        "overall_status": "degraded",
        "ts": 1730000000.0,
        "ok": 4, "degraded": 1, "fail": 1,
        "core_fail_items": [],
    },
    "items": [
        {"name": "ollama",         "status": "ok",       "message": "ok"},
        {"name": "l3_api_key",     "status": "ok",       "message": "ok"},
        {"name": "free_router_sources", "status": "ok",  "message": "ok"},
        {"name": "sqlite_db",      "status": "ok",       "message": "ok"},
        {"name": "l1_onnx_model",  "status": "degraded", "message": "onnx not found, fallback"},
        {"name": "voice_deps",     "status": "ok",       "message": "ok"},
        {"name": "playwright",     "status": "fail",     "message": "browser not installed"},
    ],
}

overall = report.get("summary", {}).get("overall_status")
print("overall =", overall)

print("\n=== BEFORE (buggy logic from application.py:1259-1261) ===")
try:
    items = report.get("items") or report.get("services") or {}
    bad = [k for k, v in items.items()
           if isinstance(v, dict) and v.get("status") in ("degraded", "fail")]
    print("bad =", bad)
    print("[BUG] NO exception raised — items was actually a dict; repro not triggered.")
except Exception as e:
    print("!! Exception swallowed by outer try/except in _run_startup_probe:")
    traceback.print_exc()
    print(">> Result: _startup_probe_bad stays [] (status bar only shows '部分服务')")

print("\n=== AFTER (corrected list iteration) ===")
items = report.get("items") or report.get("services") or []
bad = []
for it in items:
    if isinstance(it, dict) and it.get("status") in ("degraded", "fail"):
        bad.append(it.get("name"))
print("bad =", bad)
expected = ["l1_onnx_model", "playwright"]
if bad == expected:
    print("[OK] degraded/fail names collected correctly:", "、".join(bad))
else:
    print("[FAIL] expected", expected, "got", bad)
    sys.exit(1)

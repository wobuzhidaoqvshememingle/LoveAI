# -*- coding: utf-8 -*-
"""
run_all_tests.py — 一次性跑5个算法模块的全部单元测试，输出汇总PASS。
用法: python run_all_tests.py
"""
import sys
import io
import unittest

TEST_MODULES = [
    "test_ioi_iod_detector",
    "test_four_color_signal_density",
    "test_no_contact_timer",
    "test_draft_killer",
    "test_reply_quality_scorer",
]

def main():
    total_passed = 0
    total_failed = 0
    total_errors = 0
    lines = []
    for mod in TEST_MODULES:
        # 每个模块单独跑，捕获结果
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromName(mod)
        stream = io.StringIO()
        runner = unittest.TextTestRunner(stream=stream, verbosity=0)
        result = runner.run(suite)
        n_run = result.testsRun
        n_fail = len(result.failures)
        n_err = len(result.errors)
        n_pass = n_run - n_fail - n_err
        total_passed += n_pass
        total_failed += n_fail
        total_errors += n_err
        status = "PASS" if (n_fail == 0 and n_err == 0) else "FAIL"
        line = f"{mod} ..... {status} ({n_run} tests: {n_pass} passed, {n_fail} failed, {n_err} errors)"
        print(line)
        lines.append(line)
        if result.failures:
            for t, tb in result.failures:
                print(f"  FAIL: {t}\n  {tb.splitlines()[-1] if tb else ''}")
        if result.errors:
            for t, tb in result.errors:
                print(f"  ERROR: {t}")
    print("-" * 70)
    grand = f"=== {total_passed} passed, {total_failed} failed, {total_errors} errors ==="
    if total_failed == 0 and total_errors == 0:
        grand = "=== All " + str(total_passed) + " tests PASS ==="
    print(grand)
    lines.append("-" * 70)
    lines.append(grand)
    return 0 if (total_failed == 0 and total_errors == 0) else 1

if __name__ == "__main__":
    sys.exit(main())

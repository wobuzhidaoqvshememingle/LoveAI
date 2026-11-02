"""
P1 需求 C38：多模型竞速调度器测试。
全部用 FakeGateway mock，不依赖真模型 / 真网关。

直接运行：
    & "F:\\LoveAI_Portable\\LoveAI-v2\\.venv\\Scripts\\python.exe" tests\\test_model_race.py
"""
from __future__ import annotations

import sys
import time
import os

# 让 tests 脚本能从工程根 import services.*
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.model_race import ModelRacer, get_model_racer  # noqa: E402


# --------------------------------------------------------------------------- #
# FakeGateway 们
# --------------------------------------------------------------------------- #
class FakeGatewayFastSlow:
    """local_fast (complexity=l1) 立即返回；其余 cloud 候选延迟 2 秒。"""

    def chat(self, system_prompt, user_prompt, complexity="auto",
             temperature=0.7, max_tokens=2000, **kw):
        if complexity == "l1":
            return "快回"
        time.sleep(2.0)
        return "慢回"


class FakeGatewayAllRaise:
    """所有候选一律抛异常。"""

    def chat(self, system_prompt, user_prompt, **kw):
        raise RuntimeError("boom from fake gateway")


class FakeGatewayAlwaysSlow:
    """所有候选都 sleep 30 秒（用于 timeout 测试）。"""

    def chat(self, system_prompt, user_prompt, **kw):
        time.sleep(30.0)
        return "never used"


# --------------------------------------------------------------------------- #
# 测试用例
# --------------------------------------------------------------------------- #
def test_fastest_wins():
    """用例 1：local_fast 立即返回，cloud 慢 2 秒 → 胜者必须是 local_fast，且总耗时 <1.5s。"""
    racer = ModelRacer(gateway=FakeGatewayFastSlow())
    t0 = time.monotonic()
    result = racer.race("sys", "hi", timeout=15.0)
    elapsed = time.monotonic() - t0

    assert result["winner"] == "local_fast", f"winner={result['winner']!r}, full={result}"
    assert result["text"] == "快回", f"text={result['text']!r}"
    assert result["elapsed_sec"] < 1.5, f"elapsed_sec={result['elapsed_sec']}"
    assert elapsed < 1.5, f"wall elapsed={elapsed}"
    # attempts 里至少要有 local_fast 这一条 ok=True
    names_ok = {a["name"]: a["ok"] for a in result["attempts"]}
    assert names_ok.get("local_fast") is True, f"attempts={result['attempts']}"
    print(f"[PASS] test_fastest_wins: winner={result['winner']}, "
          f"elapsed={result['elapsed_sec']:.3f}s, attempts={names_ok}")


def test_all_raise_returns_dict_no_throw():
    """用例 2：所有候选都抛异常 → 返回 dict，error 字段存在，不向外抛。"""
    racer = ModelRacer(gateway=FakeGatewayAllRaise())
    result = racer.race("sys", "hi", timeout=5.0)

    assert isinstance(result, dict), f"result is not dict: {type(result)}"
    assert "error" in result, f"no error field: {result}"
    assert result["winner"] is None, f"winner should be None: {result}"
    assert result["text"] == "", f"text should be empty: {result}"
    assert len(result["attempts"]) >= 1, f"attempts empty: {result}"
    for a in result["attempts"]:
        assert a["ok"] is False, f"attempt should be marked failed: {a}"
        assert "error" in a, f"attempt missing error: {a}"
    print(f"[PASS] test_all_raise_returns_dict_no_throw: error={result['error']!r}, "
          f"attempts={len(result['attempts'])}")


def test_timeout():
    """用例 3：候选 sleep 30s，timeout=1 → 1 秒左右返回，error 含 timeout。"""
    racer = ModelRacer(gateway=FakeGatewayAlwaysSlow())
    t0 = time.monotonic()
    result = racer.race("sys", "hi", timeout=1.0)
    wall = time.monotonic() - t0

    assert result["winner"] is None, f"winner should be None on timeout: {result}"
    assert "error" in result, f"no error field: {result}"
    assert "timeout" in result["error"].lower(), f"error doesn't mention timeout: {result['error']!r}"
    # 留一点宽松：理论上 ~1s，给 0.5s 余量
    assert wall < 2.5, f"wall clock too long: {wall:.3f}s"
    assert result["elapsed_sec"] < 2.5, f"elapsed_sec too long: {result['elapsed_sec']}"
    print(f"[PASS] test_timeout: wall={wall:.3f}s, elapsed_sec={result['elapsed_sec']}, "
          f"error={result['error']!r}")


def test_singleton_import():
    """用例 4：单例可导入、可调用。"""
    r1 = get_model_racer()
    r2 = get_model_racer()
    assert r1 is r2, "get_model_racer should return the same singleton"
    print("[PASS] test_singleton_import")


def test_race_simple_returns_text():
    """用例 5：race_simple 直接返回 winner 文本。"""
    racer = ModelRacer(gateway=FakeGatewayFastSlow())
    txt = racer.race_simple("在吗", timeout=15.0)
    assert txt == "快回", f"race_simple returned {txt!r}"
    print(f"[PASS] test_race_simple_returns_text: text={txt!r}")


# --------------------------------------------------------------------------- #
# 入口
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    tests = [
        test_fastest_wins,
        test_all_raise_returns_dict_no_throw,
        test_timeout,
        test_singleton_import,
        test_race_simple_returns_text,
    ]
    failed = 0
    for t in tests:
        try:
            t()
        except AssertionError as e:
            failed += 1
            print(f"[FAIL] {t.__name__}: {e}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"[ERROR] {t.__name__}: {type(e).__name__}: {e}")

    print("-" * 60)
    if failed == 0:
        print(f"ALL {len(tests)} TESTS PASSED")
        sys.exit(0)
    else:
        print(f"{failed}/{len(tests)} TESTS FAILED")
        sys.exit(1)

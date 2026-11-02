# -*- coding: utf-8 -*-
"""
P1-C37: services.tts_emotion 单元测试。

跑法（工程根目录下）：
    & "F:\\LoveAI_Portable\\LoveAI-v2\\.venv\\Scripts\\python.exe" tests\\test_tts_emotion.py

覆盖：
1. retreat(以退为进) 的 pitch 含负号（委屈=低音高）
2. tease(推拉型) 的 rate 含 "+"（调皮=快）
3. 未知 id 回退默认不崩
4. speak_sync("你好呀", "safe", out_path=临时目录) 不抛异常；
   若 edge-tts 真实网络不可用，允许 ok=False，但必须返回 dict 且含 ok 字段。
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

# 让脚本无论从哪里被调用都能 import services.*
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from services.tts_emotion import (  # noqa: E402
    TACTOR_VOICE_MAP,
    TTSEmotionService,
    get_tts_emotion_service,
)


def test_retreat_pitch_negative():
    """委屈 = 低音高：pitch 必须带负号。"""
    svc = TTSEmotionService()
    cfg = svc.get_voice_for_strategy("retreat")
    assert "pitch" in cfg, "返回必须含 pitch"
    assert cfg["pitch"].startswith("-"), (
        f"retreat pitch 应为负号（低音高），实际={cfg['pitch']!r}"
    )
    print(f"[PASS] retreat pitch = {cfg['pitch']!r} (tone={cfg['tone_name']})")


def test_tease_rate_positive():
    """调皮 = 快：rate 必须带 '+'。"""
    svc = TTSEmotionService()
    cfg = svc.get_voice_for_strategy("tease")
    assert "rate" in cfg, "返回必须含 rate"
    assert cfg["rate"].startswith("+"), (
        f"tease rate 应为 '+'（快），实际={cfg['rate']!r}"
    )
    print(f"[PASS] tease rate = {cfg['rate']!r} (tone={cfg['tone_name']}, voice={cfg['voice']})")


def test_unknown_strategy_fallback():
    """未知 id / 空 id / 非字符串 id → 回退默认，不崩。"""
    svc = TTSEmotionService()

    cfg1 = svc.get_voice_for_strategy("not_a_real_strategy_xyz")
    for key in ("voice", "rate", "pitch", "tone_name"):
        assert key in cfg1, f"回退结果必须含 {key}"

    cfg2 = svc.get_voice_for_strategy("")
    assert "voice" in cfg2

    cfg3 = svc.get_voice_for_strategy(None)  # type: ignore[arg-type]
    assert "voice" in cfg3

    print(f"[PASS] unknown id fallback: {cfg1}")


def test_safe_mapping_smoke():
    """顺手校验 safe → 温柔（rate 为负 = 稍慢）。"""
    svc = TTSEmotionService()
    cfg = svc.get_voice_for_strategy("safe")
    assert cfg["voice"] == "zh-CN-XiaoxiaoNeural"
    assert cfg["rate"].startswith("-"), f"safe rate 应为负（稍慢），实际={cfg['rate']!r}"
    print(f"[PASS] safe mapping: {cfg}")


def test_speak_sync_no_raise():
    """speak_sync 不抛异常；离线时允许 ok=False。"""
    svc = TTSEmotionService()

    with tempfile.TemporaryDirectory() as tmp:
        out_path = os.path.join(tmp, "emo_selftest.mp3")
        # 任何情况都不能抛
        result = svc.speak_sync("你好呀", "safe", out_path=out_path)

    assert isinstance(result, dict), f"speak_sync 必须返回 dict，实际={type(result)}"
    assert "ok" in result, f"返回必须含 ok 字段，实际 keys={list(result.keys())}"
    for key in ("out_path", "tone_name", "voice", "rate", "pitch"):
        assert key in result, f"返回必须含 {key}"

    if result["ok"]:
        assert result["out_path"], "ok=True 时 out_path 不能为空"
        print(f"[PASS] speak_sync 合成成功: {result['out_path']} "
              f"({result['tone_name']}, {result['voice']} {result['rate']} {result['pitch']})")
    else:
        # 离线/无网：允许失败，但要给出 error
        assert "error" in result, f"ok=False 时必须带 error，实际={result}"
        print(f"[PASS] speak_sync 离线降级（允许）: ok=False, error={result['error']!r}")


def test_singleton():
    """单例入口可 import、可调用。"""
    s1 = get_tts_emotion_service()
    s2 = get_tts_emotion_service()
    assert s1 is s2, "get_tts_emotion_service 必须返回同一个实例"
    print("[PASS] singleton 一致")


def test_map_table_keys():
    """映射表覆盖任务要求的全部战术 id。"""
    required = {"safe", "tease", "retreat", "push", "sincere", "pull_away", "mirror"}
    missing = required - set(TACTOR_VOICE_MAP.keys())
    assert not missing, f"TACTOR_VOICE_MAP 缺少战术 id: {missing}"
    print(f"[PASS] TACTOR_VOICE_MAP keys = {sorted(TACTOR_VOICE_MAP.keys())}")


def main():
    tests = [
        test_retreat_pitch_negative,
        test_tease_rate_positive,
        test_unknown_strategy_fallback,
        test_safe_mapping_smoke,
        test_speak_sync_no_raise,
        test_singleton,
        test_map_table_keys,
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
    total = len(tests)
    passed = total - failed
    print(f"测试结果: {passed}/{total} 通过, {failed} 失败")
    if failed:
        sys.exit(1)
    print("全部通过 ✅")


if __name__ == "__main__":
    main()

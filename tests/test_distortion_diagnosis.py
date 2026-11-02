# -*- coding: utf-8 -*-
"""DistortionDiagnoser 失真三层诊断单元测试（纯逻辑，无网络）。"""
import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from services.distortion_diagnosis import DistortionDiagnoser  # noqa: E402


def test_vague_words_hit_encoding_layer():
    d = DistortionDiagnoser()
    r = d.diagnose("这个你看着办吧，随便搞搞就行")
    assert r["layer"] == "encoding"
    assert r["repair_action"] == "补全"
    assert "确认" in r["suggested_fix"]
    assert r["matched_signals"]["vague"]


def test_tone_sarcasm_hit_decoding_layer():
    d = DistortionDiagnoser()
    r = d.diagnose("呵呵，可真是厉害呢。")
    assert r["layer"] == "decoding"
    assert r["repair_action"] == "换频道"
    assert "情绪" in r["suggested_fix"]


def test_context_gap_hit_channel_layer():
    d = DistortionDiagnoser()
    r = d.diagnose("把它改一下", context="")
    assert r["layer"] == "channel"
    assert r["repair_action"] == "传足上下文"
    assert r["matched_signals"]["channel_gap"] is True


def test_clear_message_no_distortion():
    d = DistortionDiagnoser()
    r = d.diagnose(
        "把 test_memory_gate.py 里 MIN_CONFIDENCE 从 0.3 调到 0.25",
        context="LoveAI v2 项目记忆闸门",
    )
    assert r["layer"] == "none"
    assert r["repair_action"] == "none"
    assert 0 <= r["confidence"] <= 1

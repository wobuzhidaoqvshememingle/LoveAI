"""
LoveAI v2.0 - C35 语音情绪融合诊断服务 测试

可直接运行（不依赖 pytest 也能跑）：
    python tests/test_voice_emotion.py
或 pytest：
    pytest tests/test_voice_emotion.py -v
"""
import os
import sys
import wave

# 让脚本在任意 cwd 下都能 import 到 services 包
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import numpy as np  # noqa: E402

from services.emotion_analyzer import EmotionAnalyzer  # noqa: E402
from services.voice_emotion import (  # noqa: E402
    VoiceEmotionService,
    get_voice_emotion_service,
)

SR = 16000  # 16kHz


# --------------------------------------------------------------------- #
# 测试桩与合成 WAV
# --------------------------------------------------------------------- #
class _MockSpeechService:
    """桩：不加载 whisper，直接返回固定转写结果。"""

    def __init__(self, text="烦死了", duration=3.0):
        self._text = text
        self._duration = duration
        self.segments = [{"start": 0.2, "end": 2.6, "text": text}]

    def transcribe(self, wav_path=None):
        return {
            "text": self._text,
            "segments": self.segments,
            "language": "zh",
            "duration": self._duration,
        }


def _make_wav(path, seconds=3.0, noise_level=0.3):
    """写一个 16kHz mono 16bit WAV：前 2 秒白噪声，后 1 秒静音。"""
    n = int(SR * seconds)
    t = np.arange(n, dtype=np.float32) / SR
    # 白噪声（前 2s）+ 静音（后 1s）
    sig = np.random.uniform(-noise_level, noise_level, n).astype(np.float32)
    sig[int(SR * 2):] = 0.0
    pcm = (sig * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return path


# --------------------------------------------------------------------- #
# 测试用例
# --------------------------------------------------------------------- #
def test_synthetic_wav_runs_and_has_required_fields(tmp_path=None):
    """合成 WAV 喂 analyze_voice：不抛异常、字段齐全。"""
    import tempfile
    tmp = tmp_path or tempfile.mkdtemp(prefix="voice_emo_test_")
    wav = _make_wav(os.path.join(str(tmp), "noise_silence.wav"))

    svc = VoiceEmotionService(
        speech_service=_MockSpeechService("嗯好的"),
        emotion_analyzer=EmotionAnalyzer(),
    )
    out = svc.analyze_voice(wav)

    assert isinstance(out, dict), "analyze_voice 必须返回 dict"
    for key in ("text", "text_emotion", "acoustic", "combined_label",
                "combined_intensity", "tone_hint", "unspoken_need",
                "degraded"):
        assert key in out, f"缺少必要字段: {key}"
    for key in ("rms_db", "energy_variation", "speech_rate", "pause_ratio"):
        assert key in out["acoustic"], f"acoustic 缺少字段: {key}"
    assert 0 <= out["combined_intensity"] <= 100
    assert out["tone_hint"] in ("热情", "冷淡", "激动", "委屈", "平静")
    assert isinstance(out["degraded"], bool)
    print("[PASS] test_synthetic_wav_runs_and_has_required_fields ->",
          out["combined_label"], out["combined_intensity"], out["tone_hint"],
          "degraded=", out["degraded"], out["acoustic"])


def test_fusion_drives_angry_label():
    """mock 转写"烦死了"：融合后 combined_label 必须落在 angry 系。"""
    import tempfile
    tmp = tempfile.mkdtemp(prefix="voice_emo_test_angry_")
    wav = _make_wav(os.path.join(tmp, "angry.wav"))

    svc = VoiceEmotionService(
        speech_service=_MockSpeechService("烦死了"),
        emotion_analyzer=EmotionAnalyzer(),
    )
    out = svc.analyze_voice(wav)

    assert out["text"] == "烦死了"
    assert out["combined_label"] == "angry", \
        f"'烦死了' 融合后应为 angry，实际 {out['combined_label']}"
    assert out["combined_intensity"] >= 20
    print("[PASS] test_fusion_drives_angry_label ->",
          out["combined_label"], "intensity=", out["combined_intensity"],
          "unspoken=", out["unspoken_need"])


def test_degraded_and_missing_path_dont_crash():
    """文件不存在 / 纯文本 override：不抛异常，字段仍在，degraded 合理置位。"""
    svc = VoiceEmotionService(
        speech_service=_MockSpeechService("烦死了"),
        emotion_analyzer=EmotionAnalyzer(),
    )
    # 1) wav 不存在 + text_override：声学分支降级，但文本链路完整
    out = svc.analyze_voice("no_such_file_voice_emotion.wav",
                            text_override="随便吧")
    assert isinstance(out, dict)
    assert out["combined_label"], "缺失音频时也应给出兜底标签"
    assert out["degraded"] is True, "文件不存在时 degraded 应为 True"
    assert out["acoustic"]["rms_db"] == 0.0

    # 2) diagnose_purpose 对不存在文件也不崩，返回字符串
    diag = svc.diagnose_purpose("no_such_file_voice_emotion.wav")
    assert isinstance(diag, str) and diag.strip()

    # 3) 单例可导入可调用
    singleton = get_voice_emotion_service()
    assert isinstance(singleton, VoiceEmotionService)
    again = get_voice_emotion_service()
    assert singleton is again, "get_voice_emotion_service 必须是单例"
    print("[PASS] test_degraded_and_missing_path_dont_crash -> degraded=",
          out["degraded"], "| diag:", diag)


def test_silence_wav_quiet_branch():
    """全静音 WAV：低能量分支不崩，停顿比高。"""
    import tempfile
    tmp = tempfile.mkdtemp(prefix="voice_emo_test_silence_")
    n = SR * 2
    pcm = np.zeros(n, dtype=np.int16)
    wav = os.path.join(tmp, "silence.wav")
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    svc = VoiceEmotionService(
        speech_service=_MockSpeechService("我没事"),
        emotion_analyzer=EmotionAnalyzer(),
    )
    out = svc.analyze_voice(wav, text_override="我没事")
    assert isinstance(out, dict)
    assert out["acoustic"]["pause_ratio"] > 0.5, \
        f"静音段停顿比应很高，实际 {out['acoustic']['pause_ratio']}"
    print("[PASS] test_silence_wav_quiet_branch ->", out["acoustic"],
          out["tone_hint"])


# --------------------------------------------------------------------- #
# 直接运行入口
# --------------------------------------------------------------------- #
if __name__ == "__main__":
    test_synthetic_wav_runs_and_has_required_fields()
    test_fusion_drives_angry_label()
    test_degraded_and_missing_path_dont_crash()
    test_silence_wav_quiet_branch()
    print("\n=== ALL TESTS PASSED (4/4) ===")

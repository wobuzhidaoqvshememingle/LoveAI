"""
LoveAI v2.0 - 语音情绪融合诊断服务（P1 / C35）

"听见语气，不只是听见内容"：
在文本情绪（EmotionAnalyzer）之上，叠加纯声学特征（RMS 能量、能量起伏、
语速、停顿比）做融合修正——
  - 能量高 + 语速快      → angry/excited 强度上调，语气偏"激动"；
  - 能量低 + 语速慢 + 停顿多 → sad/cold 强度上调，语气偏"委屈/冷淡"；
  - 高能量 + 短停顿      → excited，语气偏"热情/激动"。

设计约束（与 services 层其他服务一致）：
  - 不继承 QObject，不 import PySide6；
  - numpy / speech_service / emotion_analyzer 全部 try/except 懒加载，
    缺失时优雅降级（返回中性结果 + degraded=True），绝不抛异常阻塞主程序；
  - 声学特征只用标准库 wave + numpy，不引入 librosa 等重库；
  - 依赖注入：__init__(speech_service, emotion_analyzer)，均可为 None。
"""
import logging
import math
import os
import wave
from typing import Any, Optional

logger = logging.getLogger(__name__)


class VoiceEmotionService:
    """语音情绪融合诊断服务。

    典型用法::

        svc = VoiceEmotionService()
        out = svc.analyze_voice("recording.wav")
        # out["combined_label"] / out["tone_hint"] / out["unspoken_need"] ...
        print(svc.diagnose_purpose("recording.wav"))
    """

    #: 声学阈值（dBFS / 字每秒 / 停顿占比），按"稳特征"经验值取保守档
    _LOUD_DB = -28.0        # 平均能量高于此 → 判"响亮"
    _QUIET_DB = -45.0       # 平均能量低于此 → 判"低落/气声"
    _FAST_CPS = 4.5         # 语速高于此（字/秒）→ 判"快"
    _SLOW_CPS = 2.0         # 语速低于此（且有语速）→ 判"慢"
    _MANY_PAUSE = 0.35      # 停顿占比高于此 → 判"停顿多"
    _SHORT_PAUSE = 0.15     # 停顿占比低于此 → 判"短停顿/连珠炮"
    _GAP_SEC = 0.25         # segments 间隙超过此值才算一次停顿

    def __init__(
        self,
        speech_service: Any = None,
        emotion_analyzer: Any = None,
    ) -> None:
        """初始化语音情绪服务。

        Args:
            speech_service: 可选，已实例化的 SpeechService（或任何带
                ``transcribe(wav_path) -> {"text","segments",...}`` 的对象）；
                为 None 时 analyze_voice 走 text_override，不再尝试转写。
            emotion_analyzer: 可选，已实例化的 EmotionAnalyzer；
                为 None 时首次分析时懒加载 ``get_default_analyzer()``。
        """
        self.speech_service = speech_service
        self._analyzer = emotion_analyzer

        # numpy 可用性（模块级一次性探测，失败即全程降级声学分支）
        self._np = None
        self._numpy_ok = False
        try:
            import numpy as _np  # type: ignore
            self._np = _np
            self._numpy_ok = True
        except Exception as e:  # noqa: BLE001
            logger.warning("numpy 不可用，声学特征分支降级：%s", e)

        logger.info(
            "VoiceEmotionService 初始化完成 | numpy=%s | speech_injected=%s | analyzer_injected=%s",
            self._numpy_ok,
            speech_service is not None,
            emotion_analyzer is not None,
        )

    # ------------------------------------------------------------------ #
    # 文本情绪分析器（懒加载）
    # ------------------------------------------------------------------ #
    def _get_analyzer(self) -> Optional[Any]:
        """懒加载默认 EmotionAnalyzer；任何失败返回 None（文本分支降级）。"""
        if self._analyzer is not None:
            return self._analyzer
        try:
            from services.emotion_analyzer import get_default_analyzer  # type: ignore
            self._analyzer = get_default_analyzer()
        except Exception as e:  # noqa: BLE001
            logger.warning("EmotionAnalyzer 懒加载失败，文本情绪分支降级：%s", e)
            self._analyzer = None
        return self._analyzer

    # ------------------------------------------------------------------ #
    # 主入口
    # ------------------------------------------------------------------ #
    def analyze_voice(self, wav_path: str,
                      text_override: Optional[str] = None) -> dict:
        """分析一段录音的"语气情绪"。

        Args:
            wav_path: 16kHz mono 16bit WAV 路径；文件不存在时声学分支降级为中性。
            text_override: 直接给定文本（跳过转写）；为空才尝试调
                ``speech_service.transcribe(wav_path)``。

        Returns:
            dict:
                text(str) / text_emotion(dict) / acoustic(dict) /
                combined_label(str) / combined_intensity(int 0-100) /
                tone_hint(str: 热情/冷淡/激动/委屈/平静) /
                unspoken_need(str) / degraded(bool)。
            任何一步失败都不抛异常，只把 degraded 置位。
        """
        degraded_flags: list[bool] = []

        # 1) 文本来源：override > 转写 > 空串
        text = (text_override or "").strip()
        transcribe_segments: list = []
        duration_hint = 0.0
        if not text:
            text, transcribe_segments, duration_hint = self._transcribe_safe(
                wav_path, degraded_flags)

        # 2) 文本情绪
        analyzer = self._get_analyzer()
        if analyzer is None:
            text_emotion = {
                "label": "neutral", "intensity": 0, "confidence": 0.0,
                "keywords": [], "secondary_labels": [], "is_question": False,
            }
            degraded_flags.append(True)
        else:
            try:
                text_emotion = analyzer.analyze(text) or {}
            except Exception as e:  # noqa: BLE001
                logger.warning("文本情绪分析失败，按中性处理：%s", e)
                text_emotion = {"label": "neutral", "intensity": 0,
                                "confidence": 0.0, "keywords": []}
                degraded_flags.append(True)

        # 3) 声学特征（文件存在 + numpy 可用才算；否则中性零值）
        acoustic, ac_degraded = self._extract_acoustic(
            wav_path, segments=transcribe_segments, text=text)
        if ac_degraded:
            degraded_flags.append(True)
        # 转写拿到的时长优先于声学帧时长，用于语速兜底
        if duration_hint and not acoustic.get("speech_rate"):
            acoustic["speech_rate"] = round(
                len(text) / duration_hint, 2) if duration_hint > 0 else 0.0

        # 4) 融合
        combined_label, combined_intensity, tone_hint = self._fuse(
            text, text_emotion, acoustic)

        # 5) 没说出口的需求
        unspoken_need = self._infer_need_safe(analyzer, combined_label)

        degraded = bool(degraded_flags) or not self._numpy_ok
        result = {
            "text": text,
            "text_emotion": text_emotion,
            "acoustic": acoustic,
            "combined_label": combined_label,
            "combined_intensity": int(max(0, min(100, combined_intensity))),
            "tone_hint": tone_hint,
            "unspoken_need": unspoken_need,
            "degraded": degraded,
        }
        logger.info(
            "语音情绪: '%s' -> %s(%d) tone=%s degraded=%s",
            text[:20], combined_label, result["combined_intensity"],
            tone_hint, degraded,
        )
        return result

    # ------------------------------------------------------------------ #
    # 背后目的一句话诊断
    # ------------------------------------------------------------------ #
    def diagnose_purpose(self, wav_path: str) -> str:
        """融合后给一句"背后目的"诊断。

        例："她嘴上说没事但能量走低停顿多，其实在等你哄"。
        """
        try:
            r = self.analyze_voice(wav_path)
        except Exception as e:  # noqa: BLE001
            logger.warning("diagnose_purpose 失败：%s", e)
            return "暂时没听清语气，建议换一条更清晰的录音再听一次。"

        label = r.get("combined_label", "neutral")
        ac = r.get("acoustic", {}) or {}
        quiet = ac.get("rms_db", 0.0) < self._QUIET_DB
        many_pause = ac.get("pause_ratio", 0.0) > self._MANY_PAUSE

        if label == "angry":
            return ("她语气冲、能量又高，嘴上发火其实想要你先服软给个台阶，"
                    "不是真要跟你分对错。")
        if label == "sad":
            if quiet and many_pause:
                return "她嘴上说没事但能量走低、停顿又多，其实在等你哄。"
            return "她在难过，其实想要你先安静听她说，别急着给建议。"
        if label == "cold":
            return "她回得又短又淡，其实在等你主动多找她，但又不想显得自己急。"
        if label in ("happy", "love", "excited"):
            return "她语气是亮的、情绪在线，顺着夸一句、接住她的话头就对了。"
        return "语气偏平静，暂时听不出明显偏向，别急着下结论，多听一句再说。"

    # ------------------------------------------------------------------ #
    # 内部：安全转写
    # ------------------------------------------------------------------ #
    def _transcribe_safe(self, wav_path: str,
                         degraded_flags: list) -> tuple[str, list, float]:
        """调 speech_service.transcribe，任何异常都降级为空结果。"""
        svc = self.speech_service
        if svc is None or not wav_path or not os.path.isfile(wav_path):
            degraded_flags.append(True)
            return "", [], 0.0
        try:
            out = svc.transcribe(wav_path) or {}
            text = (out.get("text") or "").strip()
            segs = out.get("segments") or []
            dur = float(out.get("duration") or 0.0)
            if not text:
                degraded_flags.append(True)
            return text, segs, dur
        except Exception as e:  # noqa: BLE001
            logger.warning("转写失败，按空文本处理：%s", e)
            degraded_flags.append(True)
            return "", [], 0.0

    # ------------------------------------------------------------------ #
    # 内部：纯 numpy 声学特征
    # ------------------------------------------------------------------ #
    def _extract_acoustic(self, wav_path: str,
                          segments: Optional[list] = None,
                          text: str = "") -> tuple[dict, bool]:
        """读 WAV 算 RMS 能量 / 能量起伏 / 语速 / 停顿比。

        Returns:
            (features_dict, degraded_flag)。任何失败都返回中性零值 + True。
        """
        neutral = {
            "rms_db": 0.0, "energy_variation": 0.0,
            "speech_rate": 0.0, "pause_ratio": 0.0,
        }
        if not self._numpy_ok:
            return neutral, True
        if not wav_path or not os.path.isfile(wav_path):
            return neutral, True
        try:
            np = self._np
            with wave.open(wav_path, "rb") as wf:
                n_frames = wf.getnframes()
                rate = wf.getframerate() or 16000
                sampwidth = wf.getsampwidth()
                channels = wf.getnchannels()
                raw = wf.readframes(n_frames)

            if sampwidth != 2 or not raw:
                # 非 16bit：只从 segments 粗算语速/停顿，不崩
                return self._fallback_features(segments, text,
                                               len(raw) / float(rate)), True

            data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            if channels > 1:
                data = data.reshape(-1, channels).mean(axis=1)
            total = len(data)
            duration = total / float(rate) if rate else 0.0
            if total == 0:
                return neutral, True

            eps = 1e-6
            # 整体 RMS(dBFS)
            rms = float(np.sqrt(np.mean(data ** 2)))
            rms_db = 20.0 * math.log10(rms + eps)

            # 分帧能量：25ms 窗 / 10ms 跳
            win = max(1, int(round(rate * 0.025)))
            hop = max(1, int(round(rate * 0.010)))
            if total >= win:
                nf = 1 + (total - win) // hop
                frames = np.lib.stride_tricks.as_strided(
                    data, shape=(nf, win),
                    strides=(data.strides[0] * hop, data.strides[0]),
                )
                frame_rms = np.sqrt(np.mean(frames ** 2, axis=1))
            else:
                frame_rms = np.array([rms], dtype=np.float32)

            # 能量起伏：帧能量在 log 域的标准差（能量越跌宕越大）
            energy_variation = float(np.std(np.log10(frame_rms + eps)))

            # 停顿比：优先用 segments 间隙；没有 segments 用低能量帧占比
            pause_ratio = self._pause_ratio(segments, duration, frame_rms, eps)

            # 语速：字数 / 时长
            speech_rate = (len(text) / duration) if duration > 0 else 0.0

            feat = {
                "rms_db": round(rms_db, 2),
                "energy_variation": round(energy_variation, 3),
                "speech_rate": round(speech_rate, 2),
                "pause_ratio": round(pause_ratio, 3),
            }
            return feat, False
        except Exception as e:  # noqa: BLE001
            logger.warning("声学特征提取失败，降级中性：%s", e)
            return neutral, True

    def _pause_ratio(self, segments: Optional[list], duration: float,
                     frame_rms: Any, eps: float) -> float:
        """停顿占比 = 停顿总时长 / 总时长。"""
        # 1) 有 segments：用句间间隙 + 头尾静音
        if segments and duration > 0:
            gaps: list[float] = []
            prev_end = 0.0
            for seg in sorted(segments, key=lambda s: float(s.get("start", 0.0))):
                gap = float(seg.get("start", 0.0)) - prev_end
                if gap >= self._GAP_SEC:
                    gaps.append(gap)
                prev_end = float(seg.get("end", prev_end))
            tail = duration - prev_end
            if tail >= self._GAP_SEC:
                gaps.append(tail)
            return max(0.0, min(1.0, sum(gaps) / duration))
        # 2) 无 segments：低能量帧占比（峰值能量的 10% 以下视为静音）
        try:
            if frame_rms is None or len(frame_rms) == 0:
                return 0.0
            peak = float(self._np.max(frame_rms))
            thr = max(peak * 0.1, 1e-4)
            return float(self._np.mean(frame_rms < thr))
        except Exception:  # noqa: BLE001
            return 0.0

    def _fallback_features(self, segments: Optional[list], text: str,
                           duration: float) -> dict:
        """非 16bit WAV：只做 segments 粗估，不崩。"""
        return {
            "rms_db": 0.0, "energy_variation": 0.0,
            "speech_rate": (len(text) / duration) if duration > 0 else 0.0,
            "pause_ratio": self._pause_ratio(segments, duration, None, 1e-6),
        }

    # ------------------------------------------------------------------ #
    # 内部：声学修正文本情绪（融合）
    # ------------------------------------------------------------------ #
    def _base_intensity(self, text: str, text_emotion: dict) -> int:
        """0-100 基础强度：优先 intensity_100，否则 0-10 乘 10。"""
        analyzer = self._get_analyzer()
        if analyzer is not None:
            try:
                out = analyzer.intensity_100(text) or {}
                v = out.get("intensity_100")
                if isinstance(v, (int, float)):
                    return int(max(0, min(100, v)))
            except Exception:  # noqa: BLE001
                pass
        try:
            return int(max(0, min(100, int(text_emotion.get("intensity", 0)) * 10)))
        except Exception:  # noqa: BLE001
            return 50

    def _fuse(self, text: str, text_emotion: dict,
              acoustic: dict) -> tuple[str, int, str]:
        """声学特征修正文本情绪，返回 (combined_label, intensity_0_100, tone_hint)。"""
        label = str(text_emotion.get("label", "neutral") or "neutral")
        intensity = self._base_intensity(text, text_emotion)

        rms_db = float(acoustic.get("rms_db", 0.0))
        speech_rate = float(acoustic.get("speech_rate", 0.0))
        pause_ratio = float(acoustic.get("pause_ratio", 0.0))

        loud = rms_db > self._LOUD_DB
        quiet = rms_db < self._QUIET_DB
        fast = speech_rate > self._FAST_CPS
        slow = 0.0 < speech_rate < self._SLOW_CPS
        many_pause = pause_ratio > self._MANY_PAUSE
        short_pause = pause_ratio < self._SHORT_PAUSE

        delta = 0
        tone = "平静"

        # 高能量 + 快语速 → 激动（中性文本也判成 excited）
        if loud and fast:
            delta += 15
            tone = "激动"
            if label == "neutral":
                label = "excited"
        # 低能量 + 慢 + 停顿多 → 委屈/难过（中性文本判成 sad）
        if quiet and slow and many_pause:
            delta += 15
            tone = "委屈"
            if label == "neutral":
                label = "sad"
        # 偏安静 + 停顿多 → 冷淡（中性文本判成 cold）
        elif many_pause and slow and not loud:
            tone = "冷淡"
            if label == "neutral":
                label = "cold"
        # 高能量 + 短停顿 + 本身积极 → 热情
        if loud and short_pause and label in ("happy", "love", "excited"):
            delta += 8
            tone = "热情"
        # 文本已生气/难过时，声学同向再加一档
        if label == "angry" and loud:
            delta += 10
            if tone == "平静":
                tone = "激动"
        if label == "sad" and quiet:
            delta += 10
            if tone == "平静":
                tone = "委屈"

        intensity = max(0, min(100, intensity + delta))
        return label, intensity, tone

    def _infer_need_safe(self, analyzer: Any, label: str) -> str:
        """安全调 infer_unspoken_need；失败给兜底一句话。"""
        if analyzer is not None:
            try:
                need = analyzer.infer_unspoken_need(label, None)
                if need:
                    return str(need)
            except Exception as e:  # noqa: BLE001
                logger.warning("infer_unspoken_need 失败：%s", e)
        return "其实想被你在意一下，别装没看见"


# ------------------------------------------------------------------ #
# 模块级单例（与 emotion_analyzer.get_default_analyzer 风格一致）
# ------------------------------------------------------------------ #
_default_voice_emotion: Optional[VoiceEmotionService] = None


def get_voice_emotion_service() -> VoiceEmotionService:
    """全局语音情绪融合服务单例。"""
    global _default_voice_emotion
    if _default_voice_emotion is None:
        _default_voice_emotion = VoiceEmotionService()
    return _default_voice_emotion

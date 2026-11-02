# -*- coding: utf-8 -*-
"""
clip_dispatcher.py — 数字人预制片段库 + AI 现场选片调度

LoveAI 数字人真实架构：预制片段库 + AI 现场选片调度（不是实时 TTS→口型→渲染）。
输入当前对话情绪标签 → 映射到预制片段 ID → 返回该播哪段。

与 Hermes honcho_user_profile 联动：用户画像（雷区/偏好）影响片段选择。
例：用户生气时不播撒娇片段。
"""
import json
from pathlib import Path
from dataclasses import dataclass

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
EMOTION_FILE = _PROJECT_ROOT / "data" / "emotion_labels_20261026.json"

# 预制片段库骨架：情绪标签 → 片段 ID 列表
CLIP_LIBRARY = {
    "开心": ["clip_happy_01.mp4", "clip_happy_02.mp4"],
    "难过": ["clip_sad_01.mp4", "clip_sad_02.mp4"],
    "生气": ["clip_calm_01.mp4"],  # 生气时播冷静片段，不播撒娇
    "撒娇": ["clip_coquetry_01.mp4"],
    "害羞": ["clip_shy_01.mp4"],
    "期待": ["clip_excited_01.mp4"],
    "疲惫": ["clip_gentle_01.mp4"],
    "思念": ["clip_miss_01.mp4"],
    "委屈": ["clip_sad_03.mp4"],
    "平静": ["clip_idle_01.mp4"],
}


@dataclass
class ClipPick:
    emotion: str
    clip_id: str
    reason: str = ""


class ClipDispatcher:
    def __init__(self, library: dict = None):
        self.library = library or CLIP_LIBRARY
        self.user_profile = None  # 联动 honcho

    def set_profile(self, honcho_profile):
        """注入 honcho_user_profile 实例"""
        self.user_profile = honcho_profile

    def pick(self, emotion: str) -> ClipPick:
        """根据情绪标签选片段"""
        clips = self.library.get(emotion) or self.library.get("平静") or list(self.library.values())[0]
        clip = clips[0]
        reason = ""
        # 联动 honcho：用户有"撒娇雷区"时不播撒娇（landmines 存用户原话或标签均可）
        if self.user_profile and hasattr(self.user_profile, "profile"):
            landmines = getattr(self.user_profile.profile, "landmines", [])
            if any("撒娇" in m for m in landmines) and "coquetry" in clip:
                clip = (self.library.get("平静") or list(self.library.values())[0])[0]
                reason = "用户雷区含撒娇，降级播平静片段"
        return ClipPick(emotion=emotion, clip_id=clip, reason=reason)


if __name__ == "__main__":
    d = ClipDispatcher()
    print(d.pick("开心"))
    print(d.pick("生气"))

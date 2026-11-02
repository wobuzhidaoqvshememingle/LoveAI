# -*- coding: utf-8 -*-
"""
honcho_user_profile.py — Hermes 借鉴模块2：Honcho 用户建模闭环

重要互动后（吵架/表白/约会/冲突）自动更新用户画像。
画像字段：情绪基线、回避/焦虑倾向、雷区清单、偏好话术、互动频率统计。
新对话开始时 top-k 召回相关历史画像注入 prompt。

产物：
- data/honcho_profile.json（用户画像主文件）
- data/honcho_memory_index.jsonl（互动事件索引）
"""
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

# 第一批收尾/任务5：四层记忆对接（C 侧 four_layer 经 CLI 调用；失败不影响画像主流程）
try:
    from four_layer_bridge import ingest as _mem_ingest
    from four_layer_bridge import recall_prompt as _mem_recall_prompt
except Exception:
    _mem_ingest = None
    _mem_recall_prompt = None

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
PROFILE_FILE = _PROJECT_ROOT / "data" / "honcho_profile.json"
INDEX_FILE = _PROJECT_ROOT / "data" / "honcho_memory_index.jsonl"


@dataclass
class UserProfile:
    mood_baseline: str = "未知"        # 情绪基线
    avoidant_score: int = 0            # 回避倾向 0-10
    anxious_score: int = 0              # 焦虑倾向 0-10
    landmines: list = field(default_factory=list)  # 雷区
    preferred_style: list = field(default_factory=list)  # 偏好话术
    interact_count: int = 0
    last_event: str = ""


class HonchoProfile:
    def __init__(self, profile_path: str = None, index_path: str = None):
        self.profile_path = Path(profile_path) if profile_path else PROFILE_FILE
        self.index_path = Path(index_path) if index_path else INDEX_FILE
        self.profile_path.parent.mkdir(parents=True, exist_ok=True)
        self.profile = self._load_profile()

    def _load_profile(self) -> UserProfile:
        if self.profile_path.exists():
            try:
                with open(self.profile_path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                return UserProfile(
                    mood_baseline=d.get("mood_baseline", "未知"),
                    avoidant_score=int(d.get("avoidant_score", 0)),
                    anxious_score=int(d.get("anxious_score", 0)),
                    landmines=list(d.get("landmines", [])),
                    preferred_style=list(d.get("preferred_style", [])),
                    interact_count=int(d.get("interact_count", 0)),
                    last_event=d.get("last_event", ""),
                )
            except Exception:
                return UserProfile()
        return UserProfile()

    def save(self):
        tmp = self.profile_path.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(asdict(self.profile), f, ensure_ascii=False, indent=2)
        tmp.replace(self.profile_path)  # 原子替换，防中断损坏

    def on_event(self, event_type: str, user_msg: str):
        """重要互动后调用：吵架/表白/约会/冲突"""
        self.profile.interact_count += 1
        self.profile.last_event = event_type
        if event_type == "吵架":
            self.profile.anxious_score = min(10, self.profile.anxious_score + 1)
            m = user_msg[:30]
            if m not in self.profile.landmines:
                self.profile.landmines.append(m)
                if len(self.profile.landmines) > 50:  # 滚动淘汰最旧
                    self.profile.landmines = self.profile.landmines[-50:]
        elif event_type == "表白":
            self.profile.mood_baseline = "积极"
        # 追加索引
        with open(self.index_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"event": event_type, "msg": user_msg[:50]}, ensure_ascii=False) + "\n")
        self.save()
        # 第一批收尾/任务5：画像事件沉淀进四层记忆（MEM_PREF 偏好层，importance 0.6）
        if _mem_ingest is not None:
            try:
                _mem_ingest(f"[画像事件]{event_type}: {user_msg[:60]}", 6, 0.6)
            except Exception:
                pass

    def recall_prompt(self) -> str:
        """新对话开始时注入 prompt 的画像摘要"""
        base = (f"[用户画像] 情绪基线:{self.profile.mood_baseline} "
                f"焦虑:{self.profile.anxious_score}/10 雷区:{len(self.profile.landmines)}条 "
                f"互动次数:{self.profile.interact_count}")
        # 第一批收尾/任务5：对话开始召回四层记忆（关键词取最近事件类型）
        if _mem_recall_prompt is not None:
            try:
                kw = self.profile.last_event or "互动"
                mem = _mem_recall_prompt(kw, 3)
                if mem:
                    base += "\n" + mem
            except Exception:
                pass
        return base


if __name__ == "__main__":
    h = HonchoProfile(
        profile_path=str(_PROJECT_ROOT / "data" / "honcho_profile_smoke.json"),
        index_path=str(_PROJECT_ROOT / "data" / "honcho_memory_smoke.jsonl"),
    )
    h.on_event("吵架", "你又和我冷战！")
    h.on_event("表白", "我喜欢你很久了")
    print(h.recall_prompt())

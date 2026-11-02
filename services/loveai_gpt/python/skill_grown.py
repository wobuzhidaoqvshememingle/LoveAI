# -*- coding: utf-8 -*-
"""
skill_grown.py — Hermes 借鉴模块1：技能自生长闭环（运行时沉淀）

对话结束后自动判断"本轮是否产生可复用新打法/话术"，提取成结构化技能条目，
append 进 data/skills_grown.jsonl，下次相似输入自动召回。

与现有 skill_auto_distill.py 的关系：
- skill_auto_distill.py = 离线周/月蒸馏成规则（已有）
- 本模块 = 对话结束即时沉淀（运行时增量），不重复造轮子
"""
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

# 第一批收尾/任务5：四层记忆对接（技能沉淀进 MEM_SYSTEM；失败不影响技能主流程）
try:
    from four_layer_bridge import ingest as _mem_ingest
except Exception:
    _mem_ingest = None

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
GROWN_FILE = _PROJECT_ROOT / "data" / "skills_grown.jsonl"


@dataclass
class SkillEntry:
    trigger: str
    input_pattern: str
    response: str
    taboo: str = ""
    score: int = 1
    source: str = "hermes_runtime"


class SkillGrown:
    def __init__(self, path: str = None):
        self.path = Path(path) if path else GROWN_FILE
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.entries = self._load()

    def _load(self) -> list:
        out = []
        if self.path.exists():
            with open(self.path, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        out.append(json.loads(line))
                    except Exception:
                        pass
        return out

    def should_distill(self, user_msg: str, assistant_reply: str) -> bool:
        if len(assistant_reply) < 30:
            return False
        markers = ["应该", "建议", "最好", "记住", "下次", "可以试试"]
        return any(m in assistant_reply for m in markers)

    def extract(self, user_msg: str, assistant_reply: str) -> Optional[SkillEntry]:
        if not self.should_distill(user_msg, assistant_reply):
            return None
        return SkillEntry(
            trigger=user_msg[:20],
            input_pattern=f"用户说: {user_msg[:20]}...",
            response=assistant_reply[:200],
        )

    def append(self, entry: SkillEntry):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")
        self.entries.append(asdict(entry))
        # 第一批收尾/任务5：技能沉淀进四层记忆（MEM_SYSTEM 系统层）
        if _mem_ingest is not None:
            try:
                _mem_ingest(f"[技能]{entry.trigger}: {entry.response[:60]}", 7, 0.5)
            except Exception:
                pass

    def recall(self, user_msg: str, top_k: int = 3) -> list:
        hits = [e for e in self.entries if isinstance(e, dict) and e.get("trigger") and e["trigger"][:6] in user_msg]
        return hits[:top_k]


if __name__ == "__main__":
    d = SkillGrown(path=str(_PROJECT_ROOT / "data" / "skills_grown_smoke.jsonl"))
    u = "下次他再冷战怎么办"
    a = "下次他再冷战，你应该先冷静一天，然后发一条不指责的消息，比如'我有点想你了'，别追问谁对谁错。"
    e = d.extract(u, a)
    print("extract:", e)
    if e:
        d.append(e)
        print("recall:", d.recall("他又冷战了"))

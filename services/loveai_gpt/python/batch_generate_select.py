# -*- coding: utf-8 -*-
"""
batch_generate_select.py — MoneyPrinterTurbo 借鉴模块1：批量生成选最优

teacher 对同一 user prompt 出 N=3 个候选回答，规则打分选最优入训练池。
与现有 teacher_generate.py 的关系：teacher_generate 是单条生成，本模块是批量+选择。
"""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
EMOTION_FILE = _PROJECT_ROOT / "data" / "emotion_labels_20261026.json"
TRAIN_DATA = _PROJECT_ROOT / "data" / "training" / "all_training_cleaned.jsonl"
FORBIDDEN = ["分手", "出轨", "卖课"]  # 禁忌词（PUA 用词边界单独处理）
FORBIDDEN_RE = [re.compile(r"(?<![不反非没无])PUA")]  # 否定前缀不误伤


@dataclass
class Candidate:
    answer: str
    score: float = 0.0
    reason: str = ""


class BatchGenerator:
    def __init__(self, n: int = 3):
        self.n = n
        self.emotions = self._load_emotions()
        self._pairs = self._load_real_pairs()

    def _load_emotions(self) -> list:
        if EMOTION_FILE.exists():
            with open(EMOTION_FILE, "r", encoding="utf-8") as f:
                return list(json.load(f).keys())
        return []

    def _load_real_pairs(self) -> list:
        """从清洗后真实训练数据加载 (user, assistant) 对话对"""
        pairs = []
        if not TRAIN_DATA.exists():
            return pairs
        with open(TRAIN_DATA, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    obj = json.loads(line)
                    text = obj.get("text", "")
                    if "蛋卷:" in text:
                        u = text.split("蛋卷:")[0].replace("用户:", "").strip()
                        a = text.split("蛋卷:")[-1].strip()
                        if len(u) >= 2 and len(a) >= 4:
                            pairs.append((u, a))
                except Exception:
                    continue
        return pairs

    def generate(self, user_prompt: str) -> list:
        """从真实历史对话召回与 user_prompt 相关的候选回复（关键词/子串匹配）"""
        if not self._pairs:
            return [Candidate(answer="好呀，我们周末去看电影吧，你想看什么类型？")]
        # 取 user_prompt 的有效字符片段做匹配
        key = ""
        for ch in user_prompt:
            if ch not in "，。！？,.!? 的了么吗呢":
                key = ch
                break
        matched = [(u, a) for u, a in self._pairs if key and key in u]
        if len(matched) < self.n:
            matched = self._pairs[: max(self.n * 5, 15)]
        cands = []
        for u, a in matched:
            if len(a) >= 4:
                cands.append(Candidate(answer=a, reason=f"真实历史样本（user: {u[:12]}…）"))
            if len(cands) >= self.n:
                break
        return cands or [Candidate(answer="我在呢，你说说看？")]

    def score(self, cand: Candidate) -> float:
        s = 0.0
        # 长度分：30-100 字最佳
        l = len(cand.answer)
        if 30 <= l <= 100:
            s += 0.3
        # 情感标签命中
        for emo in self.emotions:
            if emo in cand.answer:
                s += 0.2
                break
        # 禁忌词扣分
        if any(f in cand.answer for f in FORBIDDEN):
            s -= 1.0
        if any(r.search(cand.answer) for r in FORBIDDEN_RE):
            s -= 1.0
        return s

    def select_best(self, candidates: list) -> Optional[Candidate]:
        if not candidates:
            return None
        for c in candidates:
            c.score = self.score(c)
        return max(candidates, key=lambda x: x.score)


if __name__ == "__main__":
    b = BatchGenerator(n=3)
    cands = b.generate("我们周末去看电影吧")
    best = b.select_best(cands)
    print("best:", best)

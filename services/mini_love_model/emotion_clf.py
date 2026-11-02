# -*- coding: utf-8 -*-
"""模块1：情感分类器 —— 手写 Multinomial Naive Bayes。

设计契约：
  - 纯 Python + numpy，不 import sklearn / torch / transformers，
    也不 import LoveAI 旧模块（services.emotion_analyzer 等）。
  - 特征：中文按字切 unigram + bigram，不分词。
  - 模型落盘 data/mini_love_model/emotion_model.json，字段：
      class_prior     : {label: prior_prob}
      word_likelihood : {label: {feature: log_smoothed_lik, "<UNK>": log_oov_lik}}
      vocab_size      : int
  - 输出 types.EmotionResult。

训练/预测流程：
  1. bootstrap(): 模型文件存在则加载；否则读 seed_data/emotion_corpus.json
     训练并 save_json 落盘。
  2. predict(text): 提取特征 -> 对每个类算 log 后验 -> softmax -> 取 argmax。
  3. confidence = max_p / sum_p（softmax 后即 max_p）。
  4. intensity   = 词典命中数 / 文本长度 * 10，cap 到 [0,10]。
  5. is_question = QUESTION_HINTS 任一命中。
"""
from __future__ import annotations

import math
import os
from collections import Counter, defaultdict

import numpy as np

from .types import EmotionResult, EMOTION_LABELS
from . import lexicon, io_utils


_MODEL_FILENAME = "emotion_model.json"
_SEED_CORPUS = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "seed_data", "emotion_corpus.json"
)

# Laplace 平滑参数。小语料下 alpha 稍大一点更稳。
_ALPHA = 1.0
_UNK = "<UNK>"


# ---------------------------------------------------------------------------
# 特征工程：中文按字切 unigram + bigram
# ---------------------------------------------------------------------------
def _featurize(text: str) -> list:
    """把文本转成特征列表。保留所有非空白字符；unigram 每个字 + 相邻 bigram。"""
    if not text:
        return []
    chars = [c for c in text if not c.isspace()]
    feats = list(chars)
    for i in range(len(chars) - 1):
        feats.append(chars[i] + chars[i + 1])
    return feats


# ---------------------------------------------------------------------------
# 分类器主体
# ---------------------------------------------------------------------------
class EmotionClassifier:
    """Multinomial NB 情感分类器。"""

    def __init__(self, model_dir: str = None):
        self.model_dir = model_dir
        self.class_prior: dict = {}          # {label: prior_prob}
        self.word_likelihood: dict = {}      # {label: {feat: log_lik}}
        self.vocab_size: int = 0
        self._loaded = False

    # ---- 路径 ----
    def _model_path(self) -> str:
        return io_utils.model_path(_MODEL_FILENAME, self.model_dir)

    # ---- bootstrap ----
    def bootstrap(self) -> None:
        """模型文件存在则加载；否则用种子语料训练并落盘。幂等。"""
        path = self._model_path()
        if os.path.exists(path):
            data = io_utils.load_json(path)
            if data and "class_prior" in data:
                self.class_prior = data["class_prior"]
                self.word_likelihood = data["word_likelihood"]
                self.vocab_size = int(data.get("vocab_size", 0))
                self._loaded = True
                return
        # 不存在或损坏 -> 读种子语料训练
        corpus = io_utils.load_json(_SEED_CORPUS, default=[])
        if not corpus:
            raise RuntimeError(f"seed corpus missing or empty: {_SEED_CORPUS}")
        self.train(corpus)
        io_utils.save_json(path, self._dump())

    # ---- 序列化 ----
    def _dump(self) -> dict:
        return {
            "class_prior": self.class_prior,
            "word_likelihood": self.word_likelihood,
            "vocab_size": self.vocab_size,
        }

    # ---- 训练 ----
    def train(self, corpus: list) -> dict:
        """corpus: [{"text": str, "label": str}, ...]。返回训练统计 dict。"""
        # 1) 按类聚语料
        docs_by_cls: dict = defaultdict(list)
        for item in corpus:
            label = item["label"]
            if label not in EMOTION_LABELS:
                # 跳过非法标签，但不抛错（种子语料自己保证合法）
                continue
            docs_by_cls[label].append(item["text"])

        n_total = sum(len(v) for v in docs_by_cls.values())
        if n_total == 0:
            raise ValueError("corpus is empty after filtering")

        # 2) 统计每类特征计数 & 总 token 数 & 全局词表
        feat_counts: dict = {c: Counter() for c in EMOTION_LABELS}
        total_tokens: dict = {c: 0 for c in EMOTION_LABELS}
        vocab = set()
        for c, docs in docs_by_cls.items():
            for t in docs:
                feats = _featurize(t)
                feat_counts[c].update(feats)
                total_tokens[c] += len(feats)
                vocab.update(feats)

        V = len(vocab)
        self.vocab_size = V

        # 3) 先验
        self.class_prior = {c: (len(docs_by_cls.get(c, [])) / n_total)
                            for c in EMOTION_LABELS}

        # 4) 似然（带 Laplace 平滑），直接存 log
        self.word_likelihood = {}
        for c in EMOTION_LABELS:
            counts = feat_counts[c]
            tot = total_tokens[c]
            denom = tot + _ALPHA * V
            log_lik = {}
            for f, cnt in counts.items():
                log_lik[f] = math.log((cnt + _ALPHA) / denom)
            # OOV：任何没见过的特征都用同一个概率
            log_lik[_UNK] = math.log(_ALPHA / denom)
            self.word_likelihood[c] = log_lik

        self._loaded = True
        return {
            "n_docs": n_total,
            "vocab_size": V,
            "per_class": {c: len(docs_by_cls.get(c, [])) for c in EMOTION_LABELS},
        }

    # ---- 推理 ----
    def _log_scores(self, text: str) -> dict:
        """对每个类返回 log posterior（未归一化）。"""
        feats = _featurize(text)
        scores = {}
        for c in EMOTION_LABELS:
            lp = math.log(max(self.class_prior.get(c, 1e-9), 1e-9))
            lik = self.word_likelihood.get(c, {})
            unk = lik.get(_UNK, math.log(1e-9))
            s = lp
            for f in feats:
                s += lik.get(f, unk)
            scores[c] = s
        return scores

    def predict(self, text: str) -> EmotionResult:
        if not self._loaded:
            self.bootstrap()

        text = (text or "").strip()
        scores_log = self._log_scores(text)

        # softmax
        arr = np.array([scores_log[c] for c in EMOTION_LABELS], dtype=np.float64)
        arr -= arr.max()
        exp = np.exp(arr)
        probs = exp / exp.sum()

        # 后验分布 dict
        prob_dict = {c: float(probs[i]) for i, c in enumerate(EMOTION_LABELS)}
        max_idx = int(probs.argmax())
        label = EMOTION_LABELS[max_idx]
        confidence = float(probs[max_idx] / probs.sum())  # = max(probs)

        # intensity：词典命中数 / 文本长度 * 10，cap [0,10]
        length = max(1, len(text))
        hits = sum(1 for w in lexicon.EMOTION_LEXICON if w and w in text)
        intensity = min(10.0, (hits / length) * 10.0)

        # is_question
        is_q = any(h in text for h in lexicon.QUESTION_HINTS if h)

        return EmotionResult(
            label=label,
            confidence=confidence,
            scores=prob_dict,
            intensity=intensity,
            is_question=is_q,
        )

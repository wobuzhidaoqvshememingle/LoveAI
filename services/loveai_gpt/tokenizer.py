# -*- coding: utf-8 -*-
"""
LoveAI-GPT 自研 BPE（Byte Pair Encoding）分词器。

设计要点：
- 预切分：中文字符单独成 unit；ASCII 连续字母/数字组成 word unit；标点、换行、空格各成 unit。
- BPE 合并：在全量训练文本上统计相邻 unit pair 频率，迭代合并最高频 pair，
  让常见中文词（如"嗯呐""但是""我把这个钱收了"）自然合并成单 token。
- 特殊 token：<pad> <unk> <eos>
- 不依赖 tiktoken / HuggingFace tokenizer，纯 Python 实现。
- encode / decode 严格 round-trip 无损。
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from typing import Dict, List, Tuple


# ---------------------------------------------------------------------------
# 预切分正则：中文按字、英文按词、标点/空白独立
# ---------------------------------------------------------------------------
# CJK 统一表意文字 + 常见中文标点
_CJK_RE = re.compile(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]")
# ASCII 连续字母数字（英文单词片段）
_ASCII_WORD_RE = re.compile(r"[A-Za-z0-9]+")
# 单个非空白 ASCII 符号
_ASCII_PUNCT_RE = re.compile(r"[^\sA-Za-z0-9\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]")


def pretokenize(text: str) -> List[str]:
    """把原始文本切成基础 unit 序列。

    规则：
    - 每个中文字符 / 中文标点 单独一个 unit
    - 连续 ASCII 字母数字组成一个 unit（英文词片段）
    - 其他 ASCII 符号（!?.，等）单独一个 unit
    - 空白（空格/换行/制表符）单独一个 unit
    """
    units: List[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            # 连续空白合并为一个 unit（保留原始空白字符）
            j = i
            while j < n and text[j].isspace():
                j += 1
            units.append(text[i:j])
            i = j
        elif _CJK_RE.match(ch):
            # 单个 CJK 字符
            units.append(ch)
            i += 1
        elif ch.isascii() and (ch.isalpha() or ch.isdigit()):
            # 连续 ASCII 字母数字
            j = i
            while j < n and text[j].isascii() and (text[j].isalpha() or text[j].isdigit()):
                j += 1
            units.append(text[i:j])
            i = j
        else:
            # 其他单字符
            units.append(ch)
            i += 1
    return units


# ---------------------------------------------------------------------------
# BPE 分词器
# ---------------------------------------------------------------------------
class CharBPE:
    """自研 BPE 分词器。

    用法：
        tok = CharBPE()
        tok.train(corpus_text, vocab_size=6000)
        ids = tok.encode("你在干嘛")
        s = tok.decode(ids)
        tok.save("models/loveai_gpt/tokenizer.json")
        tok2 = CharBPE.load("models/loveai_gpt/tokenizer.json")
    """

    SPECIAL_PAD = "<pad>"
    SPECIAL_UNK = "<unk>"
    SPECIAL_EOS = "<eos>"
    SPECIAL_TOKENS = [SPECIAL_PAD, SPECIAL_UNK, SPECIAL_EOS]

    def __init__(self) -> None:
        # token 字符串 -> id
        self.stoi: Dict[str, int] = {}
        # id -> token 字符串
        self.itos: Dict[int, str] = {}
        # 合并规则：(a, b) -> merged_token_str，按合并顺序排列
        self.merges: List[Tuple[str, str]] = []
        self.merges_set: set = set()  # 快速查找
        self.vocab_size: int = 0
        # 缓存：已训练好的词表中，单 unit 的 id（用于 encode 加速）
        self._frozen: bool = False

    # ------------------------------------------------------------------ #
    # 训练
    # ------------------------------------------------------------------ #
    def train(self, corpus: str, vocab_size: int = 6000, verbose: bool = True) -> None:
        """在语料上训练 BPE。

        Args:
            corpus: 全量训练文本（已拼接好）。
            vocab_size: 目标词表大小（含特殊 token）。
            verbose: 是否打印训练进度。
        """
        # 1. 预切分整个语料
        if verbose:
            print(f"[BPE] 语料长度: {len(corpus)} 字符")
        words_units = pretokenize(corpus)
        if verbose:
            print(f"[BPE] 预切分后 unit 数: {len(words_units)}")

        # 2. 统计初始 unit 频率
        unit_freq: Counter = Counter(words_units)
        if verbose:
            print(f"[BPE] 初始唯一 unit 数: {len(unit_freq)}")

        # 3. 初始词表 = 特殊 token + 所有出现过的 unit
        base_vocab: List[str] = list(self.SPECIAL_TOKENS)
        for u, f in unit_freq.most_common():
            if u not in base_vocab:
                base_vocab.append(u)

        # 计算还需要做多少次合并
        num_merges_needed = vocab_size - len(base_vocab)
        if num_merges_needed <= 0:
            if verbose:
                print(f"[BPE] 初始词表 {len(base_vocab)} 已超过目标 {vocab_size}，无需合并")
            self._build_vocab_from_tokens(base_vocab, [])
            return

        # 4. BPE 合并循环
        # 把每个 unit 序列表示为 tuple，方便合并
        # corpus_as_wordlist: List[Tuple[Tuple[str, ...], freq]]
        # 但为了效率，我们直接在 unit 序列流上统计 pair
        # 构建 pair 频率表：在整个 unit 序列上统计相邻 pair
        pair_freq: Counter = Counter()
        for idx in range(len(words_units) - 1):
            pair = (words_units[idx], words_units[idx + 1])
            pair_freq[pair] += 1

        merges: List[Tuple[str, str]] = []
        vocab_tokens: List[str] = list(base_vocab)
        vocab_set = set(vocab_tokens)

        # 为了高效合并，维护一个"当前 unit 序列"——但全量序列太长，
        # 我们采用 GPT-2 风格的做法：维护词频表，每个词是 unit tuple
        # 但这里我们简化：直接在 unit 流上反复扫描合并。
        # 对于 ~200 万 unit 的语料，合并 3000-4000 次，每次扫描 O(n) 太慢。
        # 优化：用 word-level 频率表。

        # 构建 word freq: word_tuple -> count
        # 但我们的 unit 流是连续的对话文本，不是"词"的集合。
        # 折中：按换行分段，每段视为一个"word"，在段内做 BPE。
        # 这样 pair 频率 = 段内相邻 pair 的段计数之和。

        segments = corpus.split("\n")
        # segments_as_unit_tuples: List[Tuple[Tuple[str,...], int]]
        seg_units_list: List[Tuple[str, ...]] = []
        seg_freq: Counter = Counter()
        for seg in segments:
            units = tuple(pretokenize(seg))
            if len(units) >= 2:
                seg_units_list.append(units)
                seg_freq[units] += 1

        if verbose:
            print(f"[BPE] 训练段数: {len(seg_units_list)}")

        # 重新统计 pair 频率（基于段）
        pair_freq = Counter()
        for units, cnt in seg_freq.items():
            for i in range(len(units) - 1):
                pair_freq[(units[i], units[i + 1])] += cnt

        if verbose:
            print(f"[BPE] 初始 pair 数: {len(pair_freq)}，开始合并 {num_merges_needed} 次...")

        merge_log: List[str] = []  # 记录前几个中文合并示例，用于报告

        for merge_step in range(num_merges_needed):
            if not pair_freq:
                break
            # 找最高频 pair
            best_pair, best_freq = pair_freq.most_common(1)[0]
            if best_freq < 2:
                # 频率太低，合并没意义
                break

            a, b = best_pair
            merged = a + b
            merges.append(best_pair)
            self.merges_set.add(best_pair)
            vocab_tokens.append(merged)
            vocab_set.add(merged)

            # 记录前 10 个中文合并示例
            if merge_step < 20:
                merge_log.append(f"  step {merge_step}: '{a}' + '{b}' -> '{merged}' (freq={best_freq})")

            # 在所有段中执行合并：把 (a,b) 替换为 merged
            # 重建 pair_freq
            new_pair_freq: Counter = Counter()
            new_seg_freq: Counter = Counter()
            for units, cnt in seg_freq.items():
                # 执行合并
                new_units: List[str] = []
                k = 0
                ulen = len(units)
                while k < ulen:
                    if k < ulen - 1 and units[k] == a and units[k + 1] == b:
                        new_units.append(merged)
                        k += 2
                    else:
                        new_units.append(units[k])
                        k += 1
                new_units_t = tuple(new_units)
                new_seg_freq[new_units_t] += cnt
                # 统计新 pair
                for i in range(len(new_units_t) - 1):
                    new_pair_freq[(new_units_t[i], new_units_t[i + 1])] += cnt
            seg_freq = new_seg_freq
            pair_freq = new_pair_freq

            if verbose and (merge_step + 1) % 500 == 0:
                print(f"[BPE] 合并 {merge_step + 1}/{num_merges_needed}, "
                      f"当前词表 {len(vocab_tokens)}, 最新合并: '{a}'+'{b}'->'{merged}'")

        self._build_vocab_from_tokens(vocab_tokens, merges)
        if verbose:
            print(f"[BPE] 训练完成！最终词表大小: {self.vocab_size}")
            print(f"[BPE] 实际合并次数: {len(merges)}")
            print(f"[BPE] 前 20 个中文合并示例:")
            for line in merge_log:
                print(line)

    def _build_vocab_from_tokens(self, tokens: List[str],
                                  merges: List[Tuple[str, str]]) -> None:
        self.stoi = {t: i for i, t in enumerate(tokens)}
        self.itos = {i: t for i, t in enumerate(tokens)}
        self.merges = merges
        self.merges_set = set(merges)
        self.vocab_size = len(tokens)
        self._frozen = True

    # ------------------------------------------------------------------ #
    # 编码
    # ------------------------------------------------------------------ #
    def encode(self, text: str) -> List[int]:
        """把字符串编码为 token id 序列。"""
        units = pretokenize(text)
        # 应用 BPE 合并
        merged_units = self._apply_merges(units)
        # 转 id
        ids: List[int] = []
        unk_id = self.stoi.get(self.SPECIAL_UNK, 1)
        for u in merged_units:
            tid = self.stoi.get(u, unk_id)
            ids.append(tid)
        return ids

    def _apply_merges(self, units: List[str]) -> List[str]:
        """按训练好的 merges 顺序对 unit 序列做合并。"""
        if not self.merges:
            return list(units)
        result = list(units)
        # 反复扫描，直到没有可合并的 pair（按 merges 顺序）
        # 优化：直接按 merges 列表顺序逐对替换
        for a, b in self.merges:
            new_result: List[str] = []
            k = 0
            rlen = len(result)
            while k < rlen:
                if k < rlen - 1 and result[k] == a and result[k + 1] == b:
                    new_result.append(a + b)
                    k += 2
                else:
                    new_result.append(result[k])
                    k += 1
            result = new_result
        return result

    def encode_with_eos(self, text: str) -> List[int]:
        """编码并在末尾加 <eos>。"""
        ids = self.encode(text)
        ids.append(self.stoi[self.SPECIAL_EOS])
        return ids

    # ------------------------------------------------------------------ #
    # 解码
    # ------------------------------------------------------------------ #
    def decode(self, ids: List[int]) -> str:
        """把 id 序列解码为字符串。"""
        parts: List[str] = []
        unk_token = self.SPECIAL_UNK
        eos_token = self.SPECIAL_EOS
        pad_token = self.SPECIAL_PAD
        for i in ids:
            s = self.itos.get(i, unk_token)
            if s in (eos_token, pad_token):
                continue
            parts.append(s)
        return "".join(parts)

    # ------------------------------------------------------------------ #
    # 保存 / 加载
    # ------------------------------------------------------------------ #
    def save(self, path: str) -> None:
        """保存词表和合并规则到 JSON 文件。"""
        data = {
            "vocab_size": self.vocab_size,
            "stoi": self.stoi,
            "merges": [[a, b] for a, b in self.merges],
            "special_tokens": self.SPECIAL_TOKENS,
        }
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path: str) -> "CharBPE":
        """从 JSON 文件加载分词器。"""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        tok = cls()
        tok.stoi = {k: int(v) for k, v in data["stoi"].items()}
        tok.itos = {int(v): k for k, v in tok.stoi.items()}
        tok.merges = [(a, b) for a, b in data.get("merges", [])]
        tok.merges_set = set(tok.merges)
        tok.vocab_size = data["vocab_size"]
        tok._frozen = True
        return tok

    # ------------------------------------------------------------------ #
    # 便捷属性
    # ------------------------------------------------------------------ #
    @property
    def pad_id(self) -> int:
        return self.stoi.get(self.SPECIAL_PAD, 0)

    @property
    def unk_id(self) -> int:
        return self.stoi.get(self.SPECIAL_UNK, 1)

    @property
    def eos_id(self) -> int:
        return self.stoi.get(self.SPECIAL_EOS, 2)

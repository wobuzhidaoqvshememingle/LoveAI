# -*- coding: utf-8 -*-
"""
LoveAI-GPT 数据集加载器。

从 jsonl 文件读取 {"text": "..."} 行，用 BPE tokenizer 编码后拼接成长序列，
再切成 block_size 长度的训练样本块。
"""

from __future__ import annotations

import json
import os
import random
from typing import List, Tuple

import torch
from torch.utils.data import Dataset

from .tokenizer import CharBPE


class DialogDataset(Dataset):
    """对话文本数据集：编码后切块。支持传入单个路径或路径列表。"""

    def __init__(self, jsonl_path, tokenizer: CharBPE,
                 block_size: int = 512, max_text_len: int = 0) -> None:
        """
        Args:
            jsonl_path: jsonl 文件路径（str 或 List[str]）。
            tokenizer: 已训练好的 BPE tokenizer。
            block_size: 每个样本的 token 长度。
            max_text_len: 单条 text 最大字符数（0=不限制）。
        """
        self.tokenizer = tokenizer
        self.block_size = block_size

        # 统一成列表
        if isinstance(jsonl_path, str):
            paths = [jsonl_path]
        else:
            paths = list(jsonl_path)

        # 读取所有文本并编码
        all_ids: List[int] = []
        n_lines = 0
        for p in paths:
            with open(p, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                        text = obj.get("text", "")
                    except json.JSONDecodeError:
                        continue
                    if not text:
                        continue
                    if max_text_len and len(text) > max_text_len:
                        text = text[:max_text_len]
                    # 编码并加 EOS
                    ids = tokenizer.encode_with_eos(text)
                    all_ids.extend(ids)
                    n_lines += 1

        print(f"[DialogDataset] 读取 {n_lines} 行, 总 token 数: {len(all_ids)}")
        self.data = torch.tensor(all_ids, dtype=torch.long)
        # 计算可用样本数
        self.n_samples = max(0, (len(self.data) - 1) // block_size)
        print(f"[DialogDataset] block_size={block_size}, 样本数: {self.n_samples}")

    def __len__(self) -> int:
        return self.n_samples

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        """返回 (x, y)：x 是输入序列，y 是向右偏移一位的目标序列。"""
        start = idx * self.block_size
        end = start + self.block_size
        x = self.data[start:end]
        y = self.data[start + 1:end + 1]
        return x, y


def load_corpus_text(jsonl_paths: List[str], max_lines: int = 0) -> str:
    """从多个 jsonl 文件读取文本，拼接成一个大字符串（用于 BPE 训练）。"""
    parts: List[str] = []
    n = 0
    for path in jsonl_paths:
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    text = obj.get("text", "")
                except json.JSONDecodeError:
                    continue
                if text:
                    parts.append(text)
                    n += 1
                    if max_lines and n >= max_lines:
                        break
    corpus = "\n".join(parts)
    print(f"[load_corpus_text] 读取 {n} 行, 总字符数: {len(corpus)}")
    return corpus

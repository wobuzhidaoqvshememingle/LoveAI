# -*- coding: utf-8 -*-
"""
LoveAI-GPT：自研小 GPT 语言模型包。

模块：
  - tokenizer: 自研 BPE 分词器
  - model: 自研 GPT Transformer 架构
  - dataset: 数据集加载
  - train: 训练脚本
  - generate: 推理生成
"""

from .tokenizer import CharBPE
from .model import LoveAIGPT, GPTConfig
from .generate import generate, load_model, build_dialogue_prompt

__all__ = [
    "CharBPE",
    "LoveAIGPT",
    "GPTConfig",
    "generate",
    "load_model",
    "build_dialogue_prompt",
]

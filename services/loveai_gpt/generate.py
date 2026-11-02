# -*- coding: utf-8 -*-
"""
LoveAI-GPT 推理生成模块。

提供：
  - load_model(model_dir) -> (model, tokenizer, config)
  - generate(prompt, ...) -> str

生成策略：温度采样 + top-k + top-p (nucleus)，支持停止符（换行/EOS）。
生成短句、口语化，max_new_tokens 默认 40。
"""

from __future__ import annotations

import json
import os
from typing import Optional, Tuple

import torch

from .model import LoveAIGPT, GPTConfig
from .tokenizer import CharBPE


# 默认模型目录（相对于项目根）
_DEFAULT_MODEL_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "models", "loveai_gpt"
)


def load_model(model_dir: Optional[str] = None
               ) -> Tuple[LoveAIGPT, CharBPE, GPTConfig]:
    """加载训练好的模型和 tokenizer。

    Args:
        model_dir: 模型目录路径，默认 models/loveai_gpt/。

    Returns:
        (model, tokenizer, config)
    """
    if model_dir is None:
        model_dir = _DEFAULT_MODEL_DIR

    # 加载 config
    config_path = os.path.join(model_dir, "config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        config = GPTConfig.from_dict(json.load(f))

    # 加载 tokenizer
    tokenizer = CharBPE.load(os.path.join(model_dir, "tokenizer.json"))

    # 加载模型权重
    model = LoveAIGPT(config)
    device = "cpu"
    ckpt_path = os.path.join(model_dir, "model.pt")
    state_dict = torch.load(ckpt_path, map_location=device, weights_only=True)
    model.load_state_dict(state_dict)
    model.eval()
    model.to(device)

    return model, tokenizer, config


@torch.no_grad()
def generate(prompt: str,
             model: Optional[LoveAIGPT] = None,
             tokenizer: Optional[CharBPE] = None,
             config: Optional[GPTConfig] = None,
             model_dir: Optional[str] = None,
             max_new_tokens: int = 40,
             temperature: float = 0.8,
             top_k: int = 40,
             top_p: float = 0.9,
             stop_on_newline: bool = True) -> str:
    """根据 prompt 生成回复。

    Args:
        prompt: 输入文本（包含对话上下文）。
        model/tokenizer/config: 已加载的模型组件（可选，不传则自动加载）。
        model_dir: 自动加载模型时指定目录。
        max_new_tokens: 最大生成 token 数（默认 40，约 30-60 字）。
        temperature: 采样温度（0.7-0.9 适合口语对话）。
        top_k: top-k 采样。
        top_p: top-p (nucleus) 采样。
        stop_on_newline: 遇到换行符就停止生成（单轮回复）。

    Returns:
        生成的回复文本。
    """
    # 自动加载模型
    if model is None or tokenizer is None:
        model, tokenizer, config = load_model(model_dir)
    else:
        if config is None:
            config = model.config

    device = next(model.parameters()).device
    model.eval()

    # 编码 prompt
    idx = tokenizer.encode(prompt)
    if len(idx) == 0:
        idx = [tokenizer.eos_id]
    idx = torch.tensor([idx], dtype=torch.long, device=device)

    eos_id = tokenizer.eos_id
    # 换行符 id（"用户" 前通常有换行，我们用换行作为单轮结束信号）
    newline_id = tokenizer.stoi.get("\n", -1)

    generated_ids: list = []
    for _ in range(max_new_tokens):
        # 截断到 block_size
        idx_cond = idx if idx.size(1) <= config.block_size else idx[:, -config.block_size:]
        logits, _ = model(idx_cond)
        # 取最后一个位置的 logits
        logits = logits[:, -1, :] / max(temperature, 1e-6)

        # top-k 过滤
        if top_k > 0:
            v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
            logits[logits < v[:, [-1]]] = float("-inf")

        # top-p 过滤
        if top_p < 1.0:
            sorted_logits, sorted_indices = torch.sort(logits, descending=True)
            cumulative_probs = torch.cumsum(torch.softmax(sorted_logits, dim=-1), dim=-1)
            # 移除累积概率超过 top_p 的 token
            sorted_indices_to_remove = cumulative_probs - torch.softmax(sorted_logits, dim=-1) > top_p
            sorted_indices_to_remove[:, 1:] = sorted_indices_to_remove[:, :-1].clone()
            sorted_indices_to_remove[:, 0] = False
            # 映射回原索引
            indices_to_remove = sorted_indices_to_remove.scatter(
                1, sorted_indices, sorted_indices_to_remove
            )
            logits[indices_to_remove] = float("-inf")

        # 采样
        probs = torch.softmax(logits, dim=-1)
        next_id = torch.multinomial(probs, num_samples=1)
        generated_ids.append(next_id.item())

        # 停止条件：EOS
        if next_id.item() == eos_id:
            break
        # 停止条件：换行（单轮回复模式）
        if stop_on_newline and newline_id >= 0 and next_id.item() == newline_id:
            break

        idx = torch.cat([idx, next_id], dim=1)

    # 解码生成部分
    reply = tokenizer.decode(generated_ids)
    return reply.strip()


def build_dialogue_prompt(user_message: str,
                          recent_turns: Optional[list] = None,
                          max_context_tokens: int = 300) -> str:
    """构造对话 prompt：拼最近几轮对话 + 当前用户消息。

    训练数据格式是 "用户: xxx\n蛋卷: yyy\n..."，我们按这个格式拼。

    Args:
        user_message: 当前用户消息。
        recent_turns: 最近对话轮次列表 [{"user": "...", "eggroll": "..."}, ...]。
        max_context_tokens: 上下文 token 上限（保守估计字符数）。

    Returns:
        拼好的 prompt 字符串，末尾追加 "蛋卷: " 引导模型生成回复。
    """
    parts: list = []
    if recent_turns:
        # 从后往前取，保留最近几轮
        for turn in recent_turns[-6:]:
            u = turn.get("user", "").strip()
            e = turn.get("eggroll", "").strip()
            if u:
                parts.append(f"用户: {u}")
            if e:
                parts.append(f"蛋卷: {e}")
    parts.append(f"用户: {user_message.strip()}")
    parts.append("蛋卷: ")
    prompt = "\n".join(parts)
    # 粗截断（字符数）
    if len(prompt) > max_context_tokens * 3:
        prompt = prompt[-max_context_tokens * 3:]
    return prompt

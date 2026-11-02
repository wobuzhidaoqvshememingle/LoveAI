# -*- coding: utf-8 -*-
"""
LoveAI-GPT 自研 GPT 模型架构（纯 PyTorch，不依赖 transformers）。

结构（GPT-2 风格 decoder-only Transformer）：
  - token embedding + 可学习位置编码
  - N 个 Block = LayerNorm -> 多头因果自注意力 -> 残差
               -> LayerNorm -> FFN(4x) -> 残差
  - 最终 LayerNorm -> lm_head（与 token embedding 权重共享）
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class GPTConfig:
    """模型配置。"""
    vocab_size: int = 6000
    block_size: int = 512       # 最大上下文长度
    d_model: int = 384           # 隐藏维度
    n_layer: int = 6             # Transformer 层数
    n_head: int = 6              # 注意力头数
    dropout: float = 0.1         # dropout
    bias: bool = True            # Linear/ LayerNorm 是否用 bias

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "GPTConfig":
        return cls(**d)


class CausalSelfAttention(nn.Module):
    """多头因果自注意力。"""

    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        assert config.d_model % config.n_head == 0, \
            f"d_model({config.d_model}) 必须能被 n_head({config.n_head}) 整除"
        self.n_head = config.n_head
        self.d_model = config.d_model
        self.head_dim = config.d_model // config.n_head

        # QKV 合并投影
        self.c_attn = nn.Linear(config.d_model, 3 * config.d_model, bias=config.bias)
        # 输出投影
        self.c_proj = nn.Linear(config.d_model, config.d_model, bias=config.bias)
        self.attn_dropout = nn.Dropout(config.dropout)
        self.resid_dropout = nn.Dropout(config.dropout)

        # 因果掩码（下三角 buffer）
        self.register_buffer(
            "bias",
            torch.tril(torch.ones(config.block_size, config.block_size))
            .view(1, 1, config.block_size, config.block_size),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        B, T, C = x.size()

        # QKV 投影并切分
        q, k, v = self.c_attn(x).split(self.d_model, dim=2)
        # reshape: (B, T, n_head, head_dim) -> (B, n_head, T, head_dim)
        q = q.view(B, T, self.n_head, self.head_dim).transpose(1, 2)
        k = k.view(B, T, self.n_head, self.head_dim).transpose(1, 2)
        v = v.view(B, T, self.n_head, self.head_dim).transpose(1, 2)

        # 注意力分数 (B, n_head, T, T)
        att = (q @ k.transpose(-2, -1)) * (1.0 / math.sqrt(self.head_dim))
        # 因果掩码：mask 掉未来位置
        att = att.masked_fill(self.bias[:, :, :T, :T] == 0, float("-inf"))
        att = F.softmax(att, dim=-1)
        att = self.attn_dropout(att)

        # 加权求和
        y = att @ v  # (B, n_head, T, head_dim)
        y = y.transpose(1, 2).contiguous().view(B, T, C)

        y = self.resid_dropout(self.c_proj(y))
        return y


class MLP(nn.Module):
    """FFN: d_model -> 4*d_model -> d_model，GELU 激活。"""

    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.c_fc = nn.Linear(config.d_model, 4 * config.d_model, bias=config.bias)
        self.gelu = nn.GELU()
        self.c_proj = nn.Linear(4 * config.d_model, config.d_model, bias=config.bias)
        self.dropout = nn.Dropout(config.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.c_fc(x)
        x = self.gelu(x)
        x = self.c_proj(x)
        x = self.dropout(x)
        return x


class Block(nn.Module):
    """一个 Transformer Block：LN -> Attn -> 残差 -> LN -> MLP -> 残差。"""

    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.ln_1 = nn.LayerNorm(config.d_model, bias=config.bias)
        self.attn = CausalSelfAttention(config)
        self.ln_2 = nn.LayerNorm(config.d_model, bias=config.bias)
        self.mlp = MLP(config)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.ln_1(x))
        x = x + self.mlp(self.ln_2(x))
        return x


class LoveAIGPT(nn.Module):
    """LoveAI 自研 GPT 语言模型。"""

    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.config = config

        self.transformer = nn.ModuleDict(dict(
            wte=nn.Embedding(config.vocab_size, config.d_model),   # token embedding
            wpe=nn.Embedding(config.block_size, config.d_model),   # 可学习位置编码
            drop=nn.Dropout(config.dropout),
            h=nn.ModuleList([Block(config) for _ in range(config.n_layer)]),
            ln_f=nn.LayerNorm(config.d_model, bias=config.bias),
        ))
        self.lm_head = nn.Linear(config.d_model, config.vocab_size, bias=False)

        # 权重共享：token embedding 和 lm_head 共享权重
        self.transformer.wte.weight = self.lm_head.weight

        # 初始化权重（GPT-2 风格）
        self.apply(self._init_weights)
        # 残差投影层按缩放初始化
        for pn, p in self.named_parameters():
            if pn.endswith("c_proj.weight"):
                nn.init.normal_(p, mean=0.0, std=0.02 / math.sqrt(2 * config.n_layer))

        n_params = sum(p.numel() for p in self.parameters())
        print(f"[LoveAIGPT] 参数量: {n_params/1e6:.2f} M")

    def _init_weights(self, module: nn.Module) -> None:
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def forward(self, idx: torch.Tensor,
                targets: Optional[torch.Tensor] = None
                ) -> Tuple[torch.Tensor, Optional[torch.Tensor]]:
        """
        Args:
            idx: (B, T) token id 序列
            targets: (B, T) 目标 token id（用于计算 loss）

        Returns:
            logits: (B, T, vocab_size)
            loss: 交叉熵损失（targets 为 None 时返回 None）
        """
        B, T = idx.size()
        assert T <= self.config.block_size, \
            f"序列长度 {T} 超过 block_size {self.config.block_size}"

        # 位置编码
        pos = torch.arange(0, T, dtype=torch.long, device=idx.device)

        # token + position embedding
        tok_emb = self.transformer.wte(idx)     # (B, T, d_model)
        pos_emb = self.transformer.wpe(pos)      # (T, d_model)
        x = self.transformer.drop(tok_emb + pos_emb)

        # Transformer blocks
        for block in self.transformer.h:
            x = block(x)

        x = self.transformer.ln_f(x)
        logits = self.lm_head(x)  # (B, T, vocab_size)

        loss = None
        if targets is not None:
            # 交叉熵：logits (B*T, vocab), targets (B*T,)
            loss = F.cross_entropy(
                logits.view(-1, logits.size(-1)),
                targets.view(-1),
                ignore_index=-100,  # 忽略 padding
            )
        return logits, loss

    def configure_optimizers(self, weight_decay: float = 0.1,
                             learning_rate: float = 3e-4,
                             betas: Tuple[float, float] = (0.9, 0.95),
                             device_type: str = "cpu") -> torch.optim.Optimizer:
        """配置 AdamW 优化器（GPT-2 风格参数分组，去重共享权重）。"""
        # 按参数对象 id 去重（wte 和 lm_head 权重共享）
        seen = set()
        decay_params = []
        nodecay_params = []
        for p in self.parameters():
            if not p.requires_grad:
                continue
            pid = id(p)
            if pid in seen:
                continue
            seen.add(pid)
            if p.dim() >= 2:
                decay_params.append(p)
            else:
                nodecay_params.append(p)
        optim_groups = [
            {"params": decay_params, "weight_decay": weight_decay},
            {"params": nodecay_params, "weight_decay": 0.0},
        ]
        optimizer = torch.optim.AdamW(
            optim_groups, lr=learning_rate, betas=betas,
        )
        return optimizer

    def num_parameters(self) -> int:
        return sum(p.numel() for p in self.parameters())

    @classmethod
    def from_config(cls, config: GPTConfig) -> "LoveAIGPT":
        return cls(config)

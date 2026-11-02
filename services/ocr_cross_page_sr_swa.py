# -*- coding: utf-8 -*-
"""用 SR-SWA 注意力层做跨页 OCR 融合（算法演示 / 离线模拟）。

实际生产里，Vision Encoder 会把每页图片压成 273 个 image tokens；
本模块用确定性 hash 嵌入把文本模拟成 image tokens，用来跑通 SR-SWA 的
跨页融合流程，方便在没有 VLM 底座的情况下验证注意力层正确性。

未来对接真实 Vision Encoder 时，只需把 :meth:`text_to_tokens` 换成
``encoder.encode_page(image) -> np.ndarray shape=(273, d_model)``，
其余 forward / 融合逻辑不变。
"""
from __future__ import annotations

import hashlib
import logging
from typing import List

import numpy as np

from services.sr_swa_attention import SRSWAAttention, TOKENS_PER_PAGE

logger = logging.getLogger(__name__)

#: 跨页融合时在分页处插入的 marker。
PAGE_BREAK: str = "\n\n=== PAGE BREAK ===\n\n"


class OCRCrossPageSRSWA:
    """用 SR-SWA 注意力层做跨页 OCR 融合。

    输入：多页 OCR 文本（或模拟的 image tokens）。
    输出：跨页融合后的结构化文本（分页处插 PAGE marker）。
    """

    def __init__(self, d_model: int = 256, n_heads: int = 8) -> None:
        self.d_model = int(d_model)
        self.n_heads = int(n_heads)
        self.attn = SRSWAAttention(d_model=d_model, n_heads=n_heads)
        logger.info(
            "OCRCrossPageSRSWA 初始化: d_model=%d n_heads=%d "
            "ref_set=%d local_window=%d",
            self.d_model, self.n_heads,
            self.attn.ref_set_size, self.attn.local_window,
        )

    # ------------------------------------------------------------------
    # 文本 → 模拟 image tokens
    # ------------------------------------------------------------------
    def text_to_tokens(self, text: str, d_model: int = 256) -> np.ndarray:
        """把文本转成模拟 image tokens（确定性 hash 嵌入）。

        每个字符 → 一个 d_model 维向量；用 MD5 哈希做种子喂给 numpy
        RandomState 生成高斯向量。同一字符在不同页里生成的向量一致，
        保证可复现。

        Parameters
        ----------
        text: 输入文本。
        d_model: 向量维度。

        Returns
        -------
        (len(text), d_model) 的 float32 向量；空文本返回 (0, d_model)。
        """
        if not text:
            return np.zeros((0, self.d_model if d_model is None else d_model),
                            dtype=np.float32)
        vecs = []
        for ch in text:
            seed_hex = hashlib.md5(ch.encode("utf-8")).hexdigest()[:8]
            seed = int(seed_hex, 16)
            rng = np.random.RandomState(seed)
            vecs.append(rng.randn(d_model).astype(np.float32))
        return np.stack(vecs, axis=0)

    # ------------------------------------------------------------------
    # 单页 → 固定 273 token
    # ------------------------------------------------------------------
    def _page_to_fixed_tokens(self, text: str) -> np.ndarray:
        """把单页文本转成固定 ``TOKENS_PER_PAGE``（273）个 token。

        多截断、少零填充。
        """
        tok = self.text_to_tokens(text, d_model=self.d_model)
        n = tok.shape[0]
        if n >= TOKENS_PER_PAGE:
            return tok[:TOKENS_PER_PAGE]
        pad = np.zeros((TOKENS_PER_PAGE - n, self.d_model), dtype=tok.dtype)
        return np.vstack([tok, pad])

    # ------------------------------------------------------------------
    # 多页融合
    # ------------------------------------------------------------------
    def merge_pages_with_attention(self, pages: List[str]) -> str:
        """用 SR-SWA 注意力融合多页文本。

        步骤：
          1. 每页文本 → 固定 273 token（多截断少 padding）。
          2. 拼接所有页 token，记录 ``page_boundaries = [0, 273, 546, ...]``。
          3. 用拼接 token 同时作为 q/k/v 跑 :meth:`SRSWAAttention.forward`
             （模拟 self-attention；真实场景 q 来自 decoder 上一步）。
          4. 文本侧：直接把原页文本按 PAGE_BREAK 拼接返回；注意力融合结果
             记录到日志（未来接真实 decoder 时再反 token 回文本）。

        Parameters
        ----------
        pages: [page1_text, page2_text, ...]

        Returns
        -------
        融合后的文本，分页处插 ``\\n\\n=== PAGE BREAK ===\\n\\n``。
        """
        if not pages:
            return ""

        page_tokens = [self._page_to_fixed_tokens(p) for p in pages]
        all_tokens = np.vstack(page_tokens)  # (N*273, d_model)

        boundaries: List[int] = [i * TOKENS_PER_PAGE for i in range(len(pages))]

        # 跑一次 forward，验证 SR-SWA 全流程能跑通；输出用于日志/调试。
        fused = self.attn.forward(
            all_tokens, all_tokens.copy(), all_tokens.copy(), boundaries,
        )
        logger.info(
            "merge_pages_with_attention: pages=%d fused_shape=%s "
            "ref_set=%d local_win=%d alpha=%.2f",
            len(pages), fused.shape,
            self.attn.ref_set_size, self.attn.local_window, self.attn.alpha,
        )

        return PAGE_BREAK.join(pages)

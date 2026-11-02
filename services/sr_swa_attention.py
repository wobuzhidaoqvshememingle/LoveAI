# -*- coding: utf-8 -*-
"""
SR-SWA (Sparse Reference Sliding Window Attention) 视觉注意力层。

对标百度 Unlimited OCR 2：
  - Vision Encoder 把每页图片压缩成 273 个 image tokens。
  - SR-SWA Decoder 把全注意力压缩为两条分支：
      1) 固定 512-token 参考集（Reference Set）
         —— 从全部 image tokens 里按 32-token 切块，选 top-16 块
         （16 × 32 = 512 token），作为全局上下文。
      2) 128-token 局部窗口（Local Window）
         —— 每个 query position 只看最近 128 个 key/value（因果）。
  - 每步解码只看 512（参考）+ 128（局部）= 640 个 token，
    不随页数二次方增长。

本模块是纯算法层，不依赖任何 VLM 底座；numpy 矩阵运算，可独立单元测试。
日志全部走 logging，不使用 print。
"""
from __future__ import annotations

import logging
from typing import List, Optional

import numpy as np

logger = logging.getLogger(__name__)

#: Unlimited OCR 2 每页 Vision Encoder 输出的 image token 数。
TOKENS_PER_PAGE: int = 273

#: mask 填充值（等价于 -inf；用大负数避免 softmax 里出现 NaN）。
_MASK_NEG_INF = -1e9


class SRSWAAttention:
    """SR-SWA 注意力层（Sparse Reference Sliding Window Attention）。

    参数
    ----------
    d_model:
        模型维度，默认 256。
    n_heads:
        多头注意力头数，默认 8；要求 ``d_model % n_heads == 0``。
    ref_set_size:
        参考集固定大小，默认 512。
    local_window:
        局部窗口大小，默认 128。
    block_size:
        块大小（token），默认 32；``top_k_blocks * block_size`` 应等于
        ``ref_set_size``。
    top_k_blocks:
        top-K 块选择数，默认 16；16 × 32 = 512。
    alpha:
        全局参考分支 / 局部分支的融合权重，默认 0.5（各占一半）。
    """

    def __init__(
        self,
        d_model: int = 256,
        n_heads: int = 8,
        ref_set_size: int = 512,
        local_window: int = 128,
        block_size: int = 32,
        top_k_blocks: int = 16,
        alpha: float = 0.5,
    ) -> None:
        if d_model % n_heads != 0:
            raise ValueError(
                f"d_model ({d_model}) 必须能被 n_heads ({n_heads}) 整除"
            )
        self.d_model = int(d_model)
        self.n_heads = int(n_heads)
        self.d_k = self.d_model // self.n_heads
        self.ref_set_size = int(ref_set_size)
        self.local_window = int(local_window)
        self.block_size = int(block_size)
        self.top_k_blocks = int(top_k_blocks)
        self.alpha = float(alpha)
        logger.info(
            "SRSWAAttention 初始化: d_model=%d n_heads=%d d_k=%d "
            "ref_set=%d local_window=%d block=%d top_k_blocks=%d alpha=%.3f",
            self.d_model, self.n_heads, self.d_k,
            self.ref_set_size, self.local_window,
            self.block_size, self.top_k_blocks, self.alpha,
        )

    # ------------------------------------------------------------------
    # 内部工具：softmax / 多头 reshape / scaled dot-product
    # ------------------------------------------------------------------
    @staticmethod
    def _softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
        """数值稳定的 softmax（沿 axis 先减最大值再 exp/归一化）。"""
        x = x - np.max(x, axis=axis, keepdims=True)
        e = np.exp(x)
        return e / np.sum(e, axis=axis, keepdims=True)

    def _split_heads(self, x: np.ndarray) -> np.ndarray:
        """(seq, d_model) -> (n_heads, seq, d_k)。"""
        seq = x.shape[0]
        return x.reshape(seq, self.n_heads, self.d_k).transpose(1, 0, 2)

    def _merge_heads(self, x: np.ndarray) -> np.ndarray:
        """(n_heads, seq, d_k) -> (seq, d_model)。"""
        seq = x.shape[1]
        return x.transpose(1, 0, 2).reshape(seq, self.d_model)

    def _scaled_dot_product(
        self,
        q: np.ndarray,
        k: np.ndarray,
        v: np.ndarray,
        mask: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        """多头 scaled dot-product attention。

        Parameters
        ----------
        q: (seq_q, d_model)
        k: (seq_kv, d_model)
        v: (seq_kv, d_model)
        mask: (seq_q, seq_kv)，True 表示该位置要被 mask 掉（打分加 -inf）。

        Returns
        -------
        (seq_q, d_model)
        """
        qh = self._split_heads(q)              # (H, Sq, dk)
        kh = self._split_heads(k)              # (H, Sk, dk)
        vh = self._split_heads(v)              # (H, Sk, dk)
        scores = np.matmul(qh, kh.transpose(0, 2, 1)) / np.sqrt(self.d_k)
        # scores: (H, Sq, Sk)
        if mask is not None:
            # mask: (Sq, Sk) -> (1, Sq, Sk)，广播到所有 head
            scores = scores + np.where(mask[None, :, :], _MASK_NEG_INF, 0.0)
        attn = self._softmax(scores, axis=-1)  # (H, Sq, Sk)
        out = np.matmul(attn, vh)              # (H, Sq, dk)
        return self._merge_heads(out)

    # ------------------------------------------------------------------
    # 1. 参考集构建：build_reference_set
    # ------------------------------------------------------------------
    def build_reference_set(
        self,
        image_tokens: np.ndarray,
        page_count: int,
    ) -> np.ndarray:
        """从全部 image tokens 构建固定 ``ref_set_size``（默认 512）参考集。

        步骤：
          1. 校验 ``total_tokens ≈ page_count * 273``（不一致仅告警）。
          2. 若 ``total_tokens <= ref_set_size``：直接零填充到 512。
          3. 否则调 :meth:`select_top_blocks`，按 32-token 切块选 top-16 块。

        Parameters
        ----------
        image_tokens: (total_tokens, d_model)
            所有页 image tokens 拼接后的向量。
        page_count:
            页数（用于 273*page_count 校验）。

        Returns
        -------
        (ref_set_size, d_model)，默认 shape=(512, 256)。
        """
        total, d = image_tokens.shape
        expected = page_count * TOKENS_PER_PAGE
        if total != expected:
            logger.warning(
                "build_reference_set: total_tokens=%d 与 page_count*273=%d "
                "不一致（差 %d），继续。",
                total, expected, total - expected,
            )

        if total <= self.ref_set_size:
            ref = np.zeros((self.ref_set_size, d), dtype=image_tokens.dtype)
            ref[:total] = image_tokens
            pad = self.ref_set_size - total
            if pad > 0:
                logger.info(
                    "build_reference_set: token 数 %d <= %d，零填充 pad=%d。",
                    total, self.ref_set_size, pad,
                )
            return ref

        # 足够多 token：走 top-K 块选择（SR-SWA 的核心机制）
        ref = self.select_top_blocks(
            image_tokens,
            top_k=self.top_k_blocks,
            block_size=self.block_size,
        )
        # 兜底：形状对齐到 ref_set_size
        if ref.shape[0] < self.ref_set_size:
            pad = self.ref_set_size - ref.shape[0]
            ref = np.vstack([ref, np.zeros((pad, d), dtype=ref.dtype)])
            logger.info("build_reference_set: top_blocks 输出不足，补 pad=%d。", pad)
        elif ref.shape[0] > self.ref_set_size:
            ref = ref[: self.ref_set_size]
        return ref

    # ------------------------------------------------------------------
    # 2. 滑动窗口注意力：sliding_window_attn
    # ------------------------------------------------------------------
    def sliding_window_attn(
        self,
        query: np.ndarray,
        key: np.ndarray,
        value: np.ndarray,
        local_window: Optional[int] = None,
    ) -> np.ndarray:
        """因果滑动窗口注意力。

        对 query position ``i``，只 attend key positions
        ``[max(0, i - local_window), min(len(key)-1, i)]``。
        超出范围的位置 mask 为 -inf（softmax 后权重为 0）。

        当 ``len(query) > len(key)`` 时，多余的 query 统一看 key 的最后
        ``local_window`` 个位置；当 ``len(query) < len(key)`` 时，key 尾部
        多出的位置被忽略。

        Parameters
        ----------
        query: (seq_q, d_model)
        key:   (seq_kv, d_model)
        value: (seq_kv, d_model)
        local_window:
            覆盖 self.local_window。

        Returns
        -------
        (seq_q, d_model)
        """
        L = self.local_window if local_window is None else int(local_window)
        sq = query.shape[0]
        sk = key.shape[0]

        # (sq, sk) mask: True = 该位置要被 mask 掉（不参与 attention）
        mask = np.ones((sq, sk), dtype=bool)
        for i in range(sq):
            if i < sk:
                lo = max(0, i - L)
                hi = i  # 因果：不看未来
            else:
                lo = max(0, sk - L)
                hi = sk - 1
            mask[i, lo:hi + 1] = False

        return self._scaled_dot_product(query, key, value, mask=mask)

    # ------------------------------------------------------------------
    # 3. top-K 块选择：select_top_blocks
    # ------------------------------------------------------------------
    def select_top_blocks(
        self,
        ref_blocks: np.ndarray,
        top_k: Optional[int] = None,
        block_size: Optional[int] = None,
    ) -> np.ndarray:
        """top-K 块选择：把 tokens 按 block_size 切块，选 top_k 块。

        步骤：
          1. 按 ``block_size`` 切块（最后一块零填充到 block_size）。
          2. 每块重要性 = 块内所有 token 的 L2 norm 之和。
          3. 按分数降序选 top_k 块（保持原相对顺序）。
          4. 拼接返回。

        Parameters
        ----------
        ref_blocks: (total_tokens, d_model)
        top_k: 选多少块，默认 self.top_k_blocks（16）。
        block_size: 块大小，默认 self.block_size（32）。

        Returns
        -------
        (top_k * block_size, d_model)，默认 shape=(512, d_model)。
        """
        k = self.top_k_blocks if top_k is None else int(top_k)
        bs = self.block_size if block_size is None else int(block_size)
        total, d = ref_blocks.shape

        # 1) 切块（最后一块零填充到 bs）
        n_blocks = int(np.ceil(total / bs))
        padded = np.zeros((n_blocks * bs, d), dtype=ref_blocks.dtype)
        padded[:total] = ref_blocks
        blocks = padded.reshape(n_blocks, bs, d)  # (B, bs, d)

        # 2) 每块重要性 = 块内 token L2 norm 之和
        token_norms = np.linalg.norm(blocks, axis=2)  # (B, bs)
        block_scores = token_norms.sum(axis=1)        # (B,)

        # 3) top-k
        k_actual = min(k, n_blocks)
        top_idx = np.argsort(-block_scores)[:k_actual]
        top_idx = np.sort(top_idx)  # 保持原始时间顺序
        selected = blocks[top_idx].reshape(k_actual * bs, d)
        logger.debug(
            "select_top_blocks: total=%d n_blocks=%d k_req=%d k_actual=%d "
            "selected_shape=%s",
            total, n_blocks, k, k_actual, selected.shape,
        )
        return selected

    # ------------------------------------------------------------------
    # 4. 完整前向：forward
    # ------------------------------------------------------------------
    def forward(
        self,
        q: np.ndarray,
        k: np.ndarray,
        v: np.ndarray,
        page_boundaries: List[int],
    ) -> np.ndarray:
        """完整 SR-SWA 前向传播。

        步骤：
          1. 用 ``page_boundaries`` 记录页数（用于参考集构建时校验 273/页）。
          2. 从 k 构建 512-token 参考集 ``ref_K``，从 v 构建 ``ref_V``。
          3. 全局分支：q attend ref_K/ref_V（全参考集上下文）。
          4. 局部分支：q attend k/v 的因果滑动窗口（最近 local_window token）。
          5. 融合：``alpha * global + (1 - alpha) * local``。

        Parameters
        ----------
        q: (seq_q, d_model)
        k: (total_kv, d_model)
        v: (total_kv, d_model)
        page_boundaries:
            每页起始 index 列表，如 ``[0, 273, 546, 819]`` 表示 3 页。

        Returns
        -------
        (seq_q, d_model)
        """
        page_count = len(page_boundaries)
        if page_count > 0:
            logger.info(
                "forward: page_count=%d boundaries=%s total_kv=%d seq_q=%d",
                page_count, page_boundaries, k.shape[0], q.shape[0],
            )

        # 2) 参考集（全局分支的 K/V）
        ref_K = self.build_reference_set(k, page_count=page_count)
        ref_V = self.build_reference_set(v, page_count=page_count)

        # 3) 全局参考注意力
        global_out = self._scaled_dot_product(q, ref_K, ref_V, mask=None)

        # 4) 局部滑动窗口注意力
        local_out = self.sliding_window_attn(
            q, k, v, local_window=self.local_window,
        )

        # 5) 融合
        out = self.alpha * global_out + (1.0 - self.alpha) * local_out
        logger.debug(
            "forward: global_norm=%.4f local_norm=%.4f out_norm=%.4f",
            float(np.linalg.norm(global_out)),
            float(np.linalg.norm(local_out)),
            float(np.linalg.norm(out)),
        )
        return out

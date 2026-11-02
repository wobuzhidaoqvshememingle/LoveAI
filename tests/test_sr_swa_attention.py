# -*- coding: utf-8 -*-
"""SR-SWA 注意力层单元测试。

覆盖：
  1. TestBuildReferenceSet  —— 参考集固定 512（少 padding / 多选 top）
  2. TestSlidingWindowAttn   —— 因果窗口 mask 正确（position 0 / 1000）
  3. TestSelectTopBlocks     —— top-16 块选择、shape=(512, d)
  4. TestForward             —— 前向 shape / page_boundaries / alpha 融合
  5. TestOCRCrossPageSRSWA   —— 文本→token、多页 PAGE marker 数
"""
import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from services.sr_swa_attention import SRSWAAttention, TOKENS_PER_PAGE  # noqa: E402
from services.ocr_cross_page_sr_swa import (  # noqa: E402
    OCRCrossPageSRSWA,
    PAGE_BREAK,
)


# ======================================================================
# 1. build_reference_set
# ======================================================================
class TestBuildReferenceSet:
    """参考集必须固定为 512 token，不管输入多少页。"""

    def setup_method(self):
        self.attn = SRSWAAttention(
            d_model=64, n_heads=4,
            ref_set_size=512, local_window=128,
            block_size=32, top_k_blocks=16,
        )

    def test_single_page_273_tokens_padded_to_512(self):
        """1 页 = 273 token < 512 → 零填充到 512。"""
        np.random.seed(1)
        tokens = np.random.randn(273, 64)
        ref = self.attn.build_reference_set(tokens, page_count=1)
        assert ref.shape == (512, 64)
        # 前 273 个与原 token 一致
        assert np.allclose(ref[:273], tokens)
        # 后 512-273=239 个为零填充
        assert np.allclose(ref[273:], 0.0)

    def test_ten_pages_2730_tokens_selects_top_512(self):
        """10 页 = 2730 token >= 512 → top-16 块选择，输出仍是 512。"""
        np.random.seed(2)
        tokens = np.random.randn(2730, 64)
        ref = self.attn.build_reference_set(tokens, page_count=10)
        assert ref.shape == (512, 64)

    def test_zero_input_padded(self):
        """全零 token 输入 → 参考集全零，shape 仍是 512。"""
        tokens = np.zeros((273, 64))
        ref = self.attn.build_reference_set(tokens, page_count=1)
        assert ref.shape == (512, 64)
        assert np.allclose(ref, 0.0)

    def test_exactly_512_tokens_no_pad_no_select(self):
        """恰好 512 token → 直接返回，不填充不选块。"""
        tokens = np.random.randn(512, 64)
        ref = self.attn.build_reference_set(tokens, page_count=2)
        # 512 <= 512 → 走 padding 分支，但 pad=0，ref 应等于 tokens
        assert ref.shape == (512, 64)
        assert np.allclose(ref, tokens)


# ======================================================================
# 2. sliding_window_attn
# ======================================================================
class TestSlidingWindowAttn:
    """因果滑动窗口：position i 只看 [i-128, i]，超出范围权重为 0。"""

    def setup_method(self):
        self.attn = SRSWAAttention(d_model=64, n_heads=4, local_window=128)

    def test_output_shape(self):
        seq = 200
        q = np.random.randn(seq, 64)
        k = np.random.randn(seq, 64)
        v = np.random.randn(seq, 64)
        out = self.attn.sliding_window_attn(q, k, v, local_window=128)
        assert out.shape == (seq, 64)

    def test_position_zero_only_attends_to_position_zero(self):
        """position 0 的窗口是 [0, 0]：扰动 k/v 的 1..N 不应改变 out[0]。"""
        np.random.seed(10)
        seq = 200
        q = np.random.randn(seq, 64)
        k = np.random.randn(seq, 64)
        v = np.random.randn(seq, 64)

        out1 = self.attn.sliding_window_attn(q, k, v, local_window=128)

        k2 = k.copy(); k2[1:] += 100.0
        v2 = v.copy(); v2[1:] += 100.0
        out2 = self.attn.sliding_window_attn(q, k2, v2, local_window=128)

        # position 0 只看 position 0，out[0] 应完全不变
        assert np.allclose(out1[0], out2[0], atol=1e-5)

    def test_position_1000_only_attends_to_872_to_1000(self):
        """position 1000 的窗口是 [872, 1000]：扰动 position 500 不影响 out[1000]。"""
        np.random.seed(11)
        seq = 1200
        q = np.random.randn(seq, 64)
        k = np.random.randn(seq, 64)
        v = np.random.randn(seq, 64)

        out1 = self.attn.sliding_window_attn(q, k, v, local_window=128)

        # 扰动 position 500（在 [872,1000] 之外）
        k2 = k.copy(); k2[500] += 999.0
        v2 = v.copy(); v2[500] += 999.0
        out2 = self.attn.sliding_window_attn(q, k2, v2, local_window=128)

        # out[1000] 不应改变
        assert np.allclose(out1[1000], out2[1000], atol=1e-4)
        # out[900] 的窗口是 [772, 900]，position 500 也在窗外
        assert np.allclose(out1[900], out2[900], atol=1e-4)
        # out[600] 的窗口是 [472, 600]，position 500 在窗内 → out[600] 应变
        assert not np.allclose(out1[600], out2[600], atol=1e-2)

    def test_mask_weights_outside_window_are_zero(self):
        """直接验证：把 k/v 全部置零后，窗口外位置的 attention 输出
        不贡献任何东西（通过只让窗口内 token 非零来反证）。"""
        np.random.seed(12)
        seq = 300
        q = np.random.randn(seq, 64)
        # 只让 position 200 非零
        v = np.zeros((seq, 64))
        v[200] = 1.0
        k = np.random.randn(seq, 64)  # k 随机，让 attention score 有区分度

        out = self.attn.sliding_window_attn(q, k, v, local_window=128)
        # position 250 的窗口是 [122, 250]，包含 200 → out[250] 应非零
        assert np.linalg.norm(out[250]) > 1e-4
        # position 100 的窗口是 [0, 100]，不包含 200 → out[100] 应为 0
        assert np.allclose(out[100], 0.0, atol=1e-6)


# ======================================================================
# 3. select_top_blocks
# ======================================================================
class TestSelectTopBlocks:
    """top-16 块选择：输出 shape=(16*32, d_model)=(512, d_model)。"""

    def setup_method(self):
        self.attn = SRSWAAttention(
            d_model=64, n_heads=4, block_size=32, top_k_blocks=16,
        )

    def test_output_shape_512(self):
        tokens = np.random.randn(1000, 64)
        out = self.attn.select_top_blocks(tokens, top_k=16, block_size=32)
        assert out.shape == (16 * 32, 64) == (512, 64)

    def test_selects_top_k_blocks(self):
        """人为放大某一块的 norm，验证它被选入 top-k。"""
        np.random.seed(20)
        # 200 token = 7 块（最后一块不满）
        tokens = np.random.randn(200, 64) * 0.1
        # 把 block 3（positions 96..127）整体放大
        tokens[96:128] += 5.0

        out = self.attn.select_top_blocks(tokens, top_k=4, block_size=32)
        assert out.shape == (4 * 32, 64) == (128, 64)
        # 放大过的 token 范数很大，必然被选入 → out 中应存在大数值
        assert np.any(np.abs(out) > 1.0)

    def test_keeps_relative_order(self):
        """选中的块按原始时间顺序拼接（不打乱位置）。"""
        np.random.seed(21)
        tokens = np.random.randn(200, 64)
        # 让 block 5 (160..191) 和 block 1 (32..63) 最显著
        tokens[160:192] += 3.0
        tokens[32:64] += 2.5

        out = self.attn.select_top_blocks(tokens, top_k=2, block_size=32)
        assert out.shape == (64, 64)
        # out 前 32 行应对应 block 1（positions 32..63），
        # 后 32 行应对应 block 5（positions 160..191），因为按原顺序拼。
        assert np.allclose(out[:32], tokens[32:64], atol=1e-5)
        assert np.allclose(out[32:], tokens[160:192], atol=1e-5)

    def test_fewer_blocks_than_k(self):
        """总块数 < k 时，返回所有块（不报错）。"""
        tokens = np.random.randn(50, 64)  # 2 块
        out = self.attn.select_top_blocks(tokens, top_k=16, block_size=32)
        # 2 块 × 32 = 64 token（最后一块零填充）
        assert out.shape == (2 * 32, 64)


# ======================================================================
# 4. forward
# ======================================================================
class TestForward:
    """完整前向：shape / page_boundaries / alpha 融合。"""

    def setup_method(self):
        self.attn = SRSWAAttention(
            d_model=64, n_heads=4,
            ref_set_size=512, local_window=128,
            block_size=32, top_k_blocks=16, alpha=0.5,
        )

    def test_output_shape_three_pages(self):
        total = 3 * TOKENS_PER_PAGE  # 819
        q = np.random.randn(total, 64)
        k = np.random.randn(total, 64)
        v = np.random.randn(total, 64)
        out = self.attn.forward(q, k, v, page_boundaries=[0, 273, 546])
        assert out.shape == (total, 64)

    def test_page_boundaries_grouping(self):
        """page_boundaries 正确分组（2 页），forward 不报错。"""
        total = 2 * TOKENS_PER_PAGE
        q = np.random.randn(total, 64)
        k = np.random.randn(total, 64)
        v = np.random.randn(total, 64)
        out = self.attn.forward(q, k, v, page_boundaries=[0, 273])
        assert out.shape == (total, 64)

    def test_alpha_one_is_global_only(self):
        """alpha=1.0 → 输出等于纯全局参考注意力。"""
        attn_g = SRSWAAttention(
            d_model=64, n_heads=4, ref_set_size=512,
            local_window=128, block_size=32, top_k_blocks=16, alpha=1.0,
        )
        np.random.seed(30)
        total = 3 * TOKENS_PER_PAGE
        q = np.random.randn(total, 64)
        k = np.random.randn(total, 64)
        v = np.random.randn(total, 64)
        out = attn_g.forward(q, k, v, [0, 273, 546])

        # 手工算全局分支
        ref_K = attn_g.build_reference_set(k, page_count=3)
        ref_V = attn_g.build_reference_set(v, page_count=3)
        manual = attn_g._scaled_dot_product(q, ref_K, ref_V, mask=None)
        assert np.allclose(out, manual, atol=1e-5)

    def test_alpha_zero_is_local_only(self):
        """alpha=0.0 → 输出等于纯局部滑动窗口。"""
        attn_l = SRSWAAttention(
            d_model=64, n_heads=4, ref_set_size=512,
            local_window=128, block_size=32, top_k_blocks=16, alpha=0.0,
        )
        np.random.seed(31)
        total = 3 * TOKENS_PER_PAGE
        q = np.random.randn(total, 64)
        k = np.random.randn(total, 64)
        v = np.random.randn(total, 64)
        out = attn_l.forward(q, k, v, [0, 273, 546])

        manual = attn_l.sliding_window_attn(q, k, v, local_window=128)
        assert np.allclose(out, manual, atol=1e-5)

    def test_global_and_local_differ(self):
        """全局分支和局部分支输出应不同（否则 alpha 没意义）。"""
        attn_g = SRSWAAttention(d_model=64, n_heads=4, alpha=1.0)
        attn_l = SRSWAAttention(d_model=64, n_heads=4, alpha=0.0)
        np.random.seed(32)
        total = 3 * TOKENS_PER_PAGE
        q = np.random.randn(total, 64)
        k = np.random.randn(total, 64)
        v = np.random.randn(total, 64)
        out_g = attn_g.forward(q, k, v, [0, 273, 546])
        out_l = attn_l.forward(q, k, v, [0, 273, 546])
        assert not np.allclose(out_g, out_l, atol=1e-3)


# ======================================================================
# 5. OCRCrossPageSRSWA
# ======================================================================
class TestOCRCrossPageSRSWA:
    """跨页 OCR 融合器：文本→token、多页 PAGE marker。"""

    def setup_method(self):
        self.merger = OCRCrossPageSRSWA(d_model=64, n_heads=4)

    def test_text_to_tokens_shape(self):
        tokens = self.merger.text_to_tokens("你好世界", d_model=64)
        assert tokens.shape == (4, 64)

    def test_text_to_tokens_deterministic(self):
        """同一文本两次生成向量一致。"""
        t1 = self.merger.text_to_tokens("abc", d_model=64)
        t2 = self.merger.text_to_tokens("abc", d_model=64)
        assert np.allclose(t1, t2)

    def test_text_to_tokens_empty(self):
        tokens = self.merger.text_to_tokens("", d_model=64)
        assert tokens.shape == (0, 64)

    def test_long_page_truncated_to_273(self):
        long_text = "字" * 1000
        tok = self.merger._page_to_fixed_tokens(long_text)
        assert tok.shape == (TOKENS_PER_PAGE, 64) == (273, 64)

    def test_short_page_padded_to_273(self):
        tok = self.merger._page_to_fixed_tokens("短")
        assert tok.shape == (273, 64)
        # position 1..272 应为零（只有 1 个字符）
        assert np.allclose(tok[1:], 0.0, atol=1e-6)

    def test_three_pages_produce_two_page_markers(self):
        """3 页输入 → 输出含 2 个 PAGE_BREAK。"""
        pages = ["第一页内容", "第二页内容", "第三页内容"]
        out = self.merger.merge_pages_with_attention(pages)
        assert out.count(PAGE_BREAK) == 2
        # 三页原文都在输出里
        assert "第一页内容" in out
        assert "第二页内容" in out
        assert "第三页内容" in out

    def test_single_page_no_marker(self):
        out = self.merger.merge_pages_with_attention(["单页内容"])
        assert PAGE_BREAK not in out
        assert out == "单页内容"

    def test_empty_pages_list(self):
        assert self.merger.merge_pages_with_attention([]) == ""

    def test_ten_pages_produce_nine_markers(self):
        """10 页 → 9 个 PAGE marker（验证多页扩展性）。"""
        pages = [f"第{i}页文本" for i in range(1, 11)]
        out = self.merger.merge_pages_with_attention(pages)
        assert out.count(PAGE_BREAK) == 9

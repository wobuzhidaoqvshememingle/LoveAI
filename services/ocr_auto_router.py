# -*- coding: utf-8 -*-
"""OCR 跨页融合自动路由：能跑 VLM 就走 SR-SWA，不能就退回规则后处理。

设计目标：
  - 上层（t4_screenshots.collect 等批量多页 OCR 场景）只调用
    :func:`ocr_cross_page_factory` 拿到一个带 ``merge_pages(pages)`` 方法的融合器；
  - 融合器内部按 mode 路由到 SR-SWA（主方案）或规则后处理（平替方案）；
  - 任何检测失败 / 初始化异常都优雅降级到 rule_based，绝不阻断主流程。

两个融合器接口完全一致：
    merger.merge_pages(pages: list[str]) -> str
"""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
from typing import List, Literal

from services.runtime_paths import models_local_dir

logger = logging.getLogger(__name__)

OCRCrossPageMode = Literal["auto", "sr_swa", "rule_based", "node_aware"]

#: VLM 显存阈值（MB）。4-bit 量化小 VLM 至少要 ~3.5GB。
_VRAM_THRESHOLD_MB = 3500

#: 模型本地根目录（随 runtime_paths 解析，冻结态/搬家后自适应）。
_MODELS_DIR = models_local_dir()

#: 视为"本地有模型"的后缀。
_MODEL_SUFFIXES = (".gguf", ".safetensors", ".bin", ".onnx")


# ---------------------------------------------------------------------------
# 能力检测
# ---------------------------------------------------------------------------

def _has_local_model() -> bool:
    """检查 models_local 下有没有任何模型权重文件（浅层递归，最多下钻 3 层）。"""
    if not os.path.isdir(_MODELS_DIR):
        return False
    # 最多遍历三层，避免扫到 LoRA 子目录无限深
    max_depth = 3
    base_depth = _MODELS_DIR.rstrip(os.sep).count(os.sep)
    for root, dirs, files in os.walk(_MODELS_DIR):
        depth = root.rstrip(os.sep).count(os.sep) - base_depth
        if depth >= max_depth:
            dirs[:] = []
        for fn in files:
            if fn.lower().endswith(_MODEL_SUFFIXES):
                # 跳过 adapter_config.json / training_args.bin 这类非权重
                low = fn.lower()
                if low in ("training_args.bin",):
                    continue
                if "adapter_config" in low:
                    continue
                return True
    return False


def detect_vlm_capability() -> Literal["sr_swa", "rule_based"]:
    """检测当前机器能不能跑 VLM / SR-SWA。

    检测项：
      1. 有没有 nvidia-smi？（没有 GPU → rule_based）
      2. 有 GPU 的话，显存够不够 4-bit VLM（>3.5GB）？
      3. 本地有没有任何模型权重文件？

    任何一项不满足 → rule_based；全部满足 → sr_swa。
    """
    # 1. 查 nvidia-smi
    if not shutil.which("nvidia-smi"):
        logger.info("ocr_auto_router: 无 nvidia-smi，回退规则后处理")
        return "rule_based"

    # 2. 查显存
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
        )
        first_line = result.stdout.strip().splitlines()[0] if result.stdout.strip() else ""
        mem_mb = float(first_line)
        if mem_mb < _VRAM_THRESHOLD_MB:
            logger.info(
                "ocr_auto_router: 显存 %.0fMB < %dMB，回退规则后处理",
                mem_mb, _VRAM_THRESHOLD_MB,
            )
            return "rule_based"
    except Exception as e:  # noqa: BLE001
        logger.warning("ocr_auto_router: nvidia-smi 查询失败: %s，回退规则后处理", e)
        return "rule_based"

    # 3. 查本地模型文件
    if not _has_local_model():
        logger.info("ocr_auto_router: models_local 下未找到模型权重，回退规则后处理")
        return "rule_based"

    logger.info("ocr_auto_router: 检测到 VLM 能力（GPU+显存+本地模型就绪），走 SR-SWA")
    return "sr_swa"


# ---------------------------------------------------------------------------
# 融合器封装（统一接口）
# ---------------------------------------------------------------------------

class _RuleBasedMerger:
    """规则后处理融合器（平替方案）。

    接口：``merge_pages(pages: list[str]) -> str``。
    分页处插 ``\\n\\n---\\n\\n``。
    """

    def merge_pages(self, pages: List[str]) -> str:
        from services.ocr_cross_page import merge_pages as _mp
        return _mp(pages)


class _SRSWAMerger:
    """SR-SWA 视觉注意力融合器（主方案）。

    接口：``merge_pages(pages: list[str]) -> str``。
    分页处插 ``\\n\\n=== PAGE BREAK ===\\n\\n``。
    """

    def __init__(self, sr_swa_instance=None) -> None:
        self._sr_swa = sr_swa_instance

    def _ensure(self):
        if self._sr_swa is None:
            from services.ocr_cross_page_sr_swa import OCRCrossPageSRSWA
            self._sr_swa = OCRCrossPageSRSWA()
        return self._sr_swa

    def merge_pages(self, pages: List[str]) -> str:
        return self._ensure().merge_pages_with_attention(pages)


# ---------------------------------------------------------------------------
# 工厂
# ---------------------------------------------------------------------------

def ocr_cross_page_factory(mode: OCRCrossPageMode = "auto"):
    """统一入口：返回跨页融合器实例。

    :param mode: ``"auto"`` | ``"sr_swa"`` | ``"rule_based"``
    :return: 带 ``merge_pages(pages: list[str]) -> str`` 方法的融合器对象。

    用法::

        merger = ocr_cross_page_factory("auto")
        merged = merger.merge_pages([page1, page2, page3])
    """
    if mode == "auto":
        try:
            mode = detect_vlm_capability()
        except Exception as e:  # noqa: BLE001
            logger.warning("ocr_auto_router: 自动检测异常: %s，强制回退 rule_based", e)
            mode = "rule_based"

    if mode == "sr_swa":
        try:
            from services.ocr_cross_page_sr_swa import OCRCrossPageSRSWA
            return _SRSWAMerger(OCRCrossPageSRSWA())
        except Exception as e:  # noqa: BLE001
            # SR-SWA 初始化失败（numpy 缺失 / 注意力模块异常等）→ 降级
            logger.warning("ocr_auto_router: SR-SWA 初始化失败: %s，降级 rule_based", e)
            return _RuleBasedMerger()

    if mode == "node_aware":
        # G7e-10 接线：节点感知跨页融合（services/ocr_node_aware_merger.py）。
        # 不按页数硬切，按 detect_page_break 的"事情节点"分组；节点内再走 SR-SWA
        # 或规则融合，节点间插 NODE_BREAK 强分隔。原先该模块零生产引用，现经本工厂可达。
        try:
            from services.ocr_node_aware_merger import NodeAwareCrossPageMerger
            sr_swa_enabled = (detect_vlm_capability() == "sr_swa")
            return NodeAwareCrossPageMerger(sr_swa_enabled=sr_swa_enabled)
        except Exception as e:  # noqa: BLE001
            logger.warning("ocr_auto_router: node_aware 初始化失败: %s，降级 rule_based", e)
            return _RuleBasedMerger()

    # 默认 / rule_based
    return _RuleBasedMerger()


__all__ = [
    "OCRCrossPageMode",
    "detect_vlm_capability",
    "ocr_cross_page_factory",
    "_RuleBasedMerger",
    "_SRSWAMerger",
]

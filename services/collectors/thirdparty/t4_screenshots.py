# -*- coding: utf-8 -*-
"""T4 任意来源"聊天截图文件夹"批量 OCR → 标准消息（本地 OCR，默认不上传）。

零/低风险、只读图片。按文件名排序逐张识别，跨张去重交给 store。
"""
from __future__ import annotations

import logging
import os
from typing import List, Optional

from ..base import (SourceAdapter, Message, Availability, RISK_LOW,
                    PLAT_THIRDPARTY, missing, ok)
from .. import env, vision

logger = logging.getLogger(__name__)

_IMG_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".webp")


class T4ScreenshotFolderAdapter(SourceAdapter):
    id = "T4_screenshot_ocr"
    name = "聊天截图文件夹批量OCR"
    platform = PLAT_THIRDPARTY
    requires = frozenset({"vision"})
    risk_level = RISK_LOW
    default_enabled = True
    local_runnable = True
    success_prior = 0.8
    produces_plaintext = True

    def available(self) -> Availability:
        if not env.ocr_available():
            return missing("本地 OCR 引擎不可用",
                           ["安装 rapidocr-onnxruntime（pip install rapidocr-onnxruntime）",
                            "或在设置中配置可用的本地视觉模型"])
        return ok("本地 OCR(rapidocr) 可用")

    def collect(self, folder: str = "", files: Optional[List[str]] = None,
                peer_name: Optional[str] = None, **opts) -> List[Message]:
        paths = self._gather(folder, files)
        out: List[Message] = []
        # 逐页收集原始 OCR 文本，供跨页融合使用（≥2 页才融合）
        page_texts: List[str] = []
        for p in paths:
            try:
                width = vision.image_width_of(p)
                result = vision.ocr_image(p)
                # 收集本页原始 OCR 文本（按行拼接），供跨页融合
                _lines = result.get("lines") or []
                _page_text = "\n".join(
                    (ln.get("text") or "").strip() for ln in _lines
                    if (ln.get("text") or "").strip()
                )
                if _page_text:
                    page_texts.append(_page_text)
                msgs = vision.parse_chat_ocr(result, width, source_id=self.id,
                                             peer_name=peer_name)
                out.extend(msgs)
            except Exception as e:  # 单张失败不阻断整批
                logger.warning("OCR 跳过 %s: %s", p, e)

        # 跨页融合（自动检测路由；≥2 页才做，单页直接跳过）
        if len(page_texts) >= 2 and out:
            try:
                from services.ocr_auto_router import ocr_cross_page_factory
                mode = opts.get("ocr_cross_page_mode", "auto")
                merger = ocr_cross_page_factory(mode)
                merged_text = merger.merge_pages(page_texts)
                if merged_text:
                    # 增量增强：挂到首条消息的 extra，不破坏既有返回结构
                    out[0].extra["cross_page_merged"] = merged_text
                    out[0].extra["cross_page_pages"] = len(page_texts)
                    out[0].extra["cross_page_mode"] = getattr(
                        merger.__class__, "__name__", "unknown"
                    )
                    logger.info(
                        "跨页融合完成: pages=%d merger=%s",
                        len(page_texts), type(merger).__name__,
                    )
            except Exception as e:  # 融合失败静默降级，回退逐张返回
                logger.warning("跨页融合失败，回退逐张返回: %s", e)
        return out

    @staticmethod
    def _gather(folder: str, files: Optional[List[str]]) -> List[str]:
        out: List[str] = []
        if files:
            out.extend(files)
        if folder and os.path.isdir(folder):
            for fn in sorted(os.listdir(folder)):
                if fn.lower().endswith(_IMG_EXT):
                    out.append(os.path.join(folder, fn))
        # 去重保序
        seen = set()
        uniq = []
        for p in out:
            ap = os.path.abspath(p)
            if ap not in seen:
                seen.add(ap)
                uniq.append(p)
        return uniq

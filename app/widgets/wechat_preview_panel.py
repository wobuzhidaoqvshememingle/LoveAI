# -*- coding: utf-8 -*-
"""微信实时预览面板（本地截图 + 本地 OCR，主线程 5s 轮询）。

设计要点：
- 构造时由外部注入 ``vision_monitor`` 实例（``services.wechat_vision_monitor.WechatVisionMonitor``），
  面板不自己 new、不 import 业务服务，便于单测与 offscreen 环境降级。
- 刷新全部在主线程跑（截图 + RapidOCR 本地很快，每 5s 一次），不起 QThread。
- 任何异常（找不到微信窗口 / PIL 截图失败 / OCR 报错）都吞掉并降级到灰色提示，
  绝不把面板或主窗口搞崩。
- OCR 文本最多保留最近 20 行（超出从头部滚掉旧行）。
"""

from __future__ import annotations

import logging
from collections import deque

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QTextEdit, QPushButton,
)

logger = logging.getLogger(__name__)

_REFRESH_INTERVAL_MS = 5000
_MAX_OCR_LINES = 20
_PLACEHOLDER_TEXT = "未找到微信窗口"


class WechatPreviewPanel(QWidget):
    """微信窗口实时画面 + 本地 OCR 文本预览面板。

    Parameters
    ----------
    vision_monitor:
        提供 ``capture_wechat_window() -> bytes|None`` 与 ``ocr_image(bytes) -> str``
        的实例；为 None 时面板仍能构造，仅停留在占位状态（便于 offscreen 测试）。
    parent:
        Qt 父控件。
    """

    def __init__(self, vision_monitor=None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._vision = vision_monitor
        self._paused = False
        self._ocr_lines: deque[str] = deque(maxlen=_MAX_OCR_LINES)

        self._build_ui()

        # 5s 轮询：截图 + OCR
        self._timer = QTimer(self)
        self._timer.setInterval(_REFRESH_INTERVAL_MS)
        self._timer.timeout.connect(self._refresh)
        self._timer.start()

        # 首屏立即刷一次，避免用户点开 Dock 后要干等 5s
        QTimer.singleShot(0, self._refresh)

    # ------------------------------------------------------------------ #
    # UI
    # ------------------------------------------------------------------ #
    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)

        # 标题栏
        title = QLabel("微信实时画面（本地OCR）")
        title.setStyleSheet(
            "color: #e5e5e8; font-size: 10pt; font-weight: 600;"
            "padding: 2px 0px;"
        )
        title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        lay.addWidget(title)

        # 上部：截图缩略图（约 300x220）
        self._image_label = QLabel(_PLACEHOLDER_TEXT)
        self._image_label.setAlignment(Qt.AlignCenter)
        self._image_label.setMinimumSize(300, 220)
        self._image_label.setStyleSheet(
            "QLabel { background: rgba(255,255,255,0.04);"
            "color: #71717a; border: 1px solid rgba(255,255,255,0.08);"
            "border-radius: 6px; }"
        )
        # 让 QLabel 内部 pixmap 按比例缩放并填满自身宽度
        self._image_label.setScaledContents(False)
        lay.addWidget(self._image_label, stretch=2)

        # 下部：OCR 只读文本（约 300x150）
        self._ocr_edit = QTextEdit()
        self._ocr_edit.setReadOnly(True)
        self._ocr_edit.setMinimumSize(300, 150)
        self._ocr_edit.setPlaceholderText("OCR 文本将在这里出现…")
        self._ocr_edit.setStyleSheet(
            "QTextEdit { background: rgba(0,0,0,0.25); color: #d4d4d8;"
            "border: 1px solid rgba(255,255,255,0.08); border-radius: 6px;"
            "padding: 4px 6px; font-size: 9pt; }"
        )
        lay.addWidget(self._ocr_edit, stretch=1)

        # 底部：暂停/恢复
        self._toggle_btn = QPushButton("暂停刷新")
        self._toggle_btn.setCheckable(False)
        self._toggle_btn.clicked.connect(self._on_toggle_pause)
        self._toggle_btn.setStyleSheet(
            "QPushButton { color: #e5e5e8; background: rgba(255,255,255,0.06);"
            "border: 1px solid rgba(255,255,255,0.10); border-radius: 6px;"
            "padding: 6px 10px; }"
            "QPushButton:hover { background: rgba(255,255,255,0.12); color: #fff; }"
        )
        lay.addWidget(self._toggle_btn)

    # ------------------------------------------------------------------ #
    # 刷新循环
    # ------------------------------------------------------------------ #
    def _on_toggle_pause(self) -> None:
        self._paused = not self._paused
        try:
            if self._paused:
                self._timer.stop()
                self._toggle_btn.setText("恢复刷新")
            else:
                self._timer.start()
                self._toggle_btn.setText("暂停刷新")
                # 恢复后立刻刷一次，避免用户以为卡死
                self._refresh()
        except Exception as e:  # pragma: no cover - 防御性
            logger.debug("暂停/恢复切换失败: %s", e)

    def _refresh(self) -> None:
        """单次刷新。

        安全红线（2026-11-02 拍板）：
        - config.vision_monitor_enabled=false（默认）时【禁止】调
          vision.capture_wechat_window()（其内部 FindWindowW("微信")+PrintWindow
          直抓本机微信句柄）——这是"config 关了还在抓帧闪退"的根因。
        - 优先走 safe_wechat_listener（远程镜像/录屏式，不碰微信句柄）的事件日志；
        - safe 未就绪时降级为"不抓窗、只显示提示文案"。
        """
        # ① 本地抓窗总闸：默认关。只有 config 显式 true 才允许直抓本机微信句柄。
        if not self._local_capture_enabled():
            # ② 优先读 safe_wechat_listener 的事件日志（不碰微信句柄）
            preview = self._read_safe_listener_preview()
            if preview:
                self._show_placeholder("远程镜像模式（safe_wechat_listener）")
                self._append_ocr(preview)
            else:
                self._show_placeholder(
                    "本地抓窗已禁用\n(config.vision_monitor_enabled=false)\n"
                    "远程镜像未启动"
                )
            return

        # ③ 仅当 config 显式开启本地抓窗，才允许调 vision.capture_wechat_window()
        if self._vision is None:
            self._show_placeholder("未注入 vision_monitor")
            return

        # 1) 截图
        png_bytes: bytes | None = None
        try:
            png_bytes = self._vision.capture_wechat_window()
        except Exception as e:
            logger.debug("capture_wechat_window 异常: %s", e)
            png_bytes = None

        if not png_bytes:
            self._show_placeholder(_PLACEHOLDER_TEXT)
        else:
            self._show_image(png_bytes)

        # 2) OCR（截图拿到才跑；没截图时不清空旧文本，避免闪烁）
        if png_bytes:
            try:
                text = self._vision.ocr_image(png_bytes) or ""
            except Exception as e:
                logger.debug("ocr_image 异常: %s", e)
                text = ""
            if text.strip():
                self._append_ocr(text)

    # ------------------------------------------------------------------ #
    # 配置门控 + safe 远程镜像读取
    # ------------------------------------------------------------------ #
    def _local_capture_enabled(self) -> bool:
        """读 config：vision_monitor_enabled。默认 False（禁止直抓本机微信句柄）。"""
        try:
            import json
            from pathlib import Path
            root = Path(__file__).resolve().parents[2]  # app/widgets -> app -> 工程根
            for cand in (root / "data" / "config.json", root / "config.json"):
                if cand.exists():
                    cfg = json.loads(cand.read_text(encoding="utf-8"))
                    # 与 app/application.py 对齐：统一读 wechat.vision_monitor_enabled
                    # （默认 False，禁止直抓本机微信句柄）；旧版读顶层 vision_monitor_enabled
                    # 在 config.json 中不存在，恒为 False，与强制 false 口径虽同值但路径不一致。
                    wechat_cfg = cfg.get("wechat", {}) or {}
                    return bool(wechat_cfg.get("vision_monitor_enabled", False))
        except Exception as e:
            logger.debug("读 vision_monitor_enabled 失败（按关闭处理）: %s", e)
        return False

    def _read_safe_listener_preview(self) -> str:
        """读 safe_wechat_listener 的事件日志最后一条 preview（不碰微信句柄）。

        safe 未启动 / 未配 region / 文件不存在 → 返回空串。
        """
        try:
            import json
            from pathlib import Path
            log = (
                Path(__file__).resolve().parents[2]
                / "services" / "loveai_gpt" / "python" / "events.log.jsonl"
            )
            if not log.exists():
                return ""
            lines = log.read_text(encoding="utf-8").splitlines()
            for line in reversed(lines[-50:]):
                line = line.strip()
                if not line:
                    continue
                try:
                    evt = json.loads(line)
                except Exception:
                    continue
                if evt.get("event") == "wechat_new_message":
                    p = evt.get("payload") or {}
                    preview = str(p.get("preview") or "").strip()
                    if preview:
                        return f"[safe] {preview}"
        except Exception as e:
            logger.debug("读 safe 事件日志失败: %s", e)
        return ""

    def _show_placeholder(self, msg: str) -> None:
        try:
            self._image_label.setPixmap(QPixmap())
            self._image_label.setText(msg)
            self._image_label.setStyleSheet(
                "QLabel { background: rgba(255,255,255,0.04);"
                "color: #71717a; border: 1px solid rgba(255,255,255,0.08);"
                "border-radius: 6px; }"
            )
        except Exception as e:  # pragma: no cover - 防御性
            logger.debug("占位渲染失败: %s", e)

    def _show_image(self, png_bytes: bytes) -> None:
        try:
            pm = QPixmap()
            if not pm.loadFromData(png_bytes, "PNG"):
                # 解码失败 → 退化为占位
                self._show_placeholder("截图解码失败")
                return
            # 缩放到 QLabel 当前宽度，保持比例；取面板可用宽度作为目标宽
            target_w = max(1, self._image_label.width())
            scaled = pm.scaledToWidth(
                target_w,
                Qt.SmoothTransformation,
            )
            self._image_label.setPixmap(scaled)
            # 清掉占位文字（setPixmap 后 text 自动隐藏，双保险）
            self._image_label.setText("")
        except Exception as e:
            logger.debug("渲染截图失败: %s", e)
            self._show_placeholder("渲染失败")

    def _append_ocr(self, text: str) -> None:
        """把新 OCR 文本按行追加进 deque，并整体重渲染到 QTextEdit。

        保留最近 _MAX_OCR_LINES 行；同一帧里可能有多行，按 \\n 拆。
        """
        try:
            for line in text.splitlines():
                line = line.strip()
                if line:
                    self._ocr_lines.append(line)
            self._ocr_edit.setPlainText("\n".join(self._ocr_lines))
            # 滚动到底部，让最新一行可见
            try:
                sb = self._ocr_edit.verticalScrollBar()
                sb.setValue(sb.maximum())
            except Exception:
                pass
        except Exception as e:
            logger.debug("追加 OCR 文本失败: %s", e)

    # ------------------------------------------------------------------ #
    # 外部控制（供主窗口/Dock 调用）
    # ------------------------------------------------------------------ #
    def is_paused(self) -> bool:
        return self._paused

    def pause(self) -> None:
        if not self._paused:
            self._on_toggle_pause()

    def resume(self) -> None:
        if self._paused:
            self._on_toggle_pause()

    def shutdown(self) -> None:
        """主窗口关闭时停掉 timer，避免 5s 后还在截屏/OCR。"""
        try:
            if self._timer is not None:
                self._timer.stop()
        except Exception:
            pass

# -*- coding: utf-8 -*-
"""
关系危机预警 + 性别自动切换 面板（需求 23.9 / 24.1.13，2026-10-27 子代理167812 真建 UI）
- 危机预警：直连 ServiceFacade.get_crisis_alert(pid)（内部调 services.batch6_tasks.crisis_alert 黄/橙/红三级）
- 性别自动切：按钮触发 ServiceFacade.auto_detect_gender(pid)（内部调 services.batch7_group3.detect_gender + 回写 persons.gender）
- 不写死任何业务数据：数据全部来自 facade 真实返回；facade 不可用时空态兜底
"""
from __future__ import annotations

import logging

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
)

logger = logging.getLogger(__name__)

# 预警等级配色（与 main_window 深色主题一致）
_LEVEL_COLOR = {
    "正常": "#71717a",
    "黄": "#eab308",
    "橙": "#f97316",
    "红": "#ef4444",
}


class CrisisGenderPanel(QWidget):
    """关系危机预警展示 + 性别自动切换入口（数据全部走 facade 真实接口）。"""

    # 性别自动切换成功后回抛 {detected, prev, to}，供 main_window 同步性别输入框
    genderChanged = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._facade = None
        self._pid = ""

        self.setStyleSheet(
            "CrisisGenderPanel { background: rgba(255,255,255,0.04);"
            " border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; }"
        )
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(8)

        # ---- 危机预警区 ----
        root.addWidget(QLabel("<b style='color:#e5e5e8'>⚠ 关系危机预警</b>"))
        row1 = QHBoxLayout()
        self._level_label = QLabel("—")
        self._level_label.setAlignment(Qt.AlignCenter)
        self._level_label.setStyleSheet(
            "QLabel { font-size: 16px; font-weight: 700; padding: 4px 14px;"
            " border-radius: 8px; background: rgba(255,255,255,0.06); }")
        row1.addWidget(self._level_label)
        self._score_label = QLabel("信号分 —")
        self._score_label.setStyleSheet("color:#a1a1aa;")
        row1.addWidget(self._score_label, stretch=1)
        root.addLayout(row1)
        self._repair_label = QLabel("")
        self._repair_label.setStyleSheet("color:#f4d03f;")
        self._repair_label.setWordWrap(True)
        root.addWidget(self._repair_label)

        # ---- 性别自动切区 ----
        root.addWidget(QLabel("<b style='color:#e5e5e8'>⚧ 性别自动识别切换</b>"))
        row2 = QHBoxLayout()
        self._gender_now_label = QLabel("当前：?")
        self._gender_now_label.setStyleSheet("color:#e5e5e8;")
        row2.addWidget(self._gender_now_label, stretch=1)
        self._detect_btn = QPushButton("从最近聊天自动识别并切换")
        self._detect_btn.setStyleSheet(
            "QPushButton { color:#fff; background:#6366f1; padding:6px 10px;"
            " border-radius:8px; border:none; }"
            "QPushButton:hover { background:#7c7ff5; }")
        self._detect_btn.clicked.connect(self._on_detect_gender)
        row2.addWidget(self._detect_btn)
        root.addLayout(row2)
        self._gender_result_label = QLabel("")
        self._gender_result_label.setStyleSheet("color:#34d399;")
        self._gender_result_label.setWordWrap(True)
        root.addWidget(self._gender_result_label)

    # ------------------------------------------------------------------ #
    # 数据接口（全部走 facade，不写死）
    # ------------------------------------------------------------------ #
    def set_person(self, facade, person_id: str) -> None:
        """绑定 facade 与当前对象 id，随后自动拉一次危机预警。"""
        self._facade = facade
        self._pid = person_id or ""
        self.load_crisis()

    def load_crisis(self) -> None:
        """调 ServiceFacade.get_crisis_alert(pid) 渲染预警等级。"""
        if not self._facade or not self._pid:
            self._level_label.setText("无对象")
            return
        try:
            resp = self._facade.get_crisis_alert(self._pid)
        except Exception as e:  # noqa: BLE001
            self._level_label.setText("取数失败")
            logger.debug("危机预警拉取异常: %s", e)
            return
        if not resp.get("ok"):
            self._level_label.setText("不可用")
            return
        data = resp.get("data") or {}
        level = str(data.get("level", "正常"))
        color = _LEVEL_COLOR.get(level, "#71717a")
        self._level_label.setText(level)
        self._level_label.setStyleSheet(
            f"QLabel {{ font-size:16px; font-weight:700; padding:4px 14px;"
            f" border-radius:8px; color:{color}; background:rgba(255,255,255,0.06); }}")
        self._score_label.setText(f"信号分 {data.get('score', '—')}")
        repair = data.get("repair_task")
        self._repair_label.setText(repair or "（无修复任务，关系平稳）")

    def set_current_gender_text(self, text: str) -> None:
        """由 main_window 同步当前性别（展示用，不触发回写）。"""
        self._gender_now_label.setText(f"当前：{text or '?'}")

    def _on_detect_gender(self) -> None:
        """按钮：调 ServiceFacade.auto_detect_gender(pid) 真实识别+回写。"""
        if not self._facade or not self._pid:
            self._gender_result_label.setText("（未选中对象）")
            return
        self._detect_btn.setEnabled(False)
        self._gender_result_label.setText("识别中…")
        try:
            resp = self._facade.auto_detect_gender(self._pid)
        except Exception as e:  # noqa: BLE001
            self._gender_result_label.setText(f"识别异常: {e}")
            self._detect_btn.setEnabled(True)
            return
        self._detect_btn.setEnabled(True)
        if not resp.get("ok"):
            self._gender_result_label.setText(f"识别失败: {resp.get('error', '')}")
            return
        d = resp.get("data") or {}
        detected = d.get("detected", "未知")
        if d.get("switched"):
            self._gender_result_label.setText(
                f"识别为「{detected}」，已自动切换 {d.get('prev') or '空'} → {d.get('to')}")
            self.genderChanged.emit(d)
        else:
            self._gender_result_label.setText(
                f"识别为「{detected}」" + ("，与当前记录一致，无需切换" if detected != "未知" else "，证据不足"))

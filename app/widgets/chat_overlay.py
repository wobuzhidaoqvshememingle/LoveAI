"""
LoveAI-v2 代聊悬浮窗（ChatOverlay）
- 无边框 / 置顶 / Tool 窗口
- 弹幕区 + 3 张回复建议卡片 + 底部输入框
- 跟随微信窗口右侧，整窗拖拽
"""

import os
import logging

from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QGroupBox, QScrollArea, QFrame, QSizePolicy,
)

from app.service_facade import ServiceFacade
from app.signals import get_signals
from app.widgets.common.danmaku_label import DanmakuLabel
from app.widgets.common.gilded_button import GildedButton

logger = logging.getLogger(__name__)

# B-26：弹幕区同时保留的最大条数（不含末尾 stretch）
MAX_DANMAKU = 8


def _load_qss(window: QWidget) -> None:
    """加载 main.qss（可选）。"""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        root = os.path.dirname(os.path.dirname(os.path.dirname(here)))
        qss_path = os.path.join(root, "resources", "qss", "main.qss")
        if os.path.exists(qss_path):
            with open(qss_path, encoding="utf-8") as f:
                window.setStyleSheet(f.read())
    except Exception:
        logger.debug("QSS 加载失败", exc_info=True)


class _ReplyCard(QGroupBox):
    """单张回复建议卡片：回复文本 + 风格标签 + 预期反应 + 好感度概率 + 填入按钮。"""

    def __init__(self, reply_text: str = "", style: str = "",
                 outcome_prob: str = "", risk_level: str = "", parent=None):
        super().__init__(parent)
        self.setStyleSheet(
            "QGroupBox { color: #f4d03f; border: 1px solid #8a7a20;"
            "border-radius: 6px; margin-top: 6px; padding: 6px; }"
        )
        v = QVBoxLayout(self)
        v.setSpacing(4)

        self._text_lbl = QLabel(reply_text or "（生成中…）")
        self._text_lbl.setWordWrap(True)
        self._text_lbl.setStyleSheet("color: #e0e0e0; background: transparent;")
        v.addWidget(self._text_lbl)

        meta = QHBoxLayout()
        self._style_lbl = QLabel(f"<span style='color:#ffd54f'>[{style}]</span>" if style else "")
        self._outcome_lbl = QLabel(f"后续: {outcome_prob}" if outcome_prob else "")
        self._risk_lbl = QLabel(f"风险: {risk_level}" if risk_level else "")
        for w in (self._style_lbl, self._outcome_lbl, self._risk_lbl):
            w.setStyleSheet("color: #b0b0c0; background: transparent; font-size: 9pt;")
            meta.addWidget(w)
        meta.addStretch(1)
        v.addLayout(meta)

        self._fill_btn = GildedButton("一键发送")
        self._fill_btn.set_gold_level(2)
        self._fill_btn.setFixedHeight(26)
        v.addWidget(self._fill_btn)

    def update_content(self, reply_text: str, style: str = "",
                       outcome_prob: str = "", risk_level: str = "") -> None:
        self._text_lbl.setText(reply_text or "（无内容）")
        self._style_lbl.setText(f"<span style='color:#ffd54f'>[{style}]</span>" if style else "")
        self._outcome_lbl.setText(f"后续: {outcome_prob}" if outcome_prob else "")
        self._risk_lbl.setText(f"风险: {risk_level}" if risk_level else "")


class ChatOverlay(QWidget):
    """代聊悬浮窗。"""

    def __init__(self, facade: ServiceFacade, parent: QWidget = None):
        super().__init__(parent)
        self._facade = facade
        self._signals = get_signals()
        self._drag_pos: QPoint | None = None
        # P2-9：存完整候选（text + style_id + style_name），用于"用这条"按钮写 outcome
        self._current_candidates: list[dict] = [{}, {}, {}]
        # 向后兼容：旧代码仍按 list[str] 读文本
        self._current_reply_texts: list[str] = ["", "", ""]
        # N2：缓存本轮对方刚发进来的最后一条消息，供写 outcome 时当 context（否则 hash 全同）
        self._last_incoming_text: str = ""
        # B-25：连续跟丢微信窗口计数，>=3 次弹黄色提示
        self._wechat_not_found_streak: int = 0

        # 窗口标志：无边框 + 置顶 + Tool（不显示任务栏）
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setFixedWidth(360)
        self.setStyleSheet("background-color: #0f0f1a;")
        _load_qss(self)

        self._build_ui()
        self._connect_signals()

        # 跟随微信窗口的定时器
        self._follow_timer = QTimer(self)
        self._follow_timer.setInterval(500)
        self._follow_timer.timeout.connect(self._follow_wechat)
        self._follow_timer.start()

    # ------------------------------------------------------------------ #
    def _build_ui(self) -> None:
        v = QVBoxLayout(self)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(6)

        # 顶部：昵称 + 收起按钮 + 关闭按钮
        top = QHBoxLayout()
        self._name_label = QLabel("代聊 · 未选择对象")
        self._name_label.setStyleSheet("color: #f4d03f; font-weight: bold;")
        top.addWidget(self._name_label, stretch=1)
        # 收起/展开按钮（借鉴 TalkTact：默认收起，点按钮才展开卡片）
        self._toggle_btn = QPushButton("▾")
        self._toggle_btn.setFixedSize(22, 22)
        self._toggle_btn.setStyleSheet(
            "QPushButton { color: #f4d03f; background: transparent; border: none; font-weight: bold; }"
            "QPushButton:hover { color: #fff; }"
        )
        self._toggle_btn.setToolTip("收起/展开回复卡片")
        self._toggle_btn.clicked.connect(self._toggle_cards)
        top.addWidget(self._toggle_btn)
        close_btn = QPushButton("×")
        close_btn.setFixedSize(22, 22)
        close_btn.setStyleSheet(
            "QPushButton { color: #ef5350; background: transparent; border: none; font-weight: bold; }"
            "QPushButton:hover { color: #ff8a80; }"
        )
        close_btn.clicked.connect(self.hide)
        top.addWidget(close_btn)
        v.addLayout(top)

        # B-25：微信窗口未找到提示（黄色，独立于弹幕区）
        self._wechat_warn = QLabel("⚠️ 未检测到微信窗口，请启动微信")
        self._wechat_warn.setStyleSheet(
            "color: #ffb300; background: #1a1400; border: 1px solid #ffb300;"
            " padding: 3px 6px; font-size: 9pt; border-radius: 3px;"
        )
        self._wechat_warn.setWordWrap(True)
        self._wechat_warn.hide()
        v.addWidget(self._wechat_warn)

        # 弹幕区（可滚动）
        self._danmaku_scroll = QScrollArea()
        self._danmaku_scroll.setWidgetResizable(True)
        self._danmaku_scroll.setFixedHeight(110)
        self._danmaku_scroll.setStyleSheet(
            "QScrollArea { border: 1px dashed #3a3a5a; background: #0a0a12; }"
        )
        self._danmaku_container = QWidget()
        self._danmaku_container.setObjectName("danmakuArea")
        self._danmaku_container.setStyleSheet("background: #0a0a12;")
        self._danmaku_layout = QVBoxLayout(self._danmaku_container)
        self._danmaku_layout.setContentsMargins(6, 6, 6, 6)
        self._danmaku_layout.setSpacing(4)
        self._danmaku_layout.addStretch(1)
        self._danmaku_scroll.setWidget(self._danmaku_container)
        v.addWidget(self._danmaku_scroll)

        # 回复建议区（3 张卡片）
        self._reply_cards: list[_ReplyCard] = []
        for i in range(3):
            card = _ReplyCard()
            self._reply_cards.append(card)
            self._danmaku_layout.parentWidget()  # no-op，保持引用
            v.addWidget(card)
            card._fill_btn.clicked.connect(lambda _checked, idx=i: self._fill_to_wechat(idx))

        # 底部输入框
        bottom = QHBoxLayout()
        self._input = QLineEdit()
        self._input.setPlaceholderText("输入回复，回车发送到微信…")
        self._input.setStyleSheet(
            "QLineEdit { background: #16213e; color: #e0e0e0; border: 1px solid #8a7a20; padding: 5px; }"
        )
        self._input.returnPressed.connect(self._on_send)
        bottom.addWidget(self._input, stretch=1)
        send_btn = GildedButton("发")
        send_btn.set_gold_level(2)
        send_btn.setFixedWidth(40)
        send_btn.clicked.connect(self._on_send)
        bottom.addWidget(send_btn)
        v.addLayout(bottom)

    # ------------------------------------------------------------------ #
    # 收起/展开回复卡片（借鉴 TalkTact：默认收起，点按钮才展开）
    # ------------------------------------------------------------------ #
    def _toggle_cards(self) -> None:
        """收起/展开回复卡片区。默认展开，点按钮收起卡片，只留弹幕区+输入框。"""
        for card in self._reply_cards:
            card.setVisible(not card.isVisible())
        # 更新按钮图标
        if self._reply_cards and self._reply_cards[0].isVisible():
            self._toggle_btn.setText("▾")
        else:
            self._toggle_btn.setText("▸")

    # ------------------------------------------------------------------ #
    def _connect_signals(self) -> None:
        self._signals.new_message.connect(self._on_new_message)
        self._signals.analysis_ready.connect(self._on_analysis_ready)
        self._signals.person_switched.connect(self._on_person_switched)
        self._signals.hide_all_windows.connect(self.hide)
        self._signals.show_all_windows.connect(self.show)

    # ------------------------------------------------------------------ #
    # 微信跟随
    # ------------------------------------------------------------------ #
    def _follow_wechat(self) -> None:
        try:
            resp = self._facade.get_wechat_window_info()
            if not resp.get("ok"):
                self._on_wechat_lost()
                return
            info = resp.get("data") or {}
            if not info.get("found"):
                self._on_wechat_lost()
                return
            # 跟随成功：清零计数 + 隐藏提示
            self._on_wechat_found()
            wx_x = int(info.get("x", 0))
            wx_y = int(info.get("y", 0))
            wx_w = int(info.get("width", 0))
            wx_h = int(info.get("height", 0))
            # 放到微信右侧
            target_x = wx_x + wx_w + 8
            target_y = wx_y + 20
            self.move(target_x, target_y)
        except Exception:
            self._on_wechat_lost()

    def _on_wechat_lost(self) -> None:
        """B-25：跟丢微信窗口，连续 3 次后显示黄色提示。"""
        self._wechat_not_found_streak += 1
        if self._wechat_not_found_streak >= 3:
            self._wechat_warn.show()

    def _on_wechat_found(self) -> None:
        """B-25：重新检测到微信窗口，清零计数并隐藏提示。"""
        if self._wechat_not_found_streak != 0 or self._wechat_warn.isVisible():
            self._wechat_not_found_streak = 0
            self._wechat_warn.hide()

    # ------------------------------------------------------------------ #
    # 信号回调
    # ------------------------------------------------------------------ #
    def _on_new_message(self, msg: dict) -> None:
        """收到新消息：弹一条弹幕并触发分析。"""
        content = msg.get("content", "")
        if not content:
            return
        direction = msg.get("direction", "in")
        emotion = "positive" if direction == "out" else "neutral"

        # N2：对方发来的消息缓存下来，写 outcome 时当 context（截断 200 字符）
        if direction not in ("out", "sent", "me"):
            self._last_incoming_text = (content or "")[:200]

        danmaku = DanmakuLabel(self._danmaku_container)
        danmaku.set_emotion(emotion, f"{'我:' if direction=='out' else '对方:'} {content[:60]}")
        # 插入到 stretch 之前
        self._danmaku_layout.insertWidget(self._danmaku_layout.count() - 1, danmaku)

        # B-26：超过 MAX_DANMAKU 条时移除最旧一条（stretch 占最后一个槽位）
        while self._danmaku_layout.count() - 1 > MAX_DANMAKU:
            oldest_item = self._danmaku_layout.itemAt(0)
            oldest = oldest_item.widget() if oldest_item is not None else None
            if oldest is None:
                break
            self._danmaku_layout.removeWidget(oldest)
            oldest.deleteLater()

        # 3 秒后淡出移除
        def _remove():
            try:
                self._danmaku_layout.removeWidget(danmaku)
                danmaku.deleteLater()
            except Exception:
                pass
        QTimer.singleShot(3000, _remove)

        # 2026-11-01 P1-5：不在 overlay 里再调 facade.analyze_chat——
        # service_facade.__init__:169 已全局监听 new_message 自动分析，
        # 这里再调一次会让同一条微信消息触发两遍完整分析。
        # overlay 只负责弹幕展示，等 analysis_ready 信号（_connect_signals:216）刷新卡片。
        # pid = msg.get("person_id") or self._current_pid()
        # if pid:
        #     self._facade.analyze_chat(content, pid)

    def _on_analysis_ready(self, payload: dict) -> None:
        data = payload.get("data") or {}
        # 期望 data.replies = [{text, style, outcome_prob, risk_level}, ...]
        replies = data.get("replies") or data.get("reply_options") or []
        # 重置候选槽，避免上一轮残留的 chosen 错配到新候选上
        self._current_candidates = [{}, {}, {}]
        self._current_reply_texts = ["", "", ""]
        for i, card in enumerate(self._reply_cards):
            if i < len(replies):
                r = replies[i]
                if isinstance(r, dict):
                    txt = r.get("text", r.get("reply", ""))
                    style_name = r.get("style", r.get("style_name", "")) or ""
                    style_id = r.get("style_id", "") or ""
                    card.update_content(
                        txt,
                        style_name,
                        r.get("outcome_prob", r.get("reaction", "")),
                        r.get("risk_level", r.get("prob", "")),
                    )
                    self._current_reply_texts[i] = txt
                    # P2-9：同步落一份带 style 的候选，供"用这条"按钮写 outcome
                    self._current_candidates[i] = {
                        "text": txt or "",
                        "style_id": style_id,
                        "style_name": style_name,
                    }
                else:
                    card.update_content(str(r))
                    self._current_reply_texts[i] = str(r)
                    self._current_candidates[i] = {
                        "text": str(r), "style_id": "", "style_name": "",
                    }

    def _on_person_switched(self, payload: dict) -> None:
        pid = payload.get("person_id")
        if not pid:
            return
        try:
            r = self._facade.get_person(pid)
            if r.get("ok"):
                p = r.get("data") or {}
                name = p.get("nickname") or p.get("wechat_nickname") or pid
                self._name_label.setText(f"代聊 · {name}")
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    def _current_pid(self) -> str | None:
        try:
            r = self._facade.get_active_person()
            if r.get("ok"):
                return (r.get("data") or {}).get("active_person_id")
        except Exception:
            pass
        return None

    def _fill_to_wechat(self, idx: int) -> None:
        # P2-9：先拿候选，再填入微信，最后写 outcome（写库失败不阻断主流程）
        cand = self._current_candidates[idx] if 0 <= idx < len(self._current_candidates) else {}
        text = cand.get("text") or (
            self._current_reply_texts[idx] if 0 <= idx < len(self._current_reply_texts) else ""
        )
        if not text:
            return
        r = self._facade.send_reply_to_wechat(text)
        if not r.get("ok"):
            logger.warning("填入微信失败: %s", r.get("error"))
            # B-09: UI 反馈——弹幕区红色提示 + 按钮闪红 2 秒
            self._show_error_danmaku("发送失败，请检查微信窗口是否在前台")
            self._flash_fill_button_red(idx)

        # ---- P2-9：写 outcome 回流（try/except 隔离，绝不阻断"填入微信"） ----
        try:
            pid = self._current_pid() or ""
            # N2：用本轮对方刚发进来的最后一条消息当 context（截断 200 字符），
            #     让不同轮次的 context_hash 有区分度；拿不到再退回空串。
            context_text = (self._last_incoming_text or "")[:200]
            # N3：过滤前先记下用户点的那条原文，过滤后按文本找回索引，
            #     避免空文本候选被剔除后 idx 错位。
            _chosen_raw = (
                self._current_candidates[idx]
                if 0 <= idx < len(self._current_candidates) else {}
            )
            _chosen_text = (
                _chosen_raw.get("text", "") if isinstance(_chosen_raw, dict) else ""
            )
            cands = [
                {"text": c.get("text", "") if isinstance(c, dict) else "",
                 "style_id": c.get("style_id", "") if isinstance(c, dict) else "",
                 "style_name": c.get("style_name", "") if isinstance(c, dict) else ""}
                for c in self._current_candidates
            ]
            # 只写有文本的槽位
            cands = [c for c in cands if c.get("text")]
            # N3：在过滤后的列表里按 chosen_text 定位；找不到再 fallback 到原 idx 越界保护
            chosen_idx = -1
            if _chosen_text:
                for _i, _c in enumerate(cands):
                    if _c.get("text") == _chosen_text:
                        chosen_idx = _i
                        break
            if chosen_idx < 0 and 0 <= idx < len(cands):
                chosen_idx = idx
            if cands and 0 <= chosen_idx < len(cands):
                from models.database import get_database
                db = get_database()
                db.log_outcome(
                    person_id=pid,
                    context=context_text,
                    candidates=cands,
                    chosen_idx=chosen_idx,
                )
                # B-05 接线：把用户实际选的战术 + 对方上下文 + 发出的回复记进
                # strategy_history。原本 record_choice/update_outcome 只在测试里写，
                # 生产从不写 → 策略学习回路是死的。这里补生产写入点，让
                # strategy_recommender 下次能参考历史选择。outcome 先记 unknown，
                # 后续由反馈回流更新。全程 try/except，绝不阻断填入微信。
                try:
                    from services.strategy_history import get_strategy_history
                    _sh = get_strategy_history()
                    _sid = str(
                        _chosen_raw.get("style_id")
                        or _chosen_raw.get("style_name")
                        or f"candidate_{chosen_idx}"
                    )
                    _sh.record_choice(
                        strategy_id=_sid,
                        opponent_message=context_text,
                        chosen_reply=_chosen_text[:200],
                        outcome="unknown",
                    )
                except Exception as _e2:
                    logger.warning("strategy_history.record_choice 失败（已忽略）：%s", _e2)
        except Exception as e:
            logger.warning("_fill_to_wechat 写 outcome 失败（已忽略）：%s", e)

    def _on_send(self) -> None:
        text = self._input.text().strip()
        if not text:
            return
        r = self._facade.send_reply_to_wechat(text)
        if r.get("ok"):
            # B-10: 成功才清空，并恢复输入框正常样式
            self._input.clear()
            self._restore_input_normal()
        else:
            # B-10: 失败保留文本、红框高亮、弹幕区错误提示，3 秒后恢复
            logger.warning("手动发送失败: %s", r.get("error"))
            self._input.setStyleSheet(
                "QLineEdit { background: #2a1010; color: #ffcccc;"
                " border: 2px solid #ef5350; padding: 5px; }"
            )
            self._show_error_danmaku("发送失败，文本已保留，请重试")
            QTimer.singleShot(3000, self._restore_input_normal)

    # ------------------------------------------------------------------ #
    # B-09/B-10 辅助：错误反馈
    # ------------------------------------------------------------------ #
    def _show_error_danmaku(self, text: str) -> None:
        """在弹幕区插入一条红色错误提示，3 秒后自动移除。"""
        try:
            lbl = QLabel(f"⚠ {text}")
            lbl.setWordWrap(True)
            lbl.setStyleSheet(
                "color: #ff6b6b; background: transparent;"
                " font-size: 9pt; padding: 2px;"
            )
            self._danmaku_layout.insertWidget(self._danmaku_layout.count() - 1, lbl)

            def _remove():
                try:
                    self._danmaku_layout.removeWidget(lbl)
                    lbl.deleteLater()
                except Exception:
                    pass
            QTimer.singleShot(3000, _remove)
        except Exception:
            logger.debug("显示错误弹幕失败", exc_info=True)

    def _flash_fill_button_red(self, idx: int) -> None:
        """一键发送按钮闪红 2 秒后恢复。"""
        try:
            if not (0 <= idx < len(self._reply_cards)):
                return
            btn = self._reply_cards[idx]._fill_btn
            _orig = btn.styleSheet()
            btn.setStyleSheet(
                "QPushButton { background: #c0392b; color: #fff;"
                " border: 1px solid #ef5350; border-radius: 4px; }"
            )

            def _restore():
                try:
                    btn.setStyleSheet(_orig)
                except Exception:
                    pass
            QTimer.singleShot(2000, _restore)
        except Exception:
            logger.debug("按钮闪红失败", exc_info=True)

    def _restore_input_normal(self) -> None:
        """恢复底部输入框默认样式。"""
        try:
            self._input.setStyleSheet(
                "QLineEdit { background: #16213e; color: #e0e0e0;"
                " border: 1px solid #8a7a20; padding: 5px; }"
            )
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    # 整窗拖拽
    # ------------------------------------------------------------------ #
    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_pos = None

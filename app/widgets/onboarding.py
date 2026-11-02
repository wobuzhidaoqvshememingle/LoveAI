"""app/widgets/onboarding.py — 新手引导 6 步 QWidget 向导（G11/U4）。

设计原则：
  - 先写完整操作教程，最后才提注意事项；
  - 绝不劝退、绝不教放弃；
  - 纯本地 UI，不依赖外部 LLM。

R5（2026-11-03）单一标记源收口：
  - **唯一源 = 运行期 config.json 顶层 ``onboarding_done``（由 ConfigService
    经 ``main_window._maybe_show_onboarding`` 写盘，与其它应用状态同文件、同一份
    内存，settings_dialog 全量写盘不会冲掉它）。**
  - 本模块无参 ``is_first_run()`` 默认即读该唯一源；``data/onboarding_done.json``
    仅作为向后兼容 / 单测注入缝（``marker_path`` 显式传入时走独立 ``{"done":bool}``
    语义），生产环境写它不影响是否再弹引导。
  - 引导完成时 main_window 会同时写 ``onboarding_done=true`` 与
    ``app.first_run=false``，避免 first_run 被回写。
"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# 状态 API
#   唯一源：运行期 config.json 顶层 onboarding_done（ConfigService 持有）。
#   _MARKER_PATH / _DEFAULT_MARKER_PATH：向后兼容 + 单测注入缝（独立 json）。
# --------------------------------------------------------------------------- #
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_MARKER_PATH = _PROJECT_ROOT / "data" / "onboarding_done.json"
_MARKER_PATH = _DEFAULT_MARKER_PATH


def _live_config_path() -> Path:
    """返回运行期 config.json 路径（与 ConfigService 同一文件）。

    优先走 runtime_paths（便携/安装模式都对）；失败回退工程根 data/config.json。
    """
    try:
        from services import runtime_paths as _rp  # 延迟导入，避免循环依赖
        return Path(_rp.config_path())
    except Exception:
        return _PROJECT_ROOT / "data" / "config.json"


def is_first_run(marker_path: Path | str | None = None) -> bool:
    """返回 True 表示尚未完成新手引导。

    - ``marker_path`` 显式传入：走独立 ``{"done":bool}`` 标记（单测/注入）。
    - 无参（生产）：读唯一源 config.json 顶层 ``onboarding_done``；
      读不到再回退独立标记文件，仍读不到则视为首次运行。
    """
    p = Path(marker_path) if marker_path else None
    if p is not None:
        # 注入缝：独立标记语义（tests/test_onboarding.py）
        try:
            if not p.exists():
                return True
            data = json.loads(p.read_text(encoding="utf-8"))
            return not bool(data.get("done", False))
        except Exception as e:
            logger.debug("is_first_run(注入) 读取失败，默认 True: %s", e)
            return True

    # 生产：唯一源 config.json
    cfg_p = _live_config_path()
    try:
        if cfg_p.exists():
            data = json.loads(cfg_p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return not bool(data.get("onboarding_done", False))
    except Exception as e:
        logger.debug("is_first_run(config) 读取失败，回退标记文件: %s", e)
    # 回退：独立标记文件
    try:
        if _DEFAULT_MARKER_PATH.exists():
            data = json.loads(_DEFAULT_MARKER_PATH.read_text(encoding="utf-8"))
            return not bool(data.get("done", False))
    except Exception as e:
        logger.debug("is_first_run(回退标记) 读取失败，默认 True: %s", e)
    return True


def complete_onboarding(marker_path: Path | str | None = None) -> dict:
    """写完成标记。

    - ``marker_path`` 显式传入：写独立 ``{"done":bool}`` 标记（单测/注入）。
    - 无参（生产，向导 ``_on_done`` 调用）：写向后兼容标记文件；
      唯一源 config.json 的写入由 main_window 经 ConfigService 在向导关闭后
      统一落盘（onboarding_done=true + app.first_run=false），避免直接写盘
      被内存快照覆盖。
    """
    p = Path(marker_path) if marker_path else _MARKER_PATH
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        payload = {"done": True, "version": 1}
        p.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return {"ok": True, "path": str(p), "done": True}
    except Exception as e:
        logger.exception("complete_onboarding 写入失败")
        return {"ok": False, "error": str(e)}


# --------------------------------------------------------------------------- #
# 向导 UI
# --------------------------------------------------------------------------- #
_PAGE_TITLES = [
    "① 欢迎认识 LoveAI",
    "② 导入聊天记录",
    "③ 查看分析结果",
    "④ 反馈点选",
    "⑤ 切换对象 / 桌宠",
    "⑥ 注意事项",
]

_PAGE_TEXTS = [
    # ① 欢迎+产品定位
    "LoveAI 是你的恋爱辅助参谋。\n\n"
    "它帮你做三件事：\n"
    "  · 读懂对方消息背后的情绪与意图\n"
    "  · 给出带预期的回复建议（不只给一句话）\n"
    "  · 追踪关系走势，在你要冲动的时候踩一脚刹车\n\n"
    "接下来 5 步，我们把它跑起来。",
    # ② 导入聊天记录
    "第一步：把聊天记录喂给它。\n\n"
    "方式一（推荐）：点主界面「📥 导入聊天记录」，\n"
    "  LoveAI 会从本地微信数据库自动拉取。\n\n"
    "方式二：从微信「迁移与备份」导出文本文件，\n"
    "  拖进导入窗口即可。\n\n"
    "导入后系统会自动做一轮局面分析，\n"
    "你不需要做任何设置。",
    # ③ 查看分析结果
    "第二步：看右侧 8 张卡片。\n\n"
    "  · 局面卡：现在是升温 / 平稳 / 降温\n"
    "  · 情绪卡：对方此刻的情绪温度\n"
    "  · 后果预判：这句话发出去可能引发什么\n"
    "  · 回复建议：3 条带预期的话术\n\n"
    "每一条建议都标注了「发出去对方大概率什么反应」，\n"
    "你自己挑最舒服的那条。",
    # ④ 反馈点选
    "第三步：教会它你的口味。\n\n"
    "每条回复建议下面有三个按钮：\n"
    "  ✅ 对——这条靠谱\n"
    "  ❌ 错——这条不行\n"
    "  ❓ 存疑——拿不准\n\n"
    "点得越多，它越懂你俩的相处模式。\n"
    "这不是考试，没有标准答案，按你的直觉点就好。",
    # ⑤ 切换对象/桌宠
    "第四步：多对象 / 桌宠。\n\n"
    "顶部下拉框可以新建或切换聊天对象，\n"
    "每个人的分析模型是独立的，不会串味。\n\n"
    "桌宠是桌面上的小助手，\n"
    "右键它可以换皮肤、开关提醒、\n"
    "或者把它藏到托盘里。",
    # ⑥ 注意事项（最后一步）
    "最后，几条让你用得顺的小提示：\n\n"
    "  · 微信需保持登录，并打开与对方的聊天窗口\n"
    "  · 首次分析可能需要 1-2 分钟，请耐心等\n"
    "  · 所有数据存在本地，不上传服务器\n"
    "  · 如果你觉得某条建议不对，直接点❌，\n"
    "    它会越学越准\n\n"
    "现在关掉这个窗口，开始用吧。",
]


def _make_page(title: str, body: str) -> QWidget:
    page = QWidget()
    lay = QVBoxLayout(page)
    lay.setContentsMargins(24, 24, 24, 24)
    lay.setSpacing(12)
    lbl_title = QLabel(title)
    lbl_title.setStyleSheet("font-size: 18px; font-weight: 600;")
    lbl_title.setAlignment(Qt.AlignLeft | Qt.AlignTop)
    lay.addWidget(lbl_title)

    txt = QTextEdit()
    txt.setReadOnly(True)
    txt.setPlainText(body)
    txt.setStyleSheet("font-size: 14px; line-height: 1.6;")
    lay.addWidget(txt)
    return page


class OnboardingWizard(QDialog):
    """6 页新手引导向导。

    用法（模态）：
        wiz = OnboardingWizard(parent)
        wiz.exec()
    """

    PAGE_COUNT = 6

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("LoveAI 新手引导")
        self.resize(560, 460)
        self.setModal(True)

        self._stack = QStackedWidget()
        for i in range(self.PAGE_COUNT):
            self._stack.addWidget(
                _make_page(_PAGE_TITLES[i], _PAGE_TEXTS[i])
            )

        self._btn_prev = QPushButton("上一步")
        self._btn_next = QPushButton("下一步")
        self._btn_done = QPushButton("开始使用")
        self._btn_done.setVisible(False)

        self._btn_prev.clicked.connect(self._go_prev)
        self._btn_next.clicked.connect(self._go_next)
        self._btn_done.clicked.connect(self._on_done)

        btn_row = QWidget()
        hlay = QHBoxLayout()
        hlay.setContentsMargins(0, 0, 0, 0)
        hlay.addWidget(self._btn_prev)
        hlay.addStretch(1)
        hlay.addWidget(self._btn_next)
        hlay.addWidget(self._btn_done)
        btn_row.setLayout(hlay)

        root = QVBoxLayout(self)
        root.addWidget(self._stack, 1)
        root.addWidget(btn_row, 0)

        self._sync_nav()

    # ------------------------------------------------------------------ #
    @property
    def stack(self) -> QStackedWidget:
        return self._stack

    def current_index(self) -> int:
        return self._stack.currentIndex()

    def go_to(self, idx: int) -> None:
        idx = max(0, min(self.PAGE_COUNT - 1, idx))
        self._stack.setCurrentIndex(idx)
        self._sync_nav()

    def _go_prev(self) -> None:
        self.go_to(self.current_index() - 1)

    def _go_next(self) -> None:
        self.go_to(self.current_index() + 1)

    def _sync_nav(self) -> None:
        i = self.current_index()
        self._btn_prev.setEnabled(i > 0)
        is_last = i == self.PAGE_COUNT - 1
        self._btn_next.setVisible(not is_last)
        self._btn_done.setVisible(is_last)

    def _on_done(self) -> None:
        try:
            complete_onboarding()
        except Exception as e:
            logger.debug("complete_onboarding 失败（忽略）: %s", e)
        self.accept()


# 暴露一个空的 QButtonGroup 引用避免 lint 未使用告警（保留扩展位）
_ = QButtonGroup

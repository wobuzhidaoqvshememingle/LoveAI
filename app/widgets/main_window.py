"""
LoveAI-v2 主窗口（PySide6 原生 QWidget 重写版）
- QMainWindow 外壳：顶部栏 + 左侧导航 + 右侧 QStackedWidget 内容区 + 底部状态栏
- 烫金暗色 QSS 主题，通过 ServiceFacade 调用后端服务
- 关闭时 hide() 而非 close()，配合全局信号总线
"""

import os
import json
import logging
import threading
import time

from PySide6.QtCore import Qt, QTimer, QSize, QThread, Signal
from PySide6.QtGui import QCloseEvent, QPixmap, QPainter, QBrush, QColor, QAction
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QStackedWidget,
    QScrollArea, QGroupBox, QTextEdit, QStatusBar, QFrame,
    QButtonGroup, QMessageBox, QCheckBox, QCalendarWidget, QListWidget,
    QListWidgetItem, QSplitter, QDateEdit, QProgressBar, QSlider,
    QFileDialog, QMenu, QInputDialog, QDockWidget, QToolButton,
)

from app.service_facade import ServiceFacade
from app.signals import get_signals
# FIX-P0-03：聊天记录导入桥接（导入并落库 / 仅统计不落库 两条路径严格分流）
from services import chat_import_bridge as _import_bridge
from services import candidate_panel
from services.lexicon_registry import get_words as _lex_get_words
from app.widgets.common.affection_ring import AffectionRing
from app.widgets.common.radar_chart import RadarChart
from app.widgets.common.gilded_button import GildedButton
from app.widgets.common.timeline_widget import TimelineWidget
from app.widgets.common.crisis_gender_panel import CrisisGenderPanel
from app.widgets.kanban_widget import KanbanWidget
from app.widgets.digital_twin_panel import DigitalTwinPanel
from app.widgets.quick_panel import QuickPanel
from app.widgets.profile_optimize_card import ProfileOptimizeCard
from app.widgets.onboarding import OnboardingWizard

# E-2：权威 10 级关系阶段中文名（G17 R-0063：唯一来源 lexicon_registry；有序对齐 affection_engine.INTERVALS）
_STAGE_NAMES_V10 = list(_lex_get_words("interaction_stage_words"))

# 动效背景（可选依赖：PySide6 / offscreen 测试环境下导入失败时静默降级）
try:
    from app.dynamic_background import DynamicBackground
    _HAS_DYNAMIC_BG = True
except Exception:
    _HAS_DYNAMIC_BG = False
    DynamicBackground = None  # type: ignore[assignment]

# 单轮分析输出卡（意图/把握/策略/3候选/风险/预测 六字段固定槽位）
try:
    from app.widgets.analysis_output_card import AnalysisOutputCard
    _HAS_ANALYSIS_CARD = True
except Exception:
    _HAS_ANALYSIS_CARD = False
    AnalysisOutputCard = None  # type: ignore[assignment]

# 微信实时预览面板（可选依赖：构造失败 / 模块缺失时主窗口仍能起来）
try:
    from app.widgets.wechat_preview_panel import WechatPreviewPanel
    _HAS_WECHAT_PREVIEW = True
except Exception:
    _HAS_WECHAT_PREVIEW = False
    WechatPreviewPanel = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)


def _format_triage_status_label(policy: str, timing: str) -> str:
    """Format the triage status label without hiding the timing.

    Previously only ``optional + later`` showed "（可晚点回）"; a ``must + later``
    (e.g. a low acknowledgement after a distress disclosure) showed "值得回"
    but not the delay, which contradicted the actual triage result.
    """
    policy = str(policy or "")
    timing = str(timing or "")
    if not policy:
        return ""
    label = {
        "must": "分诊：值得回",
        "optional": "分诊：可回可不回",
        "skip": "分诊：建议不回",
    }.get(policy, f"分诊：{policy}")
    if timing == "later" and policy != "skip":
        label += "（可晚点回）"
    return label

# 导航页索引常量
PAGE_CHAT_ANALYSIS = 0
PAGE_CONSULT = 1
PAGE_PROFILE = 2
PAGE_HERO_WALL = 3
PAGE_MEDAL_WALL = 4
PAGE_CALENDAR = 5
PAGE_RELATION_GRAPH = 6
PAGE_TASKS = 7
PAGE_TWIN = 8

# 聊天分析页 8 个卡片的标题与 key
_ANALYSIS_CARDS = [
    ("emotion", "情绪与言外之意"),
    ("unknown", "事实推测 / 未知信息"),
    ("reply", "回复建议"),
    ("situation", "当前局面"),
    ("action", "行动建议"),
    ("consequence", "后果预判"),
    ("tutorial", "操作教程"),
    ("observation", "观察窗口"),
]


# ------------------------------------------------------------------ #
# 【回复】链路：候选话术提取（消费侧）；与生产侧
# app/service_facade.py::collect_reply_candidates 保持同一优先级与同一数据源。
# ------------------------------------------------------------------ #
def _extract_reply_candidates(data: dict) -> list:
    """从分析结果 data 提取最多 3 条候选话术（真实数据源）。

    优先级：
      1. data 顶层 reply_candidates / replies / suggested_replies / reply_options
         （生产侧 service_facade 现已透传 reply_candidates）；
      2. 嵌套 data["orchestration"]["candidates"]
         （auto_strategy_pipeline 真实产出的 3 条话术）；
      3. 单条字符串 data["reply"] / data["suggested_reply"]（旧键兼容）。

    修复背景（R-Reply）：此前只认顶层 4 个键 + data["reply"]，而生产侧真实候选
    藏在嵌套 orchestration["candidates"] 里，两边对不上 → 三个候选框恒空。
    """
    if not isinstance(data, dict):
        return []
    items: list = []
    for key in ("reply_candidates", "replies", "suggested_replies", "reply_options"):
        raw = data.get(key)
        if isinstance(raw, (list, tuple)) and raw:
            items = list(raw)
            break
    if not items:
        orch = data.get("orchestration")
        if isinstance(orch, dict):
            raw = orch.get("candidates")
            if isinstance(raw, (list, tuple)) and raw:
                items = list(raw)
    cands: list[str] = []
    for item in items:
        if isinstance(item, str):
            cands.append(item)
        elif isinstance(item, dict):
            cands.append(str(item.get("text") or item.get("reply")
                             or item.get("content") or ""))
    if not cands:
        for key in ("reply", "suggested_reply"):
            v = data.get(key)
            if isinstance(v, str) and v.strip():
                cands.append(v)
                break
    return [c.strip() for c in cands if c and str(c).strip()][:3]


def _analysis_card_value(key: str, data: dict, cands: list) -> str:
    """计算某张分析卡的展示文本。

    「回复建议」(key="reply") 卡片与三个候选框共用同一真实数据源 cands，
    有候选时逐条列出，否则回落到 data["reply"]/data["suggested_reply"]。
    """
    if key == "reply":
        if cands:
            return "\n".join(cands)
        v = data.get("reply") or data.get("suggested_reply") or ""
        return str(v).strip() if v else ""
    val = data.get(key, "")
    if isinstance(val, (dict, list)):
        val = json.dumps(val, ensure_ascii=False, indent=2)
    return str(val) if val else ""


def _load_qss(window: QWidget) -> None:
    """加载 resources/qss/main.qss（可选，文件不存在时静默跳过）。"""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        # __file__ 在 app/widgets/ 下，往上三级到项目根
        root = os.path.dirname(os.path.dirname(os.path.dirname(here)))
        qss_path = os.path.join(root, "resources", "qss", "main.qss")
        if os.path.exists(qss_path):
            with open(qss_path, encoding="utf-8") as f:
                window.setStyleSheet(f.read())
    except Exception:
        logger.debug("QSS 加载失败，使用内联默认样式", exc_info=True)


class _CircularAvatar(QLabel):
    """圆形头像控件：默认显示首字符，有图片时裁剪为圆形。"""

    def __init__(self, text: str = "?", size: int = 44, parent=None):
        super().__init__(parent)
        self._size = size
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignCenter)
        self.setText(text[:1] or "?")
        self.setStyleSheet(
            "background-color: #6366f1; color: #ffffff;"
            "border-radius: %dpx; font-weight: 600; font-size: %dpt;"
            % (size // 2, max(10, size // 4))
        )

    def set_pixmap(self, path: str) -> None:
        """从文件路径加载图片并裁剪为圆形。"""
        if not path or not os.path.exists(path):
            return
        pm = QPixmap(path)
        if pm.isNull():
            return
        pm = pm.scaled(self._size, self._size, Qt.KeepAspectRatioByExpanding,
                       Qt.SmoothTransformation)
        # 用 QPainter 裁剪圆形
        rounded = QPixmap(self._size, self._size)
        rounded.fill(Qt.transparent)
        p = QPainter(rounded)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QBrush(QColor("#3a3060")))
        p.drawEllipse(0, 0, self._size, self._size)
        p.setClipRect(0, 0, self._size, self._size)
        # 居中绘制
        x = (self._size - pm.width()) // 2
        y = (self._size - pm.height()) // 2
        p.drawPixmap(x, y, pm)
        p.end()
        self.setPixmap(rounded)
        self.setText("")


class _WechatImportWorker(QThread):
    """后台线程：从微信拉取聊天记录，避免阻塞 UI 线程。

    成功发 done(dict)；线程内未捕获异常发 failed(str)。
    信号在子线程 emit，由于接收端在主线程，自动走 QueuedConnection 回主线程。
    """

    done = Signal(object)
    failed = Signal(str)

    def __init__(self, facade, pid, limit: int = 0, parent=None) -> None:
        super().__init__(parent)
        self._facade = facade
        self._pid = pid
        self._limit = limit

    def run(self) -> None:
        try:
            r = self._facade.import_wechat_chat(self._pid, limit=self._limit)
            self.done.emit(r)
        except Exception as e:  # noqa: BLE001 - 后台线程必须兜底，防止静默崩溃
            logger.exception("后台导入微信聊天记录异常")
            self.failed.emit(str(e))


class _FileImportWorker(QThread):
    """B-12: 后台线程：从本地导出文件导入聊天记录，避免大文件假死 UI 线程。"""

    done = Signal(object)
    failed = Signal(str)

    def __init__(self, facade, pid: str, path: str, parent=None) -> None:
        super().__init__(parent)
        self._facade = facade
        self._pid = pid
        self._path = path

    def run(self) -> None:
        try:
            r = self._facade.import_chat_from_file(self._pid, self._path)
            self.done.emit(r)
        except Exception as e:  # noqa: BLE001
            logger.exception("后台从文件导入聊天记录异常")
            self.failed.emit(str(e))


class _DecryptedImportWorker(QThread):
    """FIX-P0-03: 后台线程——从已解密本地库导入聊天记录并真落库 chat_messages。

    与「仅统计不落库」路径严格分流：本 worker 走 chat_import_bridge.import_decrypted_db，
    real_sender_id=15 系统消息整行丢弃，按 wechat_msg_id 增量去重，person 唯一映射。
    """

    done = Signal(object)
    failed = Signal(str)

    def __init__(self, facade, pid: str, parent=None) -> None:
        super().__init__(parent)
        self._facade = facade
        self._pid = pid

    def run(self) -> None:
        try:
            db = None
            if getattr(self._facade, "services", None):
                db = self._facade.services.get("db")
            r = _import_bridge.import_decrypted_db(self._pid, db=db)
            self.done.emit(r)
        except Exception as e:  # noqa: BLE001
            logger.exception("后台从已解密本地库导入异常")
            self.failed.emit(str(e))


class _GenerateRepliesWorker(QThread):
    """B-13: 后台线程：调 LLM 网关生成回复候选，避免 UI 冻结 5-30s。"""

    done = Signal(object)
    failed = Signal(str)

    def __init__(self, facade, text: str, pid: str, parent=None) -> None:
        super().__init__(parent)
        self._facade = facade
        self._text = text
        self._pid = pid

    def run(self) -> None:
        try:
            r = self._facade.generate_reply_candidates(self._text, self._pid)
            self.done.emit(r)
        except Exception as e:  # noqa: BLE001
            logger.exception("后台生成回复候选异常")
            self.failed.emit(str(e))


class _SummarizeWorker(QThread):
    """后台：历史对话 AI 总结（分段 + 合并，可能跑十几秒，不能阻塞 GUI）。"""

    done = Signal(object)
    failed = Signal(str)

    def __init__(self, facade, pid: str, limit: int = 2000,
                 window: str = "all", parent=None) -> None:
        super().__init__(parent)
        self._facade = facade
        self._pid = pid
        self._limit = limit
        self._window = window

    def run(self) -> None:
        try:
            r = self._facade.summarize_conversation(
                self._pid, self._limit, self._window)
            self.done.emit(r)
        except Exception as e:  # noqa: BLE001
            logger.exception("后台历史对话总结异常")
            self.failed.emit(str(e))


# 2026-11-11：模块级 onboarding 锁，跨一切实例阻断递归
_ONBOARDING_LOCK = False


class MainWindow(QMainWindow):
    """LoveAI 主窗口。

    用法::

        win = MainWindow(facade)
        win.show()
    """

    # R7-G7f：v4 judge LLM 移出 GUI 线程——后台算完经信号回刷 UI
    # （跨线程自动 queued 连接，emit 永远在 GUI 线程执行）
    _v4_loaded = Signal(object)

    def __init__(self, facade: ServiceFacade, parent: QWidget = None):
        super().__init__(parent)
        self._facade = facade
        self._signals = get_signals()
        self._current_person_id: str | None = None
        self._analysis_card_labels: dict[str, QLabel] = {}
        # 【回复】链路：最近一次分析的真实候选话术（与三个候选框同源），供一键填入取用
        self._reply_candidates_cache: list[str] = []
        # W-18：打字机逐字线程池（每个候选框一个，重渲染/关闭时先停旧线程）
        self._reply_stream_threads: list = []
        # P0#6：三选一真选中——默认第 0 条，用户点「用这条」按钮后更新
        self._selected_cand_idx: int = 0

        # 标题版本号读配置，不再硬编码（避免发版后标题与实际版本脱节）
        _ver = "3.1.0"
        try:
            _cfg = facade.services.get("config")
            _ver = _cfg.get("app.version", _ver) if _cfg else _ver
        except Exception:
            pass
        self.setWindowTitle(f"LoveAI v{_ver}")
        self.resize(1180, 780)
        _load_qss(self)

        self._build_ui()
        self._connect_signals()
        self._v4_loaded.connect(self._apply_v4_data)
        self._reload_active_person()
        # P0-2: 首启时按"是否有可用模型"刷新生成按钮置灰/点亮
        QTimer.singleShot(0, self._refresh_generate_button_state)

        # 动效背景：主窗口底层铺一层 DynamicBackground，不挡交互（lower 到最底）
        self._init_dynamic_background()
        # 启动时读回 ui_settings（动效背景开关 / 悬浮卡透明度）
        self._apply_ui_settings()
        # 五步流程⑤：首次启动弹一次引导（config 里 onboarding_done 标记后不再弹）
        QTimer.singleShot(300, self._maybe_show_onboarding)

    def _maybe_show_onboarding(self) -> None:
        """首次启动：弹 6 页 OnboardingWizard（模态），关闭后写 config 标记，不再弹。"""
        # 2026-11-11 修复：wiz.exec() 是模态阻塞调用，其内部事件循环会处理
        # pending QTimer；若 onboarding_done 未在 exec 返回前写入（config 读取失败
        # 或写盘异常），singleShot timer 再次触发本方法 → 无限递归栈溢出。
        # 守卫标志位确保同一时刻只有一个 wizard 实例在跑。
        # 2026-11-11 v4：模块级全局锁，彻底阻断一切重入/跨实例/同步回调递归。
        global _ONBOARDING_LOCK
        if _ONBOARDING_LOCK:
            return
        _ONBOARDING_LOCK = True
        try:
            cfg = self._ui_config()
            if cfg is not None:
                done = bool(cfg.get("onboarding_done", False))
            else:
                done = False
            if done:
                return
            try:
                wiz = OnboardingWizard(parent=self)
                wiz.exec()
            except Exception as e:
                logger.warning("OnboardingWizard 弹出失败（降级为静默跳过）: %s", e)
            # 注意：_onboarding_active **不在此处清除**。
            # wiz.exec() 模态期间嵌套事件循环会反复触发 singleShot timer，
            # 若清标志位，下一次 timer 又重入 → 无限递归。作为一次性锁，
            # 本方法在窗口生命周期内只允许执行一次完整流程。
            # 写标记（ConfigService.set 会即时落盘）
            # R5 单一标记源收口：config.json 顶层 onboarding_done 为唯一源；
            # 同时经同一份内存 ConfigService 把 app.first_run 收口为 False，
            # 后续 settings_dialog 全量写盘（约 30 次/会话）dump 的是这份内存，
            # 不会再把 first_run 回写成 True。
            try:
                if cfg is not None:
                    cfg.set("onboarding_done", True)
                    cfg.set("app.first_run", False)
            except Exception:
                # 兜底走 facade 公开 API（set_config_value 内部 json.loads，
                # "true"/"false" 会被解析为 bool）
                try:
                    self._facade.set_config_value("onboarding_done", "true")
                    self._facade.set_config_value("app.first_run", "false")
                except Exception:
                    pass
        except Exception as e:
            logger.debug("引导弹窗失败（忽略）: %s", e)

    # ------------------------------------------------------------------ #
    # ui_settings：开关状态启动时读回（config.json 的 ui_settings 段）
    # ------------------------------------------------------------------ #
    def _ui_config(self):
        """安全拿到 ConfigService；不可用返回 None。"""
        try:
            return getattr(self._facade, "_config", None)
        except Exception:
            return None

    def _apply_ui_settings(self) -> None:
        """按 config 的 ui_settings 段应用界面开关；任何异常都不影响主窗口起来。"""
        try:
            cfg = self._ui_config()
            if cfg is None:
                return
            # 1) 动效背景开关（默认开）——关掉时背景层退化为纯色（不是隐藏整个 widget）
            try:
                bg_on = bool(cfg.get("ui_settings.dynamic_background_enabled", True))
            except Exception:
                bg_on = True
            if getattr(self, "_bg_widget", None) is not None:
                try:
                    self._bg_widget.set_enabled(bg_on)
                except Exception:
                    pass
            # 2) 悬浮卡透明度（0-100，默认 90）——存到属性，供悬浮窗/卡片取用；
            #    同时接到动效背景层（滑条控制粒子/连线不透明度）
            try:
                self._floating_card_opacity = int(cfg.get("ui_settings.floating_card_opacity", 90))
            except Exception:
                self._floating_card_opacity = 90
            if getattr(self, "_bg_widget", None) is not None:
                try:
                    self._bg_widget.set_opacity(self._floating_card_opacity)
                except Exception:
                    pass
        except Exception as e:
            logger.debug("应用 ui_settings 失败（忽略）: %s", e)

    # ------------------------------------------------------------------ #
    # 动效背景（底层粒子层，不可交互）
    # ------------------------------------------------------------------ #
    def _init_dynamic_background(self) -> None:
        """在主窗口底层创建 DynamicBackground；offscreen / Qt 缺失时静默跳过。"""
        self._bg_widget = None
        if not _HAS_DYNAMIC_BG or DynamicBackground is None:
            return
        try:
            self._bg_widget = DynamicBackground(self, particle_count=60)
            # 放到所有内容之下，不挡交互
            self._bg_widget.lower()
            # 跟随主窗口尺寸
            self._bg_widget.resize(self.size())
            self._bg_widget.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        except Exception as e:
            logger.debug("DynamicBackground 创建失败（忽略，不影响主窗口）: %s", e)
            self._bg_widget = None

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt 虚函数签名
        super().resizeEvent(event)
        try:
            if self._bg_widget is not None:
                self._bg_widget.resize(self.size())
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    # UI 构建
    # ------------------------------------------------------------------ #
    def _build_ui(self) -> None:
        central = QWidget()
        # 中央容器透明：让 lowered 在最底的动效背景层（DynamicBackground）能透出来；
        # 各内容页自身带微透深色底（rgba），视觉上与原 #0f0f1a 几乎一致。
        central.setAttribute(Qt.WA_StyledBackground, False)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_top_bar())

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        body.addWidget(self._build_nav_bar())
        body.addWidget(self._build_stack(), stretch=1)

        # 全局右侧快捷面板（26.3.14：最近任务 + 好感度四维 + 快捷动作）
        self._quick_panel = QuickPanel()
        self._quick_panel.setFixedWidth(248)
        self._quick_panel.action_triggered.connect(self._on_quick_action)
        body.addWidget(self._quick_panel)

        root.addLayout(body, stretch=1)

        self._build_status_bar()

        # 微信实时预览 Dock（右侧停靠，默认 hidden；失败时静默降级，不影响主窗口）
        try:
            self._build_wechat_preview_dock()
        except Exception as e:
            logger.warning("微信预览 Dock 构建失败（已降级）: %s", e)
            self._wechat_preview_dock = None
            self._wechat_preview_panel = None

    def _build_top_bar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("topBar")
        bar.setFixedHeight(64)
        bar.setStyleSheet(
            "QWidget#topBar { background-color: #1a1a1d;"
            "border-bottom: 1px solid rgba(255,255,255,0.08); }"
        )
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(14, 8, 14, 8)
        lay.setSpacing(12)

        # 左侧：头像 + 昵称 + 阶段徽章
        self._avatar = _CircularAvatar("?", 48)
        lay.addWidget(self._avatar)

        info_box = QVBoxLayout()
        info_box.setSpacing(2)
        self._nickname_label = QLabel("未选择对象")
        self._nickname_label.setStyleSheet("color: #e5e5e8; font-size: 12pt; font-weight: 600;")
        self._badge = QLabel("#badge")
        self._badge.setStyleSheet(
            "color: #71717a; font-size: 9pt; background: transparent;"
        )
        info_box.addWidget(self._nickname_label)
        info_box.addWidget(self._badge)
        lay.addLayout(info_box)

        # 好感度环
        self._affection_ring = AffectionRing()
        self._affection_ring.setMinimumSize(56, 56)
        self._affection_ring.setMaximumSize(56, 56)
        lay.addWidget(self._affection_ring)

        # R7-G7e-GUI：v4 好感度双维（心理好感 / 行为投入），baseline→recent500 两口径
        self._v4_psych_label = QLabel("心理 --")
        self._v4_psych_label.setStyleSheet(
            "color:#f4d03f; font-size:8pt; font-weight:600; background:transparent;")
        self._v4_behav_label = QLabel("行为 --")
        self._v4_behav_label.setStyleSheet(
            "color:#34d399; font-size:8pt; font-weight:600; background:transparent;")
        v4_box = QVBoxLayout()
        v4_box.setSpacing(0)
        v4_box.addWidget(self._v4_psych_label)
        v4_box.addWidget(self._v4_behav_label)
        lay.addLayout(v4_box)

        lay.addStretch(1)

        # 右侧：搜索框 + 设置按钮
        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("搜索对象（回车切换）…")
        self._search_edit.setFixedWidth(240)
        self._search_edit.setStyleSheet(
            "QLineEdit { background: rgba(255,255,255,0.06); color: #e5e5e8;"
            "border: 1px solid rgba(255,255,255,0.10); border-radius: 8px; padding: 6px 10px; }"
            "QLineEdit:focus { border: 1px solid #6366f1; }"
        )
        self._search_edit.returnPressed.connect(self._on_search_person)
        lay.addWidget(self._search_edit)

        self._settings_btn = QPushButton("设置")
        self._settings_btn.setStyleSheet(
            "QPushButton { color: #e5e5e8; background: rgba(255,255,255,0.06);"
            "border: 1px solid rgba(255,255,255,0.10); border-radius: 8px; padding: 6px 14px; }"
            "QPushButton:hover { background: rgba(255,255,255,0.10); color: #fff; }"
        )
        self._settings_btn.clicked.connect(self._on_settings)
        lay.addWidget(self._settings_btn)

        # 微信预览 Dock 切换按钮（默认显示，微信登录桌面即自动露出）
        self._wechat_preview_btn = QPushButton("微信预览")
        self._wechat_preview_btn.setCheckable(True)
        self._wechat_preview_btn.setChecked(True)
        self._wechat_preview_btn.setStyleSheet(
            "QPushButton { color: #e5e5e8; background: rgba(255,255,255,0.06);"
            "border: 1px solid rgba(255,255,255,0.10); border-radius: 8px; padding: 6px 14px; }"
            "QPushButton:hover { background: rgba(255,255,255,0.10); color: #fff; }"
            "QPushButton:checked { background: rgba(99,102,241,0.35);"
            "border: 1px solid #6366f1; color: #fff; }"
        )
        self._wechat_preview_btn.clicked.connect(self._on_toggle_wechat_preview)
        lay.addWidget(self._wechat_preview_btn)
        return bar

    def _build_nav_bar(self) -> QWidget:
        nav = QWidget()
        nav.setObjectName("sideBar")
        nav.setFixedWidth(200)
        nav.setStyleSheet(
            "QWidget#sideBar { background-color: #26262b; border-right: 1px solid rgba(255,255,255,0.06); }"
        )
        lay = QVBoxLayout(nav)
        lay.setContentsMargins(10, 16, 10, 16)
        lay.setSpacing(4)

        self._nav_buttons: list[GildedButton] = []
        nav_items = [
            ("聊天分析", PAGE_CHAT_ANALYSIS),
            ("情感咨询", PAGE_CONSULT),
            ("人物档案", PAGE_PROFILE),
            ("英雄墙", PAGE_HERO_WALL),
            ("勋章墙", PAGE_MEDAL_WALL),
            ("日历备忘", PAGE_CALENDAR),
            ("NPC 关系图", PAGE_RELATION_GRAPH),
            ("任务列表", PAGE_TASKS),
            ("数字分身", PAGE_TWIN),
        ]
        self._nav_group = QButtonGroup(self)
        for text, idx in nav_items:
            btn = GildedButton(text)
            btn.setCheckable(True)
            btn.setMinimumHeight(40)
            btn.set_gold_level(1)
            self._nav_group.addButton(btn, idx)
            btn.clicked.connect(lambda checked, i=idx: self._switch_page(i))
            lay.addWidget(btn)
            self._nav_buttons.append(btn)
        lay.addStretch(1)

        # 默认选中第一页
        if self._nav_buttons:
            self._nav_buttons[0].setChecked(True)
        return nav

    def _build_stack(self) -> QWidget:
        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_chat_analysis_page())
        self._stack.addWidget(self._build_consult_page())
        self._stack.addWidget(self._build_profile_page())
        self._stack.addWidget(self._build_hero_wall_page())
        self._stack.addWidget(self._build_medal_wall_page())
        self._stack.addWidget(self._build_calendar_page())
        self._stack.addWidget(self._build_relation_graph_page())
        self._stack.addWidget(self._build_tasks_page())
        self._stack.addWidget(self._build_twin_page())
        return self._stack

    # ---- 页面 1：聊天分析 ----
    def _build_chat_analysis_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background-color: #1f1f22;")
        v = QVBoxLayout(page)
        v.setContentsMargins(14, 14, 14, 14)
        v.setSpacing(10)

        # 顶部工具行
        tool = QHBoxLayout()
        tool.addWidget(QLabel("当前对象："))
        self._person_combo = QComboBox()
        self._person_combo.setStyleSheet(
            "QComboBox { background: rgba(255,255,255,0.06); color: #e5e5e8; border: 1px solid rgba(255,255,255,0.10); padding: 5px 8px; border-radius: 8px; }"
            "QComboBox:focus { border: 1px solid #6366f1; }"
        )
        tool.addWidget(self._person_combo, stretch=1)

        # P0#3：新建对象入口（空库首启的唯一出路，此前全项目无 UI 调用 create_person）
        self._create_person_btn = GildedButton("➕ 新建对象")
        self._create_person_btn.set_gold_level(2)
        self._create_person_btn.setToolTip("创建一个新的聊天对象（之后可在档案页补全资料）")
        self._create_person_btn.clicked.connect(self._on_create_person_clicked)
        tool.addWidget(self._create_person_btn)

        # 截图分析：可勾选项（勾选后自动截图当前屏幕识别）
        self._screenshot_check = QCheckBox("截图分析")
        self._screenshot_check.setStyleSheet("QCheckBox { color: #c8c8cf; spacing: 6px; background: transparent; }")
        self._screenshot_check.setToolTip("勾选后，分析时自动截取当前屏幕并识别文字")
        tool.addWidget(self._screenshot_check)

        # 五步流程①：导入聊天记录（自动从微信拉取 / 从导出文件导入）
        self._import_btn = GildedButton("📥 导入聊天记录")
        self._import_btn.set_gold_level(2)
        self._import_btn.setToolTip("把微信聊天记录导入到当前对象，导入后自动分析")
        self._import_btn.clicked.connect(self._on_import_chat_clicked)
        tool.addWidget(self._import_btn)

        self._load_btn = GildedButton("加载分析")
        self._load_btn.set_gold_level(2)
        self._load_btn.clicked.connect(self._on_load_analysis)
        tool.addWidget(self._load_btn)

        # 填入微信按钮：把建议回复一键填入微信输入框
        self._fill_wechat_btn = GildedButton("填入微信")
        self._fill_wechat_btn.set_gold_level(1)
        self._fill_wechat_btn.setToolTip("把建议回复一键填入微信输入框（不自动发送）")
        self._fill_wechat_btn.clicked.connect(self._on_fill_wechat)
        tool.addWidget(self._fill_wechat_btn)
        v.addLayout(tool)

        # 五步流程②③：对方刚说的话 → 实时出3条带预期的回复建议
        opp_row = QHBoxLayout()
        opp_row.setSpacing(8)
        opp_row.addWidget(QLabel("对方说："))
        self._opponent_input = QLineEdit()
        self._opponent_input.setPlaceholderText("粘贴对方刚发的消息，回车或点「生成回复」…")
        self._opponent_input.setStyleSheet(
            "QLineEdit { background: rgba(255,255,255,0.06); color:#e5e5e8;"
            "border:1px solid rgba(255,255,255,0.10); padding:7px 10px; border-radius:8px; }"
            "QLineEdit:focus { border:1px solid #6366f1; background: rgba(255,255,255,0.09); }"
        )
        self._opponent_input.returnPressed.connect(self._on_generate_replies)
        opp_row.addWidget(self._opponent_input, stretch=1)
        self._gen_reply_btn = GildedButton("🎯 生成回复")
        self._gen_reply_btn.set_gold_level(2)
        self._gen_reply_btn.setToolTip("根据对方这句话，实时生成3条不同风格的回复（含预期/风险标注）")
        self._gen_reply_btn.clicked.connect(self._on_generate_replies)
        opp_row.addWidget(self._gen_reply_btn)
        v.addLayout(opp_row)

        # 实时回复的状态/预期摘要（命中率、吵架预警等）
        self._reply_status_label = QLabel("")
        self._reply_status_label.setStyleSheet("color:#8b8b93; font-size:11px;")
        self._reply_status_label.setWordWrap(True)
        v.addWidget(self._reply_status_label)

        # 心情状态行（类似微信状态，显示当前心情，点击可手动切换）
        mood_row = QHBoxLayout()
        self._mood_state_btn = QPushButton("💭 设置状态")
        self._mood_state_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.06); color: #e5e5e8; border: 1px solid rgba(255,255,255,0.10);
                border-radius: 16px; padding: 6px 14px; text-align: left;
            }
            QPushButton:hover { background: rgba(255,255,255,0.10); border-color: rgba(255,255,255,0.18); }
        """)
        self._mood_state_btn.setCursor(Qt.PointingHandCursor)
        self._mood_state_btn.clicked.connect(self._show_mood_picker)
        mood_row.addWidget(self._mood_state_btn)
        # 惯例情绪模式提示（如"一到晚上就没安全感"）
        self._mood_pattern_label = QLabel("")
        self._mood_pattern_label.setStyleSheet("color: #71717a; font-size: 11px;")
        self._mood_pattern_label.setWordWrap(True)
        mood_row.addWidget(self._mood_pattern_label, stretch=1)
        v.addLayout(mood_row)

        # 候选回复：3 个话术并排（左右三块，不是一个长列表）
        cand_group = QGroupBox("候选回复（三选一）")
        cand_group.setStyleSheet(
            "QGroupBox { color:#a1a1aa; border:1px solid rgba(255,255,255,0.08); border-radius:10px;"
            "margin-top:12px; padding-top:10px; background: rgba(255,255,255,0.02); }"
            "QGroupBox::title { left:12px; padding:0 6px; }")
        cand_lay = QHBoxLayout(cand_group)
        cand_lay.setSpacing(8)
        self._reply_candidate_edits: list[QTextEdit] = []
        self._candidate_select_btns: list[QPushButton] = []
        # 五步流程④：每条候选下方挂一个「预期」小字标签（概率/风格/对方反应/风险）
        self._reply_expected_labels: list[QLabel] = []
        for i in range(3):
            col = QVBoxLayout()
            col.setSpacing(3)
            box = QTextEdit()
            box.setReadOnly(True)
            box.setPlaceholderText(f"候选 {i + 1}（暂无）")
            box.setMaximumHeight(96)
            box.setStyleSheet(
                "QTextEdit { background: rgba(255,255,255,0.04); color:#e5e5e8;"
                "border:1px solid rgba(255,255,255,0.08); border-radius:8px; padding:8px; }")
            col.addWidget(box, stretch=1)
            # P0#6：每条候选一个「用这条」按钮，点击记录选中索引
            sel_btn = QPushButton(f"用第 {i + 1} 条")
            sel_btn.setCheckable(True)
            sel_btn.setStyleSheet(
                "QPushButton { background: rgba(99,102,241,0.15); color:#c7d2fe;"
                "border:1px solid rgba(99,102,241,0.4); border-radius:6px; padding:4px; }"
                "QPushButton:checked { background: rgba(99,102,241,0.55); color:#fff; font-weight:bold; }")
            sel_btn.clicked.connect(lambda _checked=False, idx=i: self._select_candidate(idx))
            col.addWidget(sel_btn)
            exp_lbl = QLabel("")
            exp_lbl.setWordWrap(True)
            exp_lbl.setStyleSheet(
                "QLabel { color:#cbd5e1; font-size:11px; background:transparent; }")
            exp_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
            col.addWidget(exp_lbl)
            cand_lay.addLayout(col)
            self._reply_candidate_edits.append(box)
            self._candidate_select_btns.append(sel_btn)
            self._reply_expected_labels.append(exp_lbl)
        # 默认选中第 1 条
        if self._candidate_select_btns:
            self._candidate_select_btns[0].setChecked(True)
        v.addWidget(cand_group)

        # R3.3-22 单轮分析输出卡：意图 + 预测有效度 + 策略 + 3候选 + 风险 + 预测
        self._analysis_output_card = None
        if _HAS_ANALYSIS_CARD and AnalysisOutputCard is not None:
            try:
                self._analysis_output_card = AnalysisOutputCard()
                self._analysis_output_card.setMaximumHeight(260)
                v.addWidget(self._analysis_output_card)
            except Exception as e:
                logger.debug("AnalysisOutputCard 创建失败（忽略）: %s", e)
                self._analysis_output_card = None

        # 主体：左右分栏 —— 左侧8模块卡片，右侧实时任务列表
        splitter = QSplitter(Qt.Horizontal)

        # 左侧：滚动区 8 张卡片
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; } QScrollArea > QWidget > QWidget { background: transparent; }")
        inner = QWidget()
        grid = QGridLayout(inner)
        grid.setSpacing(10)
        grid.setContentsMargins(0, 0, 0, 0)

        for i, (key, title) in enumerate(_ANALYSIS_CARDS):
            box = QGroupBox(title)
            box.setStyleSheet(
                "QGroupBox { color: #a1a1aa; border: 1px solid rgba(255,255,255,0.08);"
                "border-radius: 10px; margin-top: 12px; padding-top: 10px; background: rgba(255,255,255,0.02); }"
                "QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; }"
            )
            bv = QVBoxLayout(box)
            lbl = QLabel("（暂无数据）")
            lbl.setWordWrap(True)
            lbl.setStyleSheet("color: #c8c8cf; background: transparent;")
            lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
            bv.addWidget(lbl)
            self._analysis_card_labels[key] = lbl

            r, c = divmod(i, 2)
            grid.addWidget(box, r, c)

        scroll.setWidget(inner)
        splitter.addWidget(scroll)

        # 右侧：实时任务列表（任务引擎自动更新，无需手动触发）
        task_panel = QWidget()
        task_lay = QVBoxLayout(task_panel)
        task_lay.setContentsMargins(4, 4, 4, 4)
        task_header = QLabel("<b style='color:#e5e5e8'>实时任务</b>")
        task_lay.addWidget(task_header)
        self._task_list_widget = QListWidget()
        self._task_list_widget.setStyleSheet("""
            QListWidget { background: rgba(255,255,255,0.03); color: #e5e5e8; border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 4px; }
            QListWidget::item { padding: 8px 10px; border-radius: 6px; color: #c8c8cf; }
            QListWidget::item:hover { background: rgba(255,255,255,0.06); }
            QListWidget::item:selected { background: rgba(99,102,241,0.25); color: #fff; }
        """)
        task_lay.addWidget(self._task_list_widget, stretch=1)
        # 任务统计
        self._task_stats_label = QLabel("进行中: 0 | 已完成: 0")
        self._task_stats_label.setStyleSheet("color: #71717a; font-size: 11px;")
        task_lay.addWidget(self._task_stats_label)
        splitter.addWidget(task_panel)

        # 设置分栏比例（卡片占大部分，任务栏窄一些）
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([700, 240])

        v.addWidget(splitter, stretch=1)
        return page

    # ---- 页面 2：情感咨询 ----
    def _build_consult_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background-color: #1f1f22;")
        v = QVBoxLayout(page)
        v.setContentsMargins(14, 14, 14, 14)
        v.setSpacing(8)

        # 模式切换
        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("咨询模式："))
        self._consult_mode = QComboBox()
        self._consult_mode.addItem("主窗口模式（自我成长）", "self")
        self._consult_mode.addItem("目标窗口模式（对象视角）", "other")
        self._consult_mode.setStyleSheet(
            "QComboBox { background: rgba(255,255,255,0.06); color: #e5e5e8; border: 1px solid rgba(255,255,255,0.10); padding: 5px 8px; border-radius: 8px; }"
            "QComboBox:focus { border: 1px solid #6366f1; }"
        )
        mode_row.addWidget(self._consult_mode, stretch=1)
        v.addLayout(mode_row)

        # 历史（借鉴 Cherry Studio：用户消息右对齐浅灰气泡，AI 消息左对齐无气泡）
        self._consult_history = QTextEdit()
        self._consult_history.setReadOnly(True)
        self._consult_history.setStyleSheet(
            "QTextEdit { background: #1a1a1d; color: #e5e5e8; border: none; border-radius: 10px; padding: 12px; }"
        )
        v.addWidget(self._consult_history, stretch=1)

        # 输入行
        in_row = QHBoxLayout()
        self._consult_input = QLineEdit()
        self._consult_input.setPlaceholderText("输入你的情感困惑…")
        self._consult_input.setStyleSheet(
            "QLineEdit { background: rgba(255,255,255,0.06); color: #e5e5e8; border: 1px solid rgba(255,255,255,0.10); padding: 8px 12px; border-radius: 10px; }"
            "QLineEdit:focus { border: 1px solid #6366f1; background: rgba(255,255,255,0.08); }"
        )
        self._consult_input.returnPressed.connect(self._on_send_consult)
        in_row.addWidget(self._consult_input, stretch=1)

        send_btn = GildedButton("发送")
        send_btn.set_gold_level(2)
        send_btn.clicked.connect(self._on_send_consult)
        in_row.addWidget(send_btn)
        v.addLayout(in_row)
        return page

    # ---- 页面 3：人物档案 ----
    def _build_profile_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background-color: #1f1f22;")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }"
        )
        host = QWidget()
        host.setStyleSheet("background: transparent;")
        h = QHBoxLayout(host)
        h.setContentsMargins(14, 14, 14, 14)
        h.setSpacing(14)

        # 左侧：基本信息表单 + 心理学侧写 + 资料优化建议卡
        left = QVBoxLayout()
        left.addWidget(QLabel("<h3 style='color:#e5e5e8'>基本信息</h3>"))
        self._profile_fields: dict[str, QLineEdit] = {}
        for field, label_text in [
            ("nickname", "昵称"),
            ("wechat_nickname", "微信昵称"),
            ("gender", "性别"),
            ("birthday", "生日"),
            ("occupation", "职业"),
            ("relationship_stage", "关系阶段"),
        ]:
            row = QHBoxLayout()
            row.addWidget(QLabel(label_text + "："))
            ed = QLineEdit()
            ed.setPlaceholderText({
                "nickname": "怎么称呼 TA（如：小雅）",
                "wechat_nickname": "微信里显示的名字",
                "gender": "男 / 女 / 其他",
                "birthday": "如 1998-06-15（不确定可留空）",
                "occupation": "职业或身份（如：设计师）",
                "relationship_stage": "如：刚认识 / 暧昧 / 恋爱中",
            }.get(field, ""))
            ed.setStyleSheet(
                "QLineEdit { background: rgba(255,255,255,0.06); color: #e5e5e8; border: 1px solid rgba(255,255,255,0.10); padding: 5px 8px; border-radius: 8px; }"
            )
            self._profile_fields[field] = ed
            row.addWidget(ed, stretch=1)
            left.addLayout(row)

        # P0#3：档案页保存按钮（此前 _profile_fields 只有 setText，无任何写回）
        save_row = QHBoxLayout()
        self._save_profile_btn = GildedButton("💾 保存档案")
        self._save_profile_btn.set_gold_level(2)
        self._save_profile_btn.setToolTip("把上面的基本信息写回当前对象")
        self._save_profile_btn.clicked.connect(self._on_save_profile_clicked)
        save_row.addStretch(1)
        save_row.addWidget(self._save_profile_btn)
        left.addLayout(save_row)

        left.addWidget(QLabel("<h3 style='color:#e5e5e8'>心理学侧写</h3>"))
        self._portrait_edit = QTextEdit()
        self._portrait_edit.setReadOnly(True)
        self._portrait_edit.setMinimumHeight(150)
        self._portrait_edit.setStyleSheet(
            "QTextEdit { background: rgba(255,255,255,0.04); color: #e5e5e8; border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 6px; }"
        )
        left.addWidget(self._portrait_edit)

        # 23.7 个人资料优化建议卡
        self._profile_optimize_card = ProfileOptimizeCard()
        left.addWidget(self._profile_optimize_card)
        left.addStretch(1)
        h.addLayout(left, stretch=1)

        # 右侧：18 维雷达图 + 完整诊断报告入口 + 关系时间线（23.8）
        right = QVBoxLayout()
        right.addWidget(QLabel("<h3 style='color:#e5e5e8'>好感度雷达</h3>"))
        # fix5（D2-1/D3-3）：好感度进度文案行——当前区间/距下一档/推荐动作。
        #   内容来自 facade.get_affection_progress（薄封装 engine.get_progress）；
        #   无数据时 setText("") + 隐藏，不影响原雷达与数字环渲染。
        self._affection_progress_label = QLabel("")
        self._affection_progress_label.setStyleSheet(
            "color:#f4d03f; font-size:9pt; background:transparent;")
        self._affection_progress_label.setWordWrap(True)
        self._affection_progress_label.setVisible(False)
        right.addWidget(self._affection_progress_label)
        self._radar = RadarChart()
        self._radar.setMinimumHeight(300)
        right.addWidget(self._radar)
        # R7-G7e-GUI：v4 双口径真实值（心理好感/行为投入，经 service_facade.get_affection_v4）
        right.addWidget(QLabel("<h3 style='color:#e5e5e8'>好感度 v4（心理好感 / 行为投入）</h3>"))
        self._v4_profile_label = QLabel("v4 好感度未加载")
        self._v4_profile_label.setStyleSheet(
            "color:#e5e5e8; font-size:10pt; background:transparent;")
        self._v4_profile_label.setWordWrap(True)
        right.addWidget(self._v4_profile_label)
        # R7-G7f-PANEL：v4 定性报告面板（依恋类型/趋势箭头/Top3 正负信号/一句话总结）
        right.addWidget(QLabel("<h3 style='color:#e5e5e8'>v4 定性报告</h3>"))
        self._v4_report_label = QLabel("暂无报告")
        self._v4_report_label.setStyleSheet(
            "color:#e5e5e8; font-size:10pt; background:transparent;")
        self._v4_report_label.setWordWrap(True)
        right.addWidget(self._v4_report_label)
        # R7-G7g：自学日志只读入口（最近10条：时间+缺口类型+摘要；可展开看搜索结果）
        right.addWidget(QLabel("<h3 style='color:#e5e5e8'>自学日志（只读）</h3>"))
        self._selfstudy_label = QLabel("暂无自学记录")
        self._selfstudy_label.setStyleSheet(
            "color:#e5e5e8; font-size:10pt; background:transparent;")
        self._selfstudy_label.setWordWrap(True)
        right.addWidget(self._selfstudy_label)
        self._selfstudy_expand_btn = QToolButton()
        self._selfstudy_expand_btn.setText("展开搜索结果详情 ▸")
        self._selfstudy_expand_btn.setCheckable(True)
        self._selfstudy_expand_btn.toggled.connect(lambda _c: self._refresh_self_study_panel())
        right.addWidget(self._selfstudy_expand_btn)
        self._diag_btn = QPushButton("🔬 完整诊断报告（18部分）")
        self._diag_btn.setStyleSheet(
            "QPushButton { color:#ffffff; background:#6366f1; padding:8px 12px; font-weight:600; border-radius:8px; border:none; }"
            "QPushButton:hover { background:#7c7ff5; }"
        )
        self._diag_btn.clicked.connect(self._on_show_diagnostic_report)
        right.addWidget(self._diag_btn)

        # 历史对话 AI 总结：读该联系人全量历史 → 分段摘要 → 合并成关系总览
        # （与上面的 18 部分诊断报告互补：诊断报告看"画像"，这里看"这段关系怎么走到今天的"）
        self._summary_btn = QPushButton("🧾 AI 总结这段关系（读全部历史）")
        self._summary_btn.setStyleSheet(
            "QPushButton { color:#ffffff; background:#0ea5e9; padding:8px 12px; font-weight:600; border-radius:8px; border:none; }"
            "QPushButton:hover { background:#38bdf8; }"
            "QPushButton:disabled { background:#475569; color:#cbd5e1; }"
        )
        self._summary_btn.clicked.connect(self._on_summarize_conversation)
        right.addWidget(self._summary_btn)
        self._summary_window = QComboBox()
        self._summary_window.addItem("全部历史", "all")
        self._summary_window.addItem("近30天", "30d")
        self._summary_window.addItem("近7天", "7d")
        self._summary_window.setCurrentIndex(0)
        self._summary_window.setStyleSheet(
            "QComboBox { background: rgba(255,255,255,0.06); color:#e5e5e8;"
            " border:1px solid rgba(255,255,255,0.10); padding:5px 8px;"
            " border-radius:8px; }"
        )
        right.addWidget(self._summary_window)
        self._summary_label = QLabel("未总结")
        self._summary_label.setWordWrap(True)
        self._summary_label.setStyleSheet(
            "color:#c7c7cc; font-size:10pt; background:transparent;")
        right.addWidget(self._summary_label)

        right.addWidget(QLabel("<h3 style='color:#e5e5e8'>关系时间线</h3>"))
        self._timeline_widget = TimelineWidget()
        self._timeline_widget.setMinimumHeight(270)
        right.addWidget(self._timeline_widget)

        # 23.9/24.1.13 危机预警 + 性别自动切面板（2026-10-27 真建，数据全走 facade）
        right.addWidget(QLabel("<h3 style='color:#e5e5e8'>预警与性别识别</h3>"))
        self._crisis_gender_panel = CrisisGenderPanel()
        self._crisis_gender_panel.setMinimumHeight(190)
        self._crisis_gender_panel.genderChanged.connect(self._on_gender_switched)
        right.addWidget(self._crisis_gender_panel)
        h.addLayout(right, stretch=1)

        scroll.setWidget(host)
        outer.addWidget(scroll)
        return page

    # ---- 页面 4：英雄墙 ----
    def _build_hero_wall_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background-color: #1f1f22;")
        v = QVBoxLayout(page)
        v.setContentsMargins(14, 14, 14, 14)
        label = QLabel("<h3 style='color:#e5e5e8'>英雄墙 — 点击对象卡片切换</h3>")
        v.addWidget(label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; } QScrollArea > QWidget > QWidget { background: transparent; }")
        self._hero_inner = QWidget()
        self._hero_grid = QGridLayout(self._hero_inner)
        self._hero_grid.setSpacing(12)
        self._hero_grid.setContentsMargins(0, 0, 0, 0)
        scroll.setWidget(self._hero_inner)
        v.addWidget(scroll, stretch=1)
        return page

    # ---- 页面 5：勋章墙 ----
    def _build_medal_wall_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background-color: #1f1f22;")
        v = QVBoxLayout(page)
        v.setContentsMargins(14, 14, 14, 14)
        v.addWidget(QLabel("<h3 style='color:#e5e5e8'>勋章墙</h3>"))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; } QScrollArea > QWidget > QWidget { background: transparent; }")
        self._medal_inner = QWidget()
        self._medal_grid = QGridLayout(self._medal_inner)
        self._medal_grid.setSpacing(12)
        scroll.setWidget(self._medal_inner)
        v.addWidget(scroll, stretch=1)
        return page

    # ---- 页面 6：日历备忘（生理周期日历 + 备忘录）----
    def _build_calendar_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background-color: #1f1f22;")
        main_lay = QHBoxLayout(page)
        main_lay.setContentsMargins(14, 14, 14, 14)
        main_lay.setSpacing(12)

        # ===== 左侧：生理周期日历 =====
        left_panel = QWidget()
        left_lay = QVBoxLayout(left_panel)
        left_lay.setContentsMargins(0, 0, 0, 0)

        left_lay.addWidget(QLabel("<h3 style='color:#e5e5e8'>生理周期日历</h3>"))

        # 日历控件
        self._cycle_calendar = QCalendarWidget()
        self._cycle_calendar.setStyleSheet("""
            QCalendarWidget { background: #26262b; color: #e5e5e8; }
            QCalendarWidget QToolButton { color: #e5e5e8; background: transparent; padding: 6px; border-radius: 6px; }
            QCalendarWidget QMenu { background: #26262b; color: #e5e5e8; }
            QCalendarWidget QSpinBox { background: #26262b; color: #e5e5e8; }
            QCalendarWidget QAbstractItemView {
                background: #26262b; color: #e5e5e8;
                selection-background-color: #6366f1; selection-color: #ffffff;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar { background: #1f1f22; }
        """)
        self._cycle_calendar.setGridVisible(True)
        left_lay.addWidget(self._cycle_calendar)

        # 生理周期录入区
        entry_group = QGroupBox("周期录入")
        entry_lay = QVBoxLayout()

        # 当前阶段显示
        self._cycle_phase_label = QLabel("当前阶段：暂无记录")
        self._cycle_phase_label.setWordWrap(True)
        self._cycle_phase_label.setStyleSheet("color: #e5e5e8; padding: 4px; font-weight: 600;")
        entry_lay.addWidget(self._cycle_phase_label)

        # 标记按钮行（女性）
        btn_row1 = QHBoxLayout()
        self._mark_period_btn = QPushButton("标记姨妈开始")
        self._mark_period_btn.setStyleSheet(
            "QPushButton { background: #6366f1; color: #ffffff; padding: 6px 12px; border-radius: 6px; border: none; font-weight: 600; }"
            "QPushButton:hover { background: #818cf8; }")
        self._mark_period_btn.clicked.connect(self._mark_period_start)
        self._mark_period_end_btn = QPushButton("标记姨妈结束")
        self._mark_period_end_btn.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,0.08); color: #e5e5e8; padding: 6px 12px; border-radius: 6px; border: 1px solid rgba(255,255,255,0.14); }"
            "QPushButton:hover { background: rgba(255,255,255,0.14); }")
        self._mark_period_end_btn.clicked.connect(self._mark_period_end)
        btn_row1.addWidget(self._mark_period_btn)
        btn_row1.addWidget(self._mark_period_end_btn)
        entry_lay.addLayout(btn_row1)

        # 标记按钮行（男性情绪周期/大姨夫）
        btn_row_male = QHBoxLayout()
        self._mark_male_low_btn = QPushButton("标记低落期开始")
        self._mark_male_low_btn.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,0.08); color: #e5e5e8; padding: 6px 12px; border-radius: 6px; border: 1px solid rgba(255,255,255,0.14); }"
            "QPushButton:hover { background: rgba(255,255,255,0.14); }")
        self._mark_male_low_btn.setToolTip("男性情绪周期（大姨夫）：观察到对方情绪低落/冷漠/需要独处时标记")
        self._mark_male_low_btn.clicked.connect(self._mark_male_low_start)
        btn_row_male.addWidget(self._mark_male_low_btn)
        male_hint = QLabel("（男性大姨夫）")
        male_hint.setStyleSheet("color: #71717a; font-size: 10px;")
        btn_row_male.addWidget(male_hint)
        entry_lay.addLayout(btn_row_male)

        # 周期长度设置
        len_row = QHBoxLayout()
        len_row.addWidget(QLabel("周期天数："))
        self._cycle_length = QComboBox()
        self._cycle_length.addItems(["26", "27", "28", "29", "30", "31", "32", "35"])
        self._cycle_length.setCurrentText("28")
        len_row.addWidget(self._cycle_length)
        len_row.addWidget(QLabel("经期天数："))
        self._period_length = QComboBox()
        self._period_length.addItems(["3", "4", "5", "6", "7"])
        self._period_length.setCurrentText("5")
        len_row.addWidget(self._period_length)
        entry_lay.addLayout(len_row)

        # 阶段图例（与主窗口 indigo 中性深色对齐，降饱和避免糖果色）
        legend = QLabel(
            "<span style='color:#c0506a'>■</span> 经期　"
            "<span style='color:#5a7fc0'>■</span> 卵泡期　"
            "<span style='color:#c0904a'>■</span> 排卵期　"
            "<span style='color:#8a6ab0'>■</span> 黄体期"
        )
        legend.setStyleSheet("font-size: 11px; padding: 4px; color: #a1a1aa;")
        entry_lay.addWidget(legend)

        # 攻略提示
        self._cycle_tip_label = QLabel("")
        self._cycle_tip_label.setWordWrap(True)
        self._cycle_tip_label.setStyleSheet("color: #71717a; font-size: 11px; padding: 4px 8px; background: rgba(255,255,255,0.04); border-radius: 6px;")
        entry_lay.addWidget(self._cycle_tip_label)

        entry_group.setLayout(entry_lay)
        left_lay.addWidget(entry_group)

        main_lay.addWidget(left_panel, stretch=3)

        # ===== 右侧：备忘录 =====
        right_panel = QWidget()
        right_lay = QVBoxLayout(right_panel)
        right_lay.setContentsMargins(0, 0, 0, 0)

        right_lay.addWidget(QLabel("<h3 style='color:#e5e5e8'>备忘录</h3>"))

        # 备忘录列表
        self._memo_list = QListWidget()
        self._memo_list.setStyleSheet("""
            QListWidget { background: rgba(255,255,255,0.03); color: #e5e5e8; border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 4px; }
            QListWidget::item { padding: 8px 10px; border-radius: 6px; color: #c8c8cf; }
            QListWidget::item:hover { background: rgba(255,255,255,0.06); }
        """)
        right_lay.addWidget(self._memo_list, stretch=1)

        # 添加备忘录
        add_group = QGroupBox("添加备忘")
        add_lay = QVBoxLayout()
        self._memo_input = QLineEdit()
        self._memo_input.setPlaceholderText("输入备忘内容...")
        self._memo_input.returnPressed.connect(self._add_memo)
        add_lay.addWidget(self._memo_input)

        memo_btn_row = QHBoxLayout()
        self._memo_category = QComboBox()
        self._memo_category.addItems(["日常", "重要", "纪念日", "待办", "喜恶", "其他"])
        add_memo_btn = QPushButton("添加")
        add_memo_btn.clicked.connect(self._add_memo)
        del_memo_btn = QPushButton("删除选中")
        del_memo_btn.setStyleSheet("background: #e74c3c; color: white;")
        del_memo_btn.clicked.connect(self._delete_memo)
        memo_btn_row.addWidget(self._memo_category)
        memo_btn_row.addWidget(add_memo_btn)
        memo_btn_row.addWidget(del_memo_btn)
        add_lay.addLayout(memo_btn_row)
        add_group.setLayout(add_lay)
        right_lay.addWidget(add_group)

        main_lay.addWidget(right_panel, stretch=2)

        return page

    # ---- 页面 7：NPC 关系网络图 ----
    def _build_relation_graph_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background-color: #1f1f22;")
        v = QVBoxLayout(page)
        v.setContentsMargins(14, 14, 14, 14)
        v.setSpacing(8)
        v.addWidget(QLabel("<h3 style='color:#e5e5e8'>NPC 关系图</h3>"))

        container = QWidget()
        cl = QVBoxLayout(container)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)

        # 图控件（可选依赖：PySide6/offscreen 缺失时静默降级）
        self._rel_graph_widget = None
        try:
            from app.widgets.common.relationship_graph_widget import (
                RelationshipGraphWidget, build_node_summary,
            )
            self._rel_graph_widget = RelationshipGraphWidget()
            self._rel_graph_widget.setMinimumHeight(420)
            # H17：生产界面用内嵌详情面板，避免点击节点弹 modal QMessageBox。
            self._rel_graph_widget.on_node_clicked = self._show_relation_node_detail
            cl.addWidget(self._rel_graph_widget, stretch=1)
        except Exception as e:
            logger.debug("RelationshipGraphWidget 不可用（显示空态）: %s", e)
            self._rel_graph_widget = None

        # 节点详情面板（点击节点后填充，不阻塞主界面）
        self._rel_detail_label = QLabel("")
        self._rel_detail_label.setWordWrap(True)
        self._rel_detail_label.setStyleSheet(
            "color:#d4d4d8; background:rgba(255,255,255,0.04);"
            "border:1px solid rgba(255,255,255,0.10); border-radius:8px;"
            "padding:10px; font-size:12px;"
        )
        self._rel_detail_label.setMaximumHeight(180)
        self._rel_detail_label.hide()
        cl.addWidget(self._rel_detail_label)

        # 空态标签（无数据或控件不可用时显示）
        self._rel_empty_label = QLabel("暂无 NPC 关系数据")
        self._rel_empty_label.setAlignment(Qt.AlignCenter)
        self._rel_empty_label.setStyleSheet(
            "color:#71717a; font-size:13px; padding:40px;"
            "background:rgba(255,255,255,0.02); border:1px dashed rgba(255,255,255,0.10); border-radius:10px;"
        )
        cl.addWidget(self._rel_empty_label)

        v.addWidget(container, stretch=1)

        # 异步刷新一次（等对象/聊天数据就绪后再拉）
        QTimer.singleShot(0, self._refresh_relation_graph)
        return page

    def _show_relation_node_detail(self, node: dict) -> None:
        """H17：点击节点后在页面内展示档案摘要，替代 modal 弹窗。"""
        label = getattr(self, "_rel_detail_label", None)
        if label is None:
            return
        try:
            from app.widgets.common.relationship_graph_widget import build_node_summary
            label.setText(build_node_summary(node or {}))
            label.show()
        except Exception:
            logger.debug("关系图节点详情渲染失败", exc_info=True)

    def _refresh_relation_graph(self) -> None:
        """从聊天记录提取 NPC 关系图；无数据时显示空态「暂无 NPC 关系数据」。"""
        widget = getattr(self, "_rel_graph_widget", None)
        empty = getattr(self, "_rel_empty_label", None)
        if widget is None:
            if empty is not None:
                empty.show()
            return

        graph = None
        try:
            pid = self._get_current_person_id()
            if pid:
                from services.relationship_graph import extract_from_chats, layout_graph
                resp = self._facade.get_chat_messages(pid, limit=200)
                if resp.get("ok"):
                    msgs = (resp.get("data") or {}).get("messages", [])
                    raw = extract_from_chats(pid, msgs or [])
                    # 注入中心「我」节点：extract_from_chats 只产出 NPC 节点，
                    # 缺中心节点会让 source=pid 的边在布局里被丢弃。补上后力导向以「我」为原点。
                    raw_nodes = raw.get("nodes", []) or []
                    if not any(n.get("id") == pid for n in raw_nodes):
                        raw_nodes = [{"id": pid, "name": "我", "relation_type": "其他",
                                      "intimacy": 100}] + raw_nodes
                        raw["nodes"] = raw_nodes
                    # 力导向布局（Fruchterman-Reingold）：得到 [-1,1] 居中坐标；
                    # 再投影成 2D（x/y）喂给原生 QWidget 自绘控件。
                    laid = layout_graph(raw, iterations=200, seed=42, dims=3)
                    # 适配控件坐标系：[-1,1] 居中 -> [0,1]；边键 source/target -> source_id/target_id
                    graph = {
                        "center": laid.get("center", pid),
                        "colors": laid.get("colors", {}),
                        "nodes": [
                            {
                                "id": n["id"],
                                "name": n.get("name", n["id"]),
                                "relation_type": n.get("relation_type", "其他"),
                                "intimacy": n.get("intimacy", 30),
                                "x": n.get("x", 0.0) * 0.5 + 0.5,
                                "y": n.get("y", 0.0) * 0.5 + 0.5,
                            }
                            for n in laid.get("nodes", [])
                        ],
                        "edges": [
                            {
                                "source_id": e.get("source"),
                                "target_id": e.get("target"),
                                "strength": e.get("strength", 0.5),
                            }
                            for e in laid.get("edges", [])
                        ],
                    }
        except Exception as e:
            logger.debug("提取 NPC 关系图失败（空态兜底）: %s", e)
            graph = None

        if graph and graph.get("nodes"):
            try:
                widget.set_graph(graph)
            except Exception:
                pass
            widget.show()
            if empty is not None:
                empty.hide()
        else:
            widget.hide()
            if empty is not None:
                empty.show()

    # ---- 页面 7：任务列表（进度总览）----
    def _build_tasks_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background-color: #1f1f22;")
        v = QVBoxLayout(page)
        v.setContentsMargins(14, 14, 14, 14)
        v.setSpacing(8)

        head = QHBoxLayout()
        head.addWidget(QLabel("<h3 style='color:#e5e5e8'>任务看板</h3>"))
        head.addStretch(1)
        self._tasks_stats_label = QLabel("全部任务: 0")
        self._tasks_stats_label.setStyleSheet("color:#b0b0c0; font-size:12px;")
        head.addWidget(self._tasks_stats_label)
        refresh_btn = GildedButton("刷新")
        refresh_btn.set_gold_level(1)
        refresh_btn.clicked.connect(self._refresh_tasks_page)
        head.addWidget(refresh_btn)
        v.addLayout(head)

        # 26.2.5 四列任务看板（横向滚动：待办 / 进行中 / 已完成 / 已放弃）
        board_scroll = QScrollArea()
        board_scroll.setWidgetResizable(True)
        board_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        board_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        board_scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }"
        )
        self._kanban = KanbanWidget()
        self._kanban.board_changed.connect(self._on_kanban_changed)
        board_scroll.setWidget(self._kanban)
        v.addWidget(board_scroll, stretch=1)

        # 对象切换后/分析完成后自动刷新一次
        QTimer.singleShot(0, self._refresh_tasks_page)
        return page

    def _refresh_tasks_page(self) -> None:
        """驱动四列任务看板：从 facade.get_task_board 分桶渲染；任何异常都空态兜底。"""
        kanban = getattr(self, "_kanban", None)
        if kanban is None:
            return
        pid = self._get_current_person_id()
        total = 0
        try:
            if pid:
                kanban.load_from_facade(self._facade, pid)
                resp = self._facade.get_task_board(pid)
                if resp.get("ok"):
                    total = int((resp.get("data") or {}).get("total") or 0)
        except Exception as e:
            logger.debug("任务看板刷新失败: %s", e)
        if hasattr(self, "_tasks_stats_label"):
            self._tasks_stats_label.setText(f"全部任务: {total}")

    def _on_kanban_changed(self) -> None:
        """看板内完成/放弃任务后：联动刷新统计、右侧快捷面板与实时任务列表。"""
        self._refresh_tasks_page()
        self._refresh_task_list()
        self._refresh_quick_panel()

    # ---- 页面 9：数字分身管理（26.2.10）----
    def _build_twin_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background-color: #1f1f22;")
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)
        self._twin_panel = DigitalTwinPanel()
        self._twin_panel.mode_changed.connect(self._on_twin_mode_changed)
        v.addWidget(self._twin_panel)
        QTimer.singleShot(0, self._refresh_twin_panel)
        return page

    def _refresh_twin_panel(self) -> None:
        panel = getattr(self, "_twin_panel", None)
        if panel is None:
            return
        pid = self._get_current_person_id()
        try:
            panel.load_from_facade(self._facade, pid or "")
        except Exception as e:
            logger.debug("数字分身面板刷新失败: %s", e)

    def _on_twin_mode_changed(self, mode: str) -> None:
        try:
            sb = self.statusBar()
            if sb is not None:
                names = {"partner": "伴侣分身", "growth": "成长分身", "adversary": "对手分身"}
                sb.showMessage(f"数字分身已切换为：{names.get(mode, mode)}", 4000)
        except Exception:
            pass

    # ---- 右侧快捷面板（26.3.14）----
    def _refresh_quick_panel(self) -> None:
        panel = getattr(self, "_quick_panel", None)
        if panel is None:
            return
        pid = self._get_current_person_id()
        try:
            panel.load_from_facade(self._facade, pid or "")
        except Exception as e:
            logger.debug("右侧快捷面板刷新失败: %s", e)

    def _on_quick_action(self, action_name: str) -> None:
        """快捷面板动作：截图分析 / 代聊 / 查档案 —— 跳到对应页并尽量直接触发。"""
        try:
            if action_name in ("查档案",):
                self._switch_page(PAGE_PROFILE)
                if hasattr(self, "_nav_buttons") and PAGE_PROFILE < len(self._nav_buttons):
                    self._nav_buttons[PAGE_PROFILE].setChecked(True)
            elif action_name in ("代聊",):
                self._switch_page(PAGE_CONSULT)
                if hasattr(self, "_nav_buttons") and PAGE_CONSULT < len(self._nav_buttons):
                    self._nav_buttons[PAGE_CONSULT].setChecked(True)
                self._consult_input.setFocus()
            elif action_name in ("截图分析",):
                self._switch_page(PAGE_CHAT_ANALYSIS)
                if hasattr(self, "_nav_buttons") and PAGE_CHAT_ANALYSIS < len(self._nav_buttons):
                    self._nav_buttons[PAGE_CHAT_ANALYSIS].setChecked(True)
                # 勾选截图分析并直接触发一次分析
                if hasattr(self, "_screenshot_check"):
                    self._screenshot_check.setChecked(True)
                self._on_load_analysis()
            else:
                # 其余动作默认回到聊天分析页
                self._switch_page(PAGE_CHAT_ANALYSIS)
        except Exception as e:
            logger.debug("快捷动作触发失败: %s", e)

    # ---- 五个新组件统一随对象切换刷新 ----
    def _refresh_new_components(self) -> None:
        pid = self._get_current_person_id() or ""
        # 时间线（23.8）
        tl = getattr(self, "_timeline_widget", None)
        if tl is not None:
            try:
                tl.load_from_facade(self._facade, pid)
            except Exception as e:
                logger.debug("时间线刷新失败: %s", e)
        # 资料优化卡（23.7）
        poc = getattr(self, "_profile_optimize_card", None)
        if poc is not None:
            try:
                poc.load_from_facade(self._facade, pid)
            except Exception as e:
                logger.debug("资料优化卡刷新失败: %s", e)
        # 看板 / 分身 / 快捷面板
        self._refresh_tasks_page()
        self._refresh_twin_panel()
        self._refresh_quick_panel()

    # ---- 生理周期相关方法 ----
    def _get_current_person_id(self):
        """获取当前选中的人物ID（下拉框优先，未填充时回退到已记录的激活对象）。"""
        # 下拉框当前项
        data = self._person_combo.currentData() if hasattr(self, "_person_combo") else None
        if data:
            return data
        # 首启填充下拉框之前、或刚切换尚未同步时，回退到已记录的激活对象
        return getattr(self, "_current_person_id", None)

    def _current_whitelist_nickname(self) -> str:
        """R-0252：当前下拉框会话的微信名；读不到 → 空串（fail-closed 按没勾处理）。"""
        combo = getattr(self, "_person_combo", None)
        if combo is None:
            return ""
        return str(combo.currentText() or "").strip()

    def _mark_period_start(self):
        """标记姨妈期开始。"""
        pid = self._get_current_person_id()
        date = self._cycle_calendar.selectedDate()
        date_str = date.toString("yyyy-MM-dd")
        try:
            if self._facade and hasattr(self._facade, 'services'):
                cycle = self._facade.services.get('cycle')
                if cycle and hasattr(cycle, 'record_period_start'):
                    cycle.record_period_start(pid, date_str)
                    QMessageBox.information(self, "周期", f"已标记 {date_str} 为姨妈期开始")
                    self._refresh_cycle_display()
                    return
            QMessageBox.information(self, "周期", f"姨妈开始: {date_str}")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"标记失败: {e}")

    def _mark_period_end(self):
        """标记姨妈期结束。"""
        pid = self._get_current_person_id()
        date = self._cycle_calendar.selectedDate()
        date_str = date.toString("yyyy-MM-dd")
        try:
            if self._facade and hasattr(self._facade, 'services'):
                cycle = self._facade.services.get('cycle')
                if cycle and hasattr(cycle, 'record_period_end'):
                    cycle.record_period_end(pid, date_str)
                    QMessageBox.information(self, "周期", f"已标记 {date_str} 为姨妈期结束")
                    self._refresh_cycle_display()
                    return
            QMessageBox.information(self, "周期", f"姨妈结束: {date_str}")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"标记失败: {e}")

    def _mark_male_low_start(self):
        """标记男性低落期（大姨夫）开始。"""
        pid = self._get_current_person_id()
        date = self._cycle_calendar.selectedDate()
        date_str = date.toString("yyyy-MM-dd")
        try:
            if self._facade and hasattr(self._facade, 'services'):
                cycle = self._facade.services.get('cycle')
                if cycle and hasattr(cycle, 'record_male_low_phase'):
                    result = cycle.record_male_low_phase(pid, date_str)
                    if result.get("ok"):
                        QMessageBox.information(self, "男性周期",
                            f"已标记 {date_str} 为低落期开始\n"
                            f"系统将自动推算精力充沛期/平稳期/恢复期")
                        self._refresh_cycle_display()
                        return
            QMessageBox.information(self, "男性周期", f"低落期开始: {date_str}")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"标记失败: {e}")

    def _refresh_cycle_display(self):
        """刷新周期阶段显示和攻略提示（自动判断男女）。"""
        pid = self._get_current_person_id()
        try:
            if self._facade and hasattr(self._facade, 'services'):
                cycle = self._facade.services.get('cycle')
                if cycle and pid:
                    # 自动根据性别选择
                    phase = None
                    gender = "female"
                    if hasattr(cycle, 'get_current_phase_auto'):
                        phase = cycle.get_current_phase_auto(pid)
                        if hasattr(cycle, '_get_person_gender'):
                            gender = cycle._get_person_gender(pid)
                    elif hasattr(cycle, 'get_current_phase'):
                        phase = cycle.get_current_phase(pid)

                    if phase:
                        name = phase.get('phase_name', phase.get('name', ''))
                        gender_label = "（男）" if gender == "male" else ""
                        self._cycle_phase_label.setText(f"当前阶段{gender_label}：{name}")
                        # 攻略提示（直接用服务返回的advice）
                        advice = phase.get('advice', '')
                        if advice:
                            self._cycle_tip_label.setText(f"攻略提示：{advice}")
                        else:
                            # 兼容旧逻辑
                            tips = {
                                "经期": "经期情绪易波动，宜体贴照顾，避免争执，可主动关心身体状况",
                                "卵泡期": "卵泡期情绪稳定、心情较好，适合邀约和推进关系",
                                "排卵期": "排卵期状态佳、魅力感强，适合约会、表白等重要行动",
                                "黄体期": "黄体期后期易烦躁焦虑（经前综合征），宜包容理解，少硬碰硬",
                                "低落": "他需要空间而非追问，别逼他说话，默默陪伴，给台阶下",
                                "精力": "对方状态好，适合一起做有挑战性的事，给予认可和崇拜",
                                "恢复": "他恢复后会有补偿心理，适合适度撒娇和提小要求",
                            }
                            for key, tip in tips.items():
                                if key in str(name):
                                    self._cycle_tip_label.setText(f"攻略提示：{tip}")
                                    break
        except Exception as e:
            logger.debug(f"刷新周期显示失败: {e}")

    # ---- 备忘录相关方法 ----
    def _add_memo(self):
        """添加备忘录条目。"""
        text = self._memo_input.text().strip()
        if not text:
            return
        category = self._memo_category.currentText()
        try:
            pid = self._get_current_person_id()
            res = None
            if self._facade and hasattr(self._facade, 'services'):
                memory = self._facade.services.get('memory')
                if memory and pid and hasattr(memory, 'add_memory'):
                    res = memory.add_memory(pid, "memo", text, category=category, source="manual")
            # 添加到列表显示；FIX-P1-04：把 DB rowid 挂到 item，供删除时真删
            item = QListWidgetItem(f"【{category}】{text}")
            rid = (res or {}).get("id")
            if rid is not None:
                item.setData(Qt.UserRole, rid)
            if category == "重要":
                item.setForeground(QColor("#e74c3c"))
            elif category == "纪念日":
                item.setForeground(QColor("#e5e5e8"))
            self._memo_list.addItem(item)
            self._memo_input.clear()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"添加失败: {e}")

    def _delete_memo(self):
        """删除选中的备忘录：先真删 DB 行（memory_service.delete_memory 硬删），再摘列表项。

        FIX-P1-04：旧实现只 takeItem，刷新后备忘从库复活。
        """
        item = self._memo_list.currentItem()
        if item is None:
            return
        mid = item.data(Qt.UserRole)
        memory = None
        if hasattr(self._facade, 'services'):
            memory = self._facade.services.get('memory')
        if mid is not None and memory and hasattr(memory, 'delete_memory'):
            memory.delete_memory(int(mid))
        self._memo_list.takeItem(self._memo_list.currentRow())

    def _build_status_bar(self) -> None:
        sb = QStatusBar()
        sb.setStyleSheet(
            "QStatusBar { background: #1a1a1d; color: #71717a;"
            "border-top: 1px solid rgba(255,255,255,0.06); }"
        )
        self.setStatusBar(sb)
        self._status_level = QLabel("等级: -")
        self._status_coins = QLabel("金币: -")
        self._status_medals = QLabel("勋章: 0/0")
        sb.addWidget(self._status_level)
        sb.addWidget(self._status_coins)
        sb.addPermanentWidget(self._status_medals)
        # H8: 导入进度条（busy 模式，隐藏时不占空间）
        self._import_progress = QProgressBar()
        self._import_progress.setRange(0, 0)  # 忙碌态（跑马灯）
        self._import_progress.setFixedWidth(180)
        self._import_progress.setTextVisible(True)
        self._import_progress.setFormat("准备中…")
        self._import_progress.hide()
        sb.addPermanentWidget(self._import_progress)
        # H8: 阶段轮换定时器（导入期间轮播 "连接微信/读取数据库/导入消息"）
        self._import_stage_timer = QTimer(self)
        self._import_stage_timer.setInterval(2500)
        self._import_stage_timer.timeout.connect(self._rotate_import_stage)
        self._import_stage_index = 0
        self._import_stages_wechat = [
            "正在连接微信…",
            "正在读取数据库…",
            "正在导入消息…",
        ]
        self._import_stages_file = [
            "正在解析文件…",
            "正在切分消息…",
            "正在写入库…",
        ]
        self._import_stages: list[str] = self._import_stages_wechat

    # ------------------------------------------------------------------ #
    # 微信实时预览 Dock（右侧停靠，默认 hidden）
    # ------------------------------------------------------------------ #
    def _build_wechat_preview_dock(self) -> None:
        """构造右侧 DockWidget，塞 WechatPreviewPanel。

        - 从 facade.services 拿 ``wechat_vision_monitor`` 实例注入面板；
        - 面板构造失败 / 服务缺失 / 模块缺失 → 直接 return，不抛异常；
        - Dock 默认 hidden()，由顶部「微信预览」按钮 toggle。
        """
        self._wechat_preview_dock = None
        self._wechat_preview_panel = None

        if not _HAS_WECHAT_PREVIEW or WechatPreviewPanel is None:
            logger.debug("WechatPreviewPanel 模块不可用，跳过 Dock 构建")
            return

        # 1) 拿 vision_monitor 实例（Facade 启动时已经注册在 services 字典里）
        vision = None
        try:
            services = getattr(self._facade, "services", None)
            if services is not None:
                vision = services.get("wechat_vision_monitor")
        except Exception as e:
            logger.debug("获取 wechat_vision_monitor 服务失败: %s", e)
            vision = None

        # 2) 构造面板（任何异常都吞掉，主窗口不能因此起不来）
        try:
            panel = WechatPreviewPanel(vision_monitor=vision, parent=None)
        except Exception as e:
            logger.warning("WechatPreviewPanel 构造失败（已降级）: %s", e)
            return

        # 3) 包进 QDockWidget，右侧停靠，默认隐藏
        try:
            dock = QDockWidget("微信预览", self)
            dock.setObjectName("wechatPreviewDock")
            dock.setAllowedAreas(Qt.RightDockWidgetArea | Qt.LeftDockWidgetArea)
            dock.setWidget(panel)
            dock.setMinimumWidth(320)
            dock.setMaximumWidth(420)
            # 默认显示：微信在桌面已登录，启动即自动露出实时画面，无需用户点按钮
            dock.show()
            # 用户手动点 Dock 的关闭叉号时，同步按钮选中态
            dock.visibilityChanged.connect(self._on_dock_visibility_changed)
            self.addDockWidget(Qt.RightDockWidgetArea, dock)
        except Exception as e:
            logger.warning("QDockWidget 挂载失败（已降级）: %s", e)
            return

        self._wechat_preview_dock = dock
        self._wechat_preview_panel = panel

        # 微信预览面板显示时，把右侧固定的快捷面板收起来（改窄到0），
        # 让实时微信画面成为右侧主视觉；用户点顶部「微信预览」按钮可切换回来。
        try:
            if hasattr(self, "_quick_panel") and self._quick_panel is not None:
                self._quick_panel.setFixedWidth(0)
                self._quick_panel.hide()
            dock.show()
            dock.raise_()
            self.addDockWidget(Qt.RightDockWidgetArea, dock)
            logger.info("微信预览 Dock 已挂载右侧，快捷面板已收起")
        except Exception as e:
            logger.warning("微信预览 Dock 后处理失败: %s", e)

    def _on_dock_visibility_changed(self, visible: bool) -> None:
        """Dock 自身可见性变化时（含用户点叉号），同步顶部按钮的选中态。"""
        try:
            if hasattr(self, "_wechat_preview_btn"):
                self._wechat_preview_btn.setChecked(bool(visible))
        except Exception:
            pass

    def _on_toggle_wechat_preview(self) -> None:
        """顶部「微信预览」按钮 toggle：显示/隐藏右侧 Dock。"""
        dock = getattr(self, "_wechat_preview_dock", None)
        if dock is None:
            QMessageBox.information(
                self, "微信预览",
                "微信预览面板当前不可用（wechat_vision_monitor 未就绪或面板构造失败）。",
            )
            try:
                self._wechat_preview_btn.setChecked(False)
            except Exception:
                pass
            return
        try:
            if dock.isVisible():
                dock.hide()
            else:
                dock.show()
                dock.raise_()
        except Exception as e:
            logger.debug("微信预览 Dock toggle 失败: %s", e)

    def _begin_import_progress(self, kind: str = "wechat") -> None:
        """H8: 导入开始——显示 busy 进度条并轮播阶段文字。"""
        try:
            self._import_stages = (
                self._import_stages_wechat if kind == "wechat" else self._import_stages_file
            )
            self._import_stage_index = 0
            self._import_progress.setFormat(self._import_stages[0])
            self._import_progress.show()
            self._import_progress.setRange(0, 0)  # 忙碌态
            self._import_stage_timer.start()
        except Exception:
            pass

    def _rotate_import_stage(self) -> None:
        """H8: 每 2.5s 轮播下一个阶段文字。"""
        try:
            self._import_stage_index = (self._import_stage_index + 1) % len(self._import_stages)
            self._import_progress.setFormat(self._import_stages[self._import_stage_index])
        except Exception:
            pass

    def _end_import_progress(self) -> None:
        """H8: 导入结束——停表、藏进度条。"""
        try:
            self._import_stage_timer.stop()
            self._import_progress.hide()
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    # 信号连接
    # ------------------------------------------------------------------ #
    def _connect_signals(self) -> None:
        self._signals.person_switched.connect(self._on_person_switched)
        self._signals.affection_changed.connect(self._on_affection_changed)
        self._signals.analysis_ready.connect(self._on_analysis_ready)
        self._signals.task_updated.connect(self._on_task_updated)
        # P1-2（2026-11-11）: 主动触达建议 → 指挥室玫红高亮卡（普通任务提醒不拦截）
        self._signals.task_reminder.connect(self._on_task_reminder)
        self._signals.medal_unlocked.connect(self._on_medal_unlocked)
        self._signals.app_quitting.connect(self.close)

    # ------------------------------------------------------------------ #
    # 数据加载
    # ------------------------------------------------------------------ #
    def _reload_active_person(self) -> None:
        """从 facade 拉取当前激活对象并刷新顶部栏 / 各页面。"""
        try:
            resp = self._facade.get_active_person()
            if not resp.get("ok"):
                return
            data = resp.get("data") or {}
            person = data.get("person")
            pid = data.get("active_person_id")
            # 先填充并选中激活对象，保证后续 _apply_person 内 _get_current_person_id 可用
            self._reload_person_combo()
            if person:
                self._current_person_id = pid
                self._apply_person(person)
            self._reload_affection()
            self._reload_hero_wall()
            self._reload_medal_wall()
            # 切换人物时刷新时间线和危机面板（此前只在分析完成后才刷）
            if getattr(self, "_timeline_widget", None) is not None and pid:
                try:
                    self._timeline_widget.load_from_facade(self._facade, pid)
                except Exception:
                    pass
            cg = getattr(self, "_crisis_gender_panel", None)
            if cg is not None and pid:
                try:
                    cg.load_crisis()
                except Exception:
                    pass
            # P0-2: 重载当前对象后重算生成按钮状态
            self._refresh_generate_button_state()
        except Exception:
            logger.exception("加载当前对象失败")

    def _apply_person(self, person: dict) -> None:
        """把 person 字典填充到顶部栏与档案表单。"""
        nickname = person.get("nickname") or person.get("wechat_nickname") or "未命名"
        self._nickname_label.setText(nickname)
        stage = person.get("relationship_stage", 0)
        # E-2：显示权威 10 级中文阶段名（对齐 affection_engine.INTERVALS），不再裸整数
        try:
            _sidx = max(0, min(9, int(stage)))
        except (TypeError, ValueError):
            _sidx = 0
        _stage_name = _STAGE_NAMES_V10[_sidx]
        self._badge.setText(f"{_stage_name} · {person.get('gender') or '?'} · {person.get('occupation') or ''}")
        portrait = person.get("portrait_path") or ""
        self._avatar.set_pixmap(portrait)

        for field, ed in self._profile_fields.items():
            val = person.get(field, "")
            ed.setText(str(val) if val is not None else "")
        # 心理学侧写：读取 SOUL.md 文件内容（而非路径字符串）
        soul_path = person.get("soul_path") or ""
        # F-R2-12：相对路径（相对 writable_data_dir）解析回绝对；绝对路径兼容旧数据
        if soul_path and not os.path.isabs(soul_path):
            try:
                from services import runtime_paths as _rp
                soul_path = os.path.join(_rp.writable_data_dir(), soul_path)
            except Exception:
                pass
        if soul_path and os.path.exists(soul_path):
            try:
                with open(soul_path, encoding="utf-8") as f:
                    self._portrait_edit.setPlainText(f.read())
            except Exception:
                self._portrait_edit.setPlainText(f"[无法读取灵魂档案: {soul_path}]")
        else:
            self._portrait_edit.setPlainText("")

        # 刷新实时任务列表、周期显示、备忘录
        self._refresh_task_list()
        self._refresh_cycle_display()
        self._refresh_memo_list()
        self._refresh_mood_state()
        # 五个新组件（时间线/看板/分身/快捷面板/资料优化卡）随对象切换联动
        self._refresh_new_components()
        # 若 NPC 关系图页已构建，跟随当前对象刷新
        if hasattr(self, "_rel_graph_widget") or hasattr(self, "_rel_empty_label"):
            try:
                self._refresh_relation_graph()
            except Exception:
                pass

    def _refresh_task_list(self) -> None:
        """从任务引擎加载实时任务列表（自动更新，无需手动触发）。"""
        if not hasattr(self, '_task_list_widget'):
            return
        pid = self._get_current_person_id()
        self._task_list_widget.clear()
        active_count = 0
        done_count = 0
        try:
            task_engine = None
            if hasattr(self._facade, 'services'):
                task_engine = self._facade.services.get('task_engine')
            if task_engine and pid and hasattr(task_engine, 'get_active_tasks'):
                tasks = task_engine.get_active_tasks(pid)
                active_count = len(tasks)
                for t in tasks:
                    title = t.get('title') or t.get('name') or '任务'
                    status = t.get('status', '')
                    priority = t.get('priority', 'normal')
                    # 进度
                    progress = ""
                    if t.get('current_step') is not None and t.get('total_steps'):
                        progress = f" ({t['current_step']}/{t['total_steps']})"
                    # 状态图标
                    icon = "○" if status == 'pending' else "◐"
                    item = QListWidgetItem(f"{icon} {title}{progress}")
                    if status == 'in_progress':
                        item.setForeground(QColor("#e5e5e8"))
                    if priority == 'high':
                        item.setForeground(QColor("#e74c3c"))
                    self._task_list_widget.addItem(item)
            # 统计已完成任务
            if task_engine and pid and hasattr(task_engine, 'db'):
                try:
                    done_rows = task_engine.db.fetch_all(
                        "SELECT COUNT(*) as cnt FROM tasks WHERE person_id=:pid AND status='completed'",
                        {"pid": pid}
                    )
                    if done_rows:
                        done_count = done_rows[0].get('cnt', 0)
                except Exception:
                    pass
            if hasattr(self, '_task_stats_label'):
                self._task_stats_label.setText(f"进行中: {active_count} | 已完成: {done_count}")
        except Exception as e:
            logger.debug(f"刷新任务列表失败: {e}")

    def _refresh_memo_list(self) -> None:
        """从记忆服务加载备忘录列表。"""
        if not hasattr(self, '_memo_list'):
            return
        pid = self._get_current_person_id()
        self._memo_list.clear()
        try:
            memory = None
            if hasattr(self._facade, 'services'):
                memory = self._facade.services.get('memory')
            if memory and pid and hasattr(memory, 'get_memories'):
                memos = memory.get_memories(pid, memory_type="memo")
                for m in memos or []:
                    content = m.get('content', '')
                    category = m.get('category', '日常')
                    item = QListWidgetItem(f"【{category}】{content}")
                    # FIX-P1-04：刷新重拉同样挂 DB rowid，删除时可真删
                    mid = m.get('id')
                    if mid is not None:
                        item.setData(Qt.UserRole, mid)
                    if category == "重要":
                        item.setForeground(QColor("#e74c3c"))
                    elif category == "纪念日":
                        item.setForeground(QColor("#e5e5e8"))
                    self._memo_list.addItem(item)
        except Exception as e:
            logger.debug(f"刷新备忘录失败: {e}")

    # ---- 心情状态相关方法 ----
    def _refresh_mood_state(self) -> None:
        """刷新当前心情状态显示和惯例情绪模式。"""
        if not hasattr(self, '_mood_state_btn'):
            return
        pid = self._get_current_person_id()
        try:
            mood = None
            if hasattr(self._facade, 'services'):
                mood = self._facade.services.get('mood')
            if mood and pid:
                # 当前心情
                current = mood.get_current_mood(pid)
                if current:
                    emoji = current.get('emoji', '')
                    name = current.get('name', '')
                    self._mood_state_btn.setText(f"{emoji} {name}")
                else:
                    self._mood_state_btn.setText("💭 设置状态")
                # 惯例情绪模式
                patterns = mood.get_patterns(pid)
                pattern_texts = []
                for p in (patterns or [])[:3]:
                    tag_name = p.get('mood_tag', p.get('tag', ''))
                    # 转换tag为中文名
                    tag_info = mood.MOOD_TAGS.get(tag_name, {})
                    cname = tag_info.get('name', tag_name)
                    time_hint = p.get('time_pattern', p.get('pattern', ''))
                    if time_hint:
                        pattern_texts.append(f"{cname}（{time_hint}）")
                    else:
                        pattern_texts.append(cname)
                if pattern_texts:
                    self._mood_pattern_label.setText("惯例模式：" + "、".join(pattern_texts))
                else:
                    self._mood_pattern_label.setText("")
        except Exception as e:
            logger.debug(f"刷新心情状态失败: {e}")

    def _show_mood_picker(self) -> None:
        """弹出心情标签选择器（分组显示，点击设置状态）。"""
        pid = self._get_current_person_id()
        if not pid:
            QMessageBox.warning(self, "提示", "请先选择对象")
            return
        # 构建选择对话框
        from PySide6.QtWidgets import QDialog, QGridLayout
        dlg = QDialog(self)
        dlg.setWindowTitle("设置心情状态")
        dlg.setStyleSheet("background: #1f1f22; color: #e5e5e8;")
        dlg.setMinimumWidth(380)
        dl = QVBoxLayout(dlg)

        mood = None
        if hasattr(self._facade, 'services'):
            mood = self._facade.services.get('mood')

        # 按分类分组显示
        categories = [
            ("positive", "积极"),
            ("neutral", "中性"),
            ("negative", "消极"),
            ("relationship", "关系"),
        ]
        for cat_key, cat_name in categories:
            dl.addWidget(QLabel(f"<b style='color:#e5e5e8'>{cat_name}</b>"))
            grid = QGridLayout()
            col = 0
            row = 0
            for tag_key, info in (mood.MOOD_TAGS if mood else {}).items():
                if info.get('category') != cat_key:
                    continue
                btn = QPushButton(f"{info.get('emoji','')} {info.get('name','')}")
                color = info.get('color', '#888')
                btn.setStyleSheet(f"""
                    QPushButton {{ background: rgba(255,255,255,0.05); color: #e5e5e8; border: 1px solid {color};
                    border-radius: 8px; padding: 6px 10px; }}
                    QPushButton:hover {{ background: {color}; color: #1f1f22; }}
                """)
                btn.clicked.connect(lambda checked, t=tag_key: self._set_mood_and_close(dlg, pid, t))
                grid.addWidget(btn, row, col)
                col += 1
                if col >= 4:
                    col = 0
                    row += 1
            dl.addLayout(grid)

        # 清除状态按钮
        clear_btn = QPushButton("清除当前状态")
        clear_btn.setStyleSheet("background: #e74c3c; color: white; padding: 6px;")
        clear_btn.clicked.connect(lambda: (self._clear_mood(pid), dlg.accept()))
        dl.addWidget(clear_btn)

        dlg.exec()

    def _set_mood_and_close(self, dlg, pid: str, tag: str) -> None:
        """设置心情并关闭选择器。"""
        try:
            resp = self._facade.set_mood(pid, tag)
            if resp.get("ok"):
                self._refresh_mood_state()
            else:
                QMessageBox.warning(self, "错误", resp.get("error", "设置失败"))
        except Exception as e:
            QMessageBox.warning(self, "错误", f"设置失败: {e}")
        dlg.accept()

    def _clear_mood(self, pid: str) -> None:
        """清除当前心情状态。"""
        try:
            mood = self._facade.services.get('mood')
            if mood and hasattr(mood, 'db'):
                mood.db.execute(
                    "UPDATE mood_records SET is_active=0 WHERE person_id=:pid AND is_active=1",
                    {"pid": pid}
                )
            self._refresh_mood_state()
        except Exception as e:
            logger.debug(f"清除心情失败: {e}")

    def _sync_create_entry_visibility(self) -> None:
        """R-0266：按 multi_object_policy.should_show_entry 显隐新建对象入口。

        off 只隐藏「新建对象」入口，已有对象数据一律不删；判定失败保持现状。
        """
        try:
            from services.multi_object_policy import should_show_entry
            cfg = db = None
            if getattr(self._facade, "services", None):
                cfg = self._facade.services.get("config")
                db = self._facade.services.get("db")
            self._create_person_btn.setVisible(bool(should_show_entry(cfg, db)))
        except Exception as _ve:
            logger.warning("多对象入口显隐判定失败，保持现状: %s", _ve)

    def _reload_person_combo(self) -> None:
        """刷新顶部 + 聊天分析页的对象下拉框。"""
        # R-0266：先按三态策略同步新建对象入口显隐（off 只隐藏，已有数据不删）
        self._sync_create_entry_visibility()
        try:
            resp = self._facade.list_persons()
            if not resp.get("ok"):
                return
            data = resp.get("data") or {}
            persons = data.get("persons") or []
            active_id = data.get("active_person_id")
            self._person_combo.blockSignals(True)
            self._person_combo.clear()
            for p in persons:
                name = p.get("nickname") or p.get("wechat_nickname") or p.get("id")
                self._person_combo.addItem(name, p.get("id"))
            # 选中当前激活
            if active_id:
                idx = self._person_combo.findData(active_id)
                if idx >= 0:
                    self._person_combo.setCurrentIndex(idx)
            self._person_combo.blockSignals(False)
        except Exception:
            logger.debug("刷新对象下拉框失败", exc_info=True)

    def _on_create_person_clicked(self) -> None:
        """P0#3：新建对象——输入昵称后调 facade.create_person，并切到新对象。"""
        try:
            # R-0266：先过 can_add_task_object 闸，不允许原样弹 reason，不进输入框
            cfg = db = None
            if getattr(self._facade, "services", None):
                cfg = self._facade.services.get("config")
                db = self._facade.services.get("db")
            try:
                from services.multi_object_policy import can_add_task_object
                allowed, reason = can_add_task_object(cfg, db)
            except Exception as _ge:
                logger.warning("多对象新增闸检查失败（放行一次）: %s", _ge)
                allowed, reason = True, ""
            if not allowed:
                QMessageBox.warning(self, "新建对象", reason or "当前不能新建对象")
                return

            name, ok = QInputDialog.getText(self, "新建对象", "对象昵称（可稍后在档案页补全）：")
            if not ok:
                return
            name = (name or "").strip()
            if not name:
                QMessageBox.warning(self, "新建对象", "昵称不能为空")
                return
            resp = self._facade.create_person(
                json.dumps({"nickname": name}, ensure_ascii=False))
            if not resp.get("ok"):
                QMessageBox.critical(self, "新建对象",
                                     f"创建失败：{resp.get('error', '未知错误')}")
                return
            pid = (resp.get("data") or {}).get("id")
            self._reload_person_combo()
            # R-0266：创建后检测真实聊天记录；无记录如实提示，不谎报成功
            inspect_msg = ""
            if pid:
                try:
                    from services.multi_object_policy import inspect_new_person
                    info = inspect_new_person(db, pid, data_role="task_object")
                    inspect_msg = info.get("message", "")
                except Exception as _ie:
                    logger.warning("新建对象聊天记录检测失败: %s", _ie)
            if pid:
                idx = self._person_combo.findData(pid)
                if idx >= 0:
                    self._person_combo.setCurrentIndex(idx)
                r = self._facade.get_person(pid)
                if r.get("ok"):
                    self._current_person_id = pid
                    self._apply_person(r.get("data") or {})
            QMessageBox.information(
                self, "新建对象",
                f"已创建「{name}」，可在档案页补全资料。"
                + (f"\n{inspect_msg}" if inspect_msg else ""))
        except Exception as e:
            logger.exception("新建对象失败")
            QMessageBox.critical(self, "新建对象", f"创建失败：{e}")

    def _on_save_profile_clicked(self) -> None:
        """P0#3：档案页保存——把基本信息表单写回 facade.update_person。"""
        try:
            pid = self._get_current_person_id()
            if not pid:
                QMessageBox.warning(self, "保存档案", "请先选择或新建一个对象")
                return
            data: dict = {}
            for field, ed in self._profile_fields.items():
                v = ed.text().strip()
                if field == "relationship_stage":
                    # E-2：合法枚举校验——阶段只能是 0-9（与引擎 10 级桶一致），越界钳制，杜绝自由整数回写
                    try:
                        v = max(0, min(9, int(v))) if v else 0
                    except (TypeError, ValueError):
                        v = 0
                data[field] = v
            resp = self._facade.update_person(
                pid, json.dumps(data, ensure_ascii=False))
            if not resp.get("ok"):
                QMessageBox.critical(self, "保存档案",
                                     f"保存失败：{resp.get('error', '未知错误')}")
                return
            QMessageBox.information(self, "保存档案", "档案已保存")
            self._reload_active_person()
        except Exception as e:
            logger.exception("保存档案失败")
            QMessageBox.critical(self, "保存档案", f"保存失败：{e}")

    def _reload_affection(self) -> None:
        if not self._current_person_id:
            return
        try:
            resp = self._facade.get_affection(self._current_person_id)
            if not resp.get("ok"):
                return
            data = resp.get("data") or {}
            total = float(data.get("total", 50.0))
            self._affection_ring.set_value(total)
            # 雷达图：scores 是 dict，取 18 维（不足补 0）
            scores = data.get("scores") or {}
            labels = list(scores.keys())[:18]
            values = [float(scores.get(k, 0)) for k in labels]
            while len(labels) < 18:
                labels.append("")
                values.append(0.0)
            self._radar.set_data(labels, values)
        except Exception:
            logger.debug("刷新好感度失败", exc_info=True)
        self._reload_affection_progress()
        self._reload_affection_v4()

    def _reload_affection_progress(self) -> None:
        """fix5（D2-1/D3-3）：把 get_progress 的核心可读字段渲染成一行文案。
        内容=当前区间名/距下一档/推荐动作；无数据或异常时隐藏该 Label。"""
        pid = self._current_person_id
        if not pid:
            self._affection_progress_label.setVisible(False)
            return
        try:
            resp = self._facade.get_affection_progress(pid)
            d = (resp or {}).get("data")
            if not resp.get("ok") or not d:
                self._affection_progress_label.setVisible(False)
                return
            parts = [f"当前：{d.get('interval_name') or '?'}"]
            pts = d.get("points_to_next")
            nxt = d.get("next_interval_name")
            if isinstance(pts, (int, float)) and pts > 0 and nxt and nxt != "已是最高区间":
                parts.append(f"距「{nxt}」还差 {pts:g} 分")
            elif nxt == "已是最高区间":
                parts.append("已是最高区间")
            act = d.get("user_action")
            if act:
                parts.append(f"建议：{act}")
            self._affection_progress_label.setText(" · ".join(parts))
            self._affection_progress_label.setVisible(True)
        except Exception:
            logger.debug("刷新好感度进度文案失败", exc_info=True)
            self._affection_progress_label.setVisible(False)

    def _reload_affection_v4(self) -> None:
        """R7-G7f：v4 judge LLM 移出 GUI 线程。

        v4 analyze() 内含 LLM 重试链（openrouter→ollama 降级，冷启动可达数分钟），
        此前在 __init__→_reload_active_person 里同步调用，把主窗口构建堵了约 3 分钟。
        现在：标签先置「计算中…」立即返回，daemon 后台线程跑 facade，
        结果经 _v4_loaded 信号回 GUI 线程刷 UI —— 窗口秒开，LLM 回来后再刷新数字。
        """
        pid = self._current_person_id
        if not pid:
            return
        try:
            self._v4_psych_label.setText("心理 计算中…")
            self._v4_behav_label.setText("行为 计算中…")
            t = threading.Thread(target=self._v4_worker, args=(pid,),
                                 daemon=True, name="v4-affection-eval")
            t.start()
        except Exception:
            logger.debug("启动 v4 后台线程失败", exc_info=True)

    def _v4_worker(self, pid: str) -> None:
        """后台线程：阻塞调 facade.get_affection_v4（LLM 慢/超时均不卡窗口）。"""
        resp = None
        try:
            resp = self._facade.get_affection_v4(pid)
        except Exception:
            logger.debug("后台计算 v4 好感度失败", exc_info=True)
        try:
            self._v4_loaded.emit(resp)   # 跨线程 → 自动 queued 到 GUI 线程
        except Exception:
            logger.debug("v4 结果信号投递失败", exc_info=True)

    def _apply_v4_data(self, resp) -> None:
        """GUI 线程：把 facade.get_affection_v4 结果刷到顶栏双标签 + 档案卡。"""
        try:
            if not isinstance(resp, dict) or not resp.get("ok"):
                return
            d = resp.get("data") or {}
            if not d:
                return

            def _f(v) -> str:
                try:
                    return f"{float(v):.2f}"
                except (TypeError, ValueError):
                    return "--"

            b_p, b_b = d.get("baseline_psych_affection"), d.get("baseline_behavior_investment")
            r_p, r_b = d.get("recent_psych_affection"), d.get("recent_behavior_investment")
            self._v4_psych_label.setText(f"心理 {_f(b_p)}→{_f(r_p)}")
            self._v4_behav_label.setText(f"行为 {_f(b_b)}→{_f(r_b)}")
            self._v4_psych_label.setToolTip(
                f"baseline {_f(b_p)} / recent500 {_f(r_p)}（{d.get('mode') or '-'}）")
            self._v4_behav_label.setToolTip(
                f"baseline {_f(b_b)} / recent500 {_f(r_b)}（{d.get('mode') or '-'}）")
            lbl = getattr(self, "_v4_profile_label", None)
            if lbl is not None:
                lbl.setText(
                    f"基准(全量)  心理好感 {_f(b_p)}  ·  行为投入 {_f(b_b)}\n"
                    f"近500条    心理好感 {_f(r_p)}  ·  行为投入 {_f(r_b)}\n"
                    f"趋势 {d.get('trend') or '-'}   ·   模式 {d.get('mode') or '-'}"
                )
            # R7-G7f-PANEL：v4 双值刷新时同步拉 affection_v4_report 最新行填定性面板
            try:
                self._apply_v4_report_panel(d.get("person_id") or "")
            except Exception:
                logger.debug("v4 定性面板刷新失败", exc_info=True)
            # R7-G7g：自学日志只读面板同步刷新
            try:
                self._refresh_self_study_panel()
            except Exception:
                logger.debug("自学日志面板刷新失败", exc_info=True)
        except Exception:
            logger.debug("刷新 v4 好感度失败", exc_info=True)

    def _apply_v4_report_panel(self, person_id: str) -> None:
        """GUI 线程：经 facade.get_affection_v4_report 读最新报告行填定性面板。

        字段：依恋类型 attachment_type / 趋势 trend（升温↑/平稳→/降温↓ 着色）
        / Top3 正信号 / Top3 负信号 / 一句话总结 one_line_summary。
        无数据 fail-soft：显示"暂无报告"。
        """
        lbl = getattr(self, "_v4_report_label", None)
        if lbl is None or not person_id:
            return
        resp = self._facade.get_affection_v4_report(person_id)
        d = (resp or {}).get("data")
        if not d:
            lbl.setText("暂无报告")
            return
        trend_map = {"rising": ("升温 ↑", "#ff9f43"),
                     "stable": ("平稳 →", "#9ca3af"),
                     "falling": ("降温 ↓", "#60a5fa")}
        t_text, t_color = trend_map.get((d.get("trend") or "").lower(),
                                        (d.get("trend") or "-", "#e5e5e8"))

        def _items(lst) -> str:
            out = []
            for it in (lst or [])[:3]:
                if isinstance(it, dict):
                    out.append("· " + str(it.get("text") or it.get("signal")
                                          or it.get("desc") or it))
                else:
                    out.append("· " + str(it))
            return "<br>".join(out) if out else "· 无"

        lbl.setText(
            f"依恋类型：<b>{d.get('attachment_type') or '未知'}</b>　"
            f"趋势：<b style='color:{t_color}'>{t_text}</b><br>"
            f"严重度：{d.get('seriousness') or '-'}　优先级：{d.get('priority') or '-'}<br>"
            f"正信号 Top3：<br>{_items(d.get('top_positive'))}<br>"
            f"负信号 Top3：<br>{_items(d.get('top_negative'))}<br>"
            f"一句话：{d.get('one_line_summary') or '-'}<br>"
            f"<span style='color:#9ca3af;font-size:9pt'>"
            f"{d.get('computed_at') or ''} · {d.get('mode') or ''}</span>"
        )

    def _refresh_self_study_panel(self) -> None:
        """R7-G7g：经 facade.get_self_study_log 拉最近 10 条自学记录填只读面板。

        列表：时间(MM-DD HH:MM) + gap_type + summary 前 50 字；
        勾选「展开搜索结果详情」后每条展开 search_results_json 前 3 条
        （标题 + URL + 前 200 字摘要）。空表显「暂无自学记录」。
        """
        lbl = getattr(self, "_selfstudy_label", None)
        if lbl is None:
            return
        try:
            resp = self._facade.get_self_study_log(10)
            rows = (resp or {}).get("data") or []
            if not rows:
                lbl.setText("暂无自学记录")
                return
            expand = bool(getattr(self, "_selfstudy_expand_btn", None)
                          and self._selfstudy_expand_btn.isChecked())
            if expand:
                self._selfstudy_expand_btn.setText("收起搜索结果详情 ▾")
            else:
                self._selfstudy_expand_btn.setText("展开搜索结果详情 ▸")
            lines = []
            for r in rows:
                ts = (r.get("created_at") or "")
                ts = ts[5:16] if len(ts) >= 16 else ts
                summary = (r.get("summary") or "").strip()
                summary = summary[:50] if summary else "—"
                lines.append(f"<b>{ts}</b>　[{r.get('gap_type') or '-'}]　{summary}")
                if expand:
                    for it in (r.get("results") or [])[:3]:
                        if isinstance(it, dict):
                            title = it.get("title") or it.get("name") or "-"
                            url = it.get("url") or ""
                            snip = (it.get("snippet") or it.get("content")
                                    or it.get("text") or "")[:200]
                        else:
                            title, url, snip = str(it), "", ""
                        lines.append(
                            f"<br>&nbsp;&nbsp;· {title}<br>"
                            f"&nbsp;&nbsp;&nbsp;&nbsp;<span style='color:#7dd3fc'>{url}</span><br>"
                            f"&nbsp;&nbsp;&nbsp;&nbsp;<span style='color:#9ca3af'>{snip}</span>")
                    lines.append("<br>")
            lbl.setText("<br>".join(lines).rstrip("<br>"))
        except Exception:
            logger.debug("刷新自学日志面板失败", exc_info=True)

    def _hero_affection_total(self, pid) -> float:
        """D2-4：取单个对象好感度总分（英雄墙排序/显示用）。失败返回 0.0，不阻断。"""
        if not pid:
            return 0.0
        try:
            r = self._facade.get_affection(pid)
            if r.get("ok"):
                return float((r.get("data") or {}).get("total", 0) or 0)
        except Exception:
            logger.debug("英雄墙取好感度失败 pid=%s", pid, exc_info=True)
        return 0.0

    def _reload_hero_wall(self) -> None:
        # 清空旧 item
        while self._hero_grid.count():
            item = self._hero_grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        try:
            resp = self._facade.list_persons()
            if not resp.get("ok"):
                return
            persons = (resp.get("data") or {}).get("persons") or []
            # D2-4（2026-11-11）需求10.2：补好感度总分并按好感度降序排序（原按 updated_at）。
            # 取分失败降级为 0（排末尾），不阻断渲染。
            for p in persons:
                p["_hero_aff_total"] = self._hero_affection_total(p.get("id"))
            persons = sorted(persons, key=lambda x: x.get("_hero_aff_total", 0), reverse=True)
            for i, p in enumerate(persons):
                card = self._make_hero_card(p)
                r, c = divmod(i, 4)
                self._hero_grid.addWidget(card, r, c)
        except Exception:
            logger.debug("刷新英雄墙失败", exc_info=True)

    def _make_hero_card(self, p: dict) -> QFrame:
        card = QFrame()
        card.setStyleSheet(
            "QFrame { background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; }"
            "QFrame:hover { border: 1px solid #6366f1; background: rgba(99,102,241,0.08); }"
        )
        v = QVBoxLayout(card)
        v.setContentsMargins(10, 10, 10, 10)
        name = p.get("nickname") or p.get("wechat_nickname") or "?"
        v.addWidget(_CircularAvatar(name[:1], 40))
        v.addWidget(QLabel(f"<b style='color:#e5e5e8'>{name}</b>"))
        try:
            _sidx = max(0, min(9, int(p.get("relationship_stage", 0) or 0)))
        except (TypeError, ValueError):
            _sidx = 0
        v.addWidget(QLabel(f"<span style='color:#b0b0c0'>{_STAGE_NAMES_V10[_sidx]}</span>"))
        # D2-4（需求10.2）：立绘下方显示好感度总分
        _aff = p.get("_hero_aff_total")
        if _aff is not None:
            v.addWidget(QLabel(f"<span style='color:#f4d03f'>好感度 {round(float(_aff))}</span>"))

        pid = p.get("id")
        # 点击切换对象
        def _on_click(_checked=False, _pid=pid):
            if not _pid:
                return
            r = self._facade.switch_person(_pid)
            if r.get("ok"):
                self._on_person_switched({"person_id": _pid})

        card.mousePressEvent = lambda e, fn=_on_click: fn()
        return card

    def _reload_medal_wall(self) -> None:
        while self._medal_grid.count():
            item = self._medal_grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        try:
            pid = self._current_person_id or ""
            resp = self._facade.get_all_medals(pid)
            if not resp.get("ok"):
                return
            medals = resp.get("data") or []
            unlocked = 0
            for i, m in enumerate(medals):
                name = m.get("name") or m.get("medal_id") or "勋章"
                got = bool(m.get("unlocked") or m.get("is_unlocked"))
                if got:
                    unlocked += 1
                cell = QLabel(f"{'★' if got else '☆'} {name}")
                cell.setAlignment(Qt.AlignCenter)
                cell.setStyleSheet(
                    "QLabel { padding: 10px; border-radius: 10px; "
                    "background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.08); "
                    "color: %s; }" % ("#a5b4fc" if got else "#555560")
                )
                cell.setMinimumSize(110, 60)
                r, c = divmod(i, 4)
                self._medal_grid.addWidget(cell, r, c)
            self._status_medals.setText(f"勋章: {unlocked}/{len(medals)}")
        except Exception:
            logger.debug("刷新勋章墙失败", exc_info=True)

    # ------------------------------------------------------------------ #
    # 事件回调
    # ------------------------------------------------------------------ #
    def _switch_page(self, idx: int) -> None:
        self._stack.setCurrentIndex(idx)

    def _on_settings(self) -> None:
        """打开设置面板。"""
        try:
            from app.widgets.settings_dialog import SettingsDialog
            config = self._facade._config if hasattr(self._facade, '_config') else None
            dlg = SettingsDialog(config, self._facade, self)
            dlg.exec()
            # P0-2: 设置改完 Key/模型后，回来重新点亮/置灰生成按钮
            self._refresh_generate_button_state()
        except Exception as e:
            logger.error(f"打开设置面板失败: {e}", exc_info=True)
            QMessageBox.warning(self, "设置", f"设置面板打开失败: {e}")

    # ------------------------------------------------------------------ #
    # 18 部分完整诊断报告查看器（原生 QDialog，滚动渲染）
    # ------------------------------------------------------------------ #
    def _on_summarize_conversation(self) -> None:
        """历史对话 AI 总结：后台跑，完成后回刷右侧面板（不阻塞界面）。"""
        try:
            pid = self._facade._get_active_person_id() or ""
            if not pid:
                QMessageBox.information(self, "AI 总结", "请先选择一个联系人。")
                return
            if getattr(self, "_summary_worker", None) is not None:
                return
            self._summary_btn.setEnabled(False)
            self._summary_label.setText("正在读历史并分段总结…（条数多会慢一些）")
            window = self._summary_window.currentData() or "all"
            w = _SummarizeWorker(self._facade, pid, 2000, window, self)
            w.done.connect(self._on_summarize_done)
            w.failed.connect(self._on_summarize_failed)
            w.finished.connect(self._on_summarize_finished)
            self._summary_worker = w
            w.start()
        except Exception as e:
            logger.exception("_on_summarize_conversation 失败")
            QMessageBox.warning(self, "AI 总结", f"启动失败：{e}")

    def _on_summarize_done(self, r: object) -> None:
        try:
            if not isinstance(r, dict) or not r.get("ok"):
                err = (r or {}).get("error", "未知错误") if isinstance(r, dict) else "未知错误"
                self._summary_label.setText(f"总结失败：{err}")
                return
            data = r.get("data") or {}
            stats = data.get("stats") or {}
            sm = data.get("summary") or {}
            stages = data.get("stages") or []
            lines = []
            if data.get("degraded"):
                lines.append("⚠ 未接入 AI（仅统计）：先去设置填 API Key")
            lines.append(
                f"共 {stats.get('count', 0)} 条 · "
                f"{stats.get('span_start', '')} ~ {stats.get('span_end', '')} · "
                f"我 {stats.get('mine', 0)} / 对方 {stats.get('theirs', 0)}"
            )
            if sm.get("arc"):
                lines.append(f"脉络：{sm['arc']}")
            if sm.get("nodes"):
                lines.append("节点：")
                for n in sm["nodes"][:5]:
                    lines.append(f"  · {n}")
            if sm.get("state"):
                lines.append(f"现状：{sm['state']}")
            if sm.get("risks"):
                lines.append("风险：")
                for x in sm["risks"][:3]:
                    lines.append(f"  · {x}")
            if sm.get("advice"):
                lines.append("建议：")
                for x in sm["advice"][:3]:
                    lines.append(f"  · {x}")
            # FIX-STORY-04：事件条（event_id + 一句话 + 可信度），来自 data["events"]
            events = data.get("events") or sm.get("events") or []
            if events:
                shown = min(len(events), 12)
                lines.append(f"事件线（共 {len(events)} 条，显示前 {shown} 条）：")
                for ev in events[:shown]:
                    eid = ev.get("event_id") or "?"
                    one = (ev.get("event") or ev.get("act") or "").strip()
                    cred = ev.get("credibility") or "-"
                    lines.append(f"  · [{eid}] {one}（可信度：{cred}）")
                if len(events) > shown:
                    lines.append(f"  · 其余 {len(events) - shown} 条见 reports\\事件简历_20261119.md")
            if stages:
                lines.append(f"（分 {len(stages)} 段总结后合并）")
            self._summary_label.setText("\n".join(lines))
        except Exception:
            logger.exception("_on_summarize_done 渲染失败")

    def _on_summarize_failed(self, err: str) -> None:
        self._summary_label.setText(f"总结失败：{err}")

    def _on_summarize_finished(self) -> None:
        self._summary_worker = None
        try:
            self._summary_btn.setEnabled(True)
        except Exception:
            pass

    def _on_show_diagnostic_report(self) -> None:
        """前台查看人物 18 部分诊断报告：顶部核心结论+人物底色白描，下方逐部分渲染。
        未校准显示「未校准/待观察」；不做病理审判、不做去留建议。"""
        from PySide6.QtWidgets import QDialog as _QDialog
        pid = self._get_current_person_id()
        name = self._nickname_label.text() if hasattr(self, "_nickname_label") else ""

        dlg = _QDialog(self)
        dlg.setWindowTitle(f"完整诊断报告（18部分）· {name or pid or ''}")
        dlg.resize(760, 720)
        outer = QVBoxLayout(dlg)
        outer.setContentsMargins(10, 10, 10, 10)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)
        host = QWidget()
        host.setStyleSheet("background: #1a1a1d;")
        col = QVBoxLayout(host)
        col.setContentsMargins(12, 12, 12, 12)
        col.setSpacing(10)
        scroll.setWidget(host)

        def _label(text, bold=False, color="#e8e8e8"):
            lb = QLabel(text)
            lb.setWordWrap(True)
            lb.setStyleSheet(
                f"color:{color}; font-weight:{'bold' if bold else 'normal'};"
                "background:transparent; border:none;"
            )
            return lb

        resp = self._facade.get_diagnostic_report(pid)
        if not resp.get("ok"):
            col.addWidget(_label(f"暂无法生成诊断报告：{resp.get('error','未知错误')}",
                                 color="#f59e0b"))
            dlg.exec()
            return

        report = resp.get("data") or {}
        ov = report.get("data_overview") or {}
        cal = (report.get("credibility") or {}).get("calibration") or {}

        # —— 顶部：核心结论 ——
        col.addWidget(_label("核心结论", bold=True, color="#e5e5e8"))
        col.addWidget(_label(
            f"消息样本：共 {ov.get('total_messages',0)} 条"
            f"（对方 {ov.get('other_messages',0)} / 我 {ov.get('my_messages',0)}）；"
            f"含冲突事件：{ov.get('has_conflict')}；含承诺事件：{ov.get('has_commitment')}。"
        ))
        cal_txt = cal.get("label") or cal.get("level") or ""
        col.addWidget(_label(
            f"校准状态：{cal_txt if cal_txt else '未校准'}　"
            f"（置信度 {cal.get('score','—') if isinstance(cal, dict) else '—'}；"
            "样本不足的部分以「待观察」为准，不做定论）"
        ))

        # —— 人物底色白描 ——
        col.addWidget(_label("人物底色白描", bold=True, color="#e5e5e8"))
        portrait = (report.get("portrait_plain") or "").strip()
        col.addWidget(_label(portrait if portrait else "（样本尚不足，人物底色白描待观察）"))

        col.addWidget(_label("—— 18 部分明细 ——", bold=True, color="#e5e5e8"))

        # —— 18 部分逐段渲染 ——
        for sec in report.get("sections", []):
            sid = sec.get("id", "?")
            title = sec.get("title", "")
            status = sec.get("status", "ok")
            badge = "未校准/待观察" if status != "ok" else "已校准"
            color = "#9ca3af" if status != "ok" else "#e8e8e8"
            col.addWidget(_label(f"{sid}. {title}　［{badge}］", bold=True, color="#e5e5e8"))
            content = sec.get("content") or {}
            if status != "ok" or not content:
                col.addWidget(_label("　证据不足，待观察。", color=color))
                continue
            for k, v in content.items():
                if isinstance(v, (dict, list)):
                    v = json.dumps(v, ensure_ascii=False)
                col.addWidget(_label(f"　{k}：{v}"))

        col.addWidget(_label(
            "说明：本报告只做事实与倾向诊断，服务于「看懂之后如何对症引导关系变好」，"
            "不做去留建议。",
            color="#9ca3af"))
        dlg.exec()

    def _on_search_person(self) -> None:
        """搜索对象：按输入关键字匹配昵称，回车后切换到匹配的对象。"""
        keyword = self._search_edit.text().strip()
        if not keyword:
            return
        try:
            resp = self._facade.list_persons()
            if not resp.get("ok"):
                return
            persons = (resp.get("data") or {}).get("persons") or []
            kw = keyword.lower()
            for p in persons:
                name = (p.get("nickname") or p.get("wechat_nickname") or "").lower()
                if kw in name:
                    pid = p.get("id")
                    if pid:
                        self._facade.switch_person(pid)
                        self._on_person_switched({"person_id": pid})
                        QMessageBox.information(self, "搜索", f"已切换到：{p.get('nickname') or p.get('wechat_nickname')}")
                    return
            QMessageBox.information(self, "搜索", f"未找到包含「{keyword}」的对象")
        except Exception as e:
            logger.debug("搜索对象失败: %s", e)

    def _on_load_analysis(self) -> None:
        """触发一次聊天分析（通过 facade.analyze_chat 异步执行）。"""
        pid = self._person_combo.currentData() or self._current_person_id
        if not pid:
            QMessageBox.warning(self, "提示", "请先选择对象")
            return
        # 取最近聊天文本
        resp = self._facade.get_chat_messages(pid, limit=50)
        chat_text = ""
        if resp.get("ok"):
            d = resp.get("data") or {}
            msgs = d.get("messages", []) if isinstance(d, dict) else []
            chat_text = "\n".join(
                f"{'我' if m.get('direction') in ('sent', 'out') else '对方'}: {m.get('content','')}"
                for m in msgs
            )
        # 截图分析：勾选时自动截屏→OCR→追加到聊天文本末尾
        if hasattr(self, '_screenshot_check') and self._screenshot_check.isChecked():
            ocr_text = self._ocr_screenshot_recognize()
            if ocr_text:
                chat_text = chat_text + "\n\n[屏幕识别文字]\n" + ocr_text
                logger.info("截图分析：已追加OCR识别文字 %d 字", len(ocr_text))
        if not chat_text.strip():
            QMessageBox.information(self, "提示", "暂无聊天记录可分析")
            return
        r = self._facade.analyze_chat(chat_text, pid)
        if not r.get("ok"):
            QMessageBox.warning(self, "分析失败", r.get("error", "未知错误"))

    # ------------------------------------------------------------------ #
    # 五步流程①：导入聊天记录（自动从微信拉取 / 从导出文件导入）
    # ------------------------------------------------------------------ #
    def _on_import_chat_clicked(self) -> None:
        """「📥 导入聊天记录」按钮：弹出来源选择菜单。"""
        pid = self._get_current_person_id()
        if not pid:
            QMessageBox.warning(self, "提示", "请先在上方下拉框选择（或新建）对象")
            return
        menu = QMenu(self)
        # FIX-P0-03：落库路径与不落库路径在文案上严格分流，不再让用户误以为导入了其实没落库
        # —— 导入并落库（真 INSERT chat_messages）
        act_decrypted = QAction("从已解密本地库导入（导入并落库，推荐）", self)
        act_decrypted.triggered.connect(self._on_import_from_decrypted)
        menu.addAction(act_decrypted)
        act_wechat = QAction("从微信自动拉取（需微信在线，导入并落库）", self)
        act_wechat.triggered.connect(self._on_import_from_wechat)
        menu.addAction(act_wechat)
        act_file = QAction("从导出文件导入（导入并落库，txt / csv / json / html）", self)
        act_file.triggered.connect(self._on_import_from_file)
        menu.addAction(act_file)
        menu.addSeparator()
        # —— 不落库（仅本轮分析 / 仅统计 / 监听启停），文案明示
        # 工单C #3①：聊天截图上传图片（选本地图片文件 → OCR，与即时截屏互补；仅本轮分析不落库）
        act_image = QAction("截图OCR分析（仅本轮分析，不落库）", self)
        act_image.triggered.connect(self._on_import_from_image)
        menu.addAction(act_image)
        act_stats = QAction("仅统计不落库：扫描消息计数（不写库）", self)
        act_stats.triggered.connect(self._on_statistics_only)
        menu.addAction(act_stats)
        # 工单C #3②：实时监听 UI 启停入口（骨架；默认关闭，点按启停，不自动启动）
        act_monitor = QAction("微信实时监听（启停开关，不落库，可选通道）", self)
        act_monitor.triggered.connect(self._on_toggle_wechat_monitor)
        menu.addAction(act_monitor)
        menu.exec(self._import_btn.mapToGlobal(self._import_btn.rect().bottomLeft()))

    def _on_import_from_wechat(self) -> None:
        """自动从微信拉取当前对象的聊天记录，成功后自动跑一次分析。

        实际拉取放到后台 QThread，避免百万条消息阻塞 UI 线程导致假死。
        """
        pid = self._get_current_person_id()
        if not pid:
            return
        # 防止重复点击：已有导入线程在跑就直接忽略
        running = getattr(self, "_wx_import_worker", None)
        if running is not None and running.isRunning():
            return
        self._set_reply_status("正在从微信拉取聊天记录…")
        self._import_btn.setEnabled(False)
        self._begin_import_progress("wechat")

        worker = _WechatImportWorker(self._facade, pid, limit=0, parent=self)
        self._wx_import_worker = worker
        worker.done.connect(self._on_wechat_import_done)
        worker.failed.connect(self._on_wechat_import_failed)
        worker.start()

    def _on_wechat_import_done(self, r: dict) -> None:
        """后台拉取完成（已在主线程）：弹结果框并按需触发分析。"""
        self._set_reply_status("")
        self._end_import_progress()
        self._import_btn.setEnabled(True)
        if not r.get("ok"):
            QMessageBox.warning(self, "导入失败", r.get("error", "未知错误"))
            return
        d = r.get("data") or {}
        new_count = d.get("new_count", 0)
        total = d.get("total", 0)
        wechat_name = d.get("wechat_name", "")
        if total == 0:
            QMessageBox.information(self, "导入",
                f"未从微信拉到「{wechat_name}」的新消息。\n"
                "请确认微信已登录并打开了与对方的聊天窗口，或改用「从导出文件导入」。")
            return
        QMessageBox.information(self, "导入完成",
            f"已从微信拉取「{wechat_name}」：共 {total} 条，新增 {new_count} 条。\n"
            "正在自动分析…")
        # 五步流程③：导入成功后自动触发一次分析（复用现有异步链路）
        QTimer.singleShot(200, self._on_load_analysis)

    def _on_wechat_import_failed(self, err: str) -> None:
        """后台拉取抛异常（已在主线程）：弹错误框。"""
        self._set_reply_status("")
        self._end_import_progress()
        self._import_btn.setEnabled(True)
        QMessageBox.warning(self, "导入失败", f"从微信拉取异常：{err}")

    def _on_import_from_file(self) -> None:
        """从本地导出文件导入聊天记录，成功后自动跑一次分析。

        B-12: 大文件解析放到 QThread，不再同步阻塞 UI 线程。
        """
        pid = self._get_current_person_id()
        if not pid:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "选择微信导出的聊天记录文件", "",
            "聊天记录 (*.txt *.csv *.json);;所有文件 (*.*)")
        if not path:
            return
        # 防重复点击
        running = getattr(self, "_file_import_worker", None)
        if running is not None and running.isRunning():
            return
        self._set_reply_status("正在解析聊天记录文件…（大文件可能需要几秒）")
        try:
            self._import_btn.setEnabled(False)
        except Exception:
            pass
        self._begin_import_progress("file")

        worker = _FileImportWorker(self._facade, pid, path, parent=self)
        self._file_import_worker = worker
        worker.done.connect(self._on_file_import_done)
        worker.failed.connect(self._on_file_import_failed)
        worker.start()

    def _on_import_from_image(self) -> None:
        """工单C #3①：聊天截图上传图片——选本地图片文件 → OCR 识别 → 送入本轮分析。

        与「截屏 OCR」互补：截屏是即时抓屏，本入口选已保存的截图/照片文件。
        OCR 不可用或用户取消时原样返回，不阻塞主流程。
        """
        pid = self._get_current_person_id()
        if not pid:
            QMessageBox.warning(self, "提示", "请先在上方下拉框选择（或新建）对象")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "选择聊天截图图片", "",
            "图片 (*.png *.jpg *.jpeg *.bmp *.webp);;所有文件 (*.*)")
        if not path:
            return
        try:
            resp = self._facade.ocr_image_file(path)
        except Exception as e:
            QMessageBox.warning(self, "识别失败", f"图片 OCR 异常：{e}")
            return
        if not resp.get("ok"):
            QMessageBox.warning(self, "识别失败", resp.get("error", "OCR 服务不可用"))
            return
        text = ((resp.get("data") or {}).get("text") or "").strip()
        if not text:
            QMessageBox.information(self, "识别结果", "未从图片中识别到文字。")
            return
        self._set_reply_status("正在按截图内容分析…")
        r = self._facade.analyze_chat(text, pid)
        self._set_reply_status("")
        if not r.get("ok"):
            QMessageBox.warning(self, "分析失败", r.get("error", "未知错误"))
            return
        QMessageBox.information(self, "截图导入",
            f"已识别 {len(text)} 字，分析完成。可在下方查看回复建议。")
        QTimer.singleShot(200, self._on_load_analysis)

    def _on_toggle_wechat_monitor(self) -> None:
        """工单C #3②：实时监听 UI 启停入口（骨架，默认保持关闭，不自动启动）。

        开关口径待用户拍板（本轮不替他选）：默认 wechat.monitor_enabled=False，
        此处只提供点按启停入口；启动前弹风险提示，未确认不启动；不写默认配置。
        """
        try:
            st = self._facade.wechat_monitor_status()
        except Exception as e:
            QMessageBox.warning(self, "实时监听", f"读取监听状态失败：{e}")
            return
        running = bool((st.get("data") or {}).get("running")) if st.get("ok") else False
        if running:
            try:
                self._facade.wechat_stop_monitor()
            except Exception as e:
                QMessageBox.warning(self, "实时监听", f"停止监听异常：{e}")
                return
            self._set_reply_status("微信实时监听已停止")
            return
        ret = QMessageBox.warning(
            self, "微信实时监听（可选通道）",
            "实时读取微信消息存在封号风险，由你自行决定是否开启。\n"
            "默认关闭；开启后仅在本次会话有效，不写入默认配置。\n\n"
            "是否现在启动监听？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if ret != QMessageBox.StandardButton.Yes:
            return
        try:
            r = self._facade.wechat_start_monitor()
        except Exception as e:
            QMessageBox.warning(self, "实时监听", f"启动监听异常：{e}")
            return
        if not r.get("ok"):
            QMessageBox.information(self, "实时监听",
                f"监听未启动：{r.get('error', '未知原因')}\n"
                "（监听器需在应用启动时按配置装配；默认关闭时未装配。）")
            return
        self._set_reply_status("微信实时监听已启动")

    def _on_file_import_done(self, r: dict) -> None:
        """B-12: 文件导入后台完成（主线程）。"""
        self._set_reply_status("")
        self._end_import_progress()
        try:
            self._import_btn.setEnabled(True)
        except Exception:
            pass
        if not r.get("ok"):
            QMessageBox.warning(self, "导入失败", r.get("error", "未知错误"))
            return
        d = r.get("data") or {}
        new_count = d.get("new_count", 0)
        parsed = d.get("parsed", 0)
        total = d.get("total", 0)
        QMessageBox.information(self, "导入完成",
            f"解析 {parsed} 条，新增 {new_count} 条，库内累计 {total} 条。\n正在自动分析…")
        QTimer.singleShot(200, self._on_load_analysis)

    def _on_file_import_failed(self, err: str) -> None:
        """B-12: 文件导入后台抛异常（主线程）。"""
        self._set_reply_status("")
        self._end_import_progress()
        try:
            self._import_btn.setEnabled(True)
        except Exception:
            pass
        QMessageBox.warning(self, "导入失败", f"文件导入异常：{err}")

    # ------------------------------------------------------------------ #
    # FIX-P0-03：导入并落库（已解密本地库） vs 仅统计不落库，菜单文案严格分流
    # ------------------------------------------------------------------ #
    def _on_import_from_decrypted(self) -> None:
        """从已解密本地库导入聊天记录并真落库（chat_messages INSERT）。

        走 chat_import_bridge.import_decrypted_db：系统消息(real_sender_id=15)丢弃、
        按 wechat_msg_id 增量去重、person 唯一映射不重复建人。
        """
        pid = self._get_current_person_id()
        if not pid:
            QMessageBox.warning(self, "提示", "请先在上方下拉框选择（或新建）对象")
            return
        running = getattr(self, "_decrypted_import_worker", None)
        if running is not None and running.isRunning():
            return
        self._set_reply_status("正在从已解密本地库导入聊天记录并落库…（大库可能需要几秒）")
        try:
            self._import_btn.setEnabled(False)
        except Exception:
            pass
        self._begin_import_progress("file")

        worker = _DecryptedImportWorker(self._facade, pid, parent=self)
        self._decrypted_import_worker = worker
        worker.done.connect(self._on_decrypted_import_done)
        worker.failed.connect(self._on_decrypted_import_failed)
        worker.start()

    def _on_decrypted_import_done(self, r: dict) -> None:
        """已解密库导入后台完成（主线程）：报落库增量，按需触发分析。"""
        self._set_reply_status("")
        self._end_import_progress()
        try:
            self._import_btn.setEnabled(True)
        except Exception:
            pass
        if not r.get("ok"):
            QMessageBox.warning(self, "导入失败", r.get("error", "未知错误"))
            return
        QMessageBox.information(
            self, "导入完成（已落库）",
            f"源表 {r.get('table', '')}：源 {r.get('src_total', 0)} 条，"
            f"跳过已有 {r.get('skipped_existing', 0)} 条，"
            f"系统消息丢弃 {r.get('dropped_system', 0)} 条，"
            f"新增落库 {r.get('inserted', 0)} 条。\n正在自动分析…")
        QTimer.singleShot(200, self._on_load_analysis)

    def _on_decrypted_import_failed(self, err: str) -> None:
        """已解密库导入后台抛异常（主线程）。"""
        self._set_reply_status("")
        self._end_import_progress()
        try:
            self._import_btn.setEnabled(True)
        except Exception:
            pass
        QMessageBox.warning(self, "导入失败", f"已解密库导入异常：{err}")

    def _on_statistics_only(self) -> None:
        """FIX-P0-03：仅统计不落库（旧一键计数路径，文案明示不写 chat_messages）。"""
        r = _import_bridge.statistics_only(self._facade)
        d = r.get("data") or r
        if not r.get("ok"):
            QMessageBox.warning(self, "仅统计", r.get("error", "统计服务不可用"))
            return
        QMessageBox.information(
            self, "仅统计不落库",
            f"扫描计数完成：共 {d.get('total', 0)} 条（未写入聊天记录库）。")

    # ------------------------------------------------------------------ #
    # 五步流程②④：输入对方一句话 → 实时生成3条带预期的回复
    # ------------------------------------------------------------------ #
    def _on_generate_replies(self) -> None:
        """根据对方刚发的一句话，实时生成3条回复（含风格/反应/概率/风险标注）。

        B-13: LLM 网关调用放 QThread，避免 UI 冻结 5-30s；期间按钮置灰 + 文字"生成中…"。
        """
        text = self._opponent_input.text().strip()
        if not text:
            QMessageBox.information(self, "提示", "请先在上方粘贴对方刚发的消息")
            return
        # 防重复点击
        running = getattr(self, "_gen_replies_worker", None)
        if running is not None and running.isRunning():
            return
        pid = self._get_current_person_id() or ""
        # R-0252 白名单 fail-closed：不在 wechat.candidate_whitelist 的会话不出 AI 候选；
        # 配置缺失/空名单/认不出会话名 → 关闭。手写通道不经本闸。
        if not candidate_panel.whitelist_allows_nickname(
                self._ui_config(), self._current_whitelist_nickname()):
            self._set_reply_status("未在白名单，AI 候选已关闭（请在配置 wechat.candidate_whitelist 添加该微信名）")
            QMessageBox.information(self, "白名单", "当前会话未在候选白名单中，AI 候选已关闭。")
            return
        self._set_reply_status("正在生成回复建议…")
        # 按钮置灰 + 文案改"生成中…"
        btn = getattr(self, "_gen_reply_btn", None)
        if btn is not None:
            try:
                self._gen_reply_orig_text = btn.text()
                btn.setEnabled(False)
                btn.setText("生成中…")
            except Exception:
                pass

        worker = _GenerateRepliesWorker(self._facade, text, pid, parent=self)
        self._gen_replies_worker = worker
        worker.done.connect(self._on_generate_replies_done)
        worker.failed.connect(self._on_generate_replies_failed)
        worker.start()

    def _restore_gen_reply_btn(self) -> None:
        """B-13: 恢复生成按钮可点 + 原文案。"""
        btn = getattr(self, "_gen_reply_btn", None)
        if btn is None:
            return
        try:
            orig = getattr(self, "_gen_reply_orig_text", None)
            if orig:
                btn.setText(orig)
        except Exception:
            pass
        # P0-2: 恢复文案后再按"是否有可用模型"重新决定 enable 状态
        self._refresh_generate_button_state()

    def _refresh_generate_button_state(self) -> None:
        """P0-2: 根据当前是否有可用模型，决定「🎯 生成回复」按钮是否可点。
        无云端 Key 且无本地模型时置灰并提示；否则点亮。任何异常都不影响主窗口。"""
        btn = getattr(self, "_gen_reply_btn", None)
        if btn is None:
            return
        # 生成中状态下不要抢 UI（worker 完成会再调一次本方法）
        worker = getattr(self, "_gen_replies_worker", None)
        if worker is not None and getattr(worker, "isRunning", lambda: False)():
            return
        try:
            llm = getattr(self._facade, "_llm", None)
            cfg = self._ui_config()
            available = False
            if llm is not None:
                # 1) 本地 Ollama / L2 可用
                if getattr(llm, "local_available", False):
                    available = True
                else:
                    # 2) 任意云端 Key 配了就算可用（DeepSeek / 豆包 / 通用 cloud）
                    if cfg is not None:
                        for k in ("llm.l3.deepseek.api_key", "llm.l3.doubao.api_key",
                                  "llm.cloud.api_key", "llm.api_key"):
                            try:
                                v = cfg.get(k, "")
                            except Exception:
                                v = ""
                            if v:
                                available = True
                                break
            if available:
                btn.setEnabled(True)
                btn.setToolTip("根据对方这句话，实时生成3条不同风格的回复（含预期/风险标注）")
            else:
                btn.setEnabled(False)
                btn.setToolTip("请先在「⚙ 设置 → 大模型」里配置云端 API Key，或启动本机 Ollama 选一个本地模型；配好后按钮自动点亮")
        except Exception:
            logger.debug("刷新生成按钮状态失败", exc_info=True)

    def _on_generate_replies_done(self, r: dict) -> None:
        """B-13: 后台生成完成（主线程）。"""
        self._restore_gen_reply_btn()
        if not r.get("ok"):
            QMessageBox.warning(self, "生成失败", r.get("error", "未知错误"))
            self._set_reply_status("")
            return
        data = r.get("data") or {}
        replies = data.get("replies") or []
        triage = data.get("reply_triage") or {}
        # 分诊 skip 是“建议不回”，不是生成失败；空候选也要给出原因，
        # 不能落进“已生成3条候选”的假成功提示。
        if not replies and (data.get("no_reply") or triage.get("reply_policy") == "skip"):
            self._render_reply_candidates([])
            reason = (data.get("skip_reason") or triage.get("reason")
                      or "这条消息没有必须回的信号")
            self._set_reply_status(
                f"这轮建议不回：{reason}。可手动回一句，或换一条消息再生成。")
            return
        if not replies:
            self._render_reply_candidates([])
            self._set_reply_status("没有生成可用候选；可换一条消息再试。")
            return
        # R-0252 UI闭环：判定路 live（失败显式未评估）+ ★本地实时评分（只打标，不发送）
        self._annotate_replies_live(replies)
        self._render_reply_candidates(replies)
        # 摘要：分诊结论 / 命中率 / 吵架预警 / 延迟建议
        predicted = data.get("predicted") or {}
        delay = data.get("delay_suggestion") or {}
        fight = bool(data.get("fight_detected", False))
        bits = []
        policy = triage.get("reply_policy")
        timing = triage.get("timing")
        if policy:
            policy_label = _format_triage_status_label(str(policy), str(timing or ""))
            if policy_label:
                bits.append(policy_label)
        sr = predicted.get("success_rate")
        if sr not in (None, "", 0, "0"):
            bits.append(f"预估命中率 {sr}")
        if fight:
            bits.append("⚠️ 检测到吵架风险，建议降温")
        if delay.get("label"):
            bits.append(f"建议节奏：{delay.get('label')}")
        advice = predicted.get("advice")
        if advice:
            bits.append(str(advice))
        self._set_reply_status(
            "　|　".join(bits) if bits
            else f"已生成{len(replies)}条候选，选一条点「填入微信」")

    def _on_generate_replies_failed(self, err: str) -> None:
        """B-13: 后台生成抛异常（主线程）。"""
        self._restore_gen_reply_btn()
        QMessageBox.warning(self, "生成失败", f"生成回复异常：{err}")
        self._set_reply_status("")

    # ------------------------------------------------------------------ #
    # R-0252 UI闭环：判定路 live + ★本地实时评分（只打标，不自动发送）
    # ------------------------------------------------------------------ #
    def _annotate_replies_live(self, replies: list) -> None:
        """判定路真发请求（llm_gateway 默认档）+ 五维本地实时打分。

        - 无网关 / LLM 异常 / 解析失败 → eval_status=unevaluated，标签显式「未评估」，
          不伪造风险结论；
        - ★由本地五维实时评分（维度与权重见 candidate_panel.SCORE_DIMENSIONS）最高分槽决定，
          与判定路成败解耦；只给 dict 型附加字段，纯字符串候选保持原样（旧调用方兼容）；
        - 本方法只打标，不触发任何发送/定时/批量。
        """
        if not replies:
            return
        llm = getattr(self._facade, "_llm", None)
        try:
            opponent = self._opponent_input.text().strip()
        except Exception:
            opponent = ""
        try:
            eval_result = candidate_panel.run_live_evaluation(llm, opponent, replies)
        except Exception:
            logger.warning("R-0252 判定路调用异常（候选标未评估，不伪造结论）", exc_info=True)
            eval_result = {"status": "unevaluated", "reason": "eval_exception"}
        evaluated = eval_result.get("status") == "evaluated"

        scored = []
        for item in replies:
            if isinstance(item, dict):
                sc = candidate_panel.score_candidate_realtime(item, opponent)
                scored.append(sc)
                item["_rt_score"] = sc["score"]
            else:
                scored.append(None)
        # 对齐槽位取最高分（纯字符串占位 -1，永不选中）
        aligned = [s if s else {"score": -1} for s in scored]
        best_slot = candidate_panel.pick_recommended_scored(aligned)
        # 元认知复核：先停一下，按“依据/正确性/替代”三问再定推荐槽。
        # 异常时 status=error，best_slot 保持上面的本地评分结果，不阻断展示。
        metacog = candidate_panel.run_metacognitive_audit(opponent, replies, eval_result)
        if metacog.get("status") == "ok":
            best_slot = metacog.get("winner") if metacog.get("winner") is not None else -1
        for slot, item in enumerate(replies):
            if not isinstance(item, dict):
                continue
            item["eval_status"] = "evaluated" if evaluated else "unevaluated"
            mc_row = {}
            if metacog.get("status") == "ok":
                mc_row = (metacog.get("per_candidate") or {}).get(str(slot), {}) or {}
            item["metacog_status"] = str(mc_row.get("verdict", "") or "")
            item["metacog_reason"] = str(mc_row.get("reason", "") or "")
            item["metacog_summary"] = str(metacog.get("summary", "") or "")
            item["recommended"] = (slot == best_slot)
            if slot == best_slot:
                item["recommend_reason"] = (scored[slot] or {}).get("reason", "")
            else:
                item["recommend_reason"] = ""

    # ------------------------------------------------------------------ #
    # W-18：打字机逐字输出接主链（候选框/分析候选共用）
    # ------------------------------------------------------------------ #
    def _reply_typewriter_enabled(self) -> bool:
        """读取 ui.typewriter_enabled；读不到时保持旧行为（逐字）。"""
        try:
            from app.widgets.ui_preferences import read_typewriter
            return bool(read_typewriter(self._ui_config()))
        except Exception:
            return True

    def _safe_set_plain(self, box, text: str) -> None:
        """线程回调安全写控件；控件已销毁时静默丢弃，不崩主线程。"""
        try:
            if box is not None:
                box.setPlainText(text)
        except RuntimeError:
            pass
        except Exception:
            logger.debug("候选框逐字写入失败（已丢弃）", exc_info=True)

    def _stop_reply_streams(self) -> None:
        """停止并回收上一轮打字机线程（重渲染/重建候选时防串字）。"""
        threads = getattr(self, "_reply_stream_threads", None) or []
        for th in list(threads):
            try:
                th.stop()
            except Exception:
                pass
        for th in list(threads):
            try:
                th.quit()
                th.wait(800)
            except Exception:
                pass
            try:
                th.deleteLater()
            except Exception:
                pass
        self._reply_stream_threads = []

    def _drop_reply_thread(self, th) -> None:
        """线程自然结束后从池中移除并延迟销毁。"""
        try:
            if th in self._reply_stream_threads:
                self._reply_stream_threads.remove(th)
        except Exception:
            pass
        try:
            th.deleteLater()
        except Exception:
            pass

    def _set_reply_text(self, box, text: str, animate: bool) -> None:
        """按开关决定逐字或一次性写入；逐字走 StreamingThread，失败降级一次性。"""
        if box is None:
            return
        if not text or not animate:
            self._safe_set_plain(box, text)
            return
        try:
            from app.widgets.streaming_reply import StreamingThread
            # 短句 18ms/字；长句自动压缩到约 1.8s 播完，避免候选框长时间不可用
            delay_ms = 18 if len(text) <= 120 else max(4, int(1800 / max(1, len(text))))
            th = StreamingThread(
                generator=lambda t=text: list(t),
                parent=self,
                config=self._ui_config(),
                delay_ms=delay_ms,
            )
            th.update_text.connect(lambda s, b=box: self._safe_set_plain(b, s), Qt.QueuedConnection)
            th.finished.connect(lambda th=th: self._drop_reply_thread(th), Qt.QueuedConnection)
            self._reply_stream_threads.append(th)
            th.start()
        except Exception:
            logger.debug("打字机线程启动失败，降级一次性渲染", exc_info=True)
            self._safe_set_plain(box, text)

    def _render_reply_candidates(self, replies: list) -> None:
        """把 generate_reply_candidates 返回的 replies 渲染到3个候选框+预期标签。

        replies 元素结构（见 service_facade._chat_assist_to_overlay）：
            {text, reply, style, reaction, prob, needs_review}
        """
        edits = getattr(self, "_reply_candidate_edits", [])
        labels = getattr(self, "_reply_expected_labels", [])
        stop = getattr(self, "_stop_reply_streams", None)
        if callable(stop):
            stop()
        animate = False
        tw = getattr(self, "_reply_typewriter_enabled", None)
        if callable(tw):
            try:
                animate = bool(tw())
            except Exception:
                animate = True
        cache_texts: list[str] = []
        self._reply_candidate_meta = [{}, {}, {}]
        for i in range(3):
            box = edits[i] if i < len(edits) else None
            lbl = labels[i] if i < len(labels) else None
            item = replies[i] if i < len(replies) else None
            if not item:
                if box:
                    setter = getattr(self, "_set_reply_text", None)
                    if callable(setter):
                        setter(box, "", False)
                    else:
                        box.setPlainText("")
                    try:
                        box.setToolTip("")
                    except Exception:
                        pass
                if lbl:
                    lbl.setText("")
                continue
            txt = str(item.get("text") or item.get("reply") or "").strip()
            if box:
                setter = getattr(self, "_set_reply_text", None)
                if callable(setter):
                    setter(box, txt, animate)
                else:
                    box.setPlainText(txt)
            cache_texts.append(txt)
            # 组装「预期」小字：风格 · 对方可能反应 · 成功概率 · 需复核风险
            parts = []
            style = str(item.get("style") or "").strip()
            if style:
                parts.append(f"【{style}】")
            reaction = str(item.get("reaction") or "").strip()
            if reaction:
                parts.append(f"对方反应：{reaction}")
            prob = str(item.get("prob") or "").strip()
            if prob and prob not in ("0", "0.0", "None"):
                parts.append(f"概率 {prob}")
            # C69 群体层结论：只在「她本人 vs 圈内最低」差异够大时才有值，不打扰
            pop_hint = str(item.get("population_hint") or "").strip()
            pop_risk = str(item.get("population_risk") or "").strip().lower()
            if pop_hint:
                parts.append(("⛔ " if pop_risk == "high" else "⚠ ") + f"圈内读法：{pop_hint}")
            if item.get("needs_review"):
                parts.append("⚠️ 发送前请复核")
            if item.get("similarity_degraded"):
                parts.append("⚠ 三条同源，建议只取一条")
            # 元认知复核只露结论；详细理由进 _reply_candidate_meta，避免标签过长。
            _mc_status = str(item.get("metacog_status", "") or "")
            if _mc_status == "veto":
                parts.append("元认知复核：否决")
            elif _mc_status == "review":
                parts.append("元认知复核：存疑")
            # R-0252：★最推荐 + 一句理由 / 偏长（>60字）/ 未评估（判定路失败）
            if item.get("recommended"):
                parts.insert(0, "★最推荐")
            _rec_reason = str(item.get("recommend_reason", "") or "").strip()
            if item.get("recommended") and _rec_reason:
                parts.append("理由：" + _rec_reason)
            _len_flag = str(item.get("length_flag", "") or "") or candidate_panel.length_flag(txt)
            if _len_flag:
                parts.append(_len_flag)
            if str(item.get("eval_status", "evaluated")) != "evaluated":
                parts.append("未评估")
            # R-0252：附加元数据平行缓存（候选缓存仍是纯字符串，旧契约不变）
            self._reply_candidate_meta[i] = {
                "recommended": bool(item.get("recommended", False)),
                "recommend_reason": str(item.get("recommend_reason", "") or ""),
                "length_flag": _len_flag,
                "eval_status": str(item.get("eval_status", "evaluated") or "evaluated"),
                "rewrite_state": str(item.get("rewrite_state", "idle") or "idle"),
                "metacog_status": str(item.get("metacog_status", "") or ""),
                "metacog_reason": str(item.get("metacog_reason", "") or ""),
                "metacog_summary": str(item.get("metacog_summary", "") or ""),
            }
            # §4.3.1（20261125）：后续三分支剧本——卡片行只留"剧本3支"标记，
            # 全文挂悬停提示，不挤占三张卡片的高度。冷淡支会标出要触发的任务。
            _branches = item.get("branches") or (item.get("followup_script") or {}).get("branches") or []
            if _branches:
                parts.append(f"剧本{len(_branches)}支")
                _tip_lines = ["她这样接 → 你这样走（这一支要拿到什么）"]
                for _b in _branches[:3]:
                    _tip = f"· {_b.get('if_other', '')} → {_b.get('then_you', '')}（目标：{_b.get('goal', '')}）"
                    if _b.get("trigger_task"):
                        _tip += f"［触发：{_b.get('trigger_task')}］"
                    _tip_lines.append(_tip)
                if box is not None:
                    box.setToolTip("\n".join(_tip_lines))
            # §4.3.1：来源必须标——模型写的 / 离线示例 / 降级重试；剧本是模板还是检索
            _src = {"llm": "模型生成", "mock": "离线示例", "fallback": "降级重试"}.get(
                str(item.get("source", "") or ""), "")
            if _src:
                parts.append(f"来源：{_src}")
            _bsrc = {"template_v1": "剧本模板v1"}.get(
                str(item.get("branch_source", "") or ""), "")
            if _bsrc:
                parts.append(_bsrc)
            if lbl:
                lbl.setText("　".join(parts) if parts else "")
        # 写入缓存，供「填入微信」直接取第一条
        self._reply_candidates_cache = [t for t in cache_texts if t]

    def _set_reply_status(self, text: str) -> None:
        if hasattr(self, "_reply_status_label") and self._reply_status_label is not None:
            self._reply_status_label.setText(text)

    def _ocr_screenshot_recognize(self) -> str:
        """截取当前屏幕并OCR识别，返回识别到的文字；失败返回空串不阻塞分析。"""
        try:
            ocr = None
            if hasattr(self._facade, 'services'):
                ocr = self._facade.services.get('ocr')
            if ocr is None:
                logger.warning("截图分析：OCR服务不可用")
                return ""
            result = ocr.capture_and_recognize(region=None)
            text = (result or {}).get("text", "") or ""
            if result.get("error"):
                logger.warning("截图分析：OCR错误: %s", result.get("error"))
            return text.strip()
        except Exception as e:
            logger.warning("截图分析：OCR异常: %s", e)
            return ""

    def _reply_needs_review(self, text: str) -> bool:
        """D5-2: 对候选文本现算复核标记（含口语敏感词 + 学术残留词）。

        宁多报不漏拦：取不到 safety 服务时按需要复核处理（保守），不静默放行。
        """
        try:
            sf = None
            if hasattr(self._facade, "services"):
                sf = self._facade.services.get("safety")
            if sf is None:
                from services.safety_filter import SafetyFilter
                sf = SafetyFilter()
            return bool(sf.contains_sensitive(text) or sf.needs_review(text))
        except Exception:
            logger.debug("needs_review 现算失败（放行，不卡界面）", exc_info=True)
            return False

    def _select_candidate(self, idx: int) -> None:
        """P0#6：记录用户选中的候选索引，并同步「用这条」按钮勾选态。"""
        try:
            self._selected_cand_idx = max(0, int(idx))
            for j, btn in enumerate(getattr(self, "_candidate_select_btns", [])):
                btn.setChecked(j == self._selected_cand_idx)
        except Exception:
            logger.debug("选中候选失败", exc_info=True)

    def _rewrite_candidate_slot(self, idx: int, mode: str) -> None:
        """R-0252：单条改写三档（再短点/更正式/换个说法），只换本槽。

        失败保持原文、rewrite_state=failed；不自动填入、不自动发送，
        换入的文本仍由用户在候选框确认后走既有填入通道。
        """
        edits = getattr(self, "_reply_candidate_edits", [])
        box = edits[idx] if idx < len(edits) else None
        if box is None:
            return
        old = box.toPlainText().strip()
        if not old:
            return
        llm = getattr(self._facade, "_llm", None)
        new_text, state = candidate_panel.rewrite_candidate(old, mode, llm_gateway=llm)
        meta = getattr(self, "_reply_candidate_meta", [{}, {}, {}])
        if state == "done":
            box.setPlainText(new_text)
        if idx < len(meta):
            meta[idx] = {**meta[idx], "rewrite_state": state}

    def _on_fill_wechat(self) -> None:
        """把建议回复一键填入微信输入框（不自动发送）。"""
        pid = self._person_combo.currentData() or self._current_person_id
        if not pid:
            QMessageBox.warning(self, "提示", "请先选择对象")
            return
        # 【回复】链路：直接取真实候选话术（与三个候选框/「回复建议」卡片同源），
        # 不再从卡片标签文本剥前缀（卡片为空时旧写法必然报「暂无建议回复」）。
        cands = [c for c in (getattr(self, "_reply_candidates_cache", None) or []) if c]
        if not cands:
            # 兼容：缓存缺失时读三个候选框里用户可见/可改的文本
            for box in (getattr(self, "_reply_candidate_edits", None) or []):
                t = box.toPlainText().strip()
                if t:
                    cands.append(t)
        # P0#6：用用户选中的那条，不再恒取第一条
        _sel = getattr(self, "_selected_cand_idx", 0)
        if cands and 0 <= _sel < len(cands):
            reply_text = cands[_sel]
        else:
            reply_text = cands[0] if cands else ""
        # R-0217 受控闸 B：候选携带部分正本元数据（canonical_id/approved_by/version）
        # 时三项必须齐全，缺一项拦下提示「未批准 / 版本不明」，不填入；
        # 纯草稿无元数据放行（既有 needs_review/红线/敏感词替换闸仍在）；
        # 手写文本不经过本闸。元数据未来由批准正本接线时随候选带入。
        _meta = {}
        _raw_cache = getattr(self, "_reply_candidates_cache", None) or []
        if 0 <= _sel < len(_raw_cache) and isinstance(_raw_cache[_sel], dict):
            _meta = _raw_cache[_sel]
        _cid = (_meta.get("canonical_id") or "").strip()
        _ab = (_meta.get("approved_by") or "").strip()
        _ver = (_meta.get("version") or "").strip()
        if _cid or _ab or _ver:
            from services import reply_canon
            _gate_ok, _gate_reason = reply_canon.gate_check(_cid, _ab, _ver)
            if not _gate_ok:
                QMessageBox.warning(
                    self, "未批准 / 版本不明",
                    f"该候选缺少完整正本元数据，禁止一键填入：{_gate_reason}")
                return
        # D5-2（2026-11-11）：needs_review 候选禁「静默一键发送」。残留学术词
        #   （入住酒店/亲密接触等歧义词，回换会误伤日常文本故不回换）需过目确认。
        #   对选中纯文本现算，不依赖缓存标记类型（缓存可能是 dict 或 str）。
        _fill_text = reply_text if isinstance(reply_text, str) else str(reply_text or "")
        # 判定器本身是纯字符串匹配；不可用时放行+记日志（守工程 fail-open 降级惯例，
        # 不把界面卡死），正常命中残留学术词/敏感词时照拦。
        try:
            _need_review = bool(self._reply_needs_review(_fill_text)) if _fill_text else False
        except Exception:
            logger.debug("填入复核判定不可用（放行）", exc_info=True)
            _need_review = False
        if _need_review:
            _ret = QMessageBox.warning(
                self, "发送前请复核",
                "该建议含需人工复核的表述（残留学术词/敏感痕迹），直接填入可能引起困惑。"
                "\n请确认已检查文本，或先在候选框修改后再填。",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if _ret != QMessageBox.StandardButton.Yes:
                return
        # === 项B #19：app 发送前红线门（先 guard.check，blocked 直接拦下，不进入替换）===
        # 与候选生成处的拦截是同一道门的第二道；守卫不可用则放行+debug，不卡界面。
        try:
            from services.safety_filter import ManipulationRedlineGuard
            _redline = ManipulationRedlineGuard()
            _rchk = _redline.check(_fill_text) if _fill_text else {"blocked": False}
        except Exception:
            logger.debug("发送前红线守卫不可用（放行）", exc_info=True)
            _rchk = {"blocked": False}
        if _rchk.get("blocked"):
            _rw = _rchk.get("rewrite") or ""
            QMessageBox.warning(
                self, "不可发送",
                f"该建议命中「{_rchk.get('category_name', '红线')}」类操纵红线，"
                f"不适合发给对方。\n命中：{'、'.join(_rchk.get('matched') or [])}"
                + (f"\n可参考更坦诚的说法：{_rw}" if _rw else ""))
            return
        # === 项A #10：发送侧敏感词替换（读 reply.sensitive_word_replace；enabled=false 原样）===
        # 替换后再填入/复制：剪贴板拿到的是替换后文本；非阻塞状态栏提示 N 处；明细写日志。
        try:
            sf = None
            if hasattr(self._facade, "services"):
                sf = self._facade.services.get("safety")
            if sf is None:
                from services.safety_filter import SafetyFilter
                sf = SafetyFilter()
            _repl_cfg = None
            _cfg = self._ui_config()
            if _cfg is not None:
                try:
                    _repl_cfg = _cfg.get("reply.sensitive_word_replace", True)
                except Exception:
                    _repl_cfg = None
            reply_text, _details = sf.replace_outbound(_fill_text, _repl_cfg)
        except Exception as e:
            logger.debug("发送侧替换失败（原样发送，不卡界面）: %s", e)
            reply_text = _fill_text
            _details = []
        if _details:
            logger.info("replace_outbound：已替换 %d 处敏感词 %s", len(_details), _details)
            try:
                _sb = self.statusBar()
                if _sb is not None:
                    _sb.showMessage(f"已替换 {len(_details)} 处敏感词", 4000)
            except Exception:
                pass
        if not reply_text:
            # 旧路径兼容：卡片标签文本（剥掉历史前缀）
            reply_lbl = self._analysis_card_labels.get("reply")
            legacy = reply_lbl.text() if reply_lbl else ""
            for prefix in ["建议回复：", "回复：", "（暂无数据）"]:
                legacy = legacy.replace(prefix, "")
            reply_text = legacy.strip()
        if not reply_text:
            QMessageBox.information(self, "提示", "暂无建议回复，请先执行分析")
            return
        # 调用微信服务填入
        try:
            wechat = None
            if hasattr(self._facade, 'services'):
                wechat = self._facade.services.get('wechat')
            if wechat and hasattr(wechat, 'fill_text'):
                # P0-4：把当前下拉框选中的对象昵称透传给 fill_text，
                # 让微信服务在 Ctrl+V 前校验"现在打开的聊天就是这个人"。
                # 拿不到昵称（没选对象）时留空，走旧行为不校验。
                target_nickname = ""
                try:
                    if hasattr(self, "_person_combo"):
                        target_nickname = (self._person_combo.currentText() or "").strip()
                except Exception:
                    target_nickname = ""
                ok = wechat.fill_text(reply_text, target_nickname=target_nickname)
                if ok:
                    QMessageBox.information(self, "填入微信", "建议回复已填入微信输入框，请检查后手动发送。")
                else:
                    QMessageBox.warning(self, "填入失败", "填入微信失败，请手动复制。")
            else:
                # 退化为复制到剪贴板
                import pyperclip
                pyperclip.copy(reply_text)
                QMessageBox.information(self, "复制", "微信服务不可用，回复已复制到剪贴板，请手动粘贴。")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"填入失败: {e}")

    def _on_send_consult(self) -> None:
        text = self._consult_input.text().strip()
        if not text:
            return
        mode = self._consult_mode.currentData() or "self"
        # 借鉴 Cherry Studio：用户消息右对齐浅灰气泡（rgba(255,255,255,0.08)），AI 左对齐无气泡
        import html as _html
        _u = _html.escape(text)
        self._consult_history.append(
            f"<div align='right' style='margin:6px 0;'>"
            f"<span style='background-color:rgba(255,255,255,0.10); color:#ffffff; "
            f"padding:8px 14px; border-radius:10px; display:inline-block;'>{_u}</span></div>"
        )
        self._consult_input.clear()
        t0 = time.perf_counter()
        try:
            resp = self._facade.consult(text, mode)
            dur = time.perf_counter() - t0
            if resp.get("ok"):
                data = resp.get("data") or {}
                answer = data.get("answer") or data.get("reply") or str(data)
                # R7-G7g-UI：指挥室四元素——徽章/耗时/token 行（P0-3 起带真实 usage；
                #   上游层无元数据则仍为 None → 降级不显示、绝不伪造）
                self._append_consult_card(answer, dur=dur,
                                          usage=data.get("usage") or None)
            else:
                self._consult_history.append(
                    f"<p style='color:#f87171; margin:6px 0;'><b>错误:</b> {_html.escape(resp.get('error',''))}</p>"
                )
        except Exception as e:
            self._consult_history.append(f"<p style='color:#ef5350'>异常: {e}</p>")

    @staticmethod
    def _format_usage_span(usage: dict | None) -> str:
        """P0-3: token 仪表盘行。无元数据（None/空）返回空串 = 降级不显示，绝不伪造。"""
        if not isinstance(usage, dict):
            return ""
        pt = usage.get("prompt_tokens")
        ct = usage.get("completion_tokens")
        tt = usage.get("total_tokens")
        if pt is None and ct is None and tt is None:
            return ""
        _pt = int(pt or 0)
        _ct = int(ct or 0)
        _tt = int(tt or (_pt + _ct))
        parts = [f"输入 {_pt}", f"输出 {_ct}", f"合计 {_tt}"]
        cached = usage.get("cached_tokens")
        if cached is not None:
            parts.append(f"缓存命中 {int(cached)}")
        prov = (usage.get("provider") or "").strip()
        if prov:
            parts.append(prov)
        _mid = " · ".join(parts)
        return ("<span style='color:#a5b4fc; margin-left:8px; font-size:8pt;'>"
                f"token {_mid}</span>")

    def _append_consult_card(self, answer: str, dur: float | None = None, proactive: bool = False,
                             usage: dict | None = None) -> None:
        """R7-G7g-UI：消息卡片四元素渲染（借鉴指挥室 COMMAND CENTER，不搬骨架）。

        1) 模型徽章：左上角圆角小方块，读 gateway.last_l3_provider 真值
           DeepSeek=蓝 / WordBuddy·HY3=橙 / OpenCode=绿 / 其他非空=青 / 空=灰「规则」。
        2) Token 仪表盘：P0-3（2026-11-11）起 consult 带真实 usage（L3 OpenAI usage /
           Ollama eval_count）时显示「输入 X · 输出 X · 合计 X[ · 缓存命中 X]」；
           免费/规则层无元数据仍降级不显示（诚实，绝不伪造）。
        3) 耗时：右上角绿色小字「完成·X.Xs」（GUI 侧 perf_counter 实测）。
        4) 主动消息高亮：proactive=True 时玫红边框+「主动建议」标签；用户问出的默认深色卡。
           P1-2（2026-11-11）已接线：background_scheduler 主动触达建议经
           signals.task_reminder(kind=proactive_outreach) → _on_task_reminder 进本卡片；
           普通任务提醒（无该 kind）仍只走托盘气泡。dur=None（非本轮实测）不显示耗时。
        """
        import html as _html
        _a = _html.escape(answer or "")
        prov = ""
        try:
            gw = self._facade.services.get("llm")
            prov = (getattr(gw, "last_l3_provider", "") or "").strip()
        except Exception:
            prov = ""
        p = prov.lower()
        if "deepseek" in p:
            badge, color = "DS", "#4f8ef7"
        elif "wordbuddy" in p or "hy3" in p:
            badge, color = "WB", "#f59e0b"
        elif "opencode" in p:
            badge, color = "OC", "#34d399"
        elif prov:
            badge, color = "AI", "#22d3ee"
        else:
            badge, color = "规则", "#9ca3af"
        border = "2px solid #ec4899" if proactive else "1px solid rgba(255,255,255,0.10)"
        # P1-2: dur=None（主动消息非 GUI 侧实测）→ 不渲染耗时，避免伪 0.0s
        _dur_span = ("" if dur is None else
                     f"<span style='color:#4ade80; margin-left:8px;'>完成·{dur:.1f}s</span>")
        _pro_chip = ("<span style='color:#ec4899; font-weight:700; margin-left:8px;'>"
                     "主动建议</span>" if proactive else "")
        self._consult_history.append(
            f"<div style='margin:8px 0; padding:8px 10px; border:{border}; border-radius:8px;'>"
            f"<div style='font-size:8pt; margin-bottom:3px;'>"
            f"<span style='background:{color}; color:#111111; padding:1px 7px; border-radius:5px; "
            f"font-weight:700;'>{badge}</span>"
            f"{_dur_span}{_pro_chip}"
            f"{self._format_usage_span(usage)}"
            f"</div>"
            f"<span style='color:#e5e5e8;'>{_a}</span>"
            f"</div>"
        )

    # ---- 全局信号回调 ----
    def _on_task_reminder(self, payload: dict) -> None:
        """P1-2（2026-11-11）：AI 主动发起的触达建议进指挥室高亮卡。

        仅 kind=proactive_outreach（background_scheduler 主动触达门控命中后发射）
        渲染玫红边框「主动建议」卡；限时任务 fired/expired 等普通提醒仍只走托盘。
        """
        try:
            if not isinstance(payload, dict):
                return
            if (payload.get("kind") or "") != "proactive_outreach":
                return
            text = str(payload.get("text") or payload.get("title") or "").strip()
            if not text:
                return
            self._append_consult_card(text, dur=None, proactive=True)
        except Exception as e:  # noqa: BLE001 - 后台信号回调不得打断 UI
            logger.debug("主动消息高亮卡渲染失败（忽略）: %s", e)

    def _on_person_switched(self, payload: dict) -> None:
        pid = payload.get("person_id") or payload.get("id")
        # P1#11：微信采集发的事件只带 wechat_nickname，这里按昵称反查 person_id
        if not pid:
            nick = payload.get("wechat_nickname") or payload.get("nickname")
            if nick:
                try:
                    r = self._facade.find_person_by_nickname(nick)
                    if r.get("ok") and r.get("data"):
                        pid = r["data"].get("id") or r["data"].get("person_id")
                        logger.info("微信聊天对象「%s」自动切换到 person_id=%s", nick, pid)
                except Exception as e:
                    logger.debug("按昵称反查 person 失败: %s", e)
        if pid:
            self._current_person_id = pid
            # 先同步下拉框到新对象，保证 _apply_person 内取到的是切换后的 id
            self._reload_person_combo()
            r = self._facade.get_person(pid)
            if r.get("ok"):
                self._apply_person(r.get("data") or {})
        self._reload_affection()
        self._reload_hero_wall()
        self._reload_medal_wall()
        # P0-2: 切对象后重算生成按钮状态
        self._refresh_generate_button_state()

    def _on_affection_changed(self, payload: dict) -> None:
        total = payload.get("total")
        if total is not None:
            try:
                self._affection_ring.set_value(float(total))
            except Exception:
                pass
        # D2-1（2026-11-11）：渲染好感度**变化原因**。
        #   affection_engine:1053 早已返回 reasons（test_affection_engine:153 有断言），
        #   但 service_facade 发射 affection_changed 时 payload 丢弃了它 →
        #   本槽与 status_bar 都无从显示。现生产端已补透传，这里挂到好感度环 tooltip。
        #   与 _reload_affection_progress 不冲突：那个是区间进度文案（当前档/差几分/建议），
        #   本处是"这次为什么变化"，两类信息各挂各的控件。
        reasons = payload.get("reasons") or []
        try:
            if isinstance(reasons, str):
                reasons = [reasons]
            self._affection_ring.setToolTip(
                "\n".join(f"· {r}" for r in reasons if r))
        except Exception:
            pass
        self._reload_affection()
        # 好感度变化联动时间线与右侧快捷面板四维
        pid = self._get_current_person_id()
        tl = getattr(self, "_timeline_widget", None)
        if tl is not None and pid:
            try:
                tl.load_from_facade(self._facade, pid)
            except Exception:
                pass
        # 危机预警/性别面板联动刷新（2026-10-27）
        cg = getattr(self, "_crisis_gender_panel", None)
        if cg is not None and pid:
            try:
                cg.set_person(self._facade, pid)
                cur = self._profile_fields.get("gender")
                cg.set_current_gender_text(cur.text() if cur else "")
            except Exception:
                pass
        self._refresh_quick_panel()

    def _on_analysis_ready(self, payload: dict) -> None:
        data = payload.get("data") or {}
        # 【回复】链路：先提取真实候选话术（顶层 reply_candidates 或嵌套 orchestration）
        cands = _extract_reply_candidates(data)
        self._reply_candidates_cache = cands
        # 8 张卡片填充；data 可能是嵌套 dict
        # 「回复建议」卡片与三个候选框共用同一真实数据源（见 _analysis_card_value）
        for key, lbl in self._analysis_card_labels.items():
            val = _analysis_card_value(key, data, cands)
            lbl.setText(val if val else "（暂无数据）")
        # R3.3-22 单轮分析输出卡（六字段）
        if getattr(self, "_analysis_output_card", None) is not None:
            try:
                self._analysis_output_card.set_result(data)
            except Exception:
                pass
        # 3 个候选话术并排填充
        self._populate_reply_candidates(data)
        # 分析完成后自动刷新后台状态：任务、心情、周期、时间线、快捷面板
        self._refresh_task_list()
        self._refresh_tasks_page()
        self._refresh_mood_state()
        self._refresh_cycle_display()
        pid = self._get_current_person_id()
        if pid and getattr(self, "_timeline_widget", None) is not None:
            try:
                self._timeline_widget.load_from_facade(self._facade, pid)
            except Exception:
                pass
        cg = getattr(self, "_crisis_gender_panel", None)
        if cg is not None and pid:
            try:
                cg.load_crisis()
            except Exception:
                pass
        self._refresh_quick_panel()

    def _on_gender_switched(self, info: dict) -> None:
        """性别自动切回抛：同步左侧基本信息性别框展示（数据已由 facade 回写 persons.gender）。"""
        try:
            ed = self._profile_fields.get("gender")
            if ed is not None and info.get("to"):
                ed.setText(str(info["to"]))
            cg = getattr(self, "_crisis_gender_panel", None)
            if cg is not None and info.get("to"):
                cg.set_current_gender_text(str(info["to"]))
        except Exception:
            pass

    def _populate_reply_candidates(self, data: dict) -> None:
        """从分析结果提取最多 3 条候选话术，并排填入三栏；无数据则清空。

        数据源与生产侧 service_facade.collect_reply_candidates 一致：
        data["reply_candidates"] 或嵌套 data["orchestration"]["candidates"]。
        """
        cands = _extract_reply_candidates(data)
        # 缓存真实候选：供「一键填入微信」直接取用（不再从卡片标签文本剥前缀）
        self._reply_candidates_cache = cands
        # R-0252：分析链路无结构化元数据，清空上一次生成路留下的附加标记
        self._reply_candidate_meta = [{}, {}, {}]
        edits = getattr(self, "_reply_candidate_edits", None)
        if not edits:
            return
        stop = getattr(self, "_stop_reply_streams", None)
        if callable(stop):
            stop()
        animate = False
        tw = getattr(self, "_reply_typewriter_enabled", None)
        if callable(tw):
            try:
                animate = bool(tw())
            except Exception:
                animate = True
        exp_labels = getattr(self, "_reply_expected_labels", [])
        for i, box in enumerate(edits):
            text = cands[i] if i < len(cands) else ""
            setter = getattr(self, "_set_reply_text", None)
            if callable(setter):
                setter(box, text, animate)
            else:
                box.setPlainText(text)
            # 分析链路给的是纯文本候选、无结构化预期，清空上一次「生成回复」留下的预期小字
            if i < len(exp_labels):
                exp_labels[i].setText("")

    def _on_task_updated(self, payload: dict) -> None:
        # 任务更新时自动刷新实时任务列表、四列看板与右侧快捷面板
        self._refresh_task_list()
        self._refresh_tasks_page()
        self._refresh_quick_panel()

    def _on_medal_unlocked(self, payload: dict) -> None:
        self._reload_medal_wall()

    # ------------------------------------------------------------------ #
    # 关闭事件：隐藏而非退出
    # ------------------------------------------------------------------ #
    def closeEvent(self, event: QCloseEvent) -> None:
        # W-18：先停打字机线程，避免窗口销毁时 QThread 仍在运行
        try:
            self._stop_reply_streams()
        except Exception:
            pass
        event.accept()
        self.hide()
        try:
            self._signals.hide_all_windows.emit()
        except Exception:
            pass

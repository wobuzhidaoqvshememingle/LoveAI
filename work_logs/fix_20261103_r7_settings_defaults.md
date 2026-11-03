# R7 组G2 设置/默认值修复记录

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- venv：`.venv\Scripts\python.exe`
- 约束遵守：微信两开关最终态 false/false 已核实（未因设置项把默认改回 true）；冻结区（services/wechat_*.py×17 + boost_glide_planner.py）未碰；未跑全量 pytest。

---

## 1. N2（P3）settings_dialog.py:654 wechat.monitor_enabled 默认 True→False

### 勘察
- 读侧 `_load_config`（:654）：`self.wechat_monitor.setChecked(self._config.get("wechat.monitor_enabled", True))` —— 键缺失时默认 **True**，勾选框误导性打勾。
- 保存侧 `_save_config`（:720）：`self._config.set("wechat.monitor_enabled", self.wechat_monitor.isChecked())` —— 忠实写勾选态。
- 对齐目标：`services/config_service.py:59` 默认 `monitor_enabled: False`、`app/application.py:720` `_wechat_on = bool(config.get("wechat.monitor_enabled", False))`。

### 修复
```python
# :654
self.wechat_monitor.setChecked(self._config.get("wechat.monitor_enabled", False))
```
- 保存侧不动（仍忠实写勾选态）；键缺失时不再默认勾选开启监听。

### 验证
- headless 冒烟（键缺失）：`[N2] missing-key wechat_monitor checked = False` ✓。

---

## 2. 需求 24.1.8 通知类型/频率可配置

### 勘察
- 通知实现：`app/tray.py` TrayManager（QSystemTrayIcon 气泡）。
- 原消费：仅 `_on_new_message` 读 `notification.new_message`（:144），气泡时长硬编码 2000ms。
- 信号总线 `app/signals.py`：已有 `new_message / task_reminder / medal_unlocked` 三个信号。
- `data/config.json` 已有 `notification` 段：`new_message / task_reminder / medal_notification / sound_enabled`，但**设置面板无对应 UI、task_reminder/medal_unlocked 无人接**。

### 修复（按最严格理解落地：类型开关 + 频率/时长 + 消费侧接线）
**settings_dialog.py（通用 Tab 新增「通知（托盘气泡）」组）**：
- 4 个类型勾选：`notification.new_message / task_reminder / medal_notification / sound_enabled`
- 频率/时长：`notification.bubble_duration_ms`（QSpinBox 1000–15000ms，默认 3000）
- `_load_config` 读回、`_save_config` 持久化全部 5 键。

**tray.py（消费侧）**：
- `__init__` 新增 `task_reminder.connect(_on_task_reminder)`、`medal_unlocked.connect(_on_medal_unlocked)`。
- 新增 `_bubble_msec()` 读 `notification.bubble_duration_ms`（默认 3000）；`_on_new_message` 改用该值（替换硬编码 2000）。
- 新增 `_on_task_reminder`（受 `notification.task_reminder` 门控）、`_on_medal_unlocked`（受 `notification.medal_notification` 门控）。

### 验证
- headless 冒烟：5 个通知控件存在；保存侧写入 `notification.new_message=False / task_reminder=False / medal_notification=True / sound_enabled=False / bubble_duration_ms=5000` ✓。
- tray：门控关闭时 `_on_task_reminder/_on_medal_unlocked` 直接 return 不抛错；`_bubble_msec()` 默认 3000 ✓。

---

## 3. 需求 26.3.15 字体大小可调

### 勘察
- `_build_general_tab` 已有 `self.ui_font = QComboBox(["小","中","大"])`（:362-363），但 `_load_config`/`_save_config` **从未读写**（死控件）。

### 修复
- 读回：`_load_config` 新增 `self.ui_font.setCurrentIndex(int(self._config.get("ui.font_size_index", 1)))`（0=小/1=中/2=大，默认中）。
- 持久化：`_save_config` 新增 `self._config.set("ui.font_size_index", self.ui_font.currentIndex())`。
- 应用侧生效：新增 `_apply_app_font(index)`（静态方法），保存时即时 `QApplication.instance().setFont()`，映射 小=9/中=10/大=12 pointSize；best-effort try/except，失败不阻断保存。

### 验证
- headless 冒烟：`ui_font items = ['小','中','大']`；选「大」保存后 `ui.font_size_index=2` 落盘 ✓。

---

## 备份与 SHA256

| 文件 | 状态 | SHA256 |
|---|---|---|
| `app/widgets/settings_dialog.py` | 修复后 | `9BD7AA068830561D6E894E0F7FD6F2A72C5BE6CF5F9B8B4644633600F5A49BBA` |
| `app/widgets/settings_dialog.py.bak_20261103_r7` | 修复前备份 | `530F3D4C63CD0152A68208F323CDDF0517DD19440735A46C6883459D950820A3` |
| `app/tray.py` | 修复后 | `3972E7894A748DD0F1CDCC1AC7FABE53A64B6EE3D53D65E86E3517F85A1E6852` |
| `app/tray.py.bak_20261103_r7` | 修复前备份 | `46FF90FD7D590DAFE8E4D571033849C234BA67C3E689C1011382CFCA2EAA46EA` |

## 验证汇总
- `pytest tests/test_onboarding.py tests/test_scam_patterns.py -q` → **24 passed**（回归绿，未跑全量）。
- `py_compile settings_dialog.py tray.py` → OK。
- headless 冒烟脚本：`work_logs/_r7_smoke_settings.py`（N2 默认 False / 通知控件 / 字体控件 / 保存落盘 全部 PASS）。
- 微信两开关最终态：`config.json` 与 `data/config.json` 均 `monitor_enabled=False, vision_monitor_enabled=False` ✓。

## 登记遗留
- `ui_theme`（主题下拉）同样是死控件（未接 config），本次未扩；如需主题持久化可后续同字体一并接线。
- `notification.sound_enabled` 当前仅落盘 + UI 暴露；Windows `QSystemTrayIcon.showMessage` 无独立静音参数，提示音实际播放需接系统音频通道，登记待后续。

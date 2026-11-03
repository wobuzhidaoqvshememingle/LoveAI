# -*- coding: utf-8 -*-
"""R7 smoke：headless 验证 settings_dialog 新控件接线 + wechat.monitor_enabled 默认 False。"""
import os
import sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv)


class FakeConfig:
    """最小 ConfigService 替身（支持点号 get/set，内存 dict）。"""
    def __init__(self, init=None):
        self._d = dict(init or {})

    def get(self, key, default=None):
        node = self._d
        for p in key.split("."):
            if isinstance(node, dict) and p in node:
                node = node[p]
            else:
                return default
        return node

    def set(self, key, value):
        parts = key.split(".")
        node = self._d
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node[parts[-1]] = value

    def get_all(self):
        import json
        return json.loads(json.dumps(self._d))


def main():
    from app.widgets.settings_dialog import SettingsDialog

    # 1) wechat.monitor_enabled 键缺失 → 默认 False（N2）
    cfg = FakeConfig({})
    dlg = SettingsDialog(cfg, facade=None)
    print("[N2] missing-key wechat_monitor checked =", dlg.wechat_monitor.isChecked())
    assert dlg.wechat_monitor.isChecked() is False, "N2 FAIL: default should be False"

    # 2) 通知控件存在且读回
    print("[24.1.8] notif widgets present:",
          all(hasattr(dlg, a) for a in
              ("notif_new_message", "notif_task_reminder", "notif_medal",
               "notif_sound", "notif_duration")))
    assert all(hasattr(dlg, a) for a in
               ("notif_new_message", "notif_task_reminder", "notif_medal",
                "notif_sound", "notif_duration"))

    # 3) 字体控件存在
    print("[26.3.15] ui_font items =", [dlg.ui_font.itemText(i) for i in range(dlg.ui_font.count())])
    assert dlg.ui_font.count() == 3

    # 4) 保存侧：拨动通知 + 字体 → config 落盘对应键
    dlg.notif_new_message.setChecked(False)
    dlg.notif_task_reminder.setChecked(False)
    dlg.notif_medal.setChecked(True)
    dlg.notif_sound.setChecked(False)
    dlg.notif_duration.setValue(5000)
    dlg.ui_font.setCurrentIndex(2)  # 大
    # 拦截 QMessageBox / 重启提示，直接调内部保存逻辑（不 exec）
    # _save_config 末尾会弹 QMessageBox.information，offscreen 下 exec 不阻塞
    from unittest.mock import patch
    with patch("app.widgets.settings_dialog.QMessageBox.information"), \
         patch("app.widgets.settings_dialog.QMessageBox.warning"), \
         patch("app.widgets.settings_dialog.QMessageBox", autospec=True):
        try:
            dlg._save_config()
        except Exception as e:
            print("save raised (expected dialog box):", type(e).__name__, e)

    print("[save] notification.new_message =", cfg.get("notification.new_message"))
    print("[save] notification.task_reminder =", cfg.get("notification.task_reminder"))
    print("[save] notification.medal_notification =", cfg.get("notification.medal_notification"))
    print("[save] notification.sound_enabled =", cfg.get("notification.sound_enabled"))
    print("[save] notification.bubble_duration_ms =", cfg.get("notification.bubble_duration_ms"))
    print("[save] ui.font_size_index =", cfg.get("ui.font_size_index"))
    assert cfg.get("notification.new_message") is False
    assert cfg.get("notification.task_reminder") is False
    assert cfg.get("notification.medal_notification") is True
    assert cfg.get("notification.sound_enabled") is False
    assert cfg.get("notification.bubble_duration_ms") == 5000
    assert cfg.get("ui.font_size_index") == 2

    print("ALL R7 SMOKE PASS")


if __name__ == "__main__":
    main()

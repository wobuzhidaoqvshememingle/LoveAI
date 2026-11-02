# -*- coding: utf-8 -*-
"""通路5 验证脚本：offscreen 构造 WechatExportWidget（真实 ServiceFacade）+ SettingsDialog 微信导出Tab。"""
import os, sys, traceback

os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, os.path.join(ROOT, ".venv", "Lib", "site-packages"))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

LINE = "=" * 70
def p(*a): print(*a)

p(LINE); p("通路5：WechatExportWidget UI 面板 装配验证"); p(LINE)

# ---------- 附：A01/A02 契约缺失实锤调用 ----------
p("\n[附录A] A01/A02 契约缺失实证（真实调用 availability_check）")
try:
    from tools.wechat_db_decryptor import WechatDbDecryptor
    WechatDbDecryptor().availability_check()
except Exception as e:
    p("  A01 WechatDbDecryptor().availability_check() -> %s: %s" % (type(e).__name__, e))
try:
    from tools.wechat_memory_dumper import WechatMemoryDumper
    WechatMemoryDumper().availability_check()
except Exception as e:
    p("  A02 WechatMemoryDumper().availability_check() -> %s: %s" % (type(e).__name__, e))

# ---------- Step1: 真实 ServiceFacade（空 services，不拉起任何重服务） ----------
p("\n[Step1] 构造真实 ServiceFacade(services={}, signals=AppSignals())")
from PySide6.QtWidgets import QApplication, QPushButton, QTabWidget, QCheckBox
app = QApplication.instance() or QApplication(sys.argv)
from app.signals import AppSignals
from app.service_facade import ServiceFacade
try:
    facade = ServiceFacade(services={}, signals=AppSignals())
    p("  真实 ServiceFacade 构造 OK: %r" % type(facade).__name__)
    contract = ["wechat_oneclick_discover", "wechat_oneclick_run", "wechat_oneclick_progress",
                "wechat_oneclick_cancel", "wechat_oneclick_highrisk_status",
                "wechat_oneclick_acquire_key_high_risk", "wechat_keyflow_precheck",
                "wechat_keyflow_run", "wechat_keyflow_progress", "wechat_keyflow_cancel"]
    miss = [c for c in contract if not callable(getattr(facade, c, None))]
    p("  契约方法检查: %s / %d 存在%s" % (len(contract) - len(miss), len(contract),
          ("" if not miss else "，缺失=" + str(miss))))
    p("  [说明] facade 为真实类实例，但 services 注入为空 dict（等价于生产环境未开启 wechat.monitor_enabled 时的降级形态）；"
      "面板只做构造与控件清点，不触发 showEvent 自动扫描")
except Exception:
    p("  ServiceFacade 构造 FAIL:")
    traceback.print_exc()
    facade = None

# ---------- Step2: offscreen 构造 WechatExportWidget ----------
p("\n[Step2] WechatExportWidget(importer=None, monitor=None, facade=真实facade) offscreen 构造")
widget = None
try:
    from app.widgets.wechat_export_widget import WechatExportWidget
    widget = WechatExportWidget(importer=None, monitor=None, facade=facade, parent=None)
    p("  实例化 OK: %r, objectName=%s" % (type(widget).__name__, widget.objectName()))
    p("  持有 facade 类型: %r（真实=%s）" % (type(widget._facade).__name__,
          type(widget._facade).__name__ == "ServiceFacade"))
except Exception:
    p("  实例化 FAIL:")
    traceback.print_exc()

# ---------- Step3: 关键控件清点（对象树取证） ----------
if widget is not None:
    p("\n[Step3] Qt 对象树清点关键控件")
    def find_btn(text):
        for b in widget.findChildren(QPushButton):
            if b.text() == text:
                return b
        return None
    checks = [
        ("主按钮「一键导入微信聊天记录」", "一键导入微信聊天记录"),
        ("取密钥区「检测」按钮", "检测"),
        ("取密钥区「一键取密钥」按钮", "一键取密钥（自动关微信 → 重启 → 等你扫码）"),
        ("取密钥区「取消取密钥」按钮", "取消取密钥"),
        ("高风险「高风险取密钥」按钮", "高风险取密钥"),
    ]
    for label, txt in checks:
        b = find_btn(txt)
        p("  [%s] %s: %s" % ("FOUND" if b else "MISS ", label,
              ("enabled=%s visible=%s" % (b.isEnabled(), b.isVisible())) if b else "未找到"))
    # 复选框
    for cb in widget.findChildren(QCheckBox):
        if "无缓存密钥" in cb.text() or "高风险" in cb.text():
            p("  [FOUND] 复选框「%s」: enabled=%s" % (cb.text(), cb.isEnabled()))
    # 直引成员
    for attr in ("_btn_oneclick", "_btn_keyprecheck", "_btn_keyflow_run",
                 "_btn_keyflow_cancel", "_keyflow_detail", "_ch_high_risk"):
        o = getattr(widget, attr, None)
        p("  成员 %-22s = %s" % (attr, type(o).__name__ if o is not None else "None"))

# ---------- Step4: SettingsDialog「微信导出」Tab 装配 ----------
p("\n[Step4] SettingsDialog(config={}, facade=真实facade) offscreen 构造（核查微信导出Tab）")
dlg = None
try:
    from app.widgets.settings_dialog import SettingsDialog
    dlg = SettingsDialog(config={}, facade=facade)
    p("  SettingsDialog 构造 OK")
    tabs = dlg.findChildren(QTabWidget)
    p("  QTabWidget 实例数 = %d" % len(tabs))
    if tabs:
        t = tabs[0]
        names = [t.tabText(i) for i in range(t.count())]
        p("  Tab 清单(%d): %s" % (t.count(), names))
        p("  「微信导出」Tab 存在: %s" % ("微信导出" in names))
    from app.widgets.wechat_export_widget import WechatExportWidget
    kids = dlg.findChildren(WechatExportWidget)
    p("  Dialog 内嵌 WechatExportWidget 实例数 = %d" % len(kids))
    if kids:
        b = None
        for bb in kids[0].findChildren(QPushButton):
            if bb.text() == "一键导入微信聊天记录":
                b = bb
        p("  Tab内主按钮「一键导入微信聊天记录」: %s" % ("FOUND" if b else "MISS"))
except Exception:
    p("  SettingsDialog 构造 FAIL（完整栈如下）:")
    traceback.print_exc()

p("\n[完成]")

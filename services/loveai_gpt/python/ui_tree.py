"""ui_tree.py - UIAutomation 拿标准控件（只读）"""
import sys

AUTO_AVAILABLE = False
try:
    import uiautomation as auto
    AUTO_AVAILABLE = True
except ImportError:
    # 2026-10-27 修复：原为模块顶层 sys.exit(0)，任何 import 直接杀死进程
    # （SystemExit 不继承 Exception，上层 except Exception 抓不住）→ 改为可用性标记，调用方优雅降级
    print("[ui_tree] uiautomation not installed, pip install uiautomation")

def find_wechat():
    """找微信主窗口；uiautomation 不可用时返回 None（不自杀进程）"""
    if not AUTO_AVAILABLE:
        return None
    win = auto.WindowControl(searchDepth=1, ClassName="WeChatMainWndForPC")
    if win.Exists(3):
        return win
    return None

def read_session_list(win):
    """读会话列表（只读）"""
    sessions = []
    list_ctrl = win.ListControl(Name="会话")
    if list_ctrl.Exists(1):
        for item in list_ctrl.GetChildren()[:10]:
            sessions.append(item.Name)
    return sessions

def read_input_box(win):
    """读输入框内容（只读）"""
    edit = win.EditControl(Name="输入")
    if edit.Exists(1):
        return edit.GetValuePattern().Value
    return ""

if __name__ == "__main__":
    win = find_wechat()
    if not win:
        print("[ui_tree] wechat window not found")
        sys.exit(0)
    print(f"[ui_tree] wechat: {win.Name}")
    sessions = read_session_list(win)
    print(f"[ui_tree] {len(sessions)} sessions: {sessions[:5]}")

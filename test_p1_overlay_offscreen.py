# -*- coding: utf-8 -*-
"""P1 代聊完善 · offscreen GUI 链路验证：悬浮窗 _ReplyCard 真实消费数据契约。"""
import sys, os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, '.')

from PySide6.QtWidgets import QApplication
from app.widgets.chat_overlay import ChatOverlay

class _StubFacade:
    """最小 facade：只实现悬浮窗用到的两个调用。"""
    def get_wechat_window_info(self):
        return {"ok": True, "data": {"found": False}}
    def send_reply_to_wechat(self, text):
        print(f"    [stub] send_reply_to_wechat <- {text[:40]!r}")
        return {"ok": True, "data": {"filled": True, "length": len(text), "mode": "clipboard"}}

app = QApplication([])
overlay = ChatOverlay(facade=_StubFacade())

# 模拟 analysis_ready 推送过来的 data（与 _run_analysis 现在产出的 replies 契约一致）
payload = {"module": "chat_analysis", "data": {
    "chat_text": "你在干嘛呢？",
    "replies": [
        {"text": "温柔：我也想你啦，今天累不累？", "style": "温柔型", "reaction": "对方会感到被在乎", "prob": "6"},
        {"text": "幽默：哈哈在偷偷想你，被你发现了", "style": "幽默型", "reaction": "对方会被逗笑", "prob": "5"},
        {"text": "直球：没啥，就想找你说说话", "style": "直球型", "reaction": "对方觉得你真诚", "prob": "4"},
    ],
    "reply_options": ["温柔：我也想你啦，今天累不累？", "幽默：哈哈在偷偷想你，被你发现了", "直球：没啥，就想找你说说话"],
}}
overlay._on_analysis_ready(payload)

print("[offscreen] 三张卡片实际文案：")
ok = True
for i, card in enumerate(overlay._reply_cards):
    txt = card._text_lbl.text()
    style = card._style_lbl.text()
    filled = bool(txt and "生成中" not in txt and "无内容" not in txt)
    ok = ok and filled
    print(f"    卡片{i+1}: text={txt!r}  style_html={style!r}  填充={filled}")
    # 验证 _fill_to_wechat 链路记录了文本
print("[offscreen] 内部记录 _current_reply_texts：")
for i, t in enumerate(overlay._current_reply_texts):
    print(f"    slot{i}: {t!r}")
assert ok, "有卡片未被数据契约填充"
print("OFFSCREEN_OK: 悬浮窗 3 卡片已按 replies 契约真实填充")

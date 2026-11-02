# -*- coding: utf-8 -*-
"""R4 复现：_WX_NICK_TS 误匹配短消息「好的 12:30」。
改前：正文被当昵称行、content 丢失；改后：content 保留。
同时守住：完整日期昵称行、三行格式、已知联系人「我 12:30」不回归。"""
import sys, os
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, ROOT)
from services.chat_importer import ChatImporter

ci = ChatImporter.__new__(ChatImporter)

def show(title, text):
    print("="*70)
    print(title)
    msgs = ci.parse_text(text)
    if not msgs:
        print("  !! NO MESSAGE (content lost)")
    for m in msgs:
        print(f"   dir={m['direction']}  ts={m['created_at']}  content={m['content']!r}")
    return msgs

# 1. 误报：三行块里正文行「好的 12:30」被当昵称行
show("A. 正文行「好的 12:30」——改前 content 丢失，改后应保留",
     "我\n2026-10-04 22:47:35\n好的 12:30")

# 2. 完整日期昵称行仍要认（日期在前在后均可）
show("B. 同昵称行「蛋卷 2026-10-05 00:00:03」——应 received/生日快乐",
     "蛋卷 2026-10-05 00:00:03\n生日快乐")

# 3. 三行格式回归（R2 已修，不能破坏）
show("C. 三行格式「蛋卷/时间/生日快乐」——应 received/生日快乐/2026-10-05",
     "蛋卷\n2026-10-05 00:00:03\n生日快乐")

# 4. 已知联系人「我 12:30」裸时间仍应认作 sent 说话人行
show("D. 「我 12:30」——已知联系人，应 sent 说话人行",
     "我 12:30\n明天见")

print("="*70)
print("DONE")

# -*- coding: utf-8 -*-
"""TDD 复现脚本：生日系 5 bug + 第3轮 6 项扩展。
直接 in-process 调用 chat_importer 函数，快速捕获改前/改后输出。
"""
import sys, os, json
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, ROOT)

from services.chat_importer import (
    _extract_birthday_smart, _extract_occupation_birthday, ChatImporter)


def line(tag, got, expect_desc):
    print(f"[{tag}] got={got!r:60} expect~{expect_desc}")


print("=" * 70)
print("A. 9/28 收到「我15号过生日」(蛋卷自述)  —— 应推断 10月15")
msgs = [{"direction": "received", "content": "我15号过生日",
         "created_at": "2026-09-28 10:00:00"}]
r = _extract_birthday_smart(msgs)
line("A birthday", r["birthday"], "10月15号 (非9月15)")

print("=" * 70)
print("B. 12/31 收到「明天我生日」—— 应回卷成 1月1日")
msgs = [{"direction": "received", "content": "明天我生日",
         "created_at": "2026-12-31 22:00:00"}]
r = _extract_birthday_smart(msgs)
line("B birthday", r["birthday"], "1月1号 (非13月1号)")

print("=" * 70)
print("C. 只有「你生日」信号(用户说) —— 改前 decision 空")
msgs = [{"direction": "sent", "content": "你生日是什么时候呀",
         "created_at": "2026-10-07 21:15:00"}]
r = _extract_birthday_smart(msgs)
line("C birthday", r["birthday"], "非 None (mention_other 有贡献)")

print("=" * 70)
print("E. 微信导出三行格式「昵称/时间/内容」解析 —— 改前合并成1条")
txt = (
    "蛋卷\n"
    "2026-10-05 00:00:03\n"
    "生日快乐\n"
    "\n"
    "我\n"
    "2026-10-04 22:47:35\n"
    "明天我生日\n"
)
ci = ChatImporter.__new__(ChatImporter)
parsed = ci.parse_text(txt)
print(f"[E] parsed msg count={len(parsed)}  (应>=2, 改前=1)")
for p in parsed:
    print(f"     dir={p['direction']:9} ts={p['created_at']:21} content={p['content']!r}")

print("=" * 70)
print("E2. 旧冒号格式回归（不得被新解析破坏）")
txt2 = "我: 在干嘛\n蛋卷: 刚下班\n"
parsed2 = ci.parse_text(txt2)
print(f"[E2] count={len(parsed2)}")
for p in parsed2:
    print(f"     dir={p['direction']:9} content={p['content']!r}")

print("=" * 70)
print("F. occupation 第三人称「我爸职业是医生」—— 改前误判 医生")
received = ["我爸职业是医生，他在医院上班"]
ob = _extract_occupation_birthday(received)
line("F occupation", ob["occupation"], "None (不把家人职业安到蛋卷)")

print("=" * 70)
print("G. 学生误报「我在上课的时候不能玩手机」—— 改前误判 学生")
received = ["我在上课的时候不能玩手机，要认真听讲"]
ob = _extract_occupation_birthday(received)
line("G occupation", ob["occupation"], "None (场景描述非身份自述)")

print("=" * 70)
print("H. 真实蛋卷生日信号回归（防回归：birthday=10月类 / user_birthday=10月5号类）")
# 用 DB 里 26 条生日消息的关键子集
msgs = [
    {"direction": "sent", "content": "我 5 号过生日，你还记得吗？", "created_at": "2026-09-21 18:50:47"},
    {"direction": "received", "content": "生日快乐", "created_at": "2026-09-21 19:06:05"},
    {"direction": "sent", "content": "明天我生日", "created_at": "2026-10-04 22:47:35"},
    {"direction": "received", "content": "生日快乐", "created_at": "2026-10-05 00:00:03"},
    {"direction": "sent", "content": "等过完我生日，又要快轮到你生日喽", "created_at": "2026-09-28 15:27:58"},
    {"direction": "sent", "content": "还有下个月你的生日", "created_at": "2026-10-07 21:15:09"},
    {"direction": "received", "content": "我这个月生日", "created_at": "2026-10-07 21:15:14"},
]
r = _extract_birthday_smart(msgs)
line("H birthday(蛋卷)", r["birthday"], "10月（具体日期未提及）类")
line("H user_birthday", r["user_birthday"], "10月5号 类")

print("=" * 70)
print("DONE")

# -*- coding: utf-8 -*-
"""深扫：上下文窗口 + sent 方向 + 显式职业后缀词。"""
import sqlite3, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
PID = "0d3d74cd"

con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

# 取全量消息（按时间），加 direction
rows = cur.execute(
    "SELECT direction, content, created_at FROM chat_messages WHERE person_id=? AND content IS NOT NULL AND content!='' ORDER BY created_at, id",
    (PID,)).fetchall()
print(f"total rows: {len(rows)}")

# 1. 含职业相关词的消息，带 direction 和上下文（前后1条）
keywords = ["上班", "工作", "公司", "同事", "领导", "老板", "客户", "项目",
            "加班", "开会", "出差", "打卡", "工资", "这行", "行业", "职业",
            "做", "干", "当", "师", "工程师", "经理", "医生", "老师", "护士",
            "会计", "律师", "设计师", "程序员", "运营", "编辑", "记者", "警察",
            "公务员", "实习", "辞职", "入职", "离职", "面试", "简历"]

# 精确：只关心"做X的/干X/当X/X师/X员"这种职业后缀
suffix_pat = re.compile(
    r"(做|干|当|是|在做|在干)\s*([\u4e00-\u9fa5A-Za-z]{1,10}?)"
    r"(的|这一行|这行|了?|啊|呢|吧|呀|，|。|！|？|\s|$)"
)
# 职业后缀词
occ_suffix = re.compile(
    r"([\u4e00-\u9fa5]{1,6}?(?:工程师|设计师|程序员|运营|编辑|记者|律师|会计|老师|"
    r"医生|护士|警察|军人|公务员|经理|主管|总监|分析师|策划|顾问|销售|客服|"
    r"前台|出纳|审计|翻译|教练|老师|学生|博士|硕士|研究生|大学生))"
)

print("\n=== 含职业后缀词的消息（所有方向）===")
seen = set()
for i, r in enumerate(rows):
    c = r["content"] or ""
    if len(c) > 200:
        continue
    m = occ_suffix.search(c)
    if m:
        key = c[:50]
        if key in seen:
            continue
        seen.add(key)
        print(f"  [{r['direction']}] {c[:150]}")

print("\n=== 含'做X的/干X/当X'模式的消息（所有方向）===")
seen2 = set()
for i, r in enumerate(rows):
    c = r["content"] or ""
    if len(c) > 200:
        continue
    m = suffix_pat.search(c)
    if m:
        key = c[:50]
        if key in seen2:
            continue
        seen2.add(key)
        # 过滤掉明显不是职业的
        tail = m.group(2)
        if tail in ("什么", "啥", "一个", "一下", "这个", "那个", "好", "坏",
                    "完", "完了", "完了吗", "啥呢", "什么呢", "谁", "哪",
                    "自己", "人家", "别人", "男朋友", "女朋友", "老公", "老婆",
                    "爸妈", "爸", "妈", "家里", "饭", "菜", "梦", "噩梦",
                    "对", "错", "不", "没", "不了", "不了了", "完了啊",
                    "做什么", "做啥", "干嘛", "干啥", "当什么", "干什么"):
            continue
        print(f"  [{r['direction']}] ({m.group(1)}->{tail}{m.group(3)}) {c[:150]}")

print("\n=== 上班/工作/公司/工资 完整上下文（前后1条）===")
ctx_words = ["上班", "工作", "公司", "工资", "加班", "开会", "出差", "打卡", "同事", "老板", "客户"]
for i, r in enumerate(rows):
    c = r["content"] or ""
    if any(w in c for w in ctx_words) and len(c) < 150:
        prev_c = rows[i-1]["content"][:80] if i > 0 else ""
        next_c = rows[i+1]["content"][:80] if i+1 < len(rows) else ""
        print(f"  [{r['direction']}] {c[:120]}")
        if prev_c:
            print(f"    <- [{rows[i-1]['direction']}] {prev_c}")
        if next_c:
            print(f"    -> [{rows[i+1]['direction']}] {next_c}")

con.close()

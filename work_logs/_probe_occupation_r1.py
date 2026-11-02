# -*- coding: utf-8 -*-
"""一次性探库：蛋卷 persons 行 + 扫描消息里可能的职业信号（只读）。"""
import sqlite3, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
PID = "0d3d74cd"

con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

# 1. persons 行
print("=== persons schema ===")
for r in cur.execute("PRAGMA table_info(persons)"):
    print(dict(r))

print("\n=== persons row for egg roll ===")
row = cur.execute("SELECT * FROM persons WHERE id=?", (PID,)).fetchone()
print(dict(row) if row else "NOT FOUND")

# 2. 消息数
print("\n=== message counts ===")
for r in cur.execute("SELECT direction, COUNT(*) c FROM chat_messages WHERE person_id=? GROUP BY direction", (PID,)):
    print(dict(r))

# 3. 扫 received 消息里的职业信号关键词
received = [r["content"] for r in cur.execute(
    "SELECT content FROM chat_messages WHERE person_id=? AND direction='received' AND content IS NOT NULL AND content!=''",
    (PID,))]
print(f"\n=== received texts: {len(received)} ===")

# 候选信号词
sig_words = ["上班", "工作", "公司", "同事", "领导", "老板", "客户", "项目",
             "加班", "开会", "出差", "打卡", "工资", "这行", "行业", "职业",
             "干", "做", "当", "师", "员", "工程师", "经理"]

# 先看含"上班/工作/公司/这行/行业/职业"的句子（按标点切句）
import itertools
hits = {"上班": [], "工作": [], "公司": [], "这行": [], "行业": [], "职业": [],
        "加班": [], "开会": [], "出差": [], "打卡": [], "同事": [], "领导": [],
        "老板": [], "客户": [], "项目": [], "工资": []}
sent_pat = re.compile(r"[^。！？!?\n]+[。！？!?\n]?")
for t in received:
    for s in sent_pat.findall(t):
        s = s.strip()
        if not s:
            continue
        for k in hits:
            if k in s:
                if len(hits[k]) < 8:
                    hits[k].append(s[:120])
                break

for k, v in hits.items():
    print(f"\n--- {k} ({len(v)} shown) ---")
    for s in v:
        print("  ", s)

con.close()

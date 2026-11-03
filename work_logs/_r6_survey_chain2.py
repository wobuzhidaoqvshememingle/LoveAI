"""R6 勘察B - deception + retention + financial 数据一致性扫描"""
import sqlite3, json, os

DB = r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'
ROOT = r'F:\LoveAI_Portable\LoveAI-v2'

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()

print("=== 1. deception_events 全量统计 ===")
cur.execute("SELECT COUNT(*) FROM deception_events")
print(f"  total rows: {cur.fetchone()[0]}")

cur.execute("SELECT COUNT(*) FROM deception_events WHERE person_id IS NULL OR person_id=''")
print(f"  empty/null person_id: {cur.fetchone()[0]}")

# 检查 person_id 是否都在 persons 表中
cur.execute("""
    SELECT COUNT(DISTINCT de.person_id) 
    FROM deception_events de 
    LEFT JOIN persons p ON de.person_id = p.id 
    WHERE p.id IS NULL
""")
print(f"  deception person_ids NOT in persons table: {cur.fetchone()[0]}")

# event_type 枚举
cur.execute("SELECT event_type, COUNT(*) FROM deception_events GROUP BY event_type")
print("  event_type distribution:")
for row in cur.fetchall():
    print(f"    {row[0]}: {row[1]}")

# classification 枚举
cur.execute("SELECT classification, COUNT(*) FROM deception_events GROUP BY classification")
print("  classification distribution:")
for row in cur.fetchall():
    print(f"    {row[0]}: {row[1]}")

# severity 枚举
cur.execute("SELECT severity, COUNT(*) FROM deception_events GROUP BY severity")
print("  severity distribution:")
for row in cur.fetchall():
    print(f"    {row[0]}: {row[1]}")

print("\n=== 2. chat_retention 相关：chat_messages 日期格式 ===")
cur.execute("SELECT DISTINCT substr(created_at, 1, 10) FROM chat_messages WHERE person_id='0d3d74cd' ORDER BY 1 LIMIT 10")
print("  蛋卷前10个日期样本:")
for row in cur.fetchall():
    print(f"    {row[0]}")

# 检查日期分隔符是否有混用（/ vs -）
cur.execute("SELECT COUNT(*) FROM chat_messages WHERE created_at LIKE '%/%'")
slash_count = cur.fetchone()[0]
cur.execute("SELECT COUNT(*) FROM chat_messages WHERE created_at LIKE '%-%' AND length(created_at)>=10")
dash_count = cur.fetchone()[0]
print(f"  日期含 / 的行数: {slash_count}")
print(f"  日期含 - 的行数: {dash_count}")

print("\n=== 3. financial_reports 枚举 ===")
cur.execute("PRAGMA table_info(financial_reports)")
cols = [r[1] for r in cur.fetchall()]
print(f"  columns: {cols}")

# 检查有没有 type/category 枚举列
for col in cols:
    if 'type' in col.lower() or 'category' in col.lower() or 'enum' in col.lower():
        cur.execute(f"SELECT DISTINCT {col} FROM financial_reports")
        vals = [r[0] for r in cur.fetchall()]
        print(f"  {col} values: {vals}")

print("\n=== 4. expense_records 枚举 ===")
cur.execute("PRAGMA table_info(expense_records)")
cols = [r[1] for r in cur.fetchall()]
print(f"  columns: {cols}")
for col in cols:
    if 'type' in col.lower() or 'category' in col.lower():
        cur.execute(f"SELECT DISTINCT {col} FROM expense_records")
        vals = [r[0] for r in cur.fetchall()]
        print(f"  {col} values: {vals}")

print("\n=== 5. affection_events 完整性 ===")
# 蛋卷的 affection_events 全量
cur.execute("SELECT event_type, dim, delta, total_before, total_after, stage_before, stage_after FROM affection_events WHERE person_id='0d3d74cd' ORDER BY id")
rows = cur.fetchall()
print(f"  蛋卷 affection_events 共 {len(rows)} 条:")
for r in rows:
    print(f"    type={r[0]}, dim={r[1]}, delta={r[2]}, before={r[3]}, after={r[4]}, stage: {r[5]}→{r[6]}")

# 检查 consistency: total_after of event N should = total_before of event N+1
print("\n  --- 一致性检查 ---")
prev_after = None
issues = []
for i, r in enumerate(rows):
    if prev_after is not None and abs(r[3] - prev_after) > 0.01:
        issues.append(f"    事件{i}: prev_after={prev_after}, curr_before={r[3]} 不一致")
    prev_after = r[4]
if issues:
    for iss in issues:
        print(iss)
else:
    print("  事件链 total_before/after 一致 ✓")

# 检查 current_affection.total_score 是否 = 最后一条事件的 total_after
cur.execute("SELECT total_score FROM current_affection WHERE person_id='0d3d74cd'")
cas = cur.fetchone()[0]
last_after = rows[-1][4] if rows else None
print(f"  current_affection.total_score = {cas}")
print(f"  最后一条事件 total_after = {last_after}")
if last_after and abs(cas - last_after) > 0.01:
    print(f"  ⚠️ 不一致！差 {cas - last_after}")
else:
    print("  ✓ 一致")

con.close()
print("\n=== 完成 ===")

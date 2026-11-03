"""R6 勘察B - 基线验证脚本（只读）"""
import sqlite3, json, os, sys

DB = r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'
ROOT = r'F:\LoveAI_Portable\LoveAI-v2'

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()

print("=== 1. 基线验证 ===")
# 蛋卷聊天数
cur.execute("SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd'")
print(f"蛋卷 chat_messages count: {cur.fetchone()[0]}")

# 表数量
cur.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
print(f"total tables: {cur.fetchone()[0]}")

# integrity check
cur.execute('PRAGMA integrity_check')
print(f"integrity: {cur.fetchone()[0]}")

print("\n=== 2. 画像相关表 ===")
# 列出所有表
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
tables = [r[0] for r in cur.fetchall()]
print("Tables:", tables)

print("\n=== 3. persona_extraction_full.json 检查 ===")
pjson = os.path.join(ROOT, 'data', 'persona_extraction_full.json')
if os.path.exists(pjson):
    with open(pjson, 'r', encoding='utf-8') as f:
        pdata = json.load(f)
    print(f"persona_extraction_full.json keys: {list(pdata.keys())[:20]}")
    # 找蛋卷
    if '0d3d74cd' in pdata:
        dj = pdata['0d3d74cd']
        print(f"蛋卷 keys: {list(dj.keys())[:30]}")
        # 检查 occupation/birthday/user_birthday
        for k in ['occupation', 'birthday', 'user_birthday', 'total_messages', 'total']:
            if k in dj:
                print(f"  {k}: {dj[k]}")
    else:
        print("蛋卷 not found in persona_extraction_full.json")
        # 打印前几个key
        print("First 5 keys:", list(pdata.keys())[:5])
else:
    print("persona_extraction_full.json NOT FOUND")

print("\n=== 4. affection 相关 ===")
# affection_events
try:
    cur.execute("SELECT event_type, COUNT(*) FROM affection_events GROUP BY event_type")
    for row in cur.fetchall():
        print(f"  affection_events {row[0]}: {row[1]}")
except Exception as e:
    print(f"  affection_events error: {e}")

# current_affection
try:
    cur.execute("SELECT person_id, current_affection, loyalty, stage FROM person_state WHERE person_id='0d3d74cd'")
    row = cur.fetchone()
    if row:
        print(f"  蛋卷 person_state: affection={row[1]}, loyalty={row[2]}, stage={row[3]}")
except Exception as e:
    print(f"  person_state error: {e}")

# loyalty 行数
try:
    cur.execute("SELECT COUNT(*) FROM loyalty_history WHERE person_id='0d3d74cd'")
    print(f"  蛋卷 loyalty_history rows: {cur.fetchone()[0]}")
except Exception as e:
    print(f"  loyalty_history error: {e}")

print("\n=== 5. deception 相关 ===")
try:
    cur.execute("SELECT COUNT(*) FROM deception_events WHERE person_id IS NULL OR person_id=''")
    print(f"  deception_events empty person_id: {cur.fetchone()[0]}")
except Exception as e:
    print(f"  deception_events error: {e}")

try:
    cur.execute("SELECT COUNT(DISTINCT person_id) FROM deception_events")
    print(f"  deception_events distinct person_id: {cur.fetchone()[0]}")
except Exception as e:
    print(f"  deception_events distinct error: {e}")

print("\n=== 6. financial 相关 ===")
try:
    cur.execute("SELECT COUNT(*) FROM financial_reports")
    print(f"  financial_reports rows: {cur.fetchone()[0]}")
except Exception as e:
    print(f"  financial_reports error: {e}")

con.close()
print("\n=== 基线验证完成 ===")

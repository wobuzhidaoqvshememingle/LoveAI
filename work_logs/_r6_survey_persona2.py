"""R6 勘察B - 深入扫描1b: 画像/侧卡链路 修正版"""
import sqlite3, json, os

DB = r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'
ROOT = r'F:\LoveAI_Portable\LoveAI-v2'

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()

print("=== 1. persons 表蛋卷数据 ===")
cur.execute("PRAGMA table_info(persons)")
cols = [r[1] for r in cur.fetchall()]
cur.execute("SELECT * FROM persons WHERE id='0d3d74cd'")
row = cur.fetchone()
if row:
    for i, c in enumerate(cols):
        val = row[i]
        if isinstance(val, str) and len(val) > 100:
            val = val[:100] + '...'
        print(f"    {c}: {val}")
else:
    print("  蛋卷 not found in persons by id='0d3d74cd'")
    cur.execute("SELECT id, nickname FROM persons")
    for r in cur.fetchall():
        print(f"    id={r[0]}, nickname={r[1]}")

print("\n=== 2. loyalty 表全量 ===")
cur.execute("SELECT COUNT(*) FROM loyalty")
print(f"  loyalty total rows: {cur.fetchone()[0]}")
cur.execute("SELECT person_id, COUNT(*) as cnt FROM loyalty GROUP BY person_id ORDER BY cnt DESC")
for row in cur.fetchall():
    print(f"    person_id={row[0]}: {row[1]} rows")

print("\n=== 3. affection_stage_log 全量 ===")
cur.execute("PRAGMA table_info(affection_stage_log)")
cols = [r[1] for r in cur.fetchall()]
print(f"  columns: {cols}")
cur.execute("SELECT COUNT(*) FROM affection_stage_log")
print(f"  total rows: {cur.fetchone()[0]}")
cur.execute("SELECT * FROM affection_stage_log WHERE person_id='0d3d74cd' ORDER BY rowid DESC LIMIT 5")
for row in cur.fetchall():
    print(f"    {dict(zip(cols, row))}")

print("\n=== 4. persona_extraction_full.json 蛋卷内容 ===")
pjson = os.path.join(ROOT, 'data', 'persons', '0d3d74cd', 'persona_extraction_full.json')
if os.path.exists(pjson):
    with open(pjson, 'r', encoding='utf-8') as f:
        pdata = json.load(f)
    print(f"  top-level keys: {list(pdata.keys())}")
    for k in ['occupation', 'birthday', 'user_birthday', 'total_messages', 'total', 'message_count']:
        if k in pdata:
            print(f"  {k}: {pdata[k]}")
    # 看 6layer 结构
    if 'six_layer' in pdata:
        sl = pdata['six_layer']
        print(f"  six_layer keys: {list(sl.keys()) if isinstance(sl, dict) else type(sl)}")
    # 看 notes
    if 'notes' in pdata:
        notes = pdata['notes']
        if isinstance(notes, list):
            print(f"  notes count: {len(notes)}")
            # 检查前几条有没有二进制垃圾
            for i, n in enumerate(notes[:3]):
                print(f"    note[{i}]: {str(n)[:80]}")
        else:
            print(f"  notes type: {type(notes)}, value: {str(notes)[:200]}")
else:
    print("  NOT FOUND")

print("\n=== 5. affection_events 蛋卷明细 ===")
cur.execute("PRAGMA table_info(affection_events)")
cols = [r[1] for r in cur.fetchall()]
print(f"  columns: {cols}")
cur.execute("SELECT event_type, COUNT(*) FROM affection_events WHERE person_id='0d3d74cd' GROUP BY event_type")
for row in cur.fetchall():
    print(f"    {row[0]}: {row[1]}")

print("\n=== 6. deception_events 枚举值 ===")
cur.execute("PRAGMA table_info(deception_events)")
cols = [r[1] for r in cur.fetchall()]
print(f"  columns: {cols}")
cur.execute("SELECT DISTINCT deception_type FROM deception_events")
print(f"  deception_type values: {[r[0] for r in cur.fetchall()]}")
cur.execute("SELECT DISTINCT status FROM deception_events")
print(f"  status values: {[r[0] for r in cur.fetchall()]}")

con.close()
print("\n=== 完成 ===")

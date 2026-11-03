"""R6 勘察B - 深入扫描1: 画像/侧卡链路"""
import sqlite3, json, os, glob

DB = r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'
ROOT = r'F:\LoveAI_Portable\LoveAI-v2'

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()

print("=== 1. 找 persona_extraction_full.json ===")
for root, dirs, files in os.walk(ROOT):
    # skip .venv, node_modules, etc
    dirs[:] = [d for d in dirs if d not in ('.venv', '.venv-liveportrait', 'node_modules', '__pycache__', '.git', 'dist', 'build', 'dist_bundle')]
    for f in files:
        if 'persona_extraction' in f.lower() or 'persona_full' in f.lower():
            fp = os.path.join(root, f)
            print(f"  FOUND: {fp}")

print("\n=== 2. current_affection 表结构和蛋卷数据 ===")
cur.execute("PRAGMA table_info(current_affection)")
cols = [r[1] for r in cur.fetchall()]
print(f"  columns: {cols}")
cur.execute("SELECT * FROM current_affection WHERE person_id='0d3d74cd'")
row = cur.fetchone()
if row:
    for i, c in enumerate(cols):
        print(f"    {c}: {row[i]}")
else:
    print("  蛋卷 not found in current_affection")
    # 看所有person_id
    cur.execute("SELECT person_id FROM current_affection")
    print(f"  all person_ids: {[r[0] for r in cur.fetchall()]}")

print("\n=== 3. loyalty 表结构和蛋卷数据 ===")
cur.execute("PRAGMA table_info(loyalty)")
cols = [r[1] for r in cur.fetchall()]
print(f"  columns: {cols}")
cur.execute("SELECT COUNT(*) FROM loyalty WHERE person_id='0d3d74cd'")
print(f"  蛋卷 loyalty rows: {cur.fetchone()[0]}")
cur.execute("SELECT * FROM loyalty WHERE person_id='0d3d74cd' LIMIT 3")
for row in cur.fetchall():
    print(f"    {dict(zip(cols, row))}")

print("\n=== 4. persons 表蛋卷数据 ===")
cur.execute("PRAGMA table_info(persons)")
cols = [r[1] for r in cur.fetchall()]
print(f"  columns: {cols}")
cur.execute("SELECT * FROM persons WHERE person_id='0d3d74cd' OR id='0d3d74cd'")
row = cur.fetchone()
if row:
    for i, c in enumerate(cols):
        val = row[i]
        if isinstance(val, str) and len(val) > 100:
            val = val[:100] + '...'
        print(f"    {c}: {val}")

print("\n=== 5. affection_stage_log 蛋卷数据 ===")
cur.execute("PRAGMA table_info(affection_stage_log)")
cols = [r[1] for r in cur.fetchall()]
print(f"  columns: {cols}")
cur.execute("SELECT * FROM affection_stage_log WHERE person_id='0d3d74cd' ORDER BY rowid DESC LIMIT 5")
for row in cur.fetchall():
    print(f"    {dict(zip(cols, row))}")

print("\n=== 6. affection_snapshots 蛋卷数据 ===")
cur.execute("PRAGMA table_info(affection_snapshots)")
cols = [r[1] for r in cur.fetchall()]
print(f"  columns: {cols}")
cur.execute("SELECT COUNT(*) FROM affection_snapshots WHERE person_id='0d3d74cd'")
print(f"  蛋卷 snapshots count: {cur.fetchone()[0]}")

con.close()
print("\n=== 完成 ===")

"""R6 勘察B - retention A/B 策略一致性 + financial + config 扫描"""
import sqlite3, json, os

DB = r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'
ROOT = r'F:\LoveAI_Portable\LoveAI-v2'

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()

print("=== 1. created_at 分隔符检查 ===")
# 检查有没有 T 分隔的
cur.execute("SELECT COUNT(*) FROM chat_messages WHERE created_at LIKE '%T%'")
print(f"  含 T 的行数: {cur.fetchone()[0]}")

# 检查日期格式分布
cur.execute("SELECT DISTINCT substr(created_at, 11, 1) FROM chat_messages")
seps = [r[0] for r in cur.fetchall()]
print(f"  日期第11位字符分布: {seps}")

# 蛋卷的 created_at 样本
cur.execute("SELECT created_at FROM chat_messages WHERE person_id='0d3d74cd' ORDER BY created_at DESC LIMIT 5")
print("  蛋卷最新5条 created_at:")
for r in cur.fetchall():
    print(f"    '{r[0]}'")

print("\n=== 2. retention 模拟：蛋卷在 keep=500 下会被删多少 ===")
cur.execute("SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd'")
total = cur.fetchone()[0]
keep = 500
will_delete = max(0, total - keep)
print(f"  蛋卷 total={total}, keep={keep}, will_delete={will_delete}")
print(f"  保留率: {keep/total*100:.1f}%")

print("\n=== 3. financial_analyzer 读侧检查 ===")
# 检查 financial_reports 的 consumption_level 枚举
cur.execute("SELECT DISTINCT consumption_level FROM financial_reports")
print(f"  consumption_level values: {[r[0] for r in cur.fetchall()]}")

cur.execute("SELECT DISTINCT suggested_amount_limit FROM financial_reports LIMIT 10")
print(f"  suggested_amount_limit sample: {[r[0] for r in cur.fetchall()]}")

print("\n=== 4. config.json 关键键检查 ===")
cfg_path = os.path.join(ROOT, 'data', 'config.json')
if os.path.exists(cfg_path):
    with open(cfg_path, 'r', encoding='utf-8') as f:
        cfg = json.load(f)
    # 检查关键键
    keys_to_check = ['first_run', 'onboarding_done', 'wechat', 'vision_monitor_enabled']
    for k in keys_to_check:
        if k in cfg:
            v = cfg[k]
            if isinstance(v, dict):
                print(f"  {k}: {json.dumps(v, ensure_ascii=False)[:200]}")
            else:
                print(f"  {k}: {v}")
        else:
            print(f"  {k}: <NOT FOUND>")
    
    # wechat 子键
    if 'wechat' in cfg and isinstance(cfg['wechat'], dict):
        w = cfg['wechat']
        print(f"\n  wechat.monitor_enabled: {w.get('monitor_enabled', '<NOT FOUND>')}")
else:
    print("  config.json NOT FOUND at data/config.json")
    # 找一下
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.venv', '.venv-liveportrait', 'node_modules', '__pycache__', '.git')]
        if 'config.json' in files and 'data' in root:
            print(f"  Found: {os.path.join(root, 'config.json')}")

print("\n=== 5. affection_events bonus 事件是谁的 ===")
cur.execute("SELECT person_id, event_type, dim, delta, total_before, total_after FROM affection_events WHERE event_type='bonus'")
for r in cur.fetchall():
    print(f"  person={r[0]}, type={r[1]}, dim={r[2]}, delta={r[3]}, before={r[4]}, after={r[5]}")

print("\n=== 6. affection_snapshots 频率 ===")
cur.execute("PRAGMA table_info(affection_snapshots)")
cols = [r[1] for r in cur.fetchall()]
print(f"  columns: {cols}")
cur.execute("SELECT COUNT(*) FROM affection_snapshots WHERE person_id='0d3d74cd'")
print(f"  蛋卷 snapshots: {cur.fetchone()[0]}")
cur.execute("SELECT * FROM affection_snapshots WHERE person_id='0d3d74cd' ORDER BY rowid DESC LIMIT 3")
for r in cur.fetchall():
    print(f"    {dict(zip(cols, r))}")

con.close()
print("\n=== 完成 ===")

"""R6 勘察B - 深入扫描: affection缺口 + deception下游消费 + 二进制垃圾"""
import sqlite3, json, os

DB = r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'
ROOT = r'F:\LoveAI_Portable\LoveAI-v2'

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()

print("=== 1. affection_events 蛋卷完整时间线 ===")
cur.execute("""
    SELECT id, changed_at, event_type, dim, delta, total_before, total_after, stage_before, stage_after
    FROM affection_events WHERE person_id='0d3d74cd' ORDER BY id
""")
rows = cur.fetchall()
for r in rows:
    print(f"  id={r[0]}, time={r[1]}, type={r[2]}, dim={r[3]}, delta={r[4]}, before={r[5]}, after={r[6]}, stage={r[7]}→{r[8]}")

print("\n=== 2. current_affection vs snapshots 一致性 ===")
cur.execute("SELECT total_score, updated_at FROM current_affection WHERE person_id='0d3d74cd'")
ca = cur.fetchone()
print(f"  current_affection: score={ca[0]}, updated={ca[1]}")

cur.execute("SELECT total_score, date, created_at FROM affection_snapshots WHERE person_id='0d3d74cd' ORDER BY id DESC LIMIT 3")
for r in cur.fetchall():
    print(f"  snapshot: score={r[0]}, date={r[1]}, created={r[2]}")

print("\n=== 3. stage_log 与当前 stage 一致性 ===")
cur.execute("SELECT relationship_stage FROM persons WHERE id='0d3d74cd'")
ps = cur.fetchone()[0]
print(f"  persons.relationship_stage = {ps}")

cur.execute("SELECT stage_from, stage_to, score_at, changed_at FROM affection_stage_log WHERE person_id='0d3d74cd' ORDER BY id DESC")
for r in cur.fetchall():
    print(f"  stage_log: {r[0]}→{r[1]}, score={r[2]}, at={r[3]}")

print("\n=== 4. 二进制垃圾消息检查（蛋卷）===")
cur.execute("""
    SELECT COUNT(*) FROM chat_messages 
    WHERE person_id='0d3d74cd' 
    AND (content LIKE "b'%x%" OR content LIKE "b'\\x%")
""")
try:
    cnt = cur.fetchone()[0]
    print(f"  蛋卷二进制垃圾消息数: {cnt}")
except Exception as e:
    print(f"  查询出错: {e}")
    # 换个方式查
    cur.execute("SELECT content FROM chat_messages WHERE person_id='0d3d74cd' LIMIT 100")
    samples = [r[0] for r in cur.fetchall()]
    binary_count = sum(1 for s in samples if s and s.startswith("b'") and '\\x' in s)
    print(f"  前100条中二进制垃圾: {binary_count}")

print("\n=== 5. persona_extraction_full.json 6layer 详情 ===")
pjson = os.path.join(ROOT, 'data', 'persons', '0d3d74cd', 'persona_extraction_full.json')
with open(pjson, 'r', encoding='utf-8') as f:
    pdata = json.load(f)

# persona_6layer
p6 = pdata.get('persona_6layer', {})
layers = p6.get('layers', {})
for lid in sorted(layers.keys(), key=lambda x: int(x)):
    ldata = layers[lid]
    print(f"  L{lid}: {json.dumps(ldata, ensure_ascii=False)[:200]}")

# occupation_birthday
ob = pdata.get('occupation_birthday', {})
print(f"\n  occupation_birthday:")
for k, v in ob.items():
    print(f"    {k}: {str(v)[:80]}")

print("\n=== 6. deception_events 蛋卷数据 ===")
cur.execute("SELECT COUNT(*) FROM deception_events WHERE person_id='0d3d74cd'")
print(f"  蛋卷 deception_events: {cur.fetchone()[0]}")
cur.execute("SELECT event_type, classification, severity, COUNT(*) FROM deception_events WHERE person_id='0d3d74cd' GROUP BY event_type, classification, severity")
for r in cur.fetchall():
    print(f"    {r[0]}/{r[1]}/{r[2]}: {r[3]}")

con.close()
print("\n=== 完成 ===")

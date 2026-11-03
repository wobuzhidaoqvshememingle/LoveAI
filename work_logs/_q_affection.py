import sqlite3, json

con = sqlite3.connect(r'file:F:\LoveAI_Portable\LoveAI-v2\data\loveai.db?mode=ro', uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

print('=== current_affection 全部人 ===')
for r in cur.execute('SELECT person_id, total_score, updated_at FROM current_affection ORDER BY total_score DESC').fetchall():
    print(dict(r))

print()
print('=== 蛋卷 scores_json 解析 ===')
row = cur.execute("SELECT person_id, scores_json FROM current_affection WHERE person_id LIKE '%0d3d74cd%'").fetchone()
if row is None:
    row = cur.execute('SELECT person_id, scores_json FROM current_affection').fetchone()
print('person_id =', row['person_id'])
d = json.loads(row['scores_json'])

def walk(o, prefix=''):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, (dict, list)):
                walk(v, prefix + k + '.')
            else:
                print(f'  {prefix}{k} = {v}')
    elif isinstance(o, list):
        print(f'  {prefix}[list len={len(o)}]')

walk(d)

print()
print('=== 最近阶段变化(stage_log) ===')
for r in cur.execute('SELECT stage_from, stage_to, score_at, changed_at FROM affection_stage_log ORDER BY id DESC LIMIT 8').fetchall():
    print(dict(r))

print()
print('=== 最近 10 条好感度变动事件 ===')
for r in cur.execute('SELECT dim, delta, reason, total_before, total_after, event_type, changed_at FROM affection_events ORDER BY id DESC LIMIT 10').fetchall():
    print(dict(r))

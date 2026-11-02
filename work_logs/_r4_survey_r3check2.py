# -*- coding: utf-8 -*-
"""R4 recheck follow-up: clarify 3 ambiguous baseline points (READ ONLY)."""
import sqlite3, sys, json, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = r'F:\LoveAI_Portable\LoveAI-v2'
DB = os.path.join(ROOT, 'data', 'loveai.db')
con = sqlite3.connect('file:' + DB.replace('\\', '/') + '?mode=ro', uri=True)
cur = con.cursor()

print('=== A. deception_events person_id distribution ===')
for r in cur.execute("SELECT person_id, COUNT(*) c FROM deception_events GROUP BY person_id ORDER BY c DESC LIMIT 20").fetchall():
    print(r)
print('--- person_id = 0 (int) ---', cur.execute('SELECT COUNT(*) FROM deception_events WHERE person_id=0').fetchone()[0])
print('--- person_id = "0" (text) ---', cur.execute("SELECT COUNT(*) FROM deception_events WHERE person_id='0'").fetchone()[0])
print('--- person_id IS NULL ---', cur.execute('SELECT COUNT(*) FROM deception_events WHERE person_id IS NULL').fetchone()[0])
print('--- person_id not matching a real person ---')
try:
    print(cur.execute("SELECT COUNT(*) FROM deception_events WHERE person_id NOT IN (SELECT id FROM persons)").fetchone()[0])
except Exception as e:
    print('ERR', repr(e))
print('--- sample 3 rows ---')
for r in cur.execute('SELECT id, person_id, event_type, detected_at FROM deception_events ORDER BY id DESC LIMIT 3').fetchall():
    print(r)

con.close()

print('=== B. config.json structure, search first_run ===')
with open(os.path.join(ROOT, 'config.json'), 'r', encoding='utf-8') as f:
    cfg = json.load(f)
print('top-level keys:', list(cfg.keys()))

def walk(obj, path=''):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = path + '/' + k
            if 'first' in k.lower() or 'run' in k.lower():
                print('KEY MATCH:', p, '=', repr(v))
            walk(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            walk(v, path + '[%d]' % i)
walk(cfg)
print('DONE')

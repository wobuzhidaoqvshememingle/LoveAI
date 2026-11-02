# -*- coding: utf-8 -*-
"""R4 recheck item 1: R3 fix status quick survey (READ ONLY).
DB opened with mode=ro; code files hashed read-only; config.json read-only.
Never writes DB or project files."""
import sqlite3, sys, json, io, os, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = r'F:\LoveAI_Portable\LoveAI-v2'
DB = os.path.join(ROOT, 'data', 'loveai.db')
con = sqlite3.connect('file:' + DB.replace('\\', '/') + '?mode=ro', uri=True)
cur = con.cursor()

print('=== 1. integrity_check ===')
print(cur.execute('PRAGMA integrity_check').fetchone()[0])

print('=== 2. chat_messages count ===')
print(cur.execute('SELECT COUNT(*) FROM chat_messages').fetchone()[0])

print('=== 3. egg roll person 0d3d74cd chat_messages count ===')
print(cur.execute("SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd'").fetchone()[0])

print('=== 4. deception_events ===')
try:
    cols = [r[1] for r in cur.execute('PRAGMA table_info(deception_events)').fetchall()]
    print('cols =', cols)
    n = cur.execute('SELECT COUNT(*) FROM deception_events').fetchone()[0]
    print('deception_events count =', n)
except Exception as e:
    print('ERR', repr(e))

print('=== 5. loyalty-ish tables row counts ===')
for r in cur.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view') AND name LIKE '%loyalty%'").fetchall():
    nm = r[0]
    try:
        c = cur.execute('SELECT COUNT(*) FROM "%s"' % nm).fetchone()[0]
    except Exception as e:
        c = 'ERR %r' % e
    print(nm, '->', c)

print('=== 6. current_affection egg ===')
try:
    cols = [r[1] for r in cur.execute('PRAGMA table_info(current_affection)').fetchall()]
    print('cols =', cols)
    row = cur.execute("SELECT * FROM current_affection WHERE person_id='0d3d74cd'").fetchone()
    print('row =', row)
    if row:
        d = dict(zip(cols, row))
        print('total_score =', d.get('total_score'), '| stage =', d.get('stage'))
        sj = d.get('scores_json')
        print('scores_json raw =', sj)
        try:
            j = json.loads(sj) if sj else {}
            print('scores_json keys =', list(j.keys()))
            print('has loyalty key =', 'loyalty' in j)
        except Exception as e:
            print('json parse err', repr(e))
except Exception as e:
    print('ERR', repr(e))

print('=== 7. affection_events id=62 ===')
try:
    cols = [r[1] for r in cur.execute('PRAGMA table_info(affection_events)').fetchall()]
    print('cols =', cols)
    row = cur.execute('SELECT * FROM affection_events WHERE id=62').fetchone()
    print('row id=62 =', row)
    print('affection_events total =', cur.execute('SELECT COUNT(*) FROM affection_events').fetchone()[0])
except Exception as e:
    print('ERR', repr(e))

print('=== 8. persons egg row ===')
try:
    cols = [r[1] for r in cur.execute('PRAGMA table_info(persons)').fetchall()]
    row = cur.execute("SELECT * FROM persons WHERE id='0d3d74cd'").fetchone()
    d = dict(zip(cols, row))
    for k in ('id', 'name', 'occupation', 'birthday', 'user_birthday', 'soul_path', 'personality_path'):
        print(k, '=', repr(d.get(k)))
except Exception as e:
    print('ERR', repr(e))

con.close()

print('=== 9. config.json first_run ===')
try:
    with open(os.path.join(ROOT, 'config.json'), 'r', encoding='utf-8') as f:
        cfg = json.load(f)
    print('first_run =', cfg.get('first_run'))
except Exception as e:
    print('ERR', repr(e))

print('=== 10. SHA256 of code files (expected prefixes from R3) ===')
expected = {
    'services/chat_retention.py': '1D786B1F',
    'services/deception_detector.py': '1747586C',
    'services/chat_importer.py': '9C80645E',
    'models/database.py': '5BA75580',
    'services/persona_analyzer.py': '408F4DE0',
}
for f, exp in expected.items():
    p = os.path.join(ROOT, f.replace('/', os.sep))
    if not os.path.exists(p):
        print(f, 'MISSING ON DISK')
        continue
    h = hashlib.sha256(open(p, 'rb').read()).hexdigest().upper()
    print(f, '| sha256=', h, '| expected_prefix=', exp, '|', 'MATCH' if h.startswith(exp) else 'MISMATCH')

print('DONE')

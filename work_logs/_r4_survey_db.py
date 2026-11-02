# -*- coding: utf-8 -*-
"""R4-1a read-only survey v2: fixed SQL quoting."""
import sqlite3, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DB = r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'
con = sqlite3.connect('file:' + DB.replace('\\','/') + '?mode=ro', uri=True)
cur = con.cursor()

total = cur.execute('SELECT COUNT(*) FROM chat_messages').fetchone()[0]
print('TOTAL chat_messages =', total)

# b' prefix AND \x present
Q = ("SELECT COUNT(*) FROM chat_messages "
     "WHERE content LIKE 'b''%' AND content LIKE '%\\x%'")
gc = cur.execute(Q).fetchone()[0]
print("GARBAGE (content like b'%...\\x...) =", gc)

# b" prefix variant
Q2 = ("SELECT COUNT(*) FROM chat_messages "
      "WHERE content LIKE 'b\"%' AND content LIKE '%\\x%'")
gc2 = cur.execute(Q2).fetchone()[0]
print('GARBAGE (b" prefix) =', gc2)

# Union
Q3 = ("SELECT COUNT(*) FROM chat_messages "
      "WHERE (content LIKE 'b''%' OR content LIKE 'b\"%') "
      "AND content LIKE '%\\x%'")
gc3 = cur.execute(Q3).fetchone()[0]
print('GARBAGE union =', gc3)
print()

# Garbage by person
print('=== GARBAGE by person_id ===')
for r in cur.execute(Q3.replace('SELECT COUNT(*)', 'SELECT person_id, COUNT(*) c') + ' GROUP BY person_id ORDER BY c DESC').fetchall():
    print(r)
print()

# Garbage by msg_type
print('=== GARBAGE by msg_type ===')
for r in cur.execute(Q3.replace('SELECT COUNT(*)', 'SELECT msg_type, COUNT(*) c') + ' GROUP BY msg_type ORDER BY c DESC').fetchall():
    print(r)
print()

# Garbage by direction
print('=== GARBAGE by direction ===')
for r in cur.execute(Q3.replace('SELECT COUNT(*)', 'SELECT direction, COUNT(*) c') + ' GROUP BY direction ORDER BY c DESC').fetchall():
    print(r)
print()

# Date range
print('=== GARBAGE created_at min/max ===')
print(cur.execute(Q3.replace('SELECT COUNT(*)', 'SELECT MIN(created_at), MAX(created_at)')).fetchone())
print('=== ALL created_at min/max ===')
print(cur.execute('SELECT MIN(created_at), MAX(created_at) FROM chat_messages').fetchone())
print()

# Egg roll
EGG = '0d3d74cd'
egg_total = cur.execute('SELECT COUNT(*) FROM chat_messages WHERE person_id=?', (EGG,)).fetchone()[0]
egg_g = cur.execute(Q3 + ' AND person_id=?', (EGG,)).fetchone()[0]
print('EGG total =', egg_total, '| EGG garbage =', egg_g, '| EGG after delete =', egg_total - egg_g)
print('ALL after delete =', total - gc3)
print()

# Sample 12 garbage rows
print('=== SAMPLE 12 GARBAGE ROWS ===')
q = Q3.replace('SELECT COUNT(*)', 'SELECT id, person_id, msg_type, direction, created_at, substr(content,1,260)') + ' ORDER BY id LIMIT 12'
for r in cur.execute(q).fetchall():
    print('--- id=%s person=%s type=%s dir=%s t=%s' % (r[0], r[1], r[2], r[3], r[4]))
    print('  content[:260]=', r[5])
print()

# How many garbage rows contain >=4 CJK chars (embedded readable text)
print('=== GARBAGE with embedded CJK (>=4 hanzi, GLOB) ===')
q_cjk = Q3.replace('SELECT COUNT(*)', "SELECT COUNT(*)") + " AND content GLOB '*[一-龥]*[一-龥]*[一-龥]*[一-龥]*'"
try:
    print(cur.execute(q_cjk).fetchone()[0])
except Exception as e:
    print('glob err:', e)

# Egg roll garbage msg_type breakdown
print()
print('=== EGG GARBAGE by msg_type ===')
for r in cur.execute(Q3.replace('SELECT COUNT(*)', 'SELECT msg_type, COUNT(*) c') + " AND person_id='0d3d74cd' GROUP BY msg_type ORDER BY c DESC").fetchall():
    print(r)

# Non-egg garbage persons detail
print()
print('=== NON-EGG GARBAGE rows: which persons ===')
for r in cur.execute(Q3.replace('SELECT COUNT(*)', 'SELECT person_id, COUNT(*) c') + " AND person_id<>'0d3d74cd' GROUP BY person_id ORDER BY c DESC").fetchall():
    print(r)

con.close()
print('DONE')

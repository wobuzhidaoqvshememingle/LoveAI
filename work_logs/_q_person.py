import sqlite3, json

con = sqlite3.connect(r'file:F:\LoveAI_Portable\LoveAI-v2\data\loveai.db?mode=ro', uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

print('=== persons 表结构 ===')
cols = cur.execute('PRAGMA table_info(persons)').fetchall()
for c in cols:
    print(f"  {c['name']} ({c['type']})")

print()
print('=== 蛋卷 persons 行 ===')
row = cur.execute("SELECT * FROM persons WHERE id LIKE '%0d3d74cd%'").fetchone()
if row is None:
    print('persons 表没匹配到 0d3d74cd，列出全部：')
    for r in cur.execute('SELECT * FROM persons LIMIT 5').fetchall():
        print(dict(r))
else:
    d = dict(row)
    for k, v in d.items():
        s = str(v)
        if len(s) > 120:
            s = s[:120] + '...'
        print(f'  {k} = {s}')

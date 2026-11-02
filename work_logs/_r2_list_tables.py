import sqlite3
con = sqlite3.connect("file:data/loveai.db?mode=ro", uri=True)
cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
rows = [r[0] for r in cur.fetchall()]
print("count=", len(rows))
for r in rows:
    print(" ", r)

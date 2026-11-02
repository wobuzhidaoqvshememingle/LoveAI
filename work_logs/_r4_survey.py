# -*- coding: utf-8 -*-
# R4 survey: find single-column 0-row probe table + affection_stage_log state. READ-ONLY.
import sqlite3, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
c = con.cursor()

tables = [r["name"] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()]
print("== tables:", len(tables))
cands = []
for t in tables:
    cols = c.execute(f"PRAGMA table_info({t})").fetchall()
    colnames = [x[1] for x in cols]
    nrow = c.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
    if len(cols) <= 2 and nrow == 0:
        cands.append((t, colnames, nrow))
print("== 0-row tables (any column count):")
for t in tables:
    nrow = c.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
    cols = [x[1] for x in c.execute(f'PRAGMA table_info("{t}")').fetchall()]
    if nrow == 0:
        print(f"  {t:40s} cols={cols} rows=0")
print("\n== affection_stage_log schema:")
cols = c.execute("PRAGMA table_info(affection_stage_log)").fetchall()
for x in cols:
    print("  ", tuple(x))
print("\n== affection_stage_log all rows:")
for r in c.execute("SELECT * FROM affection_stage_log ORDER BY rowid").fetchall():
    print("  ", dict(r))
print("\n== egg roll stage-related rows in affection_events (recalc):")
for r in c.execute("SELECT id, changed_at, dim, delta, reason, total_before, total_after, stage_before, stage_after, event_type FROM affection_events WHERE person_id='0d3d74cd' ORDER BY id").fetchall():
    print("  ", dict(r))
con.close()

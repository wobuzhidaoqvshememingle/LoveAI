# -*- coding: utf-8 -*-
import sqlite3, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
con = sqlite3.connect(f"file:{os.path.join(ROOT,'data','loveai.db')}?mode=ro", uri=True)
con.row_factory = sqlite3.Row
PID="0d3d74cd"
print("=== loyalty schema + row ===")
print([c['name'] for c in con.execute("PRAGMA table_info(loyalty)").fetchall()])
for r in con.execute("SELECT * FROM loyalty WHERE person_id=?",(PID,)).fetchall():
    print(dict(r))
print("=== affection_snapshots schema + row ===")
print([c['name'] for c in con.execute("PRAGMA table_info(affection_snapshots)").fetchall()])
for r in con.execute("SELECT * FROM affection_snapshots WHERE person_id=?",(PID,)).fetchall():
    d=dict(r)
    for k,v in d.items():
        s=str(v); print(" ",k,"=",s[:120])
print("=== affection_stage_log rows ===")
for r in con.execute("SELECT * FROM affection_stage_log WHERE person_id=?",(PID,)).fetchall():
    print(dict(r))
print("=== affection_events columns ===")
print([c['name'] for c in con.execute("PRAGMA table_info(affection_events)").fetchall()])
print("=== latest 5 events ===")
cols=[c['name'] for c in con.execute("PRAGMA table_info(affection_events)").fetchall()]
for r in con.execute("SELECT * FROM affection_events WHERE person_id=? ORDER BY rowid DESC LIMIT 5",(PID,)).fetchall():
    print(dict(r))
con.close()

print("\n=== data/config.json top-level keys ===")
for p in [os.path.join(ROOT,"data","config.json"), os.path.join(ROOT,"config.json")]:
    try:
        cfg=json.load(open(p,encoding="utf-8"))
        print(p, "->", list(cfg.keys()))
        print("   pet=", cfg.get("pet"))
        print("   wechat=", cfg.get("wechat"))
        print("   app.first_run/onboarding=", cfg.get("app",{}).get("first_run"), cfg.get("onboarding_done"))
    except Exception as e:
        print(p, "ERR", e)

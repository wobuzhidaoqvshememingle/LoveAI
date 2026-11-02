# -*- coding: utf-8 -*-
# R3-6: trigger the REAL AffectionEngine.recalculate_from_history on egg roll (0d3d74cd).
# Pre/post snapshots via plain sqlite3 (ro). The engine itself writes via production code path.
import sqlite3, sys, io, json, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
DB = os.path.join(ROOT, "data", "loveai.db")
PID = "0d3d74cd"

def snap(tag):
    con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    c = con.cursor()
    row = c.execute("SELECT scores_json, total_score, updated_at FROM current_affection WHERE person_id=?", (PID,)).fetchone()
    sj = json.loads(row["scores_json"]) if row else None
    stage = c.execute("SELECT relationship_stage FROM persons WHERE id=?", (PID,)).fetchone()[0]
    maxev = c.execute("SELECT MAX(id) FROM affection_events").fetchone()[0]
    evcnt = c.execute("SELECT COUNT(*) FROM affection_events WHERE person_id=?", (PID,)).fetchone()[0]
    loy = c.execute("SELECT person_id, score, source, updated_at FROM loyalty WHERE person_id=?", (PID,)).fetchone()
    loyall = c.execute("SELECT COUNT(*) FROM loyalty").fetchone()[0]
    cm_egg = c.execute("SELECT COUNT(*) FROM chat_messages WHERE person_id=?", (PID,)).fetchone()[0]
    cm_all = c.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0]
    ca_all = c.execute("SELECT COUNT(*) FROM current_affection").fetchone()[0]
    con.close()
    print(f"\n== SNAPSHOT {tag} ==")
    print(f"  current_affection total={row['total_score']} updated_at={row['updated_at']} nkeys={len(sj)} has_loyalty={'loyalty' in sj} health={sj.get('health')}")
    print(f"  persons.relationship_stage={stage}")
    print(f"  affection_events max_id={maxev} egg_ev_rows={evcnt}")
    print(f"  loyalty egg=({loy['person_id']},{loy['score']},{loy['source']},{loy['updated_at']}) loyalty_total={loyall}")
    print(f"  chat_messages egg={cm_egg} total={cm_all} current_affection_total={ca_all}")
    return {"total": row["total_score"], "updated_at": row["updated_at"], "nkeys": len(sj),
            "has_loyalty": "loyalty" in sj, "health": sj.get("health"), "stage": stage,
            "maxev": maxev, "evcnt": evcnt, "loy": tuple(loy), "loyall": loyall,
            "cm_egg": cm_egg, "cm_all": cm_all, "ca_all": ca_all, "scores": sj}

pre = snap("BEFORE")

# ---- trigger the real engine ----
os.chdir(ROOT)
sys.path.insert(0, ROOT)
from models.database import Database
from services.affection_engine import AffectionEngine

db = Database("data/loveai.db")
eng = AffectionEngine(db)
res = eng.recalculate_from_history(PID)
print("\n== ENGINE RETURN ==")
print("  total_score =", res["total_score"], " stage =", res["stage"])
print("  analysis =", res["analysis"])
print("  scores (18 dims):")
for k, v in res["scores"].items():
    print(f"    {k:22s} {v:.2f}")

post = snap("AFTER")

print("\n== DIFF ==")
print(f"  total_score: {pre['total']} -> {post['total']}  (expect ~73.9)")
print(f"  stage:       {pre['stage']} -> {post['stage']}  (expect 7)")
print(f"  affection_events: max_id {pre['maxev']} -> {post['maxev']} (expect +1), egg rows {pre['evcnt']} -> {post['evcnt']}")
print(f"  loyalty egg unchanged: {pre['loy'] == post['loy']}  total loyalty rows {pre['loyall']} -> {post['loyall']}")
print(f"  chat_messages egg {pre['cm_egg']} -> {post['cm_egg']} (must stay 11608); total {pre['cm_all']} -> {post['cm_all']} (must stay 24489)")
print(f"  scores_json has_loyalty={post['has_loyalty']} health={post['health']} nkeys={post['nkeys']}")

# show the new recalc event row
con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
r = con.execute("SELECT * FROM affection_events WHERE person_id=? AND event_type='recalc' ORDER BY id DESC LIMIT 1", (PID,)).fetchone()
print("\n  NEW recalc event row:", dict(r) if r else None)
con.close()

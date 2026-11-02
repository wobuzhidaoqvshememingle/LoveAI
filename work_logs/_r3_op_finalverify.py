# -*- coding: utf-8 -*-
# Final verification after all R3 data ops.
import sqlite3, sys, io, hashlib, os, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"

con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
c = con.cursor()
def q1(s, p=None):
    return c.execute(s, p or {}).fetchone()[0]

print("integrity_check:", q1("PRAGMA integrity_check"))
print("deception_events total:", q1("SELECT COUNT(*) FROM deception_events"))
print("deception_events empty pid:", q1("SELECT COUNT(*) FROM deception_events WHERE person_id='' OR person_id IS NULL"))
print("current_affection rows:", q1("SELECT COUNT(*) FROM current_affection"))
print("current_affection rows still w/ loyalty key:",
      sum(1 for r in c.execute("SELECT scores_json FROM current_affection")
          if "loyalty" in json.loads(r["scores_json"])))
print("loyalty rows:", q1("SELECT COUNT(*) FROM loyalty"))
print("chat_messages total:", q1("SELECT COUNT(*) FROM chat_messages"))
print("chat_messages egg:", q1("SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd'"))
print("zombie persons left:", q1("SELECT COUNT(*) FROM persons WHERE id='wx_brandprivatemsg@hardcode'"))
er = c.execute("SELECT total_score, updated_at, scores_json FROM current_affection WHERE person_id='0d3d74cd'").fetchone()
sj = json.loads(er["scores_json"])
print(f"egg roll total={er['total_score']} updated_at={er['updated_at']} nkeys={len(sj)} health={sj.get('health')}")
print("egg roll persons.stage:", q1("SELECT relationship_stage FROM persons WHERE id='0d3d74cd'"))
print("recalc events:", q1("SELECT COUNT(*) FROM affection_events WHERE event_type='recalc' AND person_id='0d3d74cd'"))
r = c.execute("SELECT id,delta,total_before,total_after,stage_before,stage_after,reason FROM affection_events WHERE person_id='0d3d74cd' AND event_type='recalc' ORDER BY id DESC LIMIT 1").fetchone()
print("latest recalc:", dict(r))
loy = c.execute("SELECT score,source,updated_at FROM loyalty WHERE person_id='0d3d74cd'").fetchone()
print("egg loyalty row:", dict(loy))
con.close()

h = hashlib.sha256()
with open(DB, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
print("POST sha256 loveai.db:", h.hexdigest(), "size=", os.path.getsize(DB))

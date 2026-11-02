# -*- coding: utf-8 -*-
# R4 read-only verification: DB mode=ro + SHA256. NO writes.
import sqlite3, os, hashlib, json, io

ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
DB = os.path.join(ROOT, "data", "loveai.db")
out = io.StringIO()
def p(*a):
    s=" ".join(str(x) for x in a); print(s); out.write(s+"\n")
def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for c in iter(lambda: f.read(1<<20), b""): h.update(c)
    return h.hexdigest().upper()

# ---- DB ----
p("=== DB mode=ro ===", DB)
con=sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro", uri=True)
con.row_factory=sqlite3.Row
cur=con.cursor()
def q1(sql,a=()):
    cur.execute(sql,a); r=cur.fetchone(); return r[0] if r else None
def qall(sql,a=()):
    cur.execute(sql,a); return cur.fetchall()

p("integrity_check=", q1("PRAGMA integrity_check"))
tables=[r[0] for r in qall("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
p("TABLE_COUNT=", len(tables))
p("_startup_probe_exists=", "_startup_probe" in tables)

pid="0d3d74cd"
p("chat_messages_total=", q1("SELECT COUNT(*) FROM chat_messages"))
p("danju_msgs=", q1("SELECT COUNT(*) FROM chat_messages WHERE person_id=?",(pid,)))
p("danju_by_dir=", [dict(r) for r in qall("SELECT direction,COUNT(*) c FROM chat_messages WHERE person_id=? GROUP BY direction",(pid,))])
p("deception_empty_pid=", q1("SELECT COUNT(*) FROM deception_events WHERE person_id IS NULL OR person_id=''"))
p("loyalty_total=", q1("SELECT COUNT(*) FROM loyalty"))
p("danju_total_score=", q1("SELECT total_score FROM current_affection WHERE person_id=?",(pid,)))
p("ae_recalc_id62=", [dict(r) for r in qall("SELECT id,event_type,total_before,total_after,stage_before,stage_after FROM affection_events WHERE person_id=? AND event_type='recalc'",(pid,))])
# affection_stage_log
p("stage_log_danju=", [dict(r) for r in qall("SELECT id,person_id,stage_from,stage_to,score_at,changed_at FROM affection_stage_log WHERE person_id=? ORDER BY id",(pid,))])
p("stage_log_id13=", [dict(r) for r in qall("SELECT * FROM affection_stage_log WHERE id=13",)])
# persons fields non-empty
p("danju_occupation=", q1("SELECT occupation FROM persons WHERE id=?",(pid,)))
p("danju_birthday=", q1("SELECT birthday FROM persons WHERE id=?",(pid,)))
p("danju_user_birthday=", q1("SELECT user_birthday FROM persons WHERE id=?",(pid,)))
con.close()

# ---- SHA256 changed files ----
p("\n=== R4 changed files ===")
changed={
 "services/financial_analyzer.py": "0AA4B2137B0BF502E56B41853CAC6E0DA2088A40FDF9E3CB09E10218CEFFD94D",
 "services/chat_importer.py": "F8B017B790B0DEE60E9A5E71BA4F50B95BE16882175C15142BE2B223911F6901",
 "services/mood_service.py": "720F8D185DCE6F135565F6401A9098D5C1F950FF6D1FFFFE23AEBEF48F9C3082",
 "services/affection_engine.py": "9A529EFB1FE107B59CA3CB38B5E20A1237F5B4DA5048E99BABBB445C66F324AE",
 "data/loveai.db": "8F998215D0E9EB53FA321D5031B7EE8CE44061DBE6339A735B19E998BD35747C",
 "data/persons/0d3d74cd/persona_extraction_full.json": "454F0AA57D74E591E774F0F488D3C7442AAE76019ADF3B44EAEC0DD3FC4698B9",
}
for rel,exp in changed.items():
    fp=os.path.join(ROOT, rel.replace("/",os.sep))
    if not os.path.exists(fp):
        p(f"CHANGED_MISSING {rel}"); continue
    got=sha256(fp)
    p(f"CHANGED {rel}: MATCH={got==exp} got={got}")

# ---- .bak pre-fix ----
p("\n=== R4 .bak pre-fix ===")
baks={
 "services/financial_analyzer.py.bak_20261103_r4_llm_schema":"D77A6E52A5AD471B3D7BC28897BDE7435764DE4D168837D1C1BC3440594CD50A",
 "services/chat_importer.py.bak_20261103_r4_family_chain":"9C80645E5E49912EB34CCD246312011C3D9E7AA2B6C48192E7E9A800B4A2186B",
 "services/mood_service.py.bak_20261103_r4_mood":"39922BCD1CF6B75836C865E17592C27816306260B351DF5903F09333309867E2",
 "services/affection_engine.py.bak_20261103_r4_audit":"73B49A217483A7268250249F9745D673D003AE8FC30B68FD0625D357EB88DB7D",
}
for rel,exp in baks.items():
    fp=os.path.join(ROOT, rel.replace("/",os.sep))
    if not os.path.exists(fp):
        p(f"BAK_MISSING {rel}"); continue
    got=sha256(fp)
    p(f"BAK {rel}: MATCH={got==exp} got={got}")

# ---- R1/R2/R3 frozen regression (must be UNCHANGED) ----
p("\n=== R1/R2/R3 frozen regression (prefix) ===")
reg={
 "app/application.py":"6CE22F7D",
 "app/widgets/settings_dialog.py":"530F3D4C",
 "app/service_facade.py":"453E6D00",
 "services/game_system.py":"CD02A9F7",
 "services/dual_track.py":"5C1651DB",
 "services/chat_retention.py":"1D786B1F",
 "services/deception_detector.py":"1747586C",
 "models/database.py":"5BA75580",
 "services/persona_analyzer.py":"408F4DE0",
}
for rel,pre in reg.items():
    fp=os.path.join(ROOT, rel.replace("/",os.sep))
    if not os.path.exists(fp):
        p(f"REG_MISSING {rel}"); continue
    got=sha256(fp)
    p(f"REG {rel}: PREFIX_MATCH={got.startswith(pre)} got={got}")

with open(os.path.join(ROOT,"work_logs","_r4_verify_out.txt"),"w",encoding="utf-8") as f:
    f.write(out.getvalue())
print("\nWROTE _r4_verify_out.txt")

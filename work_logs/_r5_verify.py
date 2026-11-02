# -*- coding: utf-8 -*-
# R5 read-only: DB mode=ro + SHA256. NO writes.
import sqlite3, os, hashlib, json, io
ROOT=r"F:\LoveAI_Portable\LoveAI-v2"; DB=os.path.join(ROOT,"data","loveai.db")
out=io.StringIO()
def p(*a):
    s=" ".join(str(x) for x in a); print(s); out.write(s+"\n")
def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for c in iter(lambda:f.read(1<<20),b""): h.update(c)
    return h.hexdigest().upper()

# ---- DB ----
p("=== DB mode=ro ===")
con=sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro",uri=True); con.row_factory=sqlite3.Row
cur=con.cursor()
def q1(sql,a=()):
    cur.execute(sql,a); r=cur.fetchone(); return r[0] if r else None
def qall(sql,a=()):
    cur.execute(sql,a); return [dict(r) for r in cur.fetchall()]
pid="0d3d74cd"
p("integrity=",q1("PRAGMA integrity_check"))
p("table_count=",q1("SELECT COUNT(*) FROM sqlite_master WHERE type='table'"))
p("chat_messages=",q1("SELECT COUNT(*) FROM chat_messages"))
p("danju_msgs=",q1("SELECT COUNT(*) FROM chat_messages WHERE person_id=?",(pid,)))
p("danju_total=",q1("SELECT total_score FROM current_affection WHERE person_id=?",(pid,)))
p("deception_empty=",q1("SELECT COUNT(*) FROM deception_events WHERE person_id IS NULL OR person_id=''"))
p("loyalty=",q1("SELECT COUNT(*) FROM loyalty"))
p("ae_interaction_writeback_count=",q1("SELECT COUNT(*) FROM affection_events WHERE event_type='interaction_writeback'"))
p("ae_interaction_writeback_sample=",qall("SELECT id,person_id,event_type,total_before,total_after,stage_before,stage_after,substr(reason,1,40) rs FROM affection_events WHERE event_type='interaction_writeback' ORDER BY id LIMIT 5"))
p("stage_log_rows=",qall("SELECT id,person_id,stage_from,stage_to,score_at FROM affection_stage_log ORDER BY id"))
p("stage_log_index=",qall("PRAGMA index_list(affection_stage_log)"))
p("snapshot_danju=",qall("SELECT person_id,date,total_score FROM affection_snapshots WHERE person_id=? ORDER BY date",(pid,)))
p("fr_limit_le0=",q1("SELECT COUNT(*) FROM financial_reports WHERE suggested_amount_limit<=0"))
p("fr_level_dist=",qall("SELECT consumption_level,COUNT(*) c FROM financial_reports GROUP BY consumption_level"))
bad=["4308df538e92","wx_YONG692282836","wx_Lee512769","wx_nimapi766492069"]
for b in bad:
    row=qall("SELECT person_id,consumption_level,suggested_amount_limit FROM financial_reports WHERE person_id LIKE ? ORDER BY created_at DESC,id DESC LIMIT 1",(b+"%",))
    p(f"fr_bad_{b}=",row)
con.close()

# ---- SHA256 changed ----
p("\n=== R5 changed files ===")
changed={
 "services/game_system.py":"01C79B420DB4839E6374EE1D7FC1CFB6A94651F4C2C90382B04D7F5AC179FF20",
 "services/affection_engine.py":"9A1EF1A4FE9809F8F119565D3F56E07B4BCE08FE6E198664725CC76BBFBEFD01",
 "services/loveai_gpt/python/ocr_franken.py":"1E74CD672E5B23A5F229D66D3E993F361106D4B45DDBB3DE11FC0D5550C2B5D7",
 "app/widgets/onboarding.py":"7C331B8103A978CD205AB654C5753197E07333BAF4324BFC78A620BB989829FE",
 "app/widgets/main_window.py":"9C8501CA06B9FE932B59B20A10DA4DBD93A53E257D79E4F72121B76F0C2A93D1",
 "gateway/app/providers/registry.py":"2D1EAED8567B39204C97572AFA6564C355E99CC6B4158666BAF56431FA0849C9",
 "tests/test_financial_analyzer.py":"02F53C57E6DDB4ECA81A291B4FC5CAC05F9B9A0EFFF46755F54052D5424A713E",
 "data/loveai.db":"52DD2006721448C7E2B068FBF7DDB968B2AD051A3434A469FAC9F0C70B2AFFD0",
 "docs/功能需求文档.md":"22F4598B5BD41A4132C093026704C001BC8EE058EA6F1FB8EE7E9D0B5F7BFD79",
}
for rel,exp in changed.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"CHANGED_MISSING {rel}"); continue
    got=sha256(fp); p(f"CHG {rel}: MATCH={got==exp} got={got}")
nt=os.path.join(ROOT,"tests","test_chat_importer_occupation.py")
p("NEW test_chat_importer_occupation.py exists=", os.path.exists(nt), "sha=", sha256(nt) if os.path.exists(nt) else "NA")
cs=os.path.join(ROOT,"services","config_service.py")
p("config_service.py sha (expect E4800B03...):", sha256(cs))

# ---- .bak ----
p("\n=== R5 .bak pre-fix ===")
baks={
 "services/game_system.py.bak_20261103_r5_audit_row":"CD02A9F7FA29603A4EEB0FC4812F8D827121CF42E3577684263B12EB62C52020",
 "services/affection_engine.py.bak_20261103_r5_stage_unq":"9A529EFB1FE107B59CA3CB38B5E20A1237F5B4DA5048E99BABBB445C66F324AE",
 "services/loveai_gpt/python/ocr_franken.py.bak_20261103_r5_focr":"A1A6ACA3CCA0875CB61536F2AEB0E39C0823BC3F4EE97A98A20A8E241F7575A3",
 "app/widgets/onboarding.py.bak_20261103_r5_onboarding":"9D81CB0B733662BD6E4B931E6041F701EC32FE2E93BC47AC5ED09580B8A068B4",
 "app/widgets/main_window.py.bak_20261103_r5_onboarding":"5D75CC769BADAE63E7A15CCC10176D13B3E0627E72CA00486FDC8AC31D755D5A",
 "gateway/app/providers/registry.py.bak_20261103_r5_registry":"EBADB8B693BE024B8102B0EAABB287C2E1A6D817DDECE4D8943F9DA81F9B0702",
 "docs/功能需求文档.md.bak_20261103_r5_registry":"E4B7F6D4EE18C3F86505F1A420F0249AEB8436104D10DC370936ACF45CBE941D",
}
for rel,exp in baks.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"BAK_MISSING {rel}"); continue
    got=sha256(fp); p(f"BAK {rel}: MATCH={got==exp} got={got}")
for bn in ["docs/功能需求文档.md.bak_20261103_r5_doc","docs/功能需求文档.md.bak_20261103_r5_registry"]:
    fp=os.path.join(ROOT,bn.replace("/",os.sep)); p(f"docbak exists {bn}=", os.path.exists(fp))

# ---- frozen regression ----
p("\n=== frozen regression prefix ===")
reg={
 "app/application.py":"6CE22F7D",
 "app/widgets/settings_dialog.py":"530F3D4C",
 "app/service_facade.py":"453E6D00",
 "services/dual_track.py":"5C1651DB",
 "services/chat_retention.py":"1D786B1F",
 "services/deception_detector.py":"1747586C",
 "models/database.py":"5BA75580",
 "services/persona_analyzer.py":"408F4DE0",
 "services/chat_importer.py":"F8B017B7",
 "services/financial_analyzer.py":"0AA4B213",
}
for rel,pre in reg.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"REG_MISSING {rel}"); continue
    got=sha256(fp); p(f"REG {rel}: PREFIX_MATCH={got.startswith(pre)} got={got}")

with open(os.path.join(ROOT,"work_logs","_r5_verify_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("\nWROTE _r5_verify_out.txt")

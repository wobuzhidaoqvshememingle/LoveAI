# -*- coding: utf-8 -*-
# R7 read-only: DB mode=ro + SHA256 + config four-key. NO writes.
import sqlite3, os, hashlib, json, io
ROOT=r"F:\LoveAI_Portable\LoveAI-v2"; DB=os.path.join(ROOT,"data","loveai.db")
out=io.StringIO()
def p(*a):
    s=" ".join(str(x) for x in a); print(s); out.write(s+"\n")
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for c in iter(lambda:f.read(1<<20),b""): h.update(c)
    return h.hexdigest().upper()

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
p("loyalty=",q1("SELECT COUNT(*) FROM loyalty"))
p("nontext_annotations_total=",q1("SELECT COUNT(*) FROM nontext_annotations"))
p("nontext_orphan=",q1("SELECT COUNT(*) FROM nontext_annotations WHERE chat_message_id NOT IN (SELECT id FROM chat_messages)"))
p("deception_empty=",q1("SELECT COUNT(*) FROM deception_events WHERE person_id IS NULL OR person_id=''"))
p("ae_interaction_writeback=",q1("SELECT COUNT(*) FROM affection_events WHERE event_type='interaction_writeback'"))
p("ae_recalc62=",qall("SELECT id,event_type,total_before,total_after FROM affection_events WHERE person_id=? AND event_type='recalc'",(pid,)))
p("stage_log=",qall("SELECT id,person_id,stage_from,stage_to,score_at FROM affection_stage_log ORDER BY id"))
p("stage_log_idx=",qall("PRAGMA index_list(affection_stage_log)"))
snaps=qall("SELECT id,person_id,date,total_score,scores_json FROM affection_snapshots ORDER BY id")
badkeys=[(s["id"],len(json.loads(s["scores_json"]))) for s in snaps if len(json.loads(s["scores_json"]))!=19 or "health" not in json.loads(s["scores_json"])]
p("snapshot_rows=",len(snaps),"non_19key_rows=",badkeys)
p("snapshot_danju=",[(s["id"],s["date"],s["total_score"]) for s in snaps if s["person_id"]==pid])
p("fr_limit_le0=",q1("SELECT COUNT(*) FROM financial_reports WHERE suggested_amount_limit<=0"))
p("danju_occ=",q1("SELECT occupation FROM persons WHERE id=?",(pid,)))
p("danju_bday=",q1("SELECT birthday FROM persons WHERE id=?",(pid,)))
p("danju_ubday=",q1("SELECT user_birthday FROM persons WHERE id=?",(pid,)))
con.close()

p("\n=== R7 changed files (post) ===")
post={
 "services/game_system.py":"6B3DDD2107AF35988302E32417ADCC1D0BFB29F8A3BE30E7598D73081501D826",
 "app/widgets/main_window.py":"AF786584A593CB24C7B94D92C14DB13988E1EF183C7D939B7D9CB8F5D82217F3",
 "app/service_facade.py":"1A0DC824E55CA41DCB305014ECE8B4D681DE3AF39BE5639FD3F783986A11146D",
 "app/tray.py":"3972E7894A748DD0F1CDCC1AC7FABE53A64B6EE3D53D65E86E3517F85A1E6852",
 "app/widgets/settings_dialog.py":"3E5610D12A11427A11541D566571BC803A477E61D00EAA3D95E268E0AD5A7EF3",
 "data/loveai.db":"44414FF5D17675A5A25BBEA0EEB444BE42D75C2D3DCC5F58D155E79D221D3038",
 "services/script_library.py":"8675403C123D50C607AF087B3754364073C6E35B99C82E4C91D413870EDF8EF1",
 "services/next_step_predictor.py":"7655045CEEACEE2C507B8D549763996C8B73439F5501105AEA5B144E0D7D5F9D",
 "services/calibration_runner.py":"2CA2D212960295409592BFB41B2013E2874BEE13CB4AEBBA56124A30932E2E26",
 "services/chat_assist.py":"62AB79ACEF5C7B4135493DAD21A0C0F67DC659397CB57CB0DB206902824DB532",
 "services/user_ability.py":"019512FE1028A0013F405E7F9CF42B4100672F80958F64B280189634E31C7780",
 "services/cold_start.py":"EC659DF5C8B46945378C9E512E3C31481B8C040DD904BF5CFE6C9731D1D8ABFB",
 "desktop-pet-electron/renderer/js/app.js":"953562A39B8F44F5A234BF83F28B4251DA6BD0E7AAB0F514D3E397517CAEB30C",
 "tests/test_r7_g6a_frontend_features.py":"5AA63770947420E25FE088F8F0A648FE515060F66788E8133C9EEE3EF868EA16",
 "tests/test_script_library.py":"AE2EA6C40C2CBED9944DD0C2E558E72273FA140F285AC1C9ADC4FC65D7D85EA4",
 "services/r7_safety_privacy.py":"37986E76C49FCDA91FED5F8AF76634B9EAB852FDBBEFF7D90A8146E391400DBD",
 "tests/test_r7_safety_privacy.py":"1C61CD3078512136319BB40A362FD1672D26845545DB6E14FD516D641ABBDB93",
 "services/free_model_router.py":"9D873204986EDEEDA075370E9B1DD221E02C0CEB0EDE133C331E0E1CACFC0207",
 "services/evidence_engine/engine.py":"2E4A5AA5D625C21D71123D3277F34EF7D395BF6D42440AFFEF2BD5BDE787FF50",
 "services/bridges/events.py":"C2CED2A4DE496DD80A30F00DA3559072CE96E9F1FD7477B0049E78057C702DF7",
 "services/bridges/__init__.py":"CC80666BCC88293F5630E97819109668BF22948FF7BA307AD97DD79FE5D4A083",
 "services/bridges/gateway_route_bridge.py":"9C3A98FFC30D199B63EE29DD3DD16626E9DC4272AB675700B4D2C20E0657FB56",
 "services/bridges/psy_risk_bridge.py":"B1B1B3908A3E29735A4A6C5E6CD777A742712C6DA5FF525AF183D6CCBA32721C",
 "services/deception_detector.py":"DC226734CFEE5B938CA81579327434B5D4C1C47CC16BBA80510613B4CB6FFBE2",
 "scripts/_free_pool_snapshot.py":"34FC37CF0111CB8E77DA740426A08C4D53393F1DCAD96C1EA56409DF91CF0600",
 "scripts/_inspect_state_db.py":"437AFF603A00B906154E505EFC105936037030C3E50F0EC3BDBCF999A1E58E45",
 "scripts/_wire_openrouter.py":"E128C560B825E41DAC9F5A0BA64D9B6601D3169EA41E95C3599E9CA185014D9B",
 "scripts/check_c1c18_status.py":"69F4B2C53E3EF2F8108928D64E0A51138F9BAEEB25D76CA2CA551FC19DBD3B02",
 "scripts/clean_training_data.py":"50C44CA9A9C75174E78EB734718BF5EE99582B029690217914C23BFA6C387803",
 "scripts/cybergf_sd_batch_gen.py":"9DC7BE189710E658FEC2FF83022F0C4A97802EE873F58EBD02278ADCB59D8FBF",
 "scripts/migrate_xml_garbage_20261102.py":"319A1192B9D1F629F3143F341419D1B89C97569F1CEAD8EAB9B46E1DFE6287A8",
 "scripts/smoke_five_modules.py":"CD1723C0720753550E549F7059F068812EB51C0E3EE8B86DADA5AADEF06E85CF",
 "scripts/verify_night_shift.py":"55620567F9744B75D01FC07D278F0210E5FC6A0586224FCA022EA81D7231239D",
 "scripts/write_bugfix_report.py":"26A89C092DFDCE53322FB78DEDA186CB9C60C9B309C0A60B2E737FC837A2B55F",
}
for rel,exp in post.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"MISSING {rel}"); continue
    g=sha(fp); p(f"POST {rel}: MATCH={g==exp}")
p("POST chat_importer(prefix18FBBD1A)=", sha(os.path.join(ROOT,"services","chat_importer.py")))
p("POST affection_engine(G7,no md)=", sha(os.path.join(ROOT,"services","affection_engine.py")))

p("\n=== R7 .bak pre-fix ===")
baks={
 "services/game_system.py.bak_20261103_r7_stage":"4FB4B172F2A10ECB7E504792B96EACEC6C45279D73F03C9420D1831B97D0AF2A",
 "app/widgets/main_window.py.bak_20261103_r7_stageui":"9C8501CA06B9FE932B59B20A10DA4DBD93A53E257D79E4F72121B76F0C2A93D1",
 "app/service_facade.py.bak_20261103_r7_loysrc":"453E6D00784668B5701514B33AECBAB27BAB794E9277450B8C196FA2AFAA0124",
 "app/widgets/settings_dialog.py.bak_20261103_r7":"530F3D4C63CD0152A68208F323CDDF0517DD19440735A46C6883459D950820A3",
 "app/tray.py.bak_20261103_r7":"46FF90FD7D590DAFE8E4D571033849C234BA67C3E689C1011382CFCA2EAA46EA",
 "data/loveai.db.bak_20261103_r7_nontext":"CA3BC3D7C3F8B161A95D32AFC1105FA28FC304DE3D97C606176C2B6D632B4917",
 "services/free_model_router.py.bak_20261103_r7":"CBED6BA635F5FB389EFA90E657112A472F34DD81AC67C4DD6C0587311CF62817",
 "services/evidence_engine/engine.py.bak_20261103_r7":"19317D368574E4691BA2022C34DE1CA87980143C301CAF8807241492CC8D286F",
 "services/bridges/events.py.bak_20261103_r7":"9DBB9A568962DD6BBF3149E3D2CDFF19CF9DE1132A4B380B2D75351E962C1CA4",
 "services/bridges/__init__.py.bak_20261103_r7":"B6BD8311996A005775504EE3B8A71665A0EC35993D304E841BFAD91C0F0F5C0D",
 "services/deception_detector.py.bak_20261103_r7":"1747586CA31F9ED0FB4EA3D063DF521E6FDD2D4D1F49BA80D203DC708A286E9D",
}
for rel,exp in baks.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"BAK_MISSING {rel}"); continue
    p(f"BAK {rel}: MATCH={sha(fp)==exp}")

p("\n=== frozen R1-R6 (untouched by R7) ===")
frozen={
 "app/application.py":"6CE22F7D","services/dual_track.py":"5C1651DB","models/database.py":"5BA75580",
 "services/financial_analyzer.py":"0AA4B213","services/persona_analyzer.py":"39E22C5B",
 "services/loveai_gpt/python/ocr_franken.py":"F62E2B2F","services/data_pool.py":"AA2739A2",
 "app/widgets/wechat_preview_panel.py":"181AB525","services/chat_retention.py":"CEBAB776",
 "gateway/app/providers/registry.py":"1223F25E","services/scam_patterns.py":"6E35D568",
}
for rel,pre in frozen.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"FROZEN_MISSING {rel}"); continue
    g=sha(fp); p(f"FROZEN {rel}: {g[:8]==pre} ({g[:8]})")

p("\n=== config four-key ===")
def lj(rel):
    with open(os.path.join(ROOT,rel.replace("/",os.sep)),encoding="utf-8") as f: return json.load(f)
def ks(c): return {"first_run":c.get("app",{}).get("first_run"),"onb":c.get("onboarding_done"),"mon":c.get("wechat",{}).get("monitor_enabled"),"vis":c.get("wechat",{}).get("vision_monitor_enabled")}
r=lj("config.json"); d=lj("data/config.json")
p("ROOT=",ks(r),"DATA=",ks(d),"equal=",ks(r)==ks(d))

with open(os.path.join(ROOT,"work_logs","_r7_verify_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("WROTE")

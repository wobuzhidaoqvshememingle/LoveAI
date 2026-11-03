# -*- coding: utf-8 -*-
# R6 read-only: DB mode=ro + SHA256 + config four-key consistency. NO writes.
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
p("ae_recalc_id62=",qall("SELECT id,event_type,total_before,total_after FROM affection_events WHERE person_id=? AND event_type='recalc'",(pid,)))
p("ae_interaction_writeback_count=",q1("SELECT COUNT(*) FROM affection_events WHERE event_type='interaction_writeback'"))
p("ae_event_type_dist=",qall("SELECT event_type,COUNT(*) n FROM affection_events GROUP BY event_type"))
p("stage_log_rows=",qall("SELECT id,person_id,stage_from,stage_to,score_at FROM affection_stage_log ORDER BY id"))
p("stage_log_index=",qall("PRAGMA index_list(affection_stage_log)"))
p("snapshot_danju=",qall("SELECT person_id,date,total_score FROM affection_snapshots WHERE person_id=? ORDER BY date",(pid,)))
sn=qall("SELECT scores_json FROM affection_snapshots WHERE person_id=? ORDER BY date DESC LIMIT 1",(pid,))
if sn:
    sj=json.loads(sn[0]["scores_json"]); p("snapshot_danju_keys=",sorted(sj.keys()),"has_loyalty=","loyalty" in sj,"has_health=","health" in sj,"n=",len(sj))
p("fr_limit_le0=",q1("SELECT COUNT(*) FROM financial_reports WHERE suggested_amount_limit<=0"))
for rid in (63,65):
    r=qall("SELECT id,stress_index,report_json FROM financial_reports WHERE id=?",(rid,))
    if r:
        rj=json.loads(r[0]["report_json"]); p(f"fr_id{rid}_stress_col=",r[0]["stress_index"],"json=",rj.get("stress_index"),"match=",r[0]["stress_index"]==rj.get("stress_index"))
bad_sum=q1("SELECT COUNT(*) FROM financial_reports WHERE json_extract(report_json,'$.summary') IS NOT NULL AND typeof(json_extract(report_json,'$.summary'))!='text'")
p("fr_summary_nonstring=",bad_sum)
for rid in (6,61):
    r=qall("SELECT id,report_json FROM financial_reports WHERE id=?",(rid,))
    if r: p(f"fr_id{rid}_summary=",json.loads(r[0]['report_json']).get('summary'))
for b in ["4308df538e92","wx_YONG692282836","wx_Lee512769","wx_nimapi766492069"]:
    r=qall("SELECT person_id,suggested_amount_limit l FROM financial_reports WHERE person_id LIKE ? ORDER BY created_at DESC,id DESC LIMIT 1",("%"+b+"%",))
    p(f"fr_bad_{b}_limit>0=", (r[0]['l']>0) if r else "NA", r[0] if r else "")
p("danju_occ=",q1("SELECT occupation FROM persons WHERE id=?",(pid,)))
p("danju_bday=",q1("SELECT birthday FROM persons WHERE id=?",(pid,)))
p("danju_ubday=",q1("SELECT user_birthday FROM persons WHERE id=?",(pid,)))
con.close()

# ---- SHA256 changed ----
p("\n=== R6 changed files ===")
changed={
 "services/persona_analyzer.py":"39E22C5BCF875A9843867C2EA103A8D36A8F94459AC4F7AB74010BF571D29594",
 "services/affection_engine.py":"F7BF33643379AAB1DB7E360F993056050CD0A55D309A66EF70D9FB071E784B76",
 "services/game_system.py":"4FB4B172F2A10ECB7E504792B96EACEC6C45279D73F03C9420D1831B97D0AF2A",
 "services/loveai_gpt/python/ocr_franken.py":"F62E2B2F2A488A4C08A8944540980F001C75BF011E941E45D8A0DAF1B82104AA",
 "services/data_pool.py":"AA2739A28394A92CDD3A210A6BA129303345E38247D9B40BC113EBA83192F4E8",
 "app/widgets/wechat_preview_panel.py":"181AB5259D541C174F7F3E67B85741676BFDF64E7B670BD2BF8E8AFF43FACEF5",
 "services/chat_retention.py":"CEBAB7766C9C8A372995DF2E68D4A4F8A2FA209D6A8B1193C1AC0DC127BC3F5F",
 "gateway/app/providers/registry.py":"1223F25E087A3B1D5E99C57B2FB3A2D9AB9D3ABA4F9ACDDFED47F2FA9F328AB9",
 "services/scam_patterns.py":"6E35D5680E343B021EC06300A58B74DAA643514792CFCF7D826B5E61EDE1ADEE",
 "data/loveai.db":"CA3BC3D7C3F8B161A95D32AFC1105FA28FC304DE3D97C606176C2B6D632B4917",
 "config.json":"5CF854F19EE111F65BF1BFE391B25FFBE39F53D3FD8872BCAF276DF81C36DD29",
}
for rel,exp in changed.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"CHANGED_MISSING {rel}"); continue
    got=sha256(fp); p(f"CHG {rel}: MATCH={got==exp} got={got}")

# ---- .bak ----
p("\n=== R6 .bak pre-fix ===")
baks={
 "services/persona_analyzer.py.bak_20261103_r6_persona":"408F4DE0C62B15B373A2AB4FA56C78CDEF38DE9BF585077C88C2BE9764B2AB6B",
 "services/affection_engine.py.bak_20261103_r6_snapshot":"9A1EF1A4FE9809F8F119565D3F56E07B4BCE08FE6E198664725CC76BBFBEFD01",
 "services/game_system.py.bak_20261103_r6_dualscoring":"01C79B420DB4839E6374EE1D7FC1CFB6A94651F4C2C90382B04D7F5AC179FF20",
 "services/loveai_gpt/python/ocr_franken.py.bak_20261103_r6_focr_env":"8C972CE472AB6BB7DA491FA0BF823176DF7F3475718669FB6E45310D02108FC5",
 "services/loveai_gpt/python/ocr_franken.py.bak_20261103_r6_focr":"1E74CD672E5B23A5F229D66D3E993F361106D4B45DDBB3DE11FC0D5550C2B5D7",
 "services/data_pool.py.bak_20261103_r6_datapool":"281BF20A3374274B3E4A19565AF55A61149C25D06570D4A040D7978D6953C075",
 "app/widgets/wechat_preview_panel.py.bak_20261103_r6_wxpreview":"04936E4B014AF79590B8072C768359EEDDE3AB2567A7371DA67C9D2690E02369",
 "services/chat_retention.py.bak_20261103_r6_retention":"1D786B1F1980C7193BE111D4E89FD75486070EA88BDA7B6F49106FADE71001E6",
 "gateway/app/providers/registry.py.bak_20261103_r6_registry":"2D1EAED8567B39204C97572AFA6564C355E99CC6B4158666BAF56431FA0849C9",
 "services/scam_patterns.py.bak_20261103_r6_scam":"E6A740C63C6E0C1A43D943E0EECBBD6B5BC89EEC53A3553AF15BB516D31518FC",
 "config.json.bak_20261103_r6_root":"6E1454AE2CA3398A1C7164C15B48CF1FF695045FC1F8BB6D7995C30E0F976341",
 "data/loveai.db.bak_20261103_r6_financial_residual":"52DD2006721448C7E2B068FBF7DDB968B2AD051A3434A469FAC9F0C70B2AFFD0",
}
for rel,exp in baks.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"BAK_MISSING {rel}"); continue
    got=sha256(fp); p(f"BAK {rel}: MATCH={got==exp} got={got}")

# ---- frozen regression ----
p("\n=== frozen regression prefix ===")
reg={
 "app/application.py":"6CE22F7D",
 "app/widgets/settings_dialog.py":"530F3D4C",
 "app/service_facade.py":"453E6D00",
 "services/dual_track.py":"5C1651DB",
 "services/deception_detector.py":"1747586C",
 "models/database.py":"5BA75580",
 "services/chat_importer.py":"F8B017B7",
 "services/financial_analyzer.py":"0AA4B213",
}
for rel,pre in reg.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"REG_MISSING {rel}"); continue
    got=sha256(fp); p(f"REG {rel}: PREFIX_MATCH={got.startswith(pre)} got={got}")

# ---- config four-key consistency ----
p("\n=== config four-key consistency ===")
def loadj(rel):
    with open(os.path.join(ROOT,rel.replace("/",os.sep)),encoding="utf-8") as f: return json.load(f)
def keyset(cfg):
    return {
        "app.first_run": cfg.get("app",{}).get("first_run"),
        "onboarding_done": cfg.get("onboarding_done"),
        "wechat.monitor_enabled": cfg.get("wechat",{}).get("monitor_enabled"),
        "wechat.vision_monitor_enabled": cfg.get("wechat",{}).get("vision_monitor_enabled"),
    }
root=loadj("config.json"); data=loadj("data/config.json")
p("ROOT=",keyset(root)); p("DATA=",keyset(data))
p("four_keys_equal=", keyset(root)==keyset(data))
p("all_consistent=", keyset(root)=={"app.first_run":False,"onboarding_done":True,"wechat.monitor_enabled":False,"wechat.vision_monitor_enabled":False})

with open(os.path.join(ROOT,"work_logs","_r6_verify_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("\nWROTE _r6_verify_out.txt")

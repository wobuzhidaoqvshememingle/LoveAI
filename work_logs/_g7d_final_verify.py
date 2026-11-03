# -*- coding: utf-8 -*-
# G7d final read-only verify
import sqlite3, os, hashlib, io, glob, datetime
ROOT=r"F:\LoveAI_Portable\LoveAI-v2"; DB=os.path.join(ROOT,"data","loveai.db")
out=io.StringIO()
def p(*a):
    s=" ".join(str(x) for x in a); print(s); out.write(s+"\n")
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for c in iter(lambda:f.read(1<<20),b""): h.update(c)
    return h.hexdigest().upper()

p("=== G7d final post hashes (prefix) ===")
expect={
 "services/affection_engine.py":"08A1",
 "services/game_system.py":"C27A88",
 "services/background_scheduler.py":"E6A7C1",
 "services/analysis_orchestrator.py":"9EAF8821",
 "services/llm_gateway.py":"64B78CCF",
 "services/hf_ssh_channel.py":"FF008DDA",
 "services/nontext_processing.py":"98DA71D4",
 "services/persona_analyzer.py":"47DFBEE5",
 "services/portrait_service.py":"D49DDAAC",
 "app/service_facade.py":"8A7704F1",
 "services/boost_glide_planner.py":"70BAADFA",
 "services/free_model_router.py":"E8C83A3F",
}
for rel,pre in expect.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"MISSING {rel}"); continue
    g=sha(fp); p(f"{rel}: pre{g.startswith(pre)}  {g[:12]}…{g[-6:]}")

p("\n=== DB mode=ro ===")
con=sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro",uri=True); con.row_factory=sqlite3.Row; cur=con.cursor()
def q1(s,a=()):
    cur.execute(s,a); r=cur.fetchone(); return r[0] if r else None
pid="0d3d74cd"
p("integrity=",q1("PRAGMA integrity_check"))
p("chat_messages=",q1("SELECT COUNT(*) FROM chat_messages"))
p("danju=",q1("SELECT COUNT(*) FROM chat_messages WHERE person_id=?",(pid,)))
p("danju_total=",q1("SELECT total_score FROM current_affection WHERE person_id=?",(pid,)))
p("loyalty=",q1("SELECT COUNT(*) FROM loyalty"))
p("nontext_total=",q1("SELECT COUNT(*) FROM nontext_annotations"))
p("nontext_asr_count=",q1("SELECT COUNT(*) FROM nontext_annotations WHERE source='asr'"))
p("nontext_orphan=",q1("SELECT COUNT(*) FROM nontext_annotations WHERE chat_message_id NOT IN (SELECT id FROM chat_messages)"))
cur.execute("SELECT id,source,label,substr(text_content,1,30) tc FROM nontext_annotations WHERE source='asr' LIMIT 3")
for r in cur.fetchall(): p("  asr_sample=",dict(r))
con.close()

p("\n=== frozen wechat x17 mtime ===")
wx=glob.glob(os.path.join(ROOT,"services","wechat_*.py"))
p("wechat count=",len(wx)," modified_after_11:30=", [os.path.basename(f) for f in wx if datetime.datetime.fromtimestamp(os.path.getmtime(f))>datetime.datetime(2026,11,3,11,30)])
p("knowledge exists=",os.path.isdir(os.path.join(ROOT,"knowledge")))

with open(os.path.join(ROOT,"work_logs","_g7d_final_verify_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("WROTE")

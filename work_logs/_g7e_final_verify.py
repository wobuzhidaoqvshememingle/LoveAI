# -*- coding: utf-8 -*-
# G7e FINAL (12-fix) read-only verify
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
def h(rel,pre=None,suf=None):
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"MISSING {rel}"); return
    g=sha(fp); ok=(g.startswith(pre) if pre else True) and (g.endswith(suf) if suf else True)
    p(f"{'OK ' if ok else 'FAIL'} {rel}: {g[:12]}…{g[-6:]}")

p("=== G7e final (12-fix) post hashes ===")
h("services/free_model_router.py","BC15C5C1")
h("services/hf_ssh_channel.py","54A60A93")
h("app/application.py","C319","DCAAE")
h("services/emotion_analyzer.py","BE26","03ADB")
h("services/affection_engine_v4.py","F376","161A")
h("gateway/app/main.py","574CD4CD","EFE2")
h("gateway/app/providers/registry.py","443DACFB","598")
h("services/ocr_auto_router.py","D3A88E0C","630")
h("app/service_facade.py","6CB880E1","26A")
h("services/loveai_gpt/pipelines/daily_retrain_workflow.json","DA933879","AD2")
h("gateway/app/routes/admin.py","1BA926BC","1B63C")
h("gateway/app/core/key_router.py","43153BCA","030EB")
h("services/analysis_orchestrator.py","A2F2C506")
h("services/self_review_loop.py","E70216D8")

p("\n=== DB mode=ro ===")
con=sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro",uri=True); con.row_factory=sqlite3.Row; cur=con.cursor()
def q1(s,a=()):
    try:
        cur.execute(s,a); r=cur.fetchone(); return r[0] if r else None
    except Exception as e: return f"ERR:{e}"
pid="0d3d74cd"
p("integrity=",q1("PRAGMA integrity_check"))
p("chat_messages=",q1("SELECT COUNT(*) FROM chat_messages"))
p("danju=",q1("SELECT COUNT(*) FROM chat_messages WHERE person_id=?",(pid,)))
p("danju_total=",q1("SELECT total_score FROM current_affection WHERE person_id=?",(pid,)))
p("loyalty=",q1("SELECT COUNT(*) FROM loyalty"))
p("nontext_total=",q1("SELECT COUNT(*) FROM nontext_annotations"))
p("nontext_orphan=",q1("SELECT COUNT(*) FROM nontext_annotations WHERE chat_message_id NOT IN (SELECT id FROM chat_messages)"))
# long_term_memory web_search seed rows
p("long_term_memory table exists=", q1("SELECT name FROM sqlite_master WHERE type='table' AND name='long_term_memory'"))
p("ltm total=", q1("SELECT COUNT(*) FROM long_term_memory"))
p("ltm source=web_search=", q1("SELECT COUNT(*) FROM long_term_memory WHERE source='web_search'"))
try:
    cur.execute("SELECT id, source, substr(content,1,40) c FROM long_term_memory WHERE source='web_search' LIMIT 3")
    for r in cur.fetchall(): p("  web_search_seed=", dict(r))
except Exception as e: p("  web_search sample ERR:", e)
con.close()

p("\n=== frozen wechat x17 mtime ===")
wx=glob.glob(os.path.join(ROOT,"services","wechat_*.py"))
p("wechat count=",len(wx)," modified_after_12:30=", [os.path.basename(f) for f in wx if datetime.datetime.fromtimestamp(os.path.getmtime(f))>datetime.datetime(2026,11,3,12,30)])

with open(os.path.join(ROOT,"work_logs","_g7e_final_verify_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("WROTE")

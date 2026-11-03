# -*- coding: utf-8 -*-
# G7d read-only verify
import sqlite3, os, hashlib, json, io, glob, datetime
ROOT=r"F:\LoveAI_Portable\LoveAI-v2"; DB=os.path.join(ROOT,"data","loveai.db")
out=io.StringIO()
def p(*a):
    s=" ".join(str(x) for x in a); print(s); out.write(s+"\n")
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for c in iter(lambda:f.read(1<<20),b""): h.update(c)
    return h.hexdigest().upper()

p("=== G7d post hashes ===")
def ps(rel,pre=None,suf=None):
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"MISSING {rel}"); return
    g=sha(fp); ok=(g.startswith(pre) if pre else True) and (g.endswith(suf) if suf else True)
    p(f"POST {rel}: {g}  pre={g.startswith(pre) if pre else '-'} suf={g.endswith(suf) if suf else '-'}  MATCH={ok}")
ps("services/affection_engine.py","5D40","4F79")
ps("services/free_model_router.py","E8C83A3F","91215")
ps("services/boost_glide_planner.py","70BAADFA",None)
ps("data/config.json","053E7BDB",None)

p("\n=== DB mode=ro ===")
con=sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro",uri=True); cur=con.cursor()
def q1(s,a=()):
    cur.execute(s,a); r=cur.fetchone(); return r[0] if r else None
pid="0d3d74cd"
p("integrity=",q1("PRAGMA integrity_check"))
p("chat_messages=",q1("SELECT COUNT(*) FROM chat_messages"))
p("danju=",q1("SELECT COUNT(*) FROM chat_messages WHERE person_id=?",(pid,)))
p("danju_total=",q1("SELECT total_score FROM current_affection WHERE person_id=?",(pid,)))
p("loyalty=",q1("SELECT COUNT(*) FROM loyalty"))
con.close()

p("\n=== frozen: wechat_*.py count + mtime ===")
wx=glob.glob(os.path.join(ROOT,"services","wechat_*.py"))
p("wechat_*.py count=",len(wx))
recent=[os.path.basename(f) for f in wx if datetime.datetime.fromtimestamp(os.path.getmtime(f))>datetime.datetime(2026,11,3,11)]
p("wechat modified after 11:00 today:",recent)
p("knowledge/ exists=",os.path.isdir(os.path.join(ROOT,"knowledge")))
# boost_glide_planner is the approved thaw
p("boost_glide_planner mtime=",datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(ROOT,'services','boost_glide_planner.py'))))

p("\n=== key blackbox ===")
for rel in ["config.json","data/config.json"]:
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    txt=open(fp,encoding="utf-8").read()
    p(f"{rel}: contains sk-or-v1-=", "sk-or-v1-" in txt)
kf=os.path.join(ROOT,"data","secrets","openrouter.key")
p("data/secrets/openrouter.key exists=",os.path.exists(kf))

with open(os.path.join(ROOT,"work_logs","_g7d_verify_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("WROTE")

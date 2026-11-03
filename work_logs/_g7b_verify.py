# -*- coding: utf-8 -*-
# G7b read-only verify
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

p("=== G7b affection_engine hash ===")
ae=os.path.join(ROOT,"services","affection_engine.py")
g=sha(ae)
p("engine post=",g)
p("prefix F293:",g.startswith("F293")," suffix 3C78C:",g.endswith("3C78C"))
bak=os.path.join(ROOT,"services","affection_engine.py.bak_20261103_g7b")
if os.path.exists(bak):
    b=sha(bak); p("bak_g7b=",b," prefix63A2:",b.startswith("63A2")," suffixBEE7:",b.endswith("BEE7"))
else: p("bak_g7b MISSING")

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

p("\n=== frozen R1-R6 (11) ===")
frozen={"app/application.py":"6CE22F7D","services/dual_track.py":"5C1651DB","models/database.py":"5BA75580",
 "services/financial_analyzer.py":"0AA4B213","services/persona_analyzer.py":"39E22C5B",
 "services/loveai_gpt/python/ocr_franken.py":"F62E2B2F","services/data_pool.py":"AA2739A2",
 "app/widgets/wechat_preview_panel.py":"181AB525","services/chat_retention.py":"CEBAB776",
 "gateway/app/providers/registry.py":"1223F25E","services/scam_patterns.py":"6E35D568"}
for rel,pre in frozen.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep)); g=sha(fp); p(f"{rel}: {g[:8]==pre} ({g[:8]})")

p("\n=== config four-key ===")
def lj(rel):
    with open(os.path.join(ROOT,rel.replace("/",os.sep)),encoding="utf-8") as f: return json.load(f)
def ks(c): return [c.get("app",{}).get("first_run"),c.get("onboarding_done"),c.get("wechat",{}).get("monitor_enabled"),c.get("wechat",{}).get("vision_monitor_enabled")]
r=lj("config.json"); d=lj("data/config.json")
p("ROOT=",ks(r),"DATA=",ks(d),"equal=",ks(r)==ks(d))

with open(os.path.join(ROOT,"work_logs","_g7b_verify_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("WROTE")

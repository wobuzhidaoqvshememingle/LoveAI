# -*- coding: utf-8 -*-
# G7c read-only verify
import sqlite3, os, hashlib, json, io, glob
ROOT=r"F:\LoveAI_Portable\LoveAI-v2"; DB=os.path.join(ROOT,"data","loveai.db")
out=io.StringIO()
def p(*a):
    s=" ".join(str(x) for x in a); print(s); out.write(s+"\n")
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for c in iter(lambda:f.read(1<<20),b""): h.update(c)
    return h.hexdigest().upper()

p("=== G7c post hashes ===")
post_full={
 "app/pet_launcher.py":"C2ACA366D79B656A68348B1BB1F9740E5BD30A68BEF3C08227A31125ABC47837",
 "services/startup_probe.py":"51109870EEB32AA052FC3338C1FAA736B8E9539B7FBAA234393C72039FFF67E2",
 "tests/test_startup_probe.py":"2E940C6656FD0A2E30E262BD70D395C3B5940C38A0B63BA126496184CF01EF3D",
}
for rel,exp in post_full.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    g=sha(fp) if os.path.exists(fp) else "MISSING"
    p(f"POST {rel}: MATCH={g==exp}")
# prefix/suffix
def ps(rel,pre,suf):
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if not os.path.exists(fp): p(f"MISSING {rel}"); return
    g=sha(fp); p(f"POST {rel}: {g}  pre{g.startswith(pre)} suf{g.endswith(suf)}")
ps("services/affection_engine.py","BA89","2AB459")
ps("app/application.py","1E13","4E575F")
ps("desktop-pet-electron/package.json","CF61FB92","")

p("\n=== .bak chain ===")
for rel,pre,suf in [("services/affection_engine.py.bak_20261103_g7c","F293","3C78C"),
                    ("app/application.py.bak_20261103_g7c_link","6CE2","F2DF2")]:
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if os.path.exists(fp):
        g=sha(fp); p(f"BAK {rel}: pre{g.startswith(pre)} suf{g.endswith(suf)}  {g[:16]}…{g[-6:]}")
    else: p(f"BAK MISSING {rel}")
# list any other g7c baks
for b in glob.glob(os.path.join(ROOT,"**","*.bak_20261103_g7c*"),recursive=True):
    p("  found bak:", os.path.relpath(b,ROOT))

p("\n=== DB mode=ro ===")
con=sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro",uri=True); cur=con.cursor()
def q1(s,a=()):
    cur.execute(s,a); r=cur.fetchone(); return r[0] if r else None
pid="0d3d74cd"
p("integrity=",q1("PRAGMA integrity_check"))
p("chat_messages=",q1("SELECT COUNT(*) FROM chat_messages"))
p("danju=",q1("SELECT COUNT(*) FROM chat_messages WHERE person_id=?",(pid,)))
p("danju_total(expect ~67.8 after G7b recalc)=",q1("SELECT total_score FROM current_affection WHERE person_id=?",(pid,)))
p("loyalty=",q1("SELECT COUNT(*) FROM loyalty"))
con.close()

p("\n=== frozen 11 prefix ===")
frozen={"app/widgets/settings_dialog.py":"530F3D4C","services/dual_track.py":"5C1651DB","models/database.py":"5BA75580",
 "services/financial_analyzer.py":"0AA4B213","services/persona_analyzer.py":"39E22C5B",
 "services/loveai_gpt/python/ocr_franken.py":"F62E2B2F","services/data_pool.py":"AA2739A2",
 "app/widgets/wechat_preview_panel.py":"181AB525","services/chat_retention.py":"CEBAB776",
 "gateway/app/providers/registry.py":"1223F25E","services/scam_patterns.py":"6E35D568"}
for rel,pre in frozen.items():
    fp=os.path.join(ROOT,rel.replace("/",os.sep)); g=sha(fp); p(f"{rel}: {g[:8]==pre} ({g[:8]})")

p("\n=== v4 trio mtime (no new touch) ===")
for rel in ["services/affection_engine_v4.py","services/prompts","tests/test_affection_engine_v4.py"]:
    fp=os.path.join(ROOT,rel.replace("/",os.sep))
    if os.path.exists(fp):
        import datetime
        mt=datetime.datetime.fromtimestamp(os.path.getmtime(fp))
        p(f"  {rel}: mtime={mt}")

with open(os.path.join(ROOT,"work_logs","_g7c_verify_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("WROTE")

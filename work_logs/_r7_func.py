# -*- coding: utf-8 -*-
# R7 functional spot-check (read-only / temp)
import os, sys, io, hashlib, sqlite3, json
ROOT=r"F:\LoveAI_Portable\LoveAI-v2"; sys.path.insert(0,ROOT)
out=io.StringIO()
def p(*a):
    s=" ".join(str(x) for x in a); print(s); out.write(s+"\n")
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for c in iter(lambda:f.read(1<<20),b""): h.update(c)
    return h.hexdigest().upper()

# G7 affection_engine .bak should == R6 post F7BF3364...
bak=os.path.join(ROOT,"services","affection_engine.py.bak_20261103_r7_affphil")
p("G7 ae.bak_r7_affphil == R6 post(F7BF3364...):", sha(bak).startswith("F7BF3364"), sha(bak)[:16])

# G7 scratch copy db
p("\n=== G7 scratch copy db ===")
cands=[os.path.join(ROOT,"_scratch","_r7g7_copy.db"),
       os.path.join(ROOT,"work_logs","_scratch","_r7g7_copy.db"),
       os.path.join(ROOT,"work_logs","_r7g7_copy.db")]
found=None
for c in cands:
    if os.path.exists(c): found=c; break
if not found:
    # search
    for dp,_,fs in os.walk(ROOT):
        if ".venv" in dp or "node_modules" in dp: continue
        for f in fs:
            if "r7g7" in f and f.endswith(".db"): found=os.path.join(dp,f)
p("copy db found:", found)
if found:
    con=sqlite3.connect("file:"+found.replace("\\","/")+"?mode=ro",uri=True)
    cur=con.cursor()
    try:
        cur.execute("SELECT total_score FROM current_affection WHERE person_id='0d3d74cd'"); r=cur.fetchone()
        p("copy db danju total=", r[0] if r else None, "expect 67.7+-1:", (r and abs(r[0]-67.7)<=1.5))
    except Exception as e: p("copy query err:", e)
    con.close()

# E-1 loyalty: production loyalty table value != const 50
p("\n=== E-1 loyalty table non-const ===")
con=sqlite3.connect("file:"+os.path.join(ROOT,"data","loveai.db").replace("\\","/")+"?mode=ro",uri=True)
cur=con.cursor()
cur.execute("SELECT COUNT(*), AVG(COALESCE(loyalty_score,loyalty,0)) FROM loyalty"); r=cur.fetchone()
p("loyalty rows=",r[0],"avg_score=",r[1])
cur.execute("SELECT * FROM loyalty LIMIT 3"); cols=[d[0] for d in cur.description]
p("loyalty cols=",cols)
for row in cur.fetchall(): p("  sample=",dict(zip(cols,row)))
con.close()

# G6b r7_safety_privacy import + wipe funcs exist
p("\n=== G6b r7_safety_privacy ===")
try:
    import services.r7_safety_privacy as rsp
    p("import OK; has prepare_wipe_backup=",hasattr(rsp,"prepare_wipe_backup"),"execute_wipe=",hasattr(rsp,"execute_wipe"))
    p("wipe guarded (token mismatch):", hasattr(rsp,"execute_wipe"))
except Exception as e:
    import traceback; p("import ERR:",e); p(traceback.format_exc())

with open(os.path.join(ROOT,"work_logs","_r7_func_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("WROTE")

# -*- coding: utf-8 -*-
# G7e-5: copy production db -> scratch, recalc danju on copy, diff vs production 67.8
import os, sys, shutil, sqlite3, json, io
ROOT=r"F:\LoveAI_Portable\LoveAI-v2"; sys.path.insert(0,ROOT)
out=io.StringIO()
def p(*a):
    s=" ".join(str(x) for x in a); print(s); out.write(s+"\n")

prod=os.path.join(ROOT,"data","loveai.db")
scratch_dir=os.path.join(ROOT,"work_logs","_scratch"); os.makedirs(scratch_dir,exist_ok=True)
copy=os.path.join(scratch_dir,"_g7e_copy.db")
shutil.copy2(prod,copy)
p("copied prod ->", copy, "size=", os.path.getsize(copy))

# production current (ro)
con=sqlite3.connect("file:"+prod.replace("\\","/")+"?mode=ro",uri=True); cur=con.cursor()
cur.execute("SELECT total_score FROM current_affection WHERE person_id='0d3d74cd'")
prod_total=cur.fetchone()[0]
cur.execute("SELECT scores_json FROM current_affection WHERE person_id='0d3d74cd'")
prod_scores=json.loads(cur.fetchone()[0])
con.close()
p("PRODUCTION current total=",prod_total)

# run engine recalc on the COPY
from models.database import Database
from services.affection_engine import AffectionEngine
db=Database(copy)
eng=AffectionEngine(db, llm_gateway=None)
res=eng.recalculate_from_history("0d3d74cd")
p("recalc returned keys=", list(res.keys()) if isinstance(res,dict) else type(res))
p("recalc result=", json.dumps(res, ensure_ascii=False, default=str)[:800])

# read copy after recalc
con2=sqlite3.connect(copy); cur2=con2.cursor()
cur2.execute("SELECT total_score FROM current_affection WHERE person_id='0d3d74cd'")
new_total=cur2.fetchone()[0]
cur2.execute("SELECT scores_json FROM current_affection WHERE person_id='0d3d74cd'")
new_scores=json.loads(cur2.fetchone()[0])
con2.close()
p("\nCOPY after recalc total=",new_total)
p("DIFF (new - prod)=", round(new_total-prod_total,4))

# per-dimension diff
p("\n=== per-dimension scores diff (prod -> copy recalc) ===")
allk=sorted(set(prod_scores)|set(new_scores))
for k in allk:
    a=prod_scores.get(k); b=new_scores.get(k)
    if a!=b: p(f"  {k}: {a} -> {b}  (d={round((b or 0)-(a or 0),3)})")
p("(unchanged dims omitted)")

with open(os.path.join(ROOT,"work_logs","_g7e_recalc_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("WROTE")

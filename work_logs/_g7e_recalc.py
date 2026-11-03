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
# R7-G7f-7 补真切：生产 recalc 入口由 v3 老引擎(llm_gateway=None)切到 v4 真引擎，
# 并注入与 application.py:688 同款真实 LLMGateway（非 None）。
from models.database import Database
from services.affection_engine import AffectionEngine as V3Engine
from services.affection_engine_v4 import AffectionEngineV4
db=Database(copy)

# 真实 LLM 网关（与主链一致）；构建失败时 fail-soft 为 None，但不阻塞 v4 hardcode 真指标
llm=None
try:
    from services.llm_gateway import LLMGateway
    cfg = db.load_config() if hasattr(db, "load_config") else {}
    llm = LLMGateway(cfg, None, db=db)
    p("LLMGateway 注入: 真实实例=", type(llm).__name__)
except Exception as e:
    p("LLMGateway 构建失败(fail-soft):", e)
    llm=None

v4 = AffectionEngineV4(db, llm_gateway=llm)
p("v4 引擎实例=", type(v4).__name__, " llm_gateway=", type(llm).__name__)
v4res = v4.analyze("0d3d74cd")
p("v4 analyze 被调: mode=", v4res.get("mode"),
  " baseline psych/behav=", v4res["baseline"]["psych_affection"],
  v4res["baseline"]["behavior_investment"])
p("v4 deviation_notes=", v4res["baseline"].get("deviation_notes"))

# v4 27 指标 -> 19 维 legacy scores；v3 get_total 加权得温度总分
scores = AffectionEngineV4.to_legacy_scores_dict(v4res)
v3 = V3Engine(db, llm_gateway=llm)
new_total = round(v3.get_total(scores), 1)
# 落 copy current_affection（只刷温度 scores_json/total，不碰 persons.relationship_status）
db.execute(
    "UPDATE current_affection SET scores_json=:sj, total_score=:ts WHERE person_id='0d3d74cd'",
    {"sj": json.dumps(scores, ensure_ascii=False), "ts": new_total})
v4.persist_report("0d3d74cd", v4res, scores)

# read copy after recalc
con2=sqlite3.connect(copy); cur2=con2.cursor()
cur2.execute("SELECT total_score FROM current_affection WHERE person_id='0d3d74cd'")
read_total=cur2.fetchone()[0]
cur2.execute("SELECT scores_json FROM current_affection WHERE person_id='0d3d74cd'")
new_scores=json.loads(cur2.fetchone()[0])
con2.close()
p("\nCOPY after v4 recalc total=", read_total, " (computed=", new_total, ")")
p("DIFF (new - prod)=", round(read_total-prod_total,4))

# per-dimension diff
p("\n=== per-dimension scores diff (prod -> copy recalc) ===")
allk=sorted(set(prod_scores)|set(new_scores))
for k in allk:
    a=prod_scores.get(k); b=new_scores.get(k)
    if a!=b: p(f"  {k}: {a} -> {b}  (d={round((b or 0)-(a or 0),3)})")
p("(unchanged dims omitted)")

with open(os.path.join(ROOT,"work_logs","_g7e_recalc_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("WROTE")

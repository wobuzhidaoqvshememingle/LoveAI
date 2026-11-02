# -*- coding: utf-8 -*-
# R3 read-only: .bak hash verification, diff spot-check, residual path grep, workflow JSON parse.
import os, hashlib, json, io, difflib

ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
out = io.StringIO()
def p(*a):
    s = " ".join(str(x) for x in a); print(s); out.write(s+"\n")

def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for c in iter(lambda: f.read(1<<20), b""): h.update(c)
    return h.hexdigest().upper()

# ---- 1. .bak pre-fix hash verification ----
p("=== .bak pre-fix hash check ===")
baks = {
 r"services\chat_retention.py.bak_20261103_r3_ts_sep": "F594C1F0C8AF7BB07B4309D4C22CA44513DF56FB7AB6F4C34AAA6BF15806234B",
 r"services\deception_detector.py.bak_20261103_r3_enum": "2DA4B3200998E19BCC856272A69E044A7720629E151E9F2B5201948006F0567E",
 r"services\chat_importer.py.bak_20261103_r3_family": "23BCF498CCDF11EAC7AC0C6A0EF04890AEDE37E57AEDED51EC8209A4F7E84EA7",
 r"services\chat_importer.py.bak_20261103_r4_nickts": "E257DB24FCFE5601F111D9A0A292B40EB38D06D89812EF0923DECE4575151AA7",
 r"models\database.py.bak_20261103_r3_busy_timeout": "8E7C12688FA20A3B2A2E27668F317586470063B9D05D8099C483F7BB1C7E2ECA",
 r"services\persona_analyzer.py.bak_20261103_r3_6layer": "207EA0E5BDDCDD2DA51C59B943FEBEC8B72711948216D242F626E9B94E43883E",
}
for rel, exp in baks.items():
    fp=os.path.join(ROOT, rel)
    if not os.path.exists(fp):
        p(f"BAK_MISSING {rel}"); continue
    got=sha256(fp)
    p(f"BAK {rel}: MATCH={got==exp} got={got}")

# loveai_gpt .bak spot (prefix/suffix pre-fix)
p("--- loveai_gpt .bak spot (pre-fix prefix/suffix) ---")
gpt_baks = {
 r"services\loveai_gpt\c\auto_compare.py.bak_20261103_r3_paths": ("A5022E03","3D8A"),
 r"services\loveai_gpt\python\analyze_corpus.py.bak_20261103_r3_paths": ("3A70571F","ED45"),
 r"services\loveai_gpt\pipelines\daily_retrain_workflow.json.bak_20261103_r3_paths": ("39BA6495","2B68"),
}
for rel,(pre,suf) in gpt_baks.items():
    fp=os.path.join(ROOT, rel)
    if not os.path.exists(fp):
        p(f"GPTBAK_MISSING {rel}"); continue
    got=sha256(fp)
    p(f"GPTBAK {rel}: matchP={got.startswith(pre)} matchS={got.endswith(suf)} got={got}")

# count all .bak_20261103_r3* files
p("--- count .bak_20261103_r3* files ---")
cnt=0
for dp,_,fns in os.walk(os.path.join(ROOT,"services","loveai_gpt")):
    for fn in fns:
        if ".bak_20261103_r3" in fn: cnt+=1
p("loveai_gpt .bak_20261103_r3* count=", cnt)

# ---- 2. diff spot-check: .bak vs current for sample loveai_gpt files ----
p("\n=== DIFF spot-check (.bak vs current) ===")
def read(p):
    with open(p,"r",encoding="utf-8",errors="replace") as f: return f.read().splitlines()
samples = [
 (r"services\loveai_gpt\c\auto_compare.py", r"services\loveai_gpt\c\auto_compare.py.bak_20261103_r3_paths"),
 (r"services\loveai_gpt\python\analyze_corpus.py", r"services\loveai_gpt\python\analyze_corpus.py.bak_20261103_r3_paths"),
 (r"services\loveai_gpt\python\_verify_franken_fallback.py", r"services\loveai_gpt\python\_verify_franken_fallback.py.bak_20261103_r3_paths"),
 (r"services\loveai_gpt\python\vector_memory.py", r"services\loveai_gpt\python\vector_memory.py.bak_20261103_r3_paths"),
 (r"services\loveai_gpt\python\teacher_generate.py", r"services\loveai_gpt\python\teacher_generate.py.bak_20261103_r3_paths"),
 (r"services\loveai_gpt\python\ocr_franken.py", r"services\loveai_gpt\python\ocr_franken.py.bak_20261103_r3_paths"),
]
for cur_rel, bak_rel in samples:
    cur=os.path.join(ROOT,cur_rel); bak=os.path.join(ROOT,bak_rel)
    if not (os.path.exists(cur) and os.path.exists(bak)):
        p(f"DIFF_MISSING {cur_rel}"); continue
    cl=read(cur); bl=read(bak)
    diff=list(difflib.unified_diff(bl, cl, lineterm="", n=1))
    p(f"\n### DIFF {cur_rel}  (+{len(cl)-len(bl)} lines net)")
    for line in diff:
        if line.startswith(("---","+++","@@")): continue
        p("   ", line)

# ---- 3. workflow JSON parse + prefix ----
p("\n=== workflow JSON ===")
wf=os.path.join(ROOT,r"services\loveai_gpt\pipelines\daily_retrain_workflow.json")
try:
    with open(wf,"r",encoding="utf-8") as f: data=json.load(f)
    p("workflow json.load OK; top keys=", list(data.keys())[:10])
    raw=open(wf,"r",encoding="utf-8").read()
    p("residual old prefix 'new-chat-28' present=", "new-chat-28" in raw)
    p("new root 'F:\\\\LoveAI_Portable\\\\LoveAI-v2' present=", "F:\\LoveAI_Portable\\LoveAI-v2" in raw)
except Exception as e:
    p("workflow JSON ERROR=", e)

# ---- 4. residual hardcoded functional path grep (exclude .bak) ----
p("\n=== residual functional path grep in loveai_gpt (exclude .bak) ===")
import re
hits_old=[]; hits_new=[]
for dp,_,fns in os.walk(os.path.join(ROOT,"services","loveai_gpt")):
    for fn in fns:
        if ".bak" in fn: continue
        if not (fn.endswith(".py") or fn.endswith(".json")): continue
        fp=os.path.join(dp,fn)
        try:
            txt=open(fp,"r",encoding="utf-8",errors="replace").read()
        except: continue
        if "C:\\Users\\87433\\Doubao\\chats" in txt:
            hits_old.append(fp)
        # functional F:\LoveAI_Portable absolute path that is NOT Path(__file__) derived
        for i,line in enumerate(txt.splitlines(),1):
            if "F:\\LoveAI_Portable\\LoveAI-v2" in line and "Path(__file__)" not in line and not line.strip().startswith("#"):
                hits_new.append((fp,i,line.strip()[:120]))
p("old dead-prefix files (new-chat-28 / Doubao\\chats):", len(hits_old), hits_old[:5])
p("non-derived F:\\LoveAI_Portable literal lines:", len(hits_new))
for h in hits_new[:20]: p("   ", h)

# ---- 5. preserved external paths still present ----
p("\n=== preserved external paths check ===")
def grep_file(fp, needles):
    if not os.path.exists(fp): return "MISSING"
    t=open(fp,"r",encoding="utf-8",errors="replace").read()
    return {n:(n in t) for n in needles}
p("ocr_franken external Focr:", grep_file(os.path.join(ROOT,r"services\loveai_gpt\python\ocr_franken.py"), ["F:\\LoveAI_Tools","G:\\Portable"]))
p("wechat_db_export external WeChat:", grep_file(os.path.join(ROOT,r"services\loveai_gpt\python\wechat_db_export.py"), ["F:\\WeChat Files","F:\\xwechat_files"]))

with open(os.path.join(ROOT,"work_logs","_r3_verify2_out.txt"),"w",encoding="utf-8") as f:
    f.write(out.getvalue())
print("\nWROTE _r3_verify2_out.txt")

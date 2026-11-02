# -*- coding: utf-8 -*-
# R5 lightweight functional spot-check (read-only, no DB writes, no live config writes)
import sys, os, io
ROOT=r"F:\LoveAI_Portable\LoveAI-v2"; sys.path.insert(0,ROOT); sys.path.insert(0,os.path.join(ROOT,"gateway"))
out=io.StringIO()
def p(*a):
    s=" ".join(str(x) for x in a); print(s); out.write(s+"\n")

# 1. registry huggingface_ssh
p("=== registry ===")
try:
    import importlib
    reg=importlib.import_module("app.providers.registry") if os.path.exists(os.path.join(ROOT,"gateway","app","providers","registry.py")) else None
    if reg is None:
        # fallback direct file load
        import importlib.util
        spec=importlib.util.spec_from_file_location("registry", os.path.join(ROOT,"gateway","app","providers","registry.py"))
        reg=importlib.util.module_from_spec(spec); spec.loader.exec_module(reg)
    # find ssh entry
    entries=None
    for attr in ["PROVIDERS","REGISTRY","ENTRIES","CATALOG"]:
        entries=getattr(reg,attr,None)
        if entries: break
    ssh=None
    if isinstance(entries,dict):
        for k,v in entries.items():
            if isinstance(v,dict) and v.get("name")=="huggingface_ssh": ssh=v
        if ssh is None and "huggingface_ssh" in entries: ssh=entries["huggingface_ssh"]
    elif isinstance(entries,list):
        for v in entries:
            if isinstance(v,dict) and v.get("name")=="huggingface_ssh": ssh=v
    p("ssh entry=", {k:ssh.get(k) for k in ("name","enabled_by_default","priority","verified_status")} if ssh else "NOT FOUND")
    p("ssh enabled_by_default=False:", bool(ssh and ssh.get("enabled_by_default") is False))
    p("ssh priority=80:", bool(ssh and ssh.get("priority")==80))
    # zero_config top3 if function exists
    zc=getattr(reg,"zero_config_entries",None)
    if zc:
        z=zc()
        names=[e.get("name") if isinstance(e,dict) else e for e in z[:3]]
        p("zero_config top3=", names)
except Exception as e:
    import traceback; p("REGISTRY ERROR:",e); p(traceback.format_exc())

# 2. focr candidate chain
p("\n=== focr path chain ===")
try:
    sys.path.insert(0, os.path.join(ROOT,"services","loveai_gpt","python"))
    import importlib.util
    spec=importlib.util.spec_from_file_location("ocr_franken", os.path.join(ROOT,"services","loveai_gpt","python","ocr_franken.py"))
    of=importlib.util.module_from_spec(spec); spec.loader.exec_module(of)
    cand=getattr(of,"_default_focr_candidates",lambda:None)()
    p("candidates=", cand)
    # env priority
    os.environ["OCR_FOCR_EXE"]=r"X:\custom\focr.exe"
    cand_env=getattr(of,"_default_focr_candidates",lambda:None)()
    p("env-first head=", cand_env[0] if cand_env else None, "OK=", str(cand_env[0]).endswith(r"X:\custom\focr.exe") if cand_env else False)
    del os.environ["OCR_FOCR_EXE"]
    # bundled exists
    bundled=os.path.join(ROOT,"tools","franken_ocr","focr.exe")
    p("bundled tools exists=", os.path.exists(bundled))
    # old absolute fallback still in list
    joined=" ".join(cand) if cand else ""
    p("old F:/G:/ fallback retained=", ("F:\\LoveAI_Tools" in joined), ("G:\\Portable" in joined))
except Exception as e:
    import traceback; p("FOCR ERROR:",e); p(traceback.format_exc())

# 3. financial validator no-regression
p("\n=== financial validator ===")
try:
    from services.financial_analyzer import FinancialAnalyzer
    fa=object.__new__(FinancialAnalyzer)
    legal=fa._validate_llm_report({"consumption_level":"mid_high","suggested_amount_limit":5000})
    ill=fa._validate_llm_report({"consumption_level":"unknown","suggested_amount_limit":0})
    p("legal passthrough=", legal is not None and legal.get("consumption_level")=="mid_high", "illegal->None=", ill is None)
except Exception as e:
    import traceback; p("FIN ERROR:",e); p(traceback.format_exc())

with open(os.path.join(ROOT,"work_logs","_r5_func_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("\nWROTE _r5_func_out.txt")

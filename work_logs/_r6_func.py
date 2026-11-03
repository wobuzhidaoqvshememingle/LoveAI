# -*- coding: utf-8 -*-
# R6 functional spot-check v2
import sys, os, io, json
ROOT=r"F:\LoveAI_Portable\LoveAI-v2"; sys.path.insert(0,ROOT); sys.path.insert(0,os.path.join(ROOT,"gateway"))
out=io.StringIO()
def p(*a):
    s=" ".join(str(x) for x in a); print(s); out.write(s+"\n")

# 1. persona window
p("=== persona window ===")
try:
    from services.persona_analyzer import build_persona_6layer
    msgs=[]
    for i in range(250):
        ts=f"2026-01-{i+1:03d}T10:00:00"  # 001..250 ascending
        if i < 50:
            txt="OLDESTMARKER_ZZZ"
        elif i >= 200:
            txt="NEWESTMARKER_QQQ"
        else:
            txt="plaintext"+str(i)
        msgs.append({"text":txt,"content":txt,"created_at":ts,"direction":"sent"})
    res=build_persona_6layer("0d3d74cd", msgs)
    layers=res.get("layers",{})
    l1=layers.get(1,{})
    notes=str(l1.get("notes",""))
    p("notes_first80=", notes[:80])
    p("NEWEST in notes=", "NEWESTMARKER_QQQ" in notes)
    p("OLDEST in notes=", "OLDESTMARKER_ZZZ" in notes)
    # evidence_chars = len(window texts)
    l3=layers.get(3,{}); p("evidence_chars=", l3.get("evidence_chars"))
    p("WINDOW_OK=", ("NEWESTMARKER_QQQ" in notes) and ("OLDESTMARKER_ZZZ" not in notes))
except Exception as e:
    import traceback; p("PERSONA ERROR:",e); p(traceback.format_exc())

# 2. focr env priority (bypass __init__)
p("\n=== focr env priority ===")
try:
    import importlib.util, tempfile
    spec=importlib.util.spec_from_file_location("ocr_franken", os.path.join(ROOT,"services","loveai_gpt","python","ocr_franken.py"))
    of=importlib.util.module_from_spec(spec); spec.loader.exec_module(of)
    fake=os.path.join(tempfile.gettempdir(),"fake_focr_r6.exe"); open(fake,"w").close()
    obj=object.__new__(of.FrankenOCR)
    import shutil
    ow=shutil.which
    shutil.which=lambda x: r"C:\PATH_HAS\focr.exe"
    os.environ["OCR_FOCR_EXE"]=fake
    r1=of.FrankenOCR._find_focr(obj)
    p("env+PATH -> env wins:", r1==fake, "got=",r1)
    del os.environ["OCR_FOCR_EXE"]
    r2=of.FrankenOCR._find_focr(obj)
    p("env removed -> PATH fallback:", r2==r"C:\PATH_HAS\focr.exe", "got=",r2)
    shutil.which=ow; os.remove(fake)
except Exception as e:
    import traceback; p("FOCR ERROR:",e); p(traceback.format_exc())

with open(os.path.join(ROOT,"work_logs","_r6_func_out.txt"),"w",encoding="utf-8") as f: f.write(out.getvalue())
print("\nWROTE")

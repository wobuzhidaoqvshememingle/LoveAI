# -*- coding: utf-8 -*-
# R4 lightweight functional spot-check (read-only, no DB writes)
import sys, os, math, io
ROOT=r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, ROOT)
out=io.StringIO()
def p(*a):
    s=" ".join(str(x) for x in a); print(s); out.write(s+"\n")

# ---- financial_analyzer._validate_llm_report ----
p("=== financial_analyzer._validate_llm_report ===")
try:
    from services.financial_analyzer import FinancialAnalyzer
    fa = object.__new__(FinancialAnalyzer)   # skip __init__ (no DB needed for pure validator)
    # legal passthrough
    legal = fa._validate_llm_report({"consumption_level":"mid_high","suggested_amount_limit":5000,"stress_index":30})
    p("LEGAL mid_high/5000 ->", legal)
    p("  passthrough level=", legal.get("consumption_level") if legal else None, "limit=", legal.get("suggested_amount_limit") if legal else None)
    # normalization of case
    norm = fa._validate_llm_report({"consumption_level":" HIGH ","suggested_amount_limit":"12000"})
    p("NORM ' HIGH '/12000 ->", norm)
    # illegal: unknown/0 -> None (triggers fallback)
    ill1 = fa._validate_llm_report({"consumption_level":"unknown","suggested_amount_limit":0})
    p("ILLEGAL unknown/0 ->", ill1, "(None => triggers _estimate_from_signals fallback)")
    ill2 = fa._validate_llm_report({"consumption_level":"mid","suggested_amount_limit":-500})
    p("ILLEGAL mid/-500 ->", ill2)
    ill3 = fa._validate_llm_report({"consumption_level":"mid","suggested_amount_limit":float('nan')})
    p("ILLEGAL mid/nan ->", ill3)
    ill4 = fa._validate_llm_report({"consumption_level":"mid","suggested_amount_limit":99999999})
    p("ILLEGAL mid/huge(>1e6) ->", ill4)
    ill5 = fa._validate_llm_report({"consumption_level":"高","suggested_amount_limit":5000})
    p("ILLEGAL cn '高' ->", ill5)
    p("LEGAL_PASS=", (legal and legal.get("consumption_level")=="mid_high" and legal.get("suggested_amount_limit")==5000))
    p("ILLEGAL_FALLBACK=", (ill1 is None and ill2 is None and ill3 is None and ill4 is None and ill5 is None))
except Exception as e:
    import traceback; p("FINANCIAL_IMPORT/CALL ERROR:", e); p(traceback.format_exc())

# confirm fallback floor logic in source
p("\n--- fallback floor (_estimate_from_signals) source ---")
src=open(os.path.join(ROOT,"services","financial_analyzer.py"),encoding="utf-8").read()
import re
for m in re.finditer(r".*max\(500\).*", src):
    p("  ", m.group(0).strip()[:120])
p("source has max(500) floor:", "max(500)" in src)

# ---- mood_service confidence=None guard ----
p("\n=== mood_service confidence=None ===")
try:
    # reproduce the exact f-string expression from :321
    for conf in [None, 0.85, 0]:
        current={"confidence":conf}
        s = f"置信度：{int((current.get('confidence') or 0) * 100)}%"
        p(f"  confidence={conf!r} -> {s}")
    p("NO_TYPE_ERROR_on_None=True")
except TypeError as e:
    p("TYPE_ERROR:", e)
# confirm source guard line
msrc=open(os.path.join(ROOT,"services","mood_service.py"),encoding="utf-8").read()
p("source guard '(current.get(\\'confidence\\') or 0)' present:", "(current.get('confidence') or 0)" in msrc)

with open(os.path.join(ROOT,"work_logs","_r4_func_out.txt"),"w",encoding="utf-8") as f:
    f.write(out.getvalue())
print("\nWROTE _r4_func_out.txt")

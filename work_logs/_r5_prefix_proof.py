# -*- coding: utf-8 -*-
"""修复前证据：模拟下游 check_demand_feasibility 对脏行的判定（只读）。"""
import sqlite3
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()
broken = ["person_4308df538e92","wx_Lee512769","wx_YONG692282836","wx_nimapi766492069"]
print("== 修复前：下游读取最新行，对一个 500 元礼物的判定 ==")
for pid in broken:
    r = cur.execute("""
      SELECT consumption_level, suggested_amount_limit, report_json
      FROM financial_reports WHERE person_id=? ORDER BY created_at DESC, id DESC LIMIT 1
    """, (pid,)).fetchone()
    # get_latest_report 会用 report_json 覆盖
    import json
    level, limit = r["consumption_level"], r["suggested_amount_limit"]
    try:
        p = json.loads(r["report_json"]); level = p.get("consumption_level", level); limit = p.get("suggested_amount_limit", limit)
    except Exception: pass
    limit = float(limit or 0)
    ratio = float("inf") if limit <= 0 else 500.0/limit
    risk = "dangerous" if ratio > 1.0 else ("high" if ratio>0.6 else "medium" if ratio>0.3 else "low")
    print(f"  {pid:32} level={level!r:12} limit={limit:<8} ratio(500)={'inf' if ratio==float('inf') else round(ratio,3)} -> {risk}")
con.close()

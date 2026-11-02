# -*- coding: utf-8 -*-
import sqlite3, os
DB=r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con=sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro",uri=True); con.row_factory=sqlite3.Row
c=con.cursor()
c.execute("SELECT person_id,consumption_level,suggested_amount_limit FROM financial_reports WHERE person_id LIKE '%4308df538e92%' ORDER BY created_at DESC,id DESC LIMIT 2")
print("4308 latest:", [dict(r) for r in c.fetchall()])
for pid_like in ["4308df538e92","wx_YONG692282836","wx_Lee512769","wx_nimapi766492069"]:
    c.execute("SELECT person_id,consumption_level,suggested_amount_limit FROM financial_reports WHERE person_id LIKE ? ORDER BY created_at DESC,id DESC LIMIT 1",("%"+pid_like+"%",))
    r=c.fetchone()
    if r:
        lim=r["suggested_amount_limit"]; ratio=500/lim if lim>0 else float("inf")
        print(f"{pid_like}: pid={r['person_id']} level={r['consumption_level']} limit={lim} ratio(500)={ratio:.3f} ratio<1={ratio<1} limit>0={lim>0}")
c.execute("SELECT event_type,COUNT(*) n FROM affection_events GROUP BY event_type")
print("ae event_type dist:", [dict(r) for r in c.fetchall()])
con.close()

# -*- coding: utf-8 -*-
import sqlite3, os, json
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
uri = "file:" + DB.replace("\\", "/") + "?mode=ro"
con = sqlite3.connect(uri, uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

def q(sql, p=()):
    return cur.execute(sql, p).fetchall()

print("== PRAGMA table_info(financial_reports) ==")
for r in q("PRAGMA table_info(financial_reports)"):
    print(" ", tuple(r))

print("\n== 总数 / 不同 person ==")
print(" rows:", q("SELECT COUNT(*) c FROM financial_reports")[0]["c"])
print(" distinct persons:", q("SELECT COUNT(DISTINCT person_id) c FROM financial_reports")[0]["c"])

print("\n== 全部 consumption_level 取值分布 ==")
for r in q("SELECT consumption_level, COUNT(*) c FROM financial_reports GROUP BY consumption_level ORDER BY c DESC"):
    print(f"  {r['consumption_level']!r}: {r['c']}")

print("\n== 全表 suggested_amount_limit 分布 ==")
for r in q("SELECT suggested_amount_limit, COUNT(*) c FROM financial_reports GROUP BY suggested_amount_limit ORDER BY c DESC LIMIT 20"):
    print(f"  limit={r['suggested_amount_limit']!r}: {r['c']}")

print("\n== 最新行(按 created_at DESC, 同刻取 max id) limit<=0 的 person ==")
latest = q("""
  SELECT m.* FROM financial_reports m
  JOIN (SELECT person_id pid, MAX(id) mid FROM financial_reports GROUP BY person_id) t
  ON m.id=t.mid
""")
zero_persons = [dict(r) for r in latest if (r["suggested_amount_limit"] or 0) <= 0]
print("  最新行 limit<=0 的 person 数:", len(zero_persons))
for r in zero_persons:
    print(f"   pid={r['person_id']!r} level={r['consumption_level']!r} limit={r['suggested_amount_limit']!r} stress={r['stress_index']!r} id={r['id']} created={r['created_at']}")

print("\n== 最新行 consumption_level 非标准枚举的 person ==")
STD = {"low","mid","mid_high","high"}
bad = [dict(r) for r in latest if (r["consumption_level"] or "") not in STD]
print("  最新行非标准枚举 person 数:", len(bad))
for r in bad:
    print(f"   pid={r['person_id']!r} level={r['consumption_level']!r} limit={r['suggested_amount_limit']!r} id={r['id']} created={r['created_at']}")

print("\n== 题目点名 4 person 的行数与时间分布 ==")
for pid in ["4308df538e92","wx_YONG692282836","wx_Lee512769","wx_nimapi766492069"]:
    rows = q("SELECT id, consumption_level, suggested_amount_limit, created_at FROM financial_reports WHERE person_id=? ORDER BY id", (pid,))
    print(f"  pid={pid!r}: {len(rows)} 行")
    for r in rows:
        print(f"     id={r['id']} level={r['consumption_level']!r} limit={r['suggested_amount_limit']!r} created={r['created_at']}")

print("\n== chat_messages 行数（红线对照，只读）==")
print("  chat_messages:", q("SELECT COUNT(*) c FROM chat_messages")[0]["c"])
con.close()

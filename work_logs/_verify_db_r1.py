# -*- coding: utf-8 -*-
"""Read-only DB verification for R1 acceptance. No writes."""
import sqlite3, os, sys

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
cur = con.cursor()

def q(label, sql, args=()):
    print("=== %s ===" % label)
    print("SQL: %s" % sql)
    for row in cur.execute(sql, args):
        print(row)
    print()

q("chat_messages total", "SELECT COUNT(*) FROM chat_messages")
q("chat_messages columns", "PRAGMA table_info(chat_messages)")
q("蛋卷 0d3d74cd total", "SELECT COUNT(*) FROM chat_messages WHERE person_id=?", ("0d3d74cd",))
q("蛋卷 by direction", "SELECT direction, COUNT(*) FROM chat_messages WHERE person_id=? GROUP BY direction", ("0d3d74cd",))
q("蛋卷 empty content rows", "SELECT COUNT(*) FROM chat_messages WHERE person_id=? AND (content IS NULL OR TRIM(content)='')", ("0d3d74cd",))
q("蛋卷 non-empty content", "SELECT COUNT(*) FROM chat_messages WHERE person_id=? AND content IS NOT NULL AND TRIM(content)<>''", ("0d3d74cd",))
q("蛋卷 by direction non-empty", "SELECT direction, COUNT(*) FROM chat_messages WHERE person_id=? AND content IS NOT NULL AND TRIM(content)<>'' GROUP BY direction", ("0d3d74cd",))
q("蛋卷 the 3 empty-content rows", "SELECT id, direction, msg_type, LENGTH(content), content FROM chat_messages WHERE person_id=? AND (content IS NULL OR TRIM(content)='')", ("0d3d74cd",))

print("=== persons columns ===")
print([r[1] for r in cur.execute("PRAGMA table_info(persons)").fetchall()])
print()

q("persons occupation/birthday non-empty rows",
  "SELECT id, nickname, occupation, birthday FROM persons WHERE (occupation IS NOT NULL AND TRIM(occupation)<>'') OR (birthday IS NOT NULL AND TRIM(birthday)<>'')")

q("蛋卷 row full", "SELECT id, nickname, occupation, birthday FROM persons WHERE id=?", ("0d3d74cd",))

q("self/user rows (nickname like 用户/自己/我)",
  "SELECT id, nickname, occupation, birthday FROM persons WHERE nickname LIKE '%用户%' OR nickname LIKE '%自己%' OR nickname LIKE '%我%' OR nickname LIKE '%me%' OR nickname LIKE '%self%'")

con.close()

# -*- coding: utf-8 -*-
import sqlite3
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
cur = con.cursor()

print("=== all persons (id, nickname, occupation, birthday, is_active) ===")
for r in cur.execute("SELECT id, nickname, occupation, birthday, is_active FROM persons"):
    print(r)
print()
print("=== persons occupation/birthday non-empty ===")
for r in cur.execute("SELECT id, nickname, occupation, birthday FROM persons WHERE (occupation IS NOT NULL AND TRIM(occupation)<>'') OR (birthday IS NOT NULL AND TRIM(birthday)<>'')"):
    print(r)
print()
print("=== 蛋卷 row ===")
for r in cur.execute("SELECT id, nickname, occupation, birthday FROM persons WHERE id='0d3d74cd'"):
    print(r)
print()
print("=== self-like rows ===")
for r in cur.execute("SELECT id, nickname, occupation, birthday FROM persons WHERE nickname LIKE '%用户%' OR nickname LIKE '%自己%' OR nickname LIKE '%我%' OR nickname LIKE '%me%' OR nickname LIKE '%self%' OR nickname LIKE '%本%'"):
    print(r)
print()
print("=== any birthday like 10月5 ===")
for r in cur.execute("SELECT id, nickname, birthday FROM persons WHERE birthday LIKE '%10月5%' OR birthday LIKE '%10-5%' OR birthday LIKE '%10/5%' OR birthday LIKE '%10.5%'"):
    print(r)
con.close()

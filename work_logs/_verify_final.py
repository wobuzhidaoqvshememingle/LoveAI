# -*- coding: utf-8 -*-
import sys, os, json, sqlite3, hashlib, tempfile
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, ROOT)

# 1. JSON occupation_birthday
p = os.path.join(ROOT, "data", "persons", "0d3d74cd", "persona_extraction_full.json")
d = json.load(open(p, encoding="utf-8"))
print("=== JSON occupation_birthday ===")
print(json.dumps(d["occupation_birthday"], ensure_ascii=False, indent=2))

# 2. DB 一致
c = sqlite3.connect(os.path.join(ROOT, "data", "loveai.db"))
r = c.execute("SELECT occupation, birthday, user_birthday FROM persons WHERE id='0d3d74cd'").fetchone()
print("\n=== DB persons ===")
print("occupation,birthday,user_birthday =", r)
n = c.execute("SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd'").fetchone()[0]
print("chat_messages count (must be 11608):", n)
c.close()

# 3. import_file 编码回退（GBK 文件不乱码）
from services.chat_importer import ChatImporter
ci = ChatImporter.__new__(ChatImporter)
gbk_txt = "蛋卷: 你好\n我: 在干嘛\n"
tmp = os.path.join(ROOT, "work_logs", "_gbk_sample.txt")
open(tmp, "wb").write(gbk_txt.encode("gb18030"))
raw = ci._read_text_auto(tmp)
print("\n=== GBK read auto ===")
print("read back:", repr(raw))
msgs = ci.parse_text(raw)
for m in msgs:
    print("  ", m["direction"], repr(m["content"]))
os.remove(tmp)

# 4. SHA256 after
print("\n=== SHA256 after ===")
for f in ["services/chat_importer.py", "_rerun_persona_full.py", "models/database.py", "data/loveai.db"]:
    fp = os.path.join(ROOT, f)
    h = hashlib.sha256(open(fp, "rb").read()).hexdigest().upper()
    print(f"{h}  {f}")

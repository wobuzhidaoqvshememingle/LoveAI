# -*- coding: utf-8 -*-
# R3 read-only verification: DB mode=ro checks + SHA256 computation. NO writes.
import sqlite3, os, sys, hashlib, json, io

ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
DB = os.path.join(ROOT, "data", "loveai.db")
out = io.StringIO()
def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    out.write(s + "\n")

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

# ---------- DB read-only ----------
p("=== DB OPEN (mode=ro) ===", DB)
con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

def q1(sql, args=()):
    cur.execute(sql, args)
    r = cur.fetchone()
    return r[0] if r else None

def qall(sql, args=()):
    cur.execute(sql, args)
    return cur.fetchall()

# tables
tables = [r[0] for r in qall("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
p("TABLE_COUNT=", len(tables))
p("TABLES=", tables)

p("--- integrity_check ---")
p("integrity_check=", q1("PRAGMA integrity_check"))

# columns helper
def cols(t):
    return [r[1] for r in qall(f"PRAGMA table_info({t})")]

for t in ["chat_messages","deception_events","current_affection","loyalty","affection_events","persons","financial_reports"]:
    p(f"COLS {t}=", cols(t))

# find 蛋卷 person id (persons PK = id)
p("--- persons matching 0d3d74cd ---")
for r in qall("SELECT id, nickname, occupation, birthday, user_birthday, relationship_stage, soul_path, personality_path, is_active FROM persons WHERE id LIKE '0d3d74cd%' LIMIT 3"):
    p("PERSON_ROW=", dict(r))

# 蛋卷 pid
pid = q1("SELECT id FROM persons WHERE id LIKE '0d3d74cd%' LIMIT 1")
p("DANJU_PID=", repr(pid))

# chat_messages counts
p("--- chat_messages ---")
p("chat_messages_total=", q1("SELECT COUNT(*) FROM chat_messages"))
p("danju_msgs=", q1("SELECT COUNT(*) FROM chat_messages WHERE person_id=?", (pid,)))
# direction breakdown
p("danju_by_dir=", [dict(r) for r in qall("SELECT direction, COUNT(*) c FROM chat_messages WHERE person_id=? GROUP BY direction", (pid,))])

# deception_events
p("--- deception_events ---")
p("deception_total=", q1("SELECT COUNT(*) FROM deception_events"))
p("deception_empty_pid=", q1("SELECT COUNT(*) FROM deception_events WHERE person_id IS NULL OR person_id=''"))
p("deception_sample_nonempty=", [dict(r) for r in qall("SELECT id, person_id, event_type FROM deception_events WHERE person_id IS NOT NULL AND person_id<>'' LIMIT 3")])

# current_affection
p("--- current_affection ---")
p("ca_total=", q1("SELECT COUNT(*) FROM current_affection"))
loyalty_rows = qall("SELECT person_id, scores_json FROM current_affection")
bad_loy = 0
danju_ca = None
for r in loyalty_rows:
    try:
        sj = json.loads(r["scores_json"])
    except Exception as e:
        p("JSON_ERR", r["person_id"], e); continue
    if "loyalty" in sj:
        bad_loy += 1
    if r["person_id"] == pid:
        danju_ca = (sj, list(sj.keys()))
p("ca_rows_with_loyalty_key=", bad_loy)
if danju_ca:
    sj, keys = danju_ca
    p("danju_scores_json_keycount=", len(keys))
    p("danju_scores_json_keys=", keys)
    p("danju_has_loyalty_in_json=", "loyalty" in sj)
# total_score & stage for danju
p("danju_ca_total_score=", q1("SELECT total_score FROM current_affection WHERE person_id=?", (pid,)))
p("danju_persons_stage=", q1("SELECT relationship_stage FROM persons WHERE id=?", (pid,)))

# loyalty table
p("--- loyalty ---")
p("loyalty_total=", q1("SELECT COUNT(*) FROM loyalty"))
# JOIN correspondence
p("ca_minus_loyalty=", q1("SELECT COUNT(*) FROM current_affection c WHERE NOT EXISTS (SELECT 1 FROM loyalty l WHERE l.person_id=c.person_id)"))
p("loyalty_minus_ca=", q1("SELECT COUNT(*) FROM loyalty l WHERE NOT EXISTS (SELECT 1 FROM current_affection c WHERE c.person_id=l.person_id)"))
p("loyalty_danju=", [dict(r) for r in qall("SELECT * FROM loyalty WHERE person_id=?", (pid,))])

# affection_events
p("--- affection_events ---")
p("ae_total=", q1("SELECT COUNT(*) FROM affection_events"))
p("ae_danju_recalc=", [dict(r) for r in qall("SELECT * FROM affection_events WHERE person_id=? AND event_type='recalc' ORDER BY id", (pid,))])
p("ae_danju_maxid=", q1("SELECT MAX(id) FROM affection_events WHERE person_id=?", (pid,)))

# zombie account
p("--- zombie wx_brandprivatemsg@hardcode ---")
zpid = "wx_brandprivatemsg@hardcode"
for t in ["persons","chat_messages","current_affection","financial_reports","affection_events","loyalty"]:
    c = cols(t)
    key = "person_id" if "person_id" in c else ("id" if "id" in c else None)
    if key is None:
        p(f"zombie_residual {t}= NO_KEY"); continue
    n = q1(f"SELECT COUNT(*) FROM {t} WHERE {key}=?", (zpid,))
    p(f"zombie_residual {t}=", n)

# persons 蛋卷 detail
p("--- persons danju detail ---")
p("danju_occupation=", q1("SELECT occupation FROM persons WHERE id=?", (pid,)))
p("danju_birthday=", q1("SELECT birthday FROM persons WHERE id=?", (pid,)))
p("danju_user_birthday=", q1("SELECT user_birthday FROM persons WHERE id=?", (pid,)))
p("danju_soul_path=", q1("SELECT soul_path FROM persons WHERE id=?", (pid,)))
p("danju_personality_path=", q1("SELECT personality_path FROM persons WHERE id=?", (pid,)))

con.close()

# ---------- SHA256 ----------
p("\n=== SHA256 ===")
files = {
 "services/chat_retention.py": "1D786B1F1980C7193BE111D4E89FD75486070EA88BDA7B6F49106FADE71001E6",
 "services/deception_detector.py": "1747586CA31F9ED0FB4EA3D063DF521E6FDD2D4D1F49BA80D203DC708A286E9D",
 "services/chat_importer.py": "9C80645E5E49912EB34CCD246312011C3D9E7AA2B6C48192E7E9A800B4A2186B",
 "models/database.py": "5BA7558080CADDBE4597D726FE6BA1CA7A2E676616C8BBE48B1CCA0EDBC4C176",
 "services/persona_analyzer.py": "408F4DE0C62B15B373A2AB4FA56C78CDEF38DE9BF585077C88C2BE9764B2AB6B",
 "data/loveai.db": "9e6ddf17509c8ef27a09aa458ed5e292c11b8ab18833ad2532aea607c20a3b7f",
 "data/config.json": "11c5dd42c94465845d5a698dd51557eb0c5bc07a5977c5c581755002acbe1824",
}
for rel, exp in files.items():
    fp = os.path.join(ROOT, rel.replace("/", os.sep))
    if not os.path.exists(fp):
        p(f"HASH_MISSING {rel}= FILE_NOT_FOUND"); continue
    got = sha256(fp).upper()
    expu = exp.upper()
    p(f"HASH {rel}: got={got} exp={expu} MATCH={got==expu}")

# R1/R2 regression prefixes (only prefix known)
reg = {
 "app/application.py": "6CE22F7D",
 "app/widgets/settings_dialog.py": "530F3D4C",
 "app/service_facade.py": "453E6D00",
 "services/game_system.py": "CD02A9F7",
 "services/dual_track.py": "5C1651DB",
 "services/affection_engine.py": "73B49A21",
}
p("--- R1/R2 regression prefix ---")
for rel, exp in reg.items():
    fp = os.path.join(ROOT, rel.replace("/", os.sep))
    if not os.path.exists(fp):
        p(f"REG_MISSING {rel}= FILE_NOT_FOUND"); continue
    got = sha256(fp).upper()
    p(f"REG {rel}: got={got} exp_prefix={exp} PREFIX_MATCH={got.startswith(exp.upper())}")

# loveai_gpt batch spot checks (prefix...suffix from md)
p("--- loveai_gpt batch spot check (prefix/suffix) ---")
gpt = {
 "services/loveai_gpt/c/auto_compare.py": ("1CE3B8B6", "2A57"),
 "services/loveai_gpt/python/analyze_corpus.py": ("59B28AEB", "A8315"),
 "services/loveai_gpt/python/_verify_franken_fallback.py": ("C579C0F9", "07FF"),
 "services/loveai_gpt/pipelines/daily_retrain_workflow.json": ("1444ACEE", "438E5"),
 "services/loveai_gpt/data/_inspect_tok.py": ("1230C37A", "1C6E"),
 "services/loveai_gpt/python/vector_memory.py": ("D236B682", "1A6"),
 "services/loveai_gpt/python/teacher_generate.py": ("7861312D", "D660"),
 "services/loveai_gpt/python/ocr_franken.py": ("A1A6ACA3", "575A3"),
 "services/loveai_gpt/python/wechat_db_export.py": ("490962D1", "DA5E"),
}
for rel,(pre,suf) in gpt.items():
    fp = os.path.join(ROOT, rel.replace("/", os.sep))
    if not os.path.exists(fp):
        p(f"GPT_MISSING {rel}= FILE_NOT_FOUND"); continue
    got = sha256(fp).upper()
    pm = got.startswith(pre.upper())
    sm = got.endswith(suf.upper())
    p(f"GPT {rel}: got={got} pre={pre} matchP={pm} suf={suf} matchS={sm}")

with open(os.path.join(ROOT, "work_logs", "_r3_verify_out.txt"), "w", encoding="utf-8") as f:
    f.write(out.getvalue())
print("\nWROTE _r3_verify_out.txt")

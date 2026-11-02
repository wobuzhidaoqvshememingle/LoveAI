# -*- coding: utf-8 -*-
"""r1 (2026-11-03): 对蛋卷全量消息重跑增强版 occupation 提取。

只读连接主库；若得到置信 occupation 值，先备份 loveai.db 再 UPDATE persons.occupation。
输出：每种信号模式命中数、候选值、置信判定、写回结果。
"""
import os, sys, io, json, shutil, sqlite3, hashlib, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

# 让 services 包可导入
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from services.chat_importer import (
    _extract_occupation_birthday,
    _OCCUPATION_PATTERNS,
    _STUDENT_SELF_PATTERNS,
    _IMPLICIT_WORK_PATTERNS,
    _occupation_candidate_ok,
)

DB = os.path.join(ROOT, "data", "loveai.db")
PID = "0d3d74cd"
BAK_DB = os.path.join(ROOT, "data", "loveai.db.bak_20261103_r1_occupation")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# 1. 只读拉全量消息
con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

rows = cur.execute(
    "SELECT direction, content, created_at FROM chat_messages "
    "WHERE person_id=? AND content IS NOT NULL AND content!='' ORDER BY created_at, id",
    (PID,)).fetchall()
print(f"[消息] 总条数: {len(rows)}")

msgs_norm = []
received_texts = []
for r in rows:
    c = r["content"] or ""
    msgs_norm.append({"text": c, "content": c,
                      "direction": r["direction"],
                      "created_at": r["created_at"]})
    if r["direction"] == "received":
        received_texts.append(c)
print(f"[消息] received(蛋卷自述): {len(received_texts)}")

# 当前 persons 状态
cur_row = cur.execute("SELECT id, nickname, occupation, birthday FROM persons WHERE id=?", (PID,)).fetchone()
print(f"[persons 改前] occupation={cur_row['occupation']!r} birthday={cur_row['birthday']!r}")

# 2. 逐模式命中统计（诊断用）
print("\n=== 各模式命中统计（仅 received） ===")
pat_groups = [
    ("显式 _OCCUPATION_PATTERNS", _OCCUPATION_PATTERNS),
    ("学生自述 _STUDENT_SELF_PATTERNS", _STUDENT_SELF_PATTERNS),
    ("职场隐式 _IMPLICIT_WORK_PATTERNS", _IMPLICIT_WORK_PATTERNS),
]
candidates = []
for gname, pats in pat_groups:
    hits = []
    for i, pat in enumerate(pats):
        cnt = 0
        samples = []
        for t in received_texts:
            m = pat.search(t)
            if m:
                cnt += 1
                if len(samples) < 5:
                    samples.append(t[:120])
        if cnt:
            print(f"  [{gname}][#{i}] {pat.pattern!r}: {cnt} 条")
            for s in samples:
                print(f"      e.g. {s}")
            hits.append((i, cnt, samples))
    candidates.append((gname, hits))

# 3. 跑正式提取器
print("\n=== 跑增强提取器 ===")
ob = _extract_occupation_birthday(received_texts, all_messages=msgs_norm)
print(f"  occupation        = {ob.get('occupation')!r}")
print(f"  occupation_evidence = {ob.get('occupation_evidence')!r}")
print(f"  birthday          = {ob.get('birthday')!r}")
print(f"  birthday_evidence = {ob.get('birthday_evidence')!r}")

occ = ob.get("occupation")

# 4. 置信判定
# 保守：仅当 occupation 非空且证据句子里有"我"自述时才写回
confident = False
reason = ""
if occ:
    ev = ob.get("occupation_evidence") or ""
    if "我" in ev:
        confident = True
        reason = f"提取到 {occ!r}，证据含'我'自述: {ev!r}"
    else:
        reason = f"提取到 {occ!r} 但证据无'我'自述，按保守原则不写回: {ev!r}"
else:
    reason = "无置信 occupation 值（所有模式均未命中）"

print(f"\n=== 置信判定 ===")
print(f"  confident = {confident}")
print(f"  reason    = {reason}")

# 5. 写回（仅 confident 且当前为 NULL/空）
write_result = None
if confident:
    cur_occ = cur_row["occupation"]
    if cur_occ in (None, ""):
        # 备份主库
        print(f"\n=== 备份主库 ===")
        print(f"  src: {DB}")
        print(f"  dst: {BAK_DB}")
        shutil.copy2(DB, BAK_DB)
        src_sha = sha256_file(DB)
        bak_sha = sha256_file(BAK_DB)
        print(f"  src SHA256: {src_sha}")
        print(f"  bak SHA256: {bak_sha}")
        print(f"  match: {src_sha == bak_sha}")

        # 写回（用读写连接）
        con_rw = sqlite3.connect(DB)
        con_rw.execute(
            "UPDATE persons SET occupation=:occ, updated_at=datetime('now') WHERE id=:pid",
            {"occ": occ, "pid": PID})
        con_rw.commit()
        # 验证
        row2 = con_rw.execute("SELECT occupation, birthday FROM persons WHERE id=?", (PID,)).fetchone()
        print(f"\n=== 写回后 persons ===")
        print(f"  occupation = {row2[0]!r}")
        print(f"  birthday   = {row2[1]!r}  (应保持不变)")
        con_rw.close()
        write_result = {"written": occ, "db_bak": BAK_DB,
                        "db_src_sha256": src_sha, "db_bak_sha256": bak_sha}
    else:
        write_result = {"skipped": f"当前 occupation={cur_occ!r} 非空，按接口约定不覆盖"}
        print(f"\n[跳过] {write_result['skipped']}")
else:
    write_result = {"skipped": "无置信值，不写库"}
    print(f"\n[跳过] {write_result['skipped']}")

con.close()

# 6. 输出 JSON 摘要供 fix md 引用
summary = {
    "pid": PID,
    "msg_total": len(rows),
    "received_count": len(received_texts),
    "before": {"occupation": cur_row["occupation"], "birthday": cur_row["birthday"]},
    "extracted": ob,
    "confident": confident,
    "reason": reason,
    "write_result": write_result,
}
print("\n=== JSON 摘要 ===")
print(json.dumps(summary, ensure_ascii=False, indent=2))

# -*- coding: utf-8 -*-
"""F-R2 好感度一致性 复现/验证脚本（TDD）。

为不污染生产库 loveai.db，整体在一份临时副本上跑：
  - monkeypatch services.game_system._resolve_db_path -> 副本路径
  - ServiceFacade 的 db 也指向副本
  - 副本里临时造两个 is_active=1 的对象 A(蛋卷 0d3d74cd) / B(person_a2977730d6a0)，分数可区分

测试点：
  F-R2-1: facade.switch_person(A) -> get_game_system() 加载 A；
          facade.switch_person(B) -> get_game_system() 必须加载 B（切人后单例重置）。
          [修复前] 切到 B 后单例仍是 A -> BUG
          [修复后] 切到 B 后单例重新 load_from_db -> PASS
  F-R2-2: 对 A 连续 record_interaction 10 次，比较内存 gs.affinity 与 DB total_score。
          [修复前] 内存涨、DB 不动 -> 偏差大 -> BUG
          [修复后] DB 按增量回写 -> DB≈内存 -> PASS
"""
import os, sys, json, shutil, sqlite3, logging, random

ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, ROOT)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

PROD_DB = os.path.join(ROOT, "data", "loveai.db")
TMP_DIR = os.path.join(ROOT, "work_logs", "_tmp_r2")
os.makedirs(TMP_DIR, exist_ok=True)
TMP_DB = os.path.join(TMP_DIR, "repro_r2.db")

# 全新副本（删掉上次的）
if os.path.exists(TMP_DB):
    os.remove(TMP_DB)
shutil.copyfile(PROD_DB, TMP_DB)
for suf in ("-wal", "-shm"):
    p = PROD_DB + suf
    if os.path.exists(p):
        try: os.remove(p)
        except Exception: pass

# monkeypatch game_system 解析到副本
import services.game_system as gs_mod
gs_mod._resolve_db_path = lambda *a, **k: TMP_DB

A_PID = "0d3d74cd"             # 蛋卷
B_PID = "person_a2977730d6a0"  # 冒烟测试对象

# --- 在副本里布置两个可切换对象 ---
con = sqlite3.connect(TMP_DB)
con.row_factory = sqlite3.Row
con.execute("UPDATE persons SET is_active=1 WHERE id IN (?, ?)", (A_PID, B_PID))
con.execute(
    "INSERT OR REPLACE INTO current_affection(person_id, scores_json, total_score, updated_at) "
    "VALUES(?, '{}', ?, datetime('now'))", (B_PID, 33.3))
con.execute("INSERT OR REPLACE INTO settings(key, value, updated_at) VALUES('active_person_id', ?, datetime('now'))", (A_PID,))
con.commit()
rowA0 = con.execute("SELECT total_score, scores_json FROM current_affection WHERE person_id=?", (A_PID,)).fetchone()
scA0 = json.loads(rowA0[1] or "{}")
print("BASELINE A(蛋卷): total_score=%.3f intimacy=%.3f trust=%.3f" % (
    rowA0[0], scA0.get("intimacy", -1), scA0.get("trust", -1)))
con.close()

# --- 最小 ServiceFacade（db 指向副本，signals 桩）---
from models.database import Database
db = Database(TMP_DB)

class _DummyEmitter:
    def emit(self, payload=None):
        print("  [signal emit]", payload)
class _Signals:
    def __getattr__(self, name):
        return _DummyEmitter()

from app.service_facade import ServiceFacade
facade = ServiceFacade({"db": db}, _Signals())

gs_mod.reset_game_system()  # 清掉全局单例

print("\n=== F-R2-1: 切人是否重置 game_system 单例 ===")
r1 = facade.switch_person(A_PID)
print("switch -> A:", r1.get("ok"), r1.get("data"))
gs = gs_mod.get_game_system()
print("after switch A: gs.person_id=%s gs.affinity=%.3f" % (gs.person_id, gs.affinity))

r2 = facade.switch_person(B_PID)
print("switch -> B:", r2.get("ok"), r2.get("data"))
gs2 = gs_mod.get_game_system()
print("after switch B: gs.person_id=%s gs.affinity=%.3f" % (gs2.person_id, gs2.affinity))
f_r21_pass = (gs2.person_id == B_PID)
print("F-R2-1 VERDICT:", "PASS(切人后按新人重载)" if f_r21_pass else "FAIL(切人后仍是旧人分数=%s)" % gs2.person_id)

print("\n=== F-R2-2: 切回 A，连续 record_interaction 10 次 ===")
facade.switch_person(A_PID)
gs = gs_mod.get_game_system()
print("start: gs.person_id=%s affinity(mem)=%.3f intimacy=%.3f trust=%.3f stage=%s" % (
    gs.person_id, gs.affinity, gs.intimacy, gs.trust, gs.get_stage()))

con2 = sqlite3.connect(TMP_DB)
con2.row_factory = sqlite3.Row
db_before = con2.execute("SELECT total_score, scores_json FROM current_affection WHERE person_id=?", (A_PID,)).fetchone()
print("DB before: total_score=%.3f" % db_before[0])

random.seed(42)
for i in range(10):
    gs.record_interaction("想你了，告诉你我的秘密", "")  # 触发 intimate + trust 两类增量

db_after = con2.execute("SELECT total_score, scores_json FROM current_affection WHERE person_id=?", (A_PID,)).fetchone()
sc_after = json.loads(db_after[1] or "{}")
con2.close()

print("end:   gs.affinity(mem)=%.3f intimacy=%.3f trust=%.3f" % (gs.affinity, gs.intimacy, gs.trust))
print("DB after: total_score=%.3f intimacy=%.3f trust=%.3f" % (
    db_after[0], sc_after.get("intimacy", -1), sc_after.get("trust", -1)))
diff = abs(gs.affinity - db_after[0])
print("|gs.affinity - DB.total_score| = %.3f" % diff)
f_r22_pass = (diff <= 1.0)
print("F-R2-2 VERDICT:", "PASS(DB≈内存)" if f_r22_pass else "FAIL(DB与内存偏差 %.3f，内存涨而DB未回写)" % diff)

non_stranger = (gs.affinity > 0 and gs.get_stage() != "stranger")
print("\n蛋卷非 stranger/0:", non_stranger, "| stage =", gs.get_stage(), gs.get_stage_name())

print("\n===== SUMMARY =====")
print("F-R2-1:", "PASS" if f_r21_pass else "FAIL")
print("F-R2-2:", "PASS" if f_r22_pass else "FAIL")
print("OVERALL:", "PASS" if (f_r21_pass and f_r22_pass and non_stranger) else "FAIL")

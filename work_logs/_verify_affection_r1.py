# -*- coding: utf-8 -*-
"""R1 好感度桥接验证（只读：仅 SELECT，不 UPDATE/INSERT）。

口径（沿用 fix_20261103_0125_p1_affection_bridge.md）：
  active_person_id=0d3d74cd（蛋卷）-> game_system 单例 load_from_db()
  期望：非 stranger/0，affinity≈62.1，stage=close 或 亲密。
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 先只读快照 DB 侧基准
import sqlite3
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
row = con.execute(
    "SELECT value FROM settings WHERE key='active_person_id'"
).fetchone()
print("DB settings.active_person_id =", row[0] if row else None)
pid = row[0]
row2 = con.execute(
    "SELECT total_score, scores_json FROM current_affection WHERE person_id=?",
    (pid,),
).fetchone()
print("DB current_affection.total_score =", row2[0])
sc = json.loads(row2[1])
print("DB scores_json intimacy =", sc.get("intimacy"), " trust =", sc.get("trust"))
con.close()

# 再走 game_system 单例 load_from_db（内部只 SELECT）
from services.game_system import get_game_system, reset_game_system
reset_game_system()          # 清掉单例，强制重新 load_from_db
gs = get_game_system()       # 首次构造自动 load_from_db

print("\n=== game_system 单例 load_from_db 后 ===")
print("person_id :", gs.person_id)
print("affinity  :", gs.affinity)
print("intimacy  :", gs.intimacy)
print("trust     :", gs.trust)
print("stage     :", gs.get_stage(), "(", gs.get_stage_name(), ")")
print("dialogue_context:")
print(gs.get_dialogue_context())

ok = (gs.affinity > 0 and gs.get_stage() != "stranger"
      and abs(gs.affinity - 62.1) < 1.0 and gs.get_stage() in ("close", "lover"))
print("\nVERDICT:", "PASS" if ok else "FAIL")

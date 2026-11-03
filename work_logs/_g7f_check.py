import sqlite3, os, glob
root = r"F:\LoveAI_Portable\LoveAI-v2"
print("=== P0-1: retention 备份文件查找 ===")
for pat in ["data/loveai.db.bak_20261102*", "data/*before_groupchat*", "**/*before_groupchat*"]:
    hits = glob.glob(os.path.join(root, pat), recursive=True)
    for h in hits:
        print(" ", h, os.path.getsize(h))
if not any(glob.glob(os.path.join(root, p), recursive=True) for p in ["data/loveai.db.bak_20261102*", "**/*before_groupchat*"]):
    print("  (无 before_groupchat_purge 备份文件)")

print("=== P0-3: 蛋卷 persons 画像字段 ===")
c = sqlite3.connect(f"file:{root}/data/loveai.db?mode=ro", uri=True)
c.row_factory = sqlite3.Row
cols = [r[1] for r in c.execute("PRAGMA table_info(persons)").fetchall()]
print("  persons columns:", cols)
r = dict(c.execute("SELECT * FROM persons WHERE id='0d3d74cd'").fetchone())
print("  蛋卷 selected:", {k: r.get(k) for k in ["id","relationship_stage","relationship_status","occupation","birthday","name","nickname"] if k in r})
print("  persons total:", c.execute("SELECT COUNT(*) FROM persons").fetchone()[0])
print("  chat_messages:", c.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0])
print("  current_affection rows:", c.execute("SELECT COUNT(*) FROM current_affection").fetchone()[0])
print("  total_score:", c.execute("SELECT total_score FROM current_affection WHERE person_id='0d3d74cd'").fetchone()[0])

print("=== P1-4: game_system 桥接（stranger/0?） ===")
# game_system 单例是否按 person_id 桥接
try:
    import sys; sys.path.insert(0, root)
    from services.game_system import GameSystem
    gs = GameSystem(c)
    st = gs.get_status_summary("0d3d74cd") if hasattr(gs, 'get_status_summary') else gs.get_level_status("0d3d74cd")
    print("  game_system status:", {k: st.get(k) for k in list(st)[:8]} if isinstance(st, dict) else st)
except Exception as e:
    print("  game_system check error:", type(e).__name__, str(e)[:200])

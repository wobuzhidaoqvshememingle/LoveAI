"""P2-9 smoke: 建临时 db，写 outcome 3 条（chosen_idx=1），再查 style_preference。"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.database import Database


def main():
    fd, path = tempfile.mkstemp(suffix=".db", prefix="p2_9_smoke_")
    os.close(fd)
    try:
        db = Database(path)
        db.init_tables()

        # 验证表建出来了
        rows = db.fetch_all(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='chat_outcome_log'"
        )
        print("[1] chat_outcome_log 表存在:", rows)
        assert rows, "表未创建"

        # 无记录返回 {}
        pref0 = db.get_style_preference("p_demo")
        print("[2] 空表偏好:", pref0)
        assert pref0 == {}, f"空表应返回 {{}}, got {pref0}"

        # 写 3 条候选，chosen_idx=1（幽默）
        candidates = [
            {"text": "晚上吃了吗", "style_id": "s_gentle", "style_name": "温柔"},
            {"text": "在干嘛，想你", "style_id": "s_funny", "style_name": "幽默"},
            {"text": "出来见一面", "style_id": "s_direct", "style_name": "直球"},
        ]
        db.log_outcome(person_id="p_demo", context="对方说在加班",
                       candidates=candidates, chosen_idx=1)

        # 再写一轮，chosen_idx=0（温柔）
        db.log_outcome(person_id="p_demo", context="",
                       candidates=candidates, chosen_idx=0)

        # 验证落库行数
        cnt = db.fetch_one("SELECT COUNT(*) AS c FROM chat_outcome_log")
        print("[3] 落库总行数:", cnt)
        assert cnt["c"] == 6, f"应为 6 行，实际 {cnt['c']}"

        # 验证 chosen 分布
        dist = db.fetch_all(
            "SELECT candidate_style, chosen, COUNT(*) AS c FROM chat_outcome_log "
            "WHERE person_id='p_demo' GROUP BY candidate_style, chosen ORDER BY candidate_style, chosen"
        )
        print("[4] chosen 分布:")
        for d in dist:
            print("   ", d)

        # 验证 get_style_preference
        pref = db.get_style_preference("p_demo", limit=100)
        print("[5] style_preference:", pref)
        assert pref.get("温柔") == 1, f"温柔 chosen 应=1, got {pref}"
        assert pref.get("幽默") == 1, f"幽默 chosen 应=1, got {pref}"
        assert pref.get("直球") == 0 or "直球" not in pref, f"直球 chosen 应=0, got {pref}"

        # 验证异常隔离：坏入参不应 raise
        db.log_outcome(person_id="x", context="", candidates=None, chosen_idx=0)
        db.log_outcome(person_id="x", context="", candidates=[1, 2, 3], chosen_idx=0)
        print("[6] 异常入参隔离 OK")

        print("\n=== P2-9 smoke ALL PASS ===")
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


if __name__ == "__main__":
    main()

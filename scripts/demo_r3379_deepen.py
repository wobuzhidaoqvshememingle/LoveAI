# -*- coding: utf-8 -*-
r"""R3.3-79 深化补充（⑧~⑫）端到端演示：NPC 侧写/可信度/矛盾检测/事件驱动。

跑法（项目根）：
    & ".venv\Scripts\python.exe" scripts\demo_r3379_deepen.py

覆盖：
  ⑧ 全节点侧写挂载：每个 NPC 挂完整侧写字典（personality/values/speech_style/...）
  ⑨ 可信度加权：每条侧写条目带 source + credibility
  ⑩ 动态更新+矛盾检测：新信息与旧条目语义冲突时自动标记降级
  ⑪ 事件驱动整张网联动：NPC 事件通过桥接层派生任务
  ⑫ to_dict 输出含 profile/events，前端可消费
"""
from __future__ import annotations

import os, sys, json, shutil, tempfile

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from models.database import Database  # noqa: E402
from services.affection_engine import AffectionEngine  # noqa: E402
from services.task_engine import TaskEngine  # noqa: E402
from services.memory_service import MemoryService  # noqa: E402
from services.direction_compass import DirectionCompass  # noqa: E402
from services.relationship_graph import RelationshipGraph  # noqa: E402
from services.six_layer_persona import SixLayerProfile  # noqa: E402
from services import script_library  # noqa: E402
from services.bridges import build_bridge_network  # noqa: E402

PID = "r3379_deepen_demo"


def main() -> int:
    tmpdir = tempfile.mkdtemp(prefix="loveai_r3379_deepen_")
    failures: list[str] = []
    printed: list[str] = []

    def check(name: str, cond: bool, detail: str = ""):
        mark = "PASS" if cond else "FAIL"
        if not cond:
            failures.append(f"{name}: {detail}")
        printed.append(f"  [{mark}] {name} {detail}")

    try:
        db = Database(os.path.join(tmpdir, "r3379d.db"))
        db.init_tables()
        db.execute("INSERT INTO persons(id, nickname) VALUES(:p, :n)",
                   {"p": PID, "n": "小雨"})
        low = {d: 25.0 for d in AffectionEngine.WEIGHTS}
        db.execute(
            "INSERT OR REPLACE INTO current_affection(person_id, scores_json) "
            "VALUES(:p, :s)", {"p": PID, "s": json.dumps(low)})

        print("=" * 68)
        print("R3.3-79 深化补充：NPC 侧写/可信度/矛盾检测/事件驱动 演示")
        print("=" * 68)

        g = RelationshipGraph(center_id="me")
        n_target = g.add_node("小雨", "暧昧对象", intimacy=70)
        n_bff = g.add_node("闺蜜", "朋友", intimacy=80)
        n_ex = g.add_node("前任", "前任", intimacy=30)

        # ====== ⑧ 全节点侧写挂载 ====== #
        g.add_profile_entry(n_target, "personality", "外向开朗，喜欢户外活动",
                            source="firsthand", credibility="high",
                            evidence=["她自己说喜欢爬山"])
        g.add_profile_entry(n_target, "values", "重视家庭，想早点稳定下来",
                            source="firsthand", credibility="high",
                            evidence=["她说想两年内结婚"])
        g.add_profile_entry(n_target, "speech_style", "说话直接，不爱绕弯子",
                            source="observed", credibility="medium")
        g.add_profile_entry(n_target, "likes_peeves", "讨厌迟到和画大饼",
                            source="observed", credibility="medium")
        g.add_profile_entry(n_target, "attitude_to_user", "目前有好感，愿意多了解",
                            source="ai_inferred", credibility="medium")
        prof = g.get_profile(n_target)
        check("⑧ 节点挂载完整侧写(5个字段)", len(prof.entries) == 5,
              f"entries={len(prof.entries)} 个")

        # ====== ⑨ 可信度加权 ====== #
        e0 = prof.entries[0]
        check("⑨ 每条条目有 source+credibility",
              e0.source == "firsthand" and e0.credibility == "high"
              and prof.entries[2].source == "observed",
              f"e0: source={e0.source} cred={e0.credibility}")

        # ====== ⑩ 动态更新+矛盾检测 ====== #
        # 先记录旧条目
        old_entry = prof.entries[0]  # personality: 外向开朗
        # 新信息：第三方说她其实很内向
        new_entry = g.add_profile_entry(n_target, "personality", "其实很内向安静，人多时会紧张",
                                        source="third_party", credibility="medium",
                                        evidence=["闺蜜私下说的"])
        updated_prof = g.get_profile(n_target)
        old_updated = [e for e in updated_prof.entries if e is old_entry][0]
        check("⑩a 旧条目标记矛盾+降级",
              old_updated.is_contradiction is True
              and old_updated.credibility == "medium",  # high→medium
              f"old.is_contradiction={old_updated.is_contradiction} "
              f"old.cred={old_updated.credibility}")
        check("⑩b 新条目标记待验证",
              new_entry.credibility == "unverified",
              f"new.cred={new_entry.credibility}")
        check("⑩c 变化轨迹保留(history快照)",
              len(updated_prof.history) >= 2,
              f"history长度={len(updated_prof.history)}")
        # 不矛盾的内容正常入库
        e_normal = g.add_profile_entry(n_target, "values", "务实，不追求奢侈品",
                                        source="observed", credibility="medium")
        check("⑩d 不矛盾内容正常入库不降级",
              e_normal.credibility == "medium" and not e_normal.is_contradiction,
              f"cred={e_normal.credibility}")

        # ====== ⑪ 事件驱动 + 桥接派生任务 ====== #
        affection = AffectionEngine(db)
        task_engine = TaskEngine(db, affection, guide_engine=None, signals=None)
        memory = MemoryService(db)
        compass = DirectionCompass(db=None)
        portrait = SixLayerProfile(person_id=PID)
        net = build_bridge_network(
            affection=affection, task_engine=task_engine, compass=compass,
            memory=memory, portrait=portrait, script_lib=script_library,
            graph=g, pet_sink=None)
        bus = net["bus"]
        npc_bridge = net["bridges"]["npc_task"]

        # 记录事件到图
        g.add_event(n_bff, "friend_breakup", "闺蜜刚分手",
                    description="闺蜜上周和男朋友分手了", severity=0.7,
                    evidence=["小雨说闺蜜最近情绪不好"])
        g.add_event(n_target, "parents_pressure", "她妈催婚升级",
                    description="她妈上周又催婚了", severity=0.6)
        g.add_event(n_ex, "ex_exposure", "前任仍在纠缠",
                    description="前任还在微信上找她", severity=0.8)

        # 策略建议
        hints = g.get_strategy_hints_from_events(n_target)
        check("⑪a 事件→中性策略建议",
              len(hints) >= 1 and "催婚" in hints[0],
              f"hints={hints}")

        # 通过桥接层发布事件 → 派生软任务
        import time
        before_tasks = len(task_engine.get_active_tasks(PID))
        bus.reset_pass()
        bus.publish("NPC_EVENT_OCCURRED", {
            "person_id": PID,
            "event_type": "friend_breakup",
            "title": "闺蜜刚分手",
            "npc_name": "闺蜜",
            "timestamp": time.time(),
        })
        after_tasks = len(task_engine.get_active_tasks(PID))
        check("⑪b 事件通过桥接派生任务",
              after_tasks > before_tasks,
              f"任务数 {before_tasks} -> {after_tasks}")
        active = [t["title"] for t in task_engine.get_active_tasks(PID)]
        check("⑪c 派生任务内容匹配事件类型",
              any("闺蜜" in t or "分手" in t for t in active),
              f"样例: {[t for t in active if '闺蜜' in t or '分手' in t][:1]}")

        # recent_events 出现在 network_summary
        summ = npc_bridge.network_summary()
        check("⑪d network_summary 含 recent_events",
              "recent_events" in summ and len(summ["recent_events"]) >= 1,
              f"recent_events={len(summ.get('recent_events', []))} 条")

        # ====== ⑫ to_dict 含 profile/events（前端可消费）====== #
        d = g.to_dict()
        raw_json = json.dumps(d, ensure_ascii=False)
        node_target = [n for n in d["nodes"] if n["name"] == "小雨"][0]
        check("⑫a to_dict 节点含 profile",
              "profile" in node_target and "entries" in node_target["profile"]
              and len(node_target["profile"]["entries"]) >= 6,
              f"profile entries={len(node_target['profile']['entries'])}")
        check("⑫b to_dict 节点含 events",
              "events" in node_target and len(node_target["events"]) >= 1,
              f"events={len(node_target['events'])} 条")
        check("⑫c profile.entry 含 source/credibility 字段",
              all("source" in e and "credibility" in e
                  for e in node_target["profile"]["entries"]),
              "字段完整")
        check("⑫d 含矛盾标记的条目正确序列化",
              any(e["is_contradiction"] for e in node_target["profile"]["entries"]),
              "矛盾条目标记已落盘")
        check("⑫e JSON 全可序列化",
              bool(raw_json), "json 长度=" + str(len(raw_json)))

        # ====== 汇总 ====== #
        print("\n" + "=" * 68)
        print("\n".join(printed))
        print("=" * 68)
        if failures:
            print("结果：FAIL")
            for f in failures:
                print("  ! " + f)
            return 1
        print("结果：ALL PASS —— R3.3-79 深化补充 ⑧~⑫ 全链路验证通过")
        return 0
    finally:
        try:
            db.engine.dispose()
        except Exception:
            pass
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())

# -*- coding: utf-8 -*-
"""R3.3-79 深化补充（⑧~⑫）单元测试。

覆盖：
  - ProfileEntry / NPCProfile / NPCEvent dataclass 序列化
  - add_profile_entry：正常入库 + source/credibility 字段存在
  - 矛盾检测：同 field 对立关键词 → 旧条目标记矛盾+降级，新条目标 unverified
  - history 快照追加
  - add_event / get_recent_events / get_strategy_hints_from_events
  - to_dict() 含 profile 和 events 序列化
  - layout_graph 透传 profile/events
  - 桥接层：NPC_EVENT_OCCURRED → event_to_task → 派生软任务
  - 桥接层：network_summary 含 recent_events
"""
import os, sys, json, unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
_TESTS = os.path.dirname(os.path.abspath(__file__))
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from services.relationship_graph import (  # noqa: E402
    RelationshipGraph, ProfileEntry, NPCProfile, NPCEvent,
    layout_graph,
)


class TestProfileEntryDataclass(unittest.TestCase):
    def test_defaults(self):
        e = ProfileEntry()
        self.assertEqual(e.field, "")
        self.assertEqual(e.source, "ai_inferred")
        self.assertEqual(e.credibility, "medium")
        self.assertFalse(e.is_contradiction)
        self.assertEqual(e.contradicting_with, "")
        self.assertEqual(e.evidence, [])

    def test_to_dict(self):
        e = ProfileEntry(field="personality", content="外向开朗",
                         source="firsthand", credibility="high",
                         evidence=["她自己说的"])
        d = e.to_dict()
        self.assertEqual(d["field"], "personality")
        self.assertEqual(d["source"], "firsthand")
        self.assertEqual(d["credibility"], "high")
        self.assertEqual(d["evidence"], ["她自己说的"])
        self.assertFalse(d["is_contradiction"])


class TestNPCProfileDataclass(unittest.TestCase):
    def test_defaults(self):
        p = NPCProfile()
        self.assertEqual(p.entries, [])
        self.assertEqual(p.history, [])

    def test_to_dict(self):
        p = NPCProfile()
        p.entries.append(ProfileEntry(field="values", content="重视家庭"))
        p.history.append({"timestamp": 123.0, "entries_summary": []})
        d = p.to_dict()
        self.assertEqual(len(d["entries"]), 1)
        self.assertEqual(d["entries"][0]["content"], "重视家庭")
        self.assertEqual(len(d["history"]), 1)


class TestNPCEventDataclass(unittest.TestCase):
    def test_defaults(self):
        e = NPCEvent()
        self.assertEqual(e.event_type, "")
        self.assertEqual(e.severity, 0.5)
        self.assertEqual(e.source, "observed")

    def test_to_dict(self):
        e = NPCEvent(event_type="friend_breakup", title="闺蜜分手",
                     description="她闺蜜上周分手了", severity=0.7,
                     affects_strategy="别频繁约")
        d = e.to_dict()
        self.assertEqual(d["event_type"], "friend_breakup")
        self.assertEqual(d["title"], "闺蜜分手")
        self.assertAlmostEqual(d["severity"], 0.7)


class TestAddProfileEntry(unittest.TestCase):
    def setUp(self):
        self.g = RelationshipGraph("me")
        self.nid = self.g.add_node("小丽", "暧昧对象", 60)

    def test_add_basic_entry(self):
        e = self.g.add_profile_entry(self.nid, "personality", "外向开朗",
                                     source="firsthand", credibility="high",
                                     evidence=["她亲口说的"])
        self.assertIsNotNone(e)
        self.assertEqual(e.field, "personality")
        self.assertEqual(e.content, "外向开朗")
        self.assertEqual(e.source, "firsthand")
        self.assertEqual(e.credibility, "high")
        self.assertEqual(len(e.evidence), 1)

    def test_get_profile(self):
        self.g.add_profile_entry(self.nid, "values", "重视家庭")
        prof = self.g.get_profile(self.nid)
        self.assertIsInstance(prof, NPCProfile)
        self.assertEqual(len(prof.entries), 1)
        self.assertEqual(prof.entries[0].field, "values")

    def test_get_profile_nonexistent_node(self):
        self.assertIsNone(self.g.get_profile("nope"))

    def test_history_snapshot_appended(self):
        self.g.add_profile_entry(self.nid, "personality", "外向")
        self.g.add_profile_entry(self.nid, "values", "务实")
        prof = self.g.get_profile(self.nid)
        self.assertGreaterEqual(len(prof.history), 2)
        # 快照含 entries_summary
        last = prof.history[-1]
        self.assertIn("entries_summary", last)
        self.assertEqual(len(last["entries_summary"]), 2)

    def test_contradiction_detection(self):
        """同 field 对立关键词 → 旧条目标矛盾+降级，新条目降 unverified。"""
        old = self.g.add_profile_entry(self.nid, "personality", "外向开朗",
                                       credibility="high")
        self.assertFalse(old.is_contradiction)
        # 新增对立内容
        new = self.g.add_profile_entry(self.nid, "personality", "内向安静",
                                       source="third_party")
        # 旧条目被标记
        old_lookup = [e for e in self.g.get_profile(self.nid).entries
                      if e is old][0]
        self.assertTrue(old_lookup.is_contradiction)
        self.assertEqual(old_lookup.credibility, "medium")  # high→medium
        self.assertTrue(old_lookup.contradicting_with)
        # 新条目降为 unverified
        self.assertEqual(new.credibility, "unverified")

    def test_no_contradiction_different_field(self):
        """不同 field 不触发矛盾。"""
        self.g.add_profile_entry(self.nid, "personality", "外向")
        e2 = self.g.add_profile_entry(self.nid, "values", "开放")
        self.assertFalse(e2.is_contradiction)
        self.assertEqual(e2.credibility, "medium")  # 默认，未降级

    def test_no_contradiction_similar_content(self):
        """同 field 不矛盾的内容不触发。"""
        self.g.add_profile_entry(self.nid, "personality", "外向开朗")
        e2 = self.g.add_profile_entry(self.nid, "personality", "活泼爱笑")
        self.assertFalse(e2.is_contradiction)

    def test_nonexistent_node_returns_none(self):
        self.assertIsNone(self.g.add_profile_entry("nope", "p", "x"))


class TestAddEvents(unittest.TestCase):
    def setUp(self):
        self.g = RelationshipGraph("me")
        self.nid = self.g.add_node("小丽", "暧昧对象", 60)

    def test_add_basic_event(self):
        evt = self.g.add_event(self.nid, "friend_breakup", "闺蜜分手",
                               description="她闺蜜上周分手", severity=0.7)
        self.assertIsNotNone(evt)
        self.assertEqual(evt.event_type, "friend_breakup")
        self.assertEqual(evt.title, "闺蜜分手")
        # 自动填充了 affects_strategy
        self.assertTrue(evt.affects_strategy)
        self.assertIn("闺蜜", evt.affects_strategy)

    def test_add_event_custom_strategy(self):
        evt = self.g.add_event(self.nid, "milestone", "第一次约会",
                               affects_strategy="把握节奏")
        self.assertEqual(evt.affects_strategy, "把握节奏")

    def test_get_recent_events_ordered(self):
        import time
        self.g.add_event(self.nid, "emotion_crisis", "情绪低落1")
        time.sleep(0.01)
        self.g.add_event(self.nid, "relationship_change", "关系变化2")
        recent = self.g.get_recent_events(self.nid, limit=5)
        self.assertEqual(len(recent), 2)
        # 最新的在前
        self.assertEqual(recent[0].title, "关系变化2")

    def test_get_recent_events_limit(self):
        for i in range(8):
            self.g.add_event(self.nid, "milestone", f"事件{i}")
        recent = self.g.get_recent_events(self.nid, limit=3)
        self.assertEqual(len(recent), 3)

    def test_get_recent_events_empty_node(self):
        self.assertEqual(self.g.get_recent_events("nope"), [])

    def test_strategy_hints_from_events(self):
        self.g.add_event(self.nid, "friend_breakup", "闺蜜分手")
        self.g.add_event(self.nid, "ex_exposure", "前任纠缠")
        hints = self.g.get_strategy_hints_from_events(self.nid)
        self.assertGreaterEqual(len(hints), 2)
        self.assertTrue(any("闺蜜" in h for h in hints))
        self.assertTrue(any("前任" in h for h in hints))

    def test_strategy_hints_empty(self):
        self.assertEqual(self.g.get_strategy_hints_from_events(self.nid), [])


class TestToDictWithProfileAndEvents(unittest.TestCase):
    def test_to_dict_includes_profile_events(self):
        g = RelationshipGraph("me")
        nid = g.add_node("小丽", "朋友", 60)
        g.add_profile_entry(nid, "personality", "外向", source="firsthand",
                            credibility="high")
        g.add_event(nid, "parents_pressure", "催婚升级", severity=0.8)
        d = g.to_dict()
        node = d["nodes"][0]
        # profile 序列化
        self.assertIn("profile", node)
        self.assertIn("entries", node["profile"])
        self.assertEqual(len(node["profile"]["entries"]), 1)
        self.assertEqual(node["profile"]["entries"][0]["field"], "personality")
        self.assertIn("history", node["profile"])
        # events 序列化
        self.assertIn("events", node)
        self.assertEqual(len(node["events"]), 1)
        self.assertEqual(node["events"][0]["event_type"], "parents_pressure")
        # JSON 可序列化
        s = json.dumps(d, ensure_ascii=False)
        self.assertTrue(s)

    def test_layout_passes_through_profile_events(self):
        g = RelationshipGraph("me")
        a = g.add_node("A", "朋友", 60)
        g.add_profile_entry(a, "values", "务实")
        g.add_event(a, "emotion_crisis", "情绪低落")
        laid = layout_graph(g.to_dict(), iterations=10, seed=1)
        node = [n for n in laid["nodes"] if n["id"] == a][0]
        self.assertIn("profile", node)
        self.assertIn("events", node)
        self.assertIn("entries", node["profile"])
        self.assertEqual(len(node["events"]), 1)


class TestBridgeEventToTask(unittest.TestCase):
    """桥接层事件→任务派生集成测试（headless 真接线）。"""

    def setUp(self):
        from services import script_library
        from services.bridges import build_bridge_network
        from test_bridges import BridgesHarness, PID
        self.PID = PID
        self.base = BridgesHarness()
        from services.relationship_graph import RelationshipGraph
        self.graph = RelationshipGraph("me")
        self.nid = self.graph.add_node("小丽", "暧昧对象", 60)
        self.graph.add_node("闺蜜", "朋友", 60)
        self.net = build_bridge_network(
            affection=self.base.affection, task_engine=self.base.tasks,
            compass=self.base.compass, memory=self.base.memory,
            portrait=self.base.portrait, script_lib=script_library,
            graph=self.graph, pet_sink=self.base.pet_sink)
        self.bus = self.net["bus"]
        self.bridge = self.net["bridges"]["npc_task"]
        self.tasks = self.base.tasks

    def tearDown(self):
        self.base.cleanup()

    def test_event_derives_soft_task(self):
        import time
        before = len(self.tasks.get_active_tasks(self.PID))
        self.bus.reset_pass()
        self.bus.publish("NPC_EVENT_OCCURRED", {
            "person_id": self.PID,
            "event_type": "friend_breakup",
            "title": "闺蜜分手",
            "npc_name": "闺蜜",
            "timestamp": time.time(),
        })
        after = len(self.tasks.get_active_tasks(self.PID))
        self.assertGreater(after, before, "事件未派生软任务")
        titles = [t["title"] for t in self.tasks.get_active_tasks(self.PID)]
        self.assertTrue(any("闺蜜" in t or "分手" in t for t in titles), titles)

    def test_event_network_summary_has_recent_events(self):
        import time
        self.bus.reset_pass()
        self.bus.publish("NPC_EVENT_OCCURRED", {
            "person_id": self.PID,
            "event_type": "ex_exposure",
            "title": "前任纠缠",
            "npc_name": "",
            "timestamp": time.time(),
        })
        summ = self.bridge.network_summary()
        self.assertIn("recent_events", summ)
        self.assertGreaterEqual(len(summ["recent_events"]), 1)
        self.assertEqual(summ["recent_events"][-1]["event_type"], "ex_exposure")


if __name__ == "__main__":
    unittest.main(verbosity=2)

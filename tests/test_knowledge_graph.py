# -*- coding: utf-8 -*-
"""KnowledgeGraph 单元测试：联想、知识缺口、统计、JSON 持久化。"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.knowledge_graph import KnowledgeGraph


def _built_graph():
    g = KnowledgeGraph()
    # 种子：依恋理论；中间：安全型依恋（度数高，已展开）；叶子：拥抱疗法（仅一条边，缺口）
    g.add_concept("依恋理论", {"domain": "psychology"})
    g.add_relation("依恋理论", "安全型依恋", "包含", weight=1.0)
    g.add_relation("安全型依恋", "情绪调节", "相关", weight=0.8)
    g.add_relation("情绪调节", "正念呼吸", "方法", weight=0.5)
    g.add_relation("依恋理论", "拥抱疗法", "提及", weight=0.2)
    return g


def test_add_concept_and_stats():
    g = KnowledgeGraph()
    g.add_concept("A")
    g.add_concept("B", {"note": "x"})
    g.add_relation("A", "B", "关联", weight=1.0)
    stats = g.stats()
    assert stats["nodes"] == 2
    assert stats["edges"] == 1
    assert stats["degree_distribution"] == {1: 2}


def test_associate_returns_neighbors_weight_sorted():
    g = _built_graph()
    neigh = g.associate("依恋理论")
    # 出边邻居：安全型依恋(1.0)、拥抱疗法(0.2)
    assert neigh == ["安全型依恋", "拥抱疗法"]


def test_associate_unknown_concept_returns_empty():
    g = _built_graph()
    assert g.associate("不存在的概念") == []


def test_find_gaps_finds_leaf_topics():
    g = _built_graph()
    gaps = g.find_gaps(["依恋理论"])
    # 拥抱疗法只被提了一句（叶子）→ 缺口；安全型依恋已展开，不是缺口
    assert "拥抱疗法" in gaps
    assert "安全型依恋" not in gaps
    assert "依恋理论" not in gaps  # 种子本身不算缺口


def test_find_gaps_multiple_seeds():
    g = _built_graph()
    gaps = g.find_gaps(["依恋理论", "情绪调节"])
    # 正念呼吸挂在情绪调节下、是叶子 → 缺口
    assert "正念呼吸" in gaps


def test_save_and_load_roundtrip(tmp_path):
    g = _built_graph()
    path = str(tmp_path / "kg.json")
    g.save(path)

    g2 = KnowledgeGraph()
    g2.load(path)
    assert g2.stats() == g.stats()
    assert g2.associate("依恋理论") == ["安全型依恋", "拥抱疗法"]
    assert g2.find_gaps(["依恋理论"]) == g.find_gaps(["依恋理论"])


def test_empty_graph_stats():
    g = KnowledgeGraph()
    assert g.stats() == {"nodes": 0, "edges": 0, "degree_distribution": {}}


def test_add_empty_name_rejected():
    g = KnowledgeGraph()
    try:
        g.add_concept("")
    except ValueError:
        return
    raise AssertionError("expected ValueError for empty concept name")

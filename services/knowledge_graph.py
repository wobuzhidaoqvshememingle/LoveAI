# -*- coding: utf-8 -*-
"""知识图谱记忆 —— 知识点之间的关系网。

注意：这是「知识点-关系网」，与 services/relationship_graph.py 的「社交关系图」
是两回事。这里存的是抽象知识节点（如「依恋理论」「安全型依恋」「回避型应对」）
及其关联边，用来支持 associate（联想）与 find_gaps（找知识缺口）。

纯内存 dict/set 实现，不联网、不建 GUI；save/load 用 JSON 持久化。
"""
from __future__ import annotations

import json


class KnowledgeGraph:
    """有向带权知识点图谱（associate 按无向邻居返回）。"""

    def __init__(self):
        self._nodes = {}              # name -> attrs dict
        self._adj = {}                # src -> {dst: (rel_type, weight)}

    # ------------------------------------------------------------------ API
    def add_concept(self, name: str, attrs: dict = None) -> None:
        """新增知识点；已存在则合并属性。"""
        if not isinstance(name, str) or not name:
            raise ValueError("concept name must be a non-empty string")
        self._nodes.setdefault(name, {})
        self._adj.setdefault(name, {})
        if attrs:
            self._nodes[name].update(attrs or {})

    def add_relation(self, src: str, dst: str, rel_type: str, weight: float = 1.0) -> None:
        """新增一条有向边 src -[rel_type, weight]-> dst，端点不存在则自动建点。"""
        self.add_concept(src)
        self.add_concept(dst)
        self._adj[src][dst] = (rel_type, float(weight))

    def associate(self, concept: str) -> list:
        """返回与 concept 相关联的概念（出边+入边邻居），按边权降序、名字升序。"""
        if concept not in self._nodes:
            return []
        neigh = {}
        for dst, (_, weight) in self._adj.get(concept, {}).items():
            neigh[dst] = max(neigh.get(dst, 0.0), weight)
        for src, dsts in self._adj.items():
            if concept in dsts:
                neigh[src] = max(neigh.get(src, 0.0), dsts[concept][1])
        return sorted(neigh.keys(), key=lambda n: (-neigh[n], n))

    def find_gaps(self, seed_concepts: list) -> list:
        """给定种子概念，找出知识缺口。

        缺口 = 与种子有边相连、但自身度数极低（叶子节点，除种子外几乎没有
        其他连接）的概念——说明这里「点到了名却没展开」，是待补全主题。
        """
        seeds = [s for s in (seed_concepts or []) if s in self._nodes]
        seed_set = set(seeds)
        neighbors = set()
        for s in seeds:
            for nb in self._adj.get(s, {}):
                neighbors.add(nb)
            for src, dsts in self._adj.items():
                if s in dsts:
                    neighbors.add(src)
        gaps = [n for n in neighbors if n not in seed_set and self._degree(n) <= 1]
        return sorted(gaps)

    def stats(self) -> dict:
        """返回节点数、边数与度数分布 {degree: node_count}。"""
        degree_dist = {}
        for name in self._nodes:
            d = self._degree(name)
            degree_dist[d] = degree_dist.get(d, 0) + 1
        edge_count = sum(len(dsts) for dsts in self._adj.values())
        return {
            "nodes": len(self._nodes),
            "edges": edge_count,
            "degree_distribution": dict(sorted(degree_dist.items())),
        }

    def save(self, path: str) -> None:
        """序列化为 JSON。"""
        edges = []
        for src, dsts in self._adj.items():
            for dst, (rel_type, weight) in dsts.items():
                edges.append({"src": src, "dst": dst, "rel_type": rel_type, "weight": weight})
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"nodes": self._nodes, "edges": edges}, fh, ensure_ascii=False, indent=2)

    def load(self, path: str) -> None:
        """从 JSON 恢复（覆盖当前图）。"""
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self._nodes = dict(data.get("nodes") or {})
        self._adj = {name: {} for name in self._nodes}
        for edge in data.get("edges") or []:
            src, dst = edge["src"], edge["dst"]
            self._nodes.setdefault(src, {})
            self._nodes.setdefault(dst, {})
            self._adj.setdefault(src, {})[dst] = (
                edge["rel_type"],
                float(edge.get("weight", 1.0)),
            )

    # ------------------------------------------------------------- internal
    def _degree(self, name: str) -> int:
        out_deg = len(self._adj.get(name, {}))
        in_deg = sum(1 for src, dsts in self._adj.items() if name in dsts)
        return out_deg + in_deg

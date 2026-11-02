# -*- coding: utf-8 -*-
"""
relation_graph.py — 人际关系网图存储（第四批任务5）

调研方案：LightRAG（本地文件模式）存人际关系网。
本机落地实况（如实标注）：
- lightrag-hku **1.5.7 已安装**到 python/vendor_lightrag（含 networkx/nano-vectordb 等全依赖）；
- 但 LightRAG 建图链路（insert_texts → LLM 抽取实体关系）需要 LLM 后端
  （llm_model_func，OpenAI 兼容 key），本机无可用 key/本地模型服务 → **全链路未启用**。
- 因此本文件提供两层：
  1) `RelationGraph`：**本地规则版关系图**（真实可测、无 LLM 依赖）——networkx 有向图 +
     中文规则抽取（喜欢/讨厌/是/约 等谓词）→ 实体-关系-实体三元组，JSON 持久化，
     与四层记忆 MEM_SYSTEM 联动写入。规则抽取与图查询均为真实计算，非 mock。
  2) `LightRAGAdapter`：LightRAG 接入点骨架（探测 import + 初始化注释 + 阻塞标注），
     等本机具备 LLM 后端（colibri MoE 常驻 / API key）后启用。
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
_VENDOR_LIGHTRAG = Path(__file__).resolve().parent / "vendor_lightrag"
if _VENDOR_LIGHTRAG.exists():
    sys.path.insert(0, str(_VENDOR_LIGHTRAG))

DATA_DIR = Path(r"F:\LoveAI_Portable\LoveAI-v2\data")
GRAPH_JSON = DATA_DIR / "relation_graph.json"

# 中文关系谓词表（本地规则抽取用；扩充即增强覆盖，非 LLM）
_PREDICATES = [
    ("喜欢", "like"), ("讨厌", "dislike"), ("害怕", "fear"), ("是", "is"),
    ("约好", "plan"), ("记得", "remember"), ("说过", "said"), ("想要", "want"),
    ("想", "want"), ("在", "at"), ("和", "with"), ("对", "to"),
]

# 记忆类型（与 four_layer.h 一致）：MEM_SYSTEM = 7
MEM_SYSTEM = 7


class RelationGraph:
    """本地规则版人际关系图：networkx 有向图 + 规则三元组抽取 + JSON 持久化"""

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else GRAPH_JSON
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            import networkx as nx
            self.nx = nx
        except ImportError:
            raise RuntimeError("networkx 未安装（应已随 lightrag-hku 装入 vendor_lightrag）")
        self._load()

    def _load(self):
        self.g = self.nx.DiGraph()
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                for e in data.get("edges", []):
                    self.g.add_edge(e["src"], e["dst"], rel=e["rel"])
            except Exception:
                pass  # 损坏则从空图开始（如实：不假装恢复）

    def _save(self):
        edges = [{"src": u, "rel": d["rel"], "dst": v} for u, v, d in self.g.edges(data=True)]
        self.path.write_text(
            json.dumps({"edges": edges}, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )

    @staticmethod
    def extract_triples(text: str) -> list[tuple[str, str, str]]:
        """规则抽取 (主语, 关系, 宾语)。简单启发式：<主体> <谓词> <客体>"""
        triples = []
        # 定位谓词
        for cn, rel in _PREDICATES:
            idx = text.find(cn)
            if idx <= 0:
                continue
            subj = text[:idx].strip().strip("，。！？,.")
            obj = text[idx + len(cn):].strip().strip("，。！？,.")
            if subj and obj:
                triples.append((subj, rel, obj))
        return triples

    def record(self, text: str) -> int:
        """从一句话写入关系（返回三元组数）；同步写入四层记忆 MEM_SYSTEM（try/except）"""
        triples = self.extract_triples(text)
        n = 0
        for subj, rel, obj in triples:
            # networkx 边 = (节点A, 节点B, 属性 rel)；语义 A -[rel]-> B
            self.g.add_edge(subj, obj, rel=rel)
            n += 1
        if n:
            self._save()
        # 与四层记忆联动（不破坏原链路）
        try:
            from four_layer_bridge import ingest
            ingest(text, MEM_SYSTEM, 0.4)
        except Exception:
            pass
        return n

    def query(self, entity: str) -> list[dict]:
        """查某实体的所有关系（出边 + 入边）"""
        out = [{"src": u, "rel": d["rel"], "dst": v} for u, v, d in self.g.out_edges(entity, data=True)]
        inn = [{"src": u, "rel": d["rel"], "dst": v} for u, v, d in self.g.in_edges(entity, data=True)]
        return out + inn

    def has_relation(self, src: str, rel: str, dst: str) -> bool:
        return self.g.has_edge(src, dst) and self.g[src][dst].get("rel") == rel

    def count_edges(self) -> int:
        return self.g.number_of_edges()


class LightRAGAdapter:
    """LightRAG 接入点骨架（阻塞标注：需 LLM 后端）"""

    def __init__(self):
        self.available = False
        self.lightrag = None
        try:
            import lightrag
            self.lightrag = lightrag
            self.available = True
        except Exception as e:
            self.block_reason = f"lightrag import 失败: {e}"
            return
        self.block_reason = (
            "lightrag-hku 1.5.7 已安装，但 insert_texts 建图依赖 llm_model_func"
            "（OpenAI 兼容 LLM 后端，如本地 colibri serve 或 API key）。"
            "本机当前无可用 LLM 后端 → 全链路未启用。"
            "启用条件：llm_router 的 colibri MoE 常驻（http://127.0.0.1:8000/v1）"
            "或配置 OpenAI 兼容 key 后，初始化: "
            "LightRAG(working_dir=..., llm_model_func=..., embedding_func=BgeSmallZhEmbedder().encode)"
        )


# --------------------------------------------------------------------------- #
# 自测
# --------------------------------------------------------------------------- #
def selftest() -> int:
    pass_n = fail_n = 0
    def chk(cond, name):
        nonlocal pass_n, fail_n
        if cond:
            pass_n += 1
            print(f"  PASS: {name}")
        else:
            fail_n += 1
            print(f"  FAIL: {name}")
    print("=== relation_graph selftest ===")
    # LightRAG 探测（如实报告）
    la = LightRAGAdapter()
    print(f"  INFO: lightrag-hku 可导入={la.available}")
    print(f"  INFO: 阻塞={la.block_reason}")
    # 本地规则图（真实）
    with tempfile.TemporaryDirectory(prefix="rg_") as td:
        rg = RelationGraph(path=Path(td) / "graph.json")
        n = rg.record("她喜欢猫")
        chk(n == 1, f"抽取'她喜欢猫' → 1 条三元组")
        n2 = rg.record("她讨厌蛇")
        chk(n2 == 1, "抽取'她讨厌蛇' → 1 条三元组")
        rg.record("我们约好周末去海边")
        chk(rg.count_edges() == 3, "3 条边入图")
        q = rg.query("她")
        chk(any(e["rel"] == "like" and e["dst"] == "猫" for e in q), "查询'她'含 like→猫")
        chk(any(e["rel"] == "dislike" and e["dst"] == "蛇" for e in q), "查询'她'含 dislike→蛇")
        chk(rg.has_relation("她", "like", "猫"), "has_relation 精确命中")
        # 持久化重载
        rg2 = RelationGraph(path=Path(td) / "graph.json")
        chk(rg2.count_edges() == 3, "JSON 持久化重载 3 条边")
        # 三元组抽取单元
        t = RelationGraph.extract_triples("他喜欢打篮球")
        chk(t and t[0] == ("他", "like", "打篮球"), "规则抽取'他喜欢打篮球'")
    print(f"=== selftest: {pass_n} PASS, {fail_n} FAIL ===")
    return 1 if fail_n else 0


if __name__ == "__main__":
    sys.exit(selftest())

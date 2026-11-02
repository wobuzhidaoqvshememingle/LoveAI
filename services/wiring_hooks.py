# -*- coding: utf-8 -*-
"""Group C 聚合挂载钩子（wiring hooks）。

把四个新模块以最小侵入方式挂进主流程，集中收口，避免散落式 import：

- ``TaskStateMachine``  → 长任务开始/结束 checkpoint + 断档 resume；
- ``MemoryDistiller``    → 重复操作计数，达阈值只 ``logger.info`` 蒸馏提议（不固化）；
- ``KnowledgeGraph``     → 新知识入图 + 与已有概念建边。

铁律：
- 全部懒 import + try/except 降级；任何失败退回原行为、绝不阻塞主流程；
- 持久化文件一律写到工程内 ``.state/`` 下，不碰 C 盘；
- 主流程侧用「函数内 lazy import 本模块」的方式调用，避免循环 import。
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, List, Optional, Union

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_STATE_DIR = _PROJECT_ROOT / ".state"

DEFAULT_TASK_STATE_PATH = _STATE_DIR / "runtime_task_state.json"
DEFAULT_DISTILLER_PATH = _STATE_DIR / "memory_distiller.json"
DEFAULT_KNOWLEDGE_PATH = _STATE_DIR / "knowledge_graph.json"

# 模块级单例（按 path 区分）
_sm = None
_sm_path: Optional[Path] = None
_distiller = None
_distiller_path: Optional[Path] = None
_kg = None
_kg_path: Optional[Path] = None


def _ensure_state_dir() -> Path:
    try:
        _STATE_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return _STATE_DIR


def _resolve(path: Optional[Union[str, Path]], default: Path) -> Path:
    return Path(path) if path is not None else default


# --------------------------------------------------------------------------- #
# TaskStateMachine：长任务四栏状态落盘 + 断档恢复
# --------------------------------------------------------------------------- #
def get_task_state_machine(path: Optional[Union[str, Path]] = None):
    """懒取 TaskStateMachine 单例；不可用时返回 None（调用方自行降级）。"""
    global _sm, _sm_path
    p = _resolve(path, DEFAULT_TASK_STATE_PATH)
    if _sm is not None and _sm_path == p:
        return _sm
    try:
        try:
            from services.task_state_machine import TaskStateMachine
        except ImportError:
            from .task_state_machine import TaskStateMachine
        _sm = TaskStateMachine(p)
        _sm_path = p
    except Exception as e:  # pragma: no cover - 降级路径
        logger.warning("TaskStateMachine 不可用: %s", e)
        return None
    return _sm


def task_begin(goal: str,
               todo: Optional[List[str]] = None,
               path: Optional[Union[str, Path]] = None) -> Optional[dict]:
    """任务开始：写 goal + 剩余 todo。"""
    sm = get_task_state_machine(path)
    if sm is None:
        return None
    try:
        return sm.checkpoint(goal=goal, todo=list(todo) if todo else [])
    except Exception as e:
        logger.warning("task_begin checkpoint 失败: %s", e)
        return None


def task_event(evidence: Any = None,
               decisions: Any = None,
               path: Optional[Union[str, Path]] = None) -> Optional[dict]:
    """任务进行中：追加一条已验证结论或决策记录。"""
    sm = get_task_state_machine(path)
    if sm is None:
        return None
    fields = {}
    if evidence is not None:
        fields["evidence"] = evidence
    if decisions is not None:
        fields["decisions"] = decisions
    if not fields:
        return None
    try:
        return sm.checkpoint(**fields)
    except Exception as e:
        logger.warning("task_event checkpoint 失败: %s", e)
        return None


def task_finish(evidence: Any = None,
                path: Optional[Union[str, Path]] = None) -> Optional[dict]:
    """任务结束：清空 todo，落一条完成证据。"""
    sm = get_task_state_machine(path)
    if sm is None:
        return None
    try:
        return sm.checkpoint(
            todo=[],
            evidence=evidence if evidence is not None else "任务已结束")
    except Exception as e:
        logger.warning("task_finish 失败: %s", e)
        return None


def task_resume(path: Optional[Union[str, Path]] = None) -> dict:
    """断档/重启后读回四栏状态；不可用时返回空 dict。"""
    sm = get_task_state_machine(path)
    if sm is None:
        return {}
    try:
        return sm.resume()
    except Exception as e:
        logger.warning("task_resume 失败: %s", e)
        return {}


# --------------------------------------------------------------------------- #
# MemoryDistiller：重复操作计数 + 蒸馏提议（只提议不固化）
# --------------------------------------------------------------------------- #
def _get_distiller(path: Optional[Union[str, Path]] = None):
    global _distiller, _distiller_path
    p = _resolve(path, DEFAULT_DISTILLER_PATH)
    if _distiller is not None and _distiller_path == p:
        return _distiller
    try:
        try:
            from services.memory_distiller import MemoryDistiller
        except ImportError:
            from .memory_distiller import MemoryDistiller
        d = MemoryDistiller()
        if p.exists():
            try:
                d.load_state(str(p))
            except Exception:
                pass  # 旧状态坏了就从 0 计数，不阻塞
        _distiller, _distiller_path = d, p
    except Exception as e:  # pragma: no cover - 降级路径
        logger.warning("MemoryDistiller 不可用: %s", e)
        return None
    return _distiller


def record_operation(op_key: str,
                     context: str = "",
                     path: Optional[Union[str, Path]] = None) -> None:
    """记录一次重复操作；达阈值时 logger.info 蒸馏提议（不自动固化）。"""
    d = _get_distiller(path)
    if d is None or not op_key:
        return
    try:
        d.record_operation(op_key, context)
        for cand in d.check_trigger():
            try:
                proposal = d.propose_skill(cand)
                logger.info(
                    "[蒸馏提议] 操作 '%s' 已出现 %d 次且上下文相似，"
                    "建议固化为技能 '%s'（待人工确认，不自动写入）: %s",
                    op_key, cand.get("count"),
                    proposal.get("skill_name"), cand.get("evidence_contexts"))
            except Exception as pe:
                logger.debug("蒸馏提案展开失败: %s", pe)
        try:
            _ensure_state_dir()
            d.save_state(str(_distiller_path))
        except Exception as e:
            logger.debug("distiller 状态落盘失败: %s", e)
    except Exception as e:
        logger.warning("record_operation 失败: %s", e)


# --------------------------------------------------------------------------- #
# KnowledgeGraph：新知识入图 + 建边
# --------------------------------------------------------------------------- #
def _get_kg(path: Optional[Union[str, Path]] = None):
    global _kg, _kg_path
    p = _resolve(path, DEFAULT_KNOWLEDGE_PATH)
    if _kg is not None and _kg_path == p:
        return _kg
    try:
        try:
            from services.knowledge_graph import KnowledgeGraph
        except ImportError:
            from .knowledge_graph import KnowledgeGraph
        g = KnowledgeGraph()
        if p.exists():
            try:
                g.load(str(p))
            except Exception:
                pass
        _kg, _kg_path = g, p
    except Exception as e:  # pragma: no cover - 降级路径
        logger.warning("KnowledgeGraph 不可用: %s", e)
        return None
    return _kg


def add_knowledge(concept: str,
                  related: Optional[List[str]] = None,
                  attrs: Optional[dict] = None,
                  path: Optional[Union[str, Path]] = None) -> None:
    """新知识入图：建概念节点 + 与 related 概念建边（related 自动建点）。"""
    g = _get_kg(path)
    if g is None or not concept:
        return
    try:
        g.add_concept(concept, attrs=attrs)
        for rel in (related or []):
            if rel:
                try:
                    g.add_relation(concept, rel, rel_type="related", weight=1.0)
                except Exception:
                    pass
        try:
            _ensure_state_dir()
            g.save(str(_kg_path))
        except Exception as e:
            logger.debug("knowledge graph 落盘失败: %s", e)
    except Exception as e:
        logger.warning("add_knowledge 失败: %s", e)


def knowledge_stats(path: Optional[Union[str, Path]] = None) -> dict:
    """返回知识图谱统计（节点/边/度数分布）；不可用时返回空 dict。"""
    g = _get_kg(path)
    if g is None:
        return {}
    try:
        return g.stats()
    except Exception:
        return {}

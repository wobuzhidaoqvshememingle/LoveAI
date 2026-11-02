# -*- coding: utf-8 -*-
"""指标总线（#43）——把所有情感/关系指标统一成函数式调用。

用法：
    from services.indicator_bus import (
        register_indicator, get_indicator, register_default_indicators,
    )
    register_default_indicators()          # 幂等，注册全套默认指标
    label = get_indicator("emotion_label", emotion_result=emo_dict)

设计原则：
  * 指标函数只吃 ctx dict（各上游模块的原始输出），不自己造数据、不碰 DB；
  * relation_metrics.message_sentiment 等已有函数直接复用，不重造；
  * 任何指标抛异常 → logger.warning + 返回 None，绝不炸主回复链路；
  * 同一份 ctx 下结果带缓存，避免重复计算。
"""
from __future__ import annotations

import json
import logging
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger(__name__)

_REGISTRY: Dict[str, Callable[[Dict[str, Any]], Any]] = {}
_CACHE: Dict[tuple, Any] = {}


def register_indicator(name: str, fn: Callable[[Dict[str, Any]], Any]) -> None:
    """注册指标：fn(ctx: dict) -> 指标值。重复注册同名指标为覆盖。"""
    _REGISTRY[name] = fn


def get_indicator(name: str, **ctx) -> Optional[Any]:
    """统一调用指标。带缓存；未注册/计算失败一律返回 None 并 warning。"""
    if name not in _REGISTRY:
        logger.warning("指标 %s 未注册", name)
        return None
    try:
        cache_key = (name, json.dumps(ctx, sort_keys=True,
                                      default=str, ensure_ascii=False))
    except Exception:
        cache_key = (name, str(sorted(ctx.items())))
    if cache_key in _CACHE:
        return _CACHE[cache_key]
    try:
        value = _REGISTRY[name](dict(ctx))
    except Exception as e:  # 指标兜底：失败只告警，不外抛
        logger.warning("指标 %s 计算失败：%s", name, e)
        value = None
    _CACHE[cache_key] = value
    return value


def list_indicators() -> list:
    """返回已注册指标名列表。"""
    return sorted(_REGISTRY)


def clear_cache() -> None:
    """清空调用缓存（每轮长流程开始时可主动清）。"""
    _CACHE.clear()


def _f(v: Any, default: float) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def register_default_indicators() -> None:
    """注册 #43 要求的全套指标。幂等：重复调用即覆盖同名注册。"""

    # ---- emotion（输入：emotion_analyzer.analyze 的原始 dict） ----
    def _emotion_label(ctx: Dict[str, Any]) -> str:
        r = ctx.get("emotion_result") or {}
        return r.get("label") or "neutral"
    register_indicator("emotion_label", _emotion_label)

    def _emotion_intensity(ctx: Dict[str, Any]) -> float:
        r = ctx.get("emotion_result") or {}
        return _f(r.get("intensity", 0.0), 0.0)
    register_indicator("emotion_intensity", _emotion_intensity)

    # ---- 游戏慢变量（输入：game_state dict） ----
    def _affinity(ctx: Dict[str, Any]) -> float:
        gs = ctx.get("game_state") or {}
        return _f(gs.get("affinity", 50), 50.0)
    register_indicator("affinity", _affinity)

    def _intimacy(ctx: Dict[str, Any]) -> float:
        gs = ctx.get("game_state") or {}
        return _f(gs.get("intimacy", 50), 50.0)
    register_indicator("intimacy", _intimacy)

    # ---- direction_prob ----
    # 原 chat_assist.py 里硬编码的 gap→方向概率映射，收编到这里统一维护。
    def _direction_prob(ctx: Dict[str, Any]) -> Dict[str, float]:
        cr = ctx.get("compass_result") or {}
        gaps = cr.get("gaps") or []
        if not gaps:
            return {}
        top_gap = gaps[0].get("dimension", "") if isinstance(gaps[0], dict) else ""
        if top_gap in ("trust", "safety"):
            return {"P后撤有效": 0.5, "P维稳": 0.3, "P升温": 0.2}
        if top_gap in ("intimacy", "passion"):
            return {"P升温": 0.6, "P维稳": 0.2, "P后撤有效": 0.2}
        return {"P维稳": 0.5, "P升温": 0.3, "P后撤有效": 0.2}
    register_indicator("direction_prob", _direction_prob)

    # ---- north_star（北极星 = 方向罗盘 alignment_score） ----
    def _north_star(ctx: Dict[str, Any]) -> float:
        cr = ctx.get("compass_result") or {}
        return _f(cr.get("alignment_score", 0.5), 0.5)
    register_indicator("north_star", _north_star)

    # ---- deception_risk（输入：deception_detector.analyze 原始 dict） ----
    # 量纲：deception_detector.analyze() 返回 risk_score 为 0-100；
    # 本指标对外统一归一化为 0-1（chat_assist 按 >0.6 阈值判断，strategy_recommender
    # 按 float 比较）。已全项目 grep 确认：get_indicator("deception_risk") 的唯一
    # 消费者是 chat_assist.py（0-1 量纲）；画像级 persona["deception_risk"] 是另一条
    # dict 通道（task_engine/strategy_advisor 等仍按 0-100 读 risk_score），不经本总线。
    def _deception_risk(ctx: Dict[str, Any]) -> float:
        r = ctx.get("deception_result") or {}
        return _f(r.get("risk_score", 0.0), 0.0) / 100.0
    register_indicator("deception_risk", _deception_risk)

    # ---- glide_confidence（输入：boost_glide 首选动作的序列化 dict） ----
    def _glide_confidence(ctx: Dict[str, Any]) -> float:
        r = ctx.get("glide_result") or {}
        return _f(r.get("confidence", 0.0), 0.0)
    register_indicator("glide_confidence", _glide_confidence)

    # ---- personality_type ----
    def _personality_type(ctx: Dict[str, Any]) -> str:
        return ctx.get("personality_type") or "secure"
    register_indicator("personality_type", _personality_type)

    # ---- current_stuck_point（输入：compass_result） ----
    def _current_stuck_point(ctx: Dict[str, Any]) -> str:
        cr = ctx.get("compass_result") or {}
        sp = cr.get("stuck_point")
        if isinstance(sp, dict):
            return sp.get("type", "") or ""
        return sp or ""
    register_indicator("current_stuck_point", _current_stuck_point)

    # ---- 复用 relation_metrics.message_sentiment（不重造情感打分轮子） ----
    def _message_ps(ctx: Dict[str, Any]) -> float:
        text = ctx.get("user_message") or ""
        from services.relation_metrics import message_sentiment
        return _f(message_sentiment(text).get("ps", 0.0), 0.0)
    register_indicator("message_ps", _message_ps)

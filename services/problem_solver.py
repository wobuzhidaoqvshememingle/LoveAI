# -*- coding: utf-8 -*-
"""问题解决补足闭环（通道库）。

铁律：「信息不足/失败」≠ 终点。
按场景从 CHANNELS 取通道列表（每场景 ≥3 条，按优先级排序）依次尝试；
某通道失败即自动换下一条实现路径；穷尽全部通道后才允许如实报「做不到」。
打通后 record_workaround(scenario, channel) 固化回写，供下次直接复用。

本模块不发任何网络请求：通道是策略枚举，实际执行由注入的 attempt_fn 完成。
纯标准库，import 无副作用。
"""
from __future__ import annotations

from typing import Callable, Optional


class ProblemSolver:
    """按通道库解决问题的补足闭环。"""

    # 场景 → 按优先级排序的通道（每条：channel 策略名 + desc 说明）
    CHANNELS = {
        "链接失效": [
            {"channel": "wayback_snapshot", "desc": "查 Wayback Machine / 网页快照"},
            {"channel": "search_cache_repost", "desc": "搜索引擎缓存 / 同名转载站"},
            {"channel": "original_source", "desc": "找原文出处或作者镜像站"},
            {"channel": "ask_user_resupply", "desc": "请用户重新提供链接/截图"},
        ],
        "工具报错": [
            {"channel": "read_error_doc", "desc": "读报错原文，查文档/源码定位"},
            {"channel": "equivalent_fallback", "desc": "换等价实现路径（fallback）"},
            {"channel": "env_check", "desc": "核对版本/依赖/权限环境"},
            {"channel": "manual_steps", "desc": "给出手工替代步骤"},
        ],
        "数据缺失": [
            {"channel": "local_cache", "desc": "先查本地缓存/已有数据"},
            {"channel": "another_source", "desc": "换数据源/官方接口"},
            {"channel": "estimate_marked", "desc": "给估算值并标注口径与假设"},
            {"channel": "ask_user_supply", "desc": "向用户索取缺失字段"},
        ],
        "抓不到正文": [
            {"channel": "readability_extract", "desc": "换正文提取器/去模板预处理"},
            {"channel": "raw_html_parse", "desc": "直接解析原始 HTML"},
            {"channel": "mobile_api_endpoint", "desc": "改调移动版/API 端点"},
            {"channel": "ocr_screenshot", "desc": "截图 OCR 兜底"},
        ],
        "评论需登录": [
            {"channel": "guest_first_screen", "desc": "游客可见区/静态首屏"},
            {"channel": "share_link_page", "desc": "无登录分享链接/分享页"},
            {"channel": "mirror_cache", "desc": "第三方转载/缓存镜像"},
            {"channel": "ask_user_export", "desc": "请用户导出/粘贴内容"},
        ],
        "找不到工具": [
            {"channel": "stdlib_builtin", "desc": "标准库/内置能力先试"},
            {"channel": "reuse_existing_module", "desc": "复用项目已有模块"},
            {"channel": "minimal_impl", "desc": "写最小可用实现"},
            {"channel": "declare_gap", "desc": "如实标记未完成并说明缺口"},
        ],
    }

    # 未登记场景的默认通道（保证「≥3 通道」铁律恒成立）
    DEFAULT_CHANNELS = [
        {"channel": "reproduce_isolate", "desc": "最小复现/隔离问题"},
        {"channel": "doc_source_read", "desc": "先读文档/源码而不是猜"},
        {"channel": "alternative_impl", "desc": "换一条实现路径再试"},
        {"channel": "honest_report", "desc": "如实报缺口，附已尝试清单"},
    ]

    MIN_CHANNELS = 3

    def __init__(self) -> None:
        # 打通后固化回写的 workaround 记录：[{scenario, channel, desc}]
        self._workarounds: list = []

    def channels_for(self, scenario: str) -> list:
        """取某场景的通道列表（未登记场景用默认通道）。"""
        return list(self.CHANNELS.get(scenario, self.DEFAULT_CHANNELS))

    def solve(
        self,
        scenario: str,
        attempt_fn: Callable[[dict], bool],
        on_success: Optional[Callable[[dict], None]] = None,
    ) -> dict:
        """按通道顺序尝试；失败自动换下一条路径，穷尽全部通道才报失败。

        attempt_fn(channel_dict) -> bool：True 表示该通道打通。
        返回 {resolved, channel_used, attempts, log, exhausted, message}。
        """
        channels = self.channels_for(scenario)
        log = []
        for idx, ch in enumerate(channels, start=1):
            ok = False
            detail = ""
            try:
                ok = bool(attempt_fn(ch))
            except Exception as exc:  # 单通道异常不炸流程，记为失败换下一条
                ok = False
                detail = f"exception: {type(exc).__name__}: {exc}"
            log.append({
                "step": idx,
                "channel": ch["channel"],
                "ok": ok,
                "desc": ch["desc"],
                "detail": detail,
            })
            if ok:
                self.record_workaround(scenario, ch)
                if on_success is not None:
                    try:
                        on_success(ch)
                    except Exception:
                        pass
                return {
                    "resolved": True,
                    "channel_used": ch["channel"],
                    "attempts": idx,
                    "log": log,
                    "exhausted": False,
                    "message": f"已通过通道[{ch['channel']}]解决",
                }
        # 穷尽全部通道仍未打通 → 如实报「做不到」
        return {
            "resolved": False,
            "channel_used": None,
            "attempts": len(channels),
            "log": log,
            "exhausted": True,
            "message": f"已穷尽 {len(channels)} 条通道仍未解决，如实报「做不到」并附日志",
        }

    def record_workaround(self, scenario: str, channel: dict) -> None:
        """打通后固化回写一条 workaround，供下次直接复用。"""
        self._workarounds.append({
            "scenario": scenario,
            "channel": channel["channel"],
            "desc": channel["desc"],
        })

    @property
    def workarounds(self) -> list:
        """已固化的 workaround 记录（只读副本）。"""
        return list(self._workarounds)

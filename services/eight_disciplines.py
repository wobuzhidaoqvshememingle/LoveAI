# -*- coding: utf-8 -*-
"""八荣八耻工作准则（可调用检查）。

八条准则从「打印口号」变成可调用的 DisciplineCheck.check(action_context)：
每条根据上下文信号给出 {id, honor, violated, evidence, fix}；
report() 汇总通过/违反情况。

诚实状态支持：未核实 / 尚未落盘 / 证据不足 —— 主动标注这些状态不算违反，
假装已核实才算违反第 7 条。

纯标准库，import 无副作用。
"""
from __future__ import annotations

HONEST_MARKERS = ("未核实", "尚未落盘", "证据不足")

# (id, honor 准则原文, action_context 里的信号键, 信号为真时的描述)
_DISCIPLINES = [
    (1, "不瞎猜接口=先查文档/源码", "interface_checked",
     "动手前已查文档或源码"),
    (2, "不模糊执行=先澄清", "clarified",
     "需求含糊处已先向用户澄清"),
    (3, "不臆想业务=人类确认", "business_confirmed",
     "业务假设已由人类确认"),
    (4, "不重复造轮子=先查复用", "reuse_checked",
     "动手前已查可复用的现有实现"),
    (5, "不跳过验证=跑真实测试", "tests_passed",
     "已跑真实测试且通过"),
    (6, "不破坏架构=遵循现有规范", "architecture_followed",
     "已遵循项目现有架构/命名/分层规范"),
    (8, "不盲目修改=影响分析+回归", "impact_analyzed",
     "修改前已做影响分析并跑回归"),
]


class DisciplineCheck:
    """八荣八耻可调用检查器。"""

    def __init__(self) -> None:
        self._last: list = []

    def check(self, action_context: dict) -> list:
        """对一次动作做八荣八耻检查，返回每条的判定列表。"""
        ctx = action_context or {}
        results = []

        for did, honor, signal_key, good_desc in _DISCIPLINES:
            ok = bool(ctx.get(signal_key))
            results.append({
                "id": did,
                "honor": honor,
                "violated": not ok,
                "evidence": f"已核实：{good_desc}" if ok
                            else f"缺少信号 {signal_key}（{good_desc}）",
                "fix": "保持现状" if ok else f"补做：{good_desc}，再继续",
            })

        # 第 7 条：不假装理解=诚实标"未核实"
        markers = self._detect_markers(ctx)
        unverified = bool(ctx.get("unverified_claims"))
        if markers:
            results.append({
                "id": 7,
                "honor": "不假装理解=诚实标未核实",
                "violated": False,
                "evidence": f"已诚实标注：{', '.join(markers)}",
                "fix": "保持现状",
            })
        elif unverified:
            results.append({
                "id": 7,
                "honor": "不假装理解=诚实标未核实",
                "violated": True,
                "evidence": "存在未核实断言却未标注「未核实/尚未落盘/证据不足」",
                "fix": "对未核实项显式标注状态，禁止当作已核实输出",
            })
        else:
            results.append({
                "id": 7,
                "honor": "不假装理解=诚实标未核实",
                "violated": False,
                "evidence": "未发现未核实断言",
                "fix": "保持现状",
            })

        results.sort(key=lambda r: r["id"])
        self._last = results
        return results

    @staticmethod
    def _detect_markers(ctx: dict) -> list:
        """从 honest_markers 列表（或整个上下文）里识别诚实状态标记。"""
        raw = ctx.get("honest_markers", [])
        haystack = " ".join(str(x) for x in raw) if isinstance(raw, (list, tuple)) else str(raw)
        return [m for m in HONEST_MARKERS if m in haystack]

    def report(self) -> str:
        """汇总最近一次 check() 结果。"""
        if not self._last:
            return "八荣八耻：尚未执行任何 check()。"
        total = len(self._last)
        bad = [r for r in self._last if r["violated"]]
        passed = total - len(bad)
        lines = [f"八荣八耻检查：通过 {passed}/{total}。"]
        if bad:
            lines.append("违反项：" + "、".join(f"{r['id']}.{r['honor']}" for r in bad))
            for r in bad:
                lines.append(f"  - {r['id']}: {r['fix']}")
        else:
            lines.append("全部通过，无需补救。")
        return "\n".join(lines)

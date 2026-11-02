# -*- coding: utf-8 -*-
"""护栏质检四闸口。

  gate_after_route     —— 方向对不对 / 有没有派错 / 该不该先问用户
  gate_midstream       —— 上一环节输出够不够 / 走没走偏
  gate_requirement     —— 做出来的是不是用户真要的（防假阳性：测试绿 ≠ 需求满足）
  gate_before_delivery —— 漏洞 / 安全 / 完整性

每个闸口返回:
    {passed: bool, gate: str, issues: [str], severity: "pass"|"存疑"|"返工"}
不通过的 issue 必须给出「具体位置 + 为什么 + 怎么改」。
"""
from __future__ import annotations

from typing import Any, Dict, List

SEV_PASS = "pass"
SEV_DOUBT = "存疑"
SEV_REWORK = "返工"


class QAGates:
    # ---------- 闸口 1：路由后 ----------
    def gate_after_route(self, task_plan: Dict[str, Any]) -> Dict[str, Any]:
        issues: List[str] = []
        if not isinstance(task_plan, dict):
            return self._res(
                "after_route", False,
                ["位置: 入参 task_plan；为什么: task_plan 必须是 dict，无法读取方向；"
                 "怎么改: 传入含 intent/route 的 dict"],
                SEV_REWORK,
            )
        intent = task_plan.get("intent")
        route = task_plan.get("route")
        needs_clarify = task_plan.get("needs_clarification", False)

        if not intent:
            issues.append(
                "位置: task_plan.intent；为什么: 用户意图为空，方向未定义；"
                "怎么改: 先把用户要什么写清楚再派单")
        if not route:
            issues.append(
                "位置: task_plan.route；为什么: 没有选择执行路径，等于派错方向；"
                "怎么改: 显式选定一条 route")
        if needs_clarify and route:
            issues.append(
                "位置: task_plan.needs_clarification=True；为什么: 信息不足却直接派单，"
                "本该先问用户；怎么改: 暂停派单，先向用户澄清")

        severity = SEV_PASS if not issues else SEV_REWORK
        return self._res("after_route", not issues, issues, severity)

    # ---------- 闸口 2：中段 ----------
    def gate_midstream(self, intermediate_output: Dict[str, Any]) -> Dict[str, Any]:
        issues: List[str] = []
        if not isinstance(intermediate_output, dict):
            return self._res(
                "midstream", False,
                ["位置: 入参 intermediate_output；为什么: 必须是 dict，无法判断中间产物；"
                 "怎么改: 返回含 artifacts/summary 的 dict"],
                SEV_REWORK,
            )
        artifacts = intermediate_output.get("artifacts")
        summary = intermediate_output.get("summary")
        drifted = intermediate_output.get("drifted", False)

        empty_artifacts = artifacts is None or (
            hasattr(artifacts, "__len__") and len(artifacts) == 0
        )
        if empty_artifacts:
            issues.append(
                "位置: intermediate_output.artifacts；为什么: 上一环节没有产出任何"
                "中间产物；怎么改: 先产出可被下游消费的中间结果再继续")
        if not summary:
            issues.append(
                "位置: intermediate_output.summary；为什么: 缺少中间结论摘要，"
                "无法判断走没走偏；怎么改: 补一段 summary")
        if drifted:
            issues.append(
                "位置: intermediate_output.drifted=True；为什么: 中间结果已偏离"
                "任务计划；怎么改: 回到 task_plan 对齐后再推进")

        if not issues:
            severity = SEV_PASS
        elif drifted:
            severity = SEV_REWORK
        else:
            severity = SEV_DOUBT
        return self._res("midstream", not issues, issues, severity)

    # ---------- 闸口 3：需求符合性（防假阳性）----------
    def gate_requirement(
        self, final_output: Dict[str, Any], user_intent: str
    ) -> Dict[str, Any]:
        issues: List[str] = []
        if not isinstance(final_output, dict):
            return self._res(
                "requirement", False,
                ["位置: 入参 final_output；为什么: 必须是 dict，无法判断是否满足需求；"
                 "怎么改: 返回含 deliverable/satisfies_intent 的 dict"],
                SEV_REWORK,
            )
        deliverable = final_output.get("deliverable")
        satisfies = final_output.get("satisfies_intent")
        coverage = final_output.get("coverage") or []
        tests_green_only = final_output.get("tests_green_only", False)

        empty_del = deliverable is None or (
            isinstance(deliverable, str) and not deliverable.strip()
        )
        if empty_del:
            issues.append(
                "位置: final_output.deliverable；为什么: 交付物为空；"
                "怎么改: 产出真实交付物而非空壳")
        if satisfies is False:
            issues.append(
                "位置: final_output.satisfies_intent=False；为什么: 做出来的不是用户"
                "真要的（假阳性）；怎么改: 对照 user_intent 重做，不要拿“测试绿”当通过")
        if (
            user_intent
            and isinstance(deliverable, str)
            and user_intent not in deliverable
            and not coverage
        ):
            issues.append(
                "位置: final_output.coverage；为什么: 交付物里看不到与用户意图对应的"
                "内容点；怎么改: 逐条覆盖 user_intent 里的要求")
        if tests_green_only and satisfies is not False:
            issues.append(
                "位置: final_output.tests_green_only=True；为什么: 只拿测试通过当需求"
                "满足，属于假阳性；怎么改: 对照 user_intent 逐条核对，补 coverage")

        if not issues:
            severity = SEV_PASS
        elif satisfies is False:
            severity = SEV_REWORK
        else:
            severity = SEV_DOUBT
        return self._res("requirement", not issues, issues, severity)

    # ---------- 闸口 4：交付前 ----------
    def gate_before_delivery(self, final_output: Dict[str, Any]) -> Dict[str, Any]:
        issues: List[str] = []
        if not isinstance(final_output, dict):
            return self._res(
                "before_delivery", False,
                ["位置: 入参 final_output；为什么: 必须是 dict；"
                 "怎么改: 传入含交付物自检信息的 dict"],
                SEV_REWORK,
            )
        has_vuln = final_output.get("has_vulnerability", False)
        todo_markers = final_output.get("todo_markers", 0) or 0
        missing_files = final_output.get("missing_files") or []
        opens_cleanly = final_output.get("opens_cleanly", True)

        if has_vuln:
            issues.append(
                "位置: final_output.has_vulnerability=True；为什么: 交付物含已知漏洞/"
                "不安全写法；怎么改: 先修漏洞再交付")
        if todo_markers:
            issues.append(
                f"位置: final_output.todo_markers={todo_markers}；为什么: 交付物仍含 "
                f"TODO/FIXME 未完成标记；怎么改: 清零 TODO 再交付")
        if missing_files:
            issues.append(
                f"位置: final_output.missing_files={missing_files}；为什么: 声明的交付"
                f"文件缺失；怎么改: 补齐缺失文件")
        if not opens_cleanly:
            issues.append(
                "位置: final_output.opens_cleanly=False；为什么: 交付物无法正常打开/"
                "复现；怎么改: 本地验证可打开后再交付")

        if not issues:
            severity = SEV_PASS
        elif has_vuln:
            severity = SEV_REWORK
        else:
            severity = SEV_DOUBT
        return self._res("before_delivery", not issues, issues, severity)

    # ---------- 工具 ----------
    @staticmethod
    def _res(gate: str, passed: bool, issues: List[str], severity: str) -> Dict[str, Any]:
        return {
            "passed": bool(passed),
            "gate": gate,
            "issues": list(issues),
            "severity": severity,
        }

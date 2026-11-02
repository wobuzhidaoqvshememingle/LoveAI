# -*- coding: utf-8 -*-
"""
no_contact_timer.py — 断联计时器（ExBack 类）

灵感来源：
  - After Us（afterus.app）：no-contact 计时器，大数字显示 days/hours/minutes，
    里程碑 7/30/90 天庆祝动画；破功不清零历史（保留"你曾坚持过 X 天"）。
  - Echo: Break The Cycle：90 天四阶段程序
      阶段1 day 1-30  stabilize   —— 睡眠/断联/情绪命名
      阶段2 day 31-60 routines    —— 日常重建
      阶段3 day 61-80 identity    —— 自我概念/价值观
      阶段4 day 81-90 reappraisal —— 复盘关系/做决定
    情绪曲线预期：第 14 天左右会有反弹。
  - NoContact App：纯规则引擎做骨架，每日一个理论模块练习（Gottman/CBT/依恋）。
  - ExBack：冲动延迟——想发消息时先写不发送的草稿，20-30 分钟后再决定。
  - noexes：urge surfing 把"想发消息"当一股浪等它过去。

输入：最后联系日期（"YYYY-MM-DD"），当前日期（可选，默认今天）
输出：断联天数、当前阶段、下一步建议窗口、里程碑、破功处理
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date, datetime

# 90 天四阶段骨架（Echo）
STAGES = [
    (1, 30,   "stabilize",  "冷静期/稳定情绪",
     "睡眠/断联/情绪命名；识别 Gottman 四骑士里你们最常出现哪个；冲动想联系时写不发送的信，20 分钟后再决定。"),
    (31, 60,  "routines",   "恢复期/日常重建",
     "重建日常节奏：每天一件 1 分钟小事（喝水/开窗/拉伸）；不主动打听对方动态；运动+规律作息。"),
    (61, 80,  "identity",    "重建期/自我概念",
     "想清楚你是谁、你要什么；识别自己是焦虑型/回避型/安全型；开始重启搁置的爱好和社交。"),
    (81, 90,  "reappraisal", "复盘期/做决定",
     "客观复盘关系：哪些是你的责任、哪些是对方的；做「复合 or 放下」两选一；不做冲动决定。"),
]

# 里程碑
MILESTONES = {
    7:  "第一周里程碑——最难的前 7 天你扛过来了",
    14: "第 14 天情绪反弹高峰（Echo 预期），正常，别破功",
    30: "一个月里程碑——stabilize 阶段完成",
    45: "45 天——routines 阶段过半",
    60: "两个月——进入 identity 阶段",
    80: "80 天——接近 reappraisal",
    90: "90 天完整周期——可以做最终决定了",
}

@dataclass
class NCReport:
    days: int
    stage_name: str
    stage_desc: str
    stage_days_left: int       # 距本阶段结束还有几天
    milestone: str             # 今日里程碑（无则空）
    next_action: str           # 下一步建议
    urge_cooldown_min: int     # 想联系时的冷静时长建议

def _parse(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()

def evaluate(last_contact: str, today: str | None = None) -> NCReport:
    """
    last_contact: 最后联系日期 "YYYY-MM-DD"
    today: 可选，默认今天
    """
    end = _parse(last_contact)
    now = _parse(today) if today else date.today()
    days = (now - end).days
    if days < 0:
        days = 0

    # 找阶段
    stage = STAGES[0]
    stage_left = stage[1] - days
    for lo, hi, key, name, desc in STAGES:
        if lo <= days <= hi:
            stage = (lo, hi, key, name, desc)
            stage_left = hi - days
            break
    else:
        if days > STAGES[-1][1]:
            stage = (STAGES[-1][0], STAGES[-1][1], "done", "已完成90天周期",
                     "90 天周期走完，按你做的决定执行：复合路径 or 放下路径。")
            stage_left = 0

    # 里程碑
    milestone = MILESTONES.get(days, "")

    # 下一步建议窗口
    if days <= 30:
        next_action = "禁止主动联系。想发消息时：先写不发送的草稿，等 20 分钟；第 14 天左右情绪会反弹，是正常现象。"
        cooldown = 20
    elif days <= 60:
        next_action = "保持断联，把注意力放回自己的日常。对方若主动联系，延迟 2 小时以上再回，回复长度不超过对方的 80%。"
        cooldown = 60
    elif days <= 80:
        next_action = "可以开始准备「复联测试」：在第 60-75 天之间选一天，发一条低压力、无索取的中性消息（比如一个共同朋友的事/她提过的事），观察反应。"
        cooldown = 120
    else:
        next_action = "基于这段时间的观察做决定：对方主动次数/质量 vs 你的情绪恢复程度。复合需要双方意愿，不做单向冲锋。"
        cooldown = 180

    return NCReport(
        days=days,
        stage_name=stage[3],
        stage_desc=stage[4],
        stage_days_left=max(stage_left, 0),
        milestone=milestone,
        next_action=next_action,
        urge_cooldown_min=cooldown,
    )

if __name__ == "__main__":
    # 自测 1：刚分手 3 天
    r1 = evaluate("2026-10-24", today="2026-10-27")
    print("=== 用例1 断联3天 ===")
    print(f"断联天数: {r1.days}")
    print(f"阶段: {r1.stage_name} (本阶段还剩 {r1.stage_days_left} 天)")
    print(f"说明: {r1.stage_desc}")
    print(f"里程碑: {r1.milestone or '无'}")
    print(f"下一步: {r1.next_action}")
    print(f"冲动冷静时长: {r1.urge_cooldown_min} 分钟")

    # 自测 2：断联 14 天（反弹高峰）
    r2 = evaluate("2026-10-13", today="2026-10-27")
    print("\n=== 用例2 断联14天 ===")
    print(f"断联天数: {r2.days}  阶段: {r2.stage_name}")
    print(f"里程碑: {r2.milestone or '无'}")

    # 自测 3：断联 45 天
    r3 = evaluate("2026-09-12", today="2026-10-27")
    print("\n=== 用例3 断联45天 ===")
    print(f"断联天数: {r3.days}  阶段: {r3.stage_name} (还剩 {r3.stage_days_left} 天)")
    print(f"下一步: {r3.next_action}")

    # 自测 4：断联 70 天（复联窗口）
    r4 = evaluate("2026-08-18", today="2026-10-27")
    print("\n=== 用例4 断联70天 ===")
    print(f"断联天数: {r4.days}  阶段: {r4.stage_name}")
    print(f"下一步: {r4.next_action}")

    # 自测 5：断联 95 天（超期）
    r5 = evaluate("2026-07-24", today="2026-10-27")
    print("\n=== 用例5 断联95天 ===")
    print(f"断联天数: {r5.days}  阶段: {r5.stage_name}")

    assert r1.days == 3, f"用例1应为3天，实际{r1.days}"
    assert "stabilize" in r1.stage_name or "冷静" in r1.stage_name
    assert r2.days == 14 and "反弹" in r2.milestone
    assert r3.days == 45
    assert r4.days == 70
    print("\n[OK] 全部断言通过")

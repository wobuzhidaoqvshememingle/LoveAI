# -*- coding: utf-8 -*-
"""演示/验证脚本：模拟对抗引擎端到端五步流程（需求 8.1#1）。

真实运行，不占位。运行方式：
  python scripts/demo_adversarial_engine.py
日志同时落盘到 logs/adversarial_engine_demo_20261027.txt。
"""
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.adversarial_engine import (
    AdversarialEngine, PreRegisteredCriterion, N_MIN, REALTIME_SYNC_DEFAULT,
)

#：输出同时打印 + 写日志
LOG_PATH = ROOT / "logs" / "adversarial_engine_demo_20261027.txt"
_buf = io.StringIO()


def out(s: str = "") -> None:
    print(s)
    _buf.write(s + "\n")


def main() -> int:
    out("=" * 78)
    out("模拟对抗引擎（内核）端到端演示 —— 需求日志 8.1#1")
    out("=" * 78)

    #：场景设定（离线、确定性、可复现）
    #：她 = 疏离/回避型（avoid），刚认识两周，最近回复偏短偏淡
    opponent_persona = {
        "person_id": "her",
        "attachment": {"type": "疏离型", "avoidance_score": 72, "anxiety_score": 30},
        "communication": {"pattern": "短句、少表情"},
        "psychology": {"overall_health": "一般"},
    }
    engine = AdversarialEngine(opponent_persona, seed=20261027)

    out("\n【第一步·建模】双人模型：个体层(她) + 个体层(我) + 关系层")
    model_info = engine.model(
        our_goal="试探性约她周末吃饭，不逼单",
        our_constraints={"time": "周末半天", "emotion": "不越界"},
    )
    out(json.dumps(model_info, ensure_ascii=False, indent=2, default=str))

    out("\n【第二步·载入状态】按相关性载入已观测消息（她实际见过的序列）")
    observed = [
        {"who": "me", "text": "今天忙不忙？", "ts": "2026-10-24 20:00"},
        {"who": "her", "text": "还好，在赶方案。", "ts": "2026-10-24 20:30"},
        {"who": "me", "text": "上次你说那家小馆子还想去吗？", "ts": "2026-10-25 19:00"},
        {"who": "her", "text": "再说吧，最近事多。", "ts": "2026-10-25 21:00"},
        {"who": "me", "text": "行，那你先忙，注意休息。", "ts": "2026-10-26 12:00"},
        {"who": "her", "text": "嗯。", "ts": "2026-10-26 12:40"},
    ]
    load_info = engine.load_state(observed, top_k=6)
    out("-- 相关性排序后入选的消息 --")
    for p in load_info["picked_by_relevance"]:
        out(f"  [rel={p['score']}] {p['who']:>3}: {p['text']}")
    out("-- 她对我方意图的信念（仅从我方消息逐轮更新，非全知）--")
    for log in engine.belief_before.update_log:
        out(f"  观测到我方消息「{log['text']}」: "
            f"before={log['before']} -> after={log['after']} (熵={log['entropy_after']})")
    out(f"  当前信念快照: {load_info['belief_before_rollout']}")
    out(f"  关系层 M(势头) 由她回复情感斜率校准: {load_info['relation_evidence']['M']}")

    out("\n【第三步·挂动作集】任务 + 3 条实时话术候选")
    task = {"id": "t_invite_weekend", "name": "试探约周末吃饭", "mainline": "升温不越界"}
    scripts = [
        {"title": "轻邀（低压力）", "message": "周末如果你没安排，那家小馆子我路过看见还开着，要不要顺路吃个饭？",
         "mainline_impact": 0.2},
        {"title": "聊她的忙（共情先）", "message": "你最近赶方案辛苦了，周末要不要出来吃点好的缓一缓？",
         "mainline_impact": 0.1},
        {"title": "施压直球（对照组）", "message": "你到底周末有没有空？我都问两次了，到底想怎样？",
         "mainline_impact": -0.5},
    ]
    attached = engine.attach_actions(task, scripts)
    for a in attached:
        out(f"  [{a['cid']}] {a['title']}: {a['message']}")

    out("\n【第四步·对抗推演】判据事前注册 → N 次蒙特卡洛采样")
    crit = PreRegisteredCriterion(
        name="她真的接了这次邀约",
        description="成功=她反应落在 积极推进/正向接纳 且真的回话、且不跳脱敷衍",
    )
    crit_text = engine.register_criterion(crit)
    out(f"  >> 推演前注册判据（锁死，事后只记账）: {crit_text}")
    out(f"  >> 实时同步口径默认={REALTIME_SYNC_DEFAULT['granularity']}"
        f"（{REALTIME_SYNC_DEFAULT['undecided']}）")
    n = 60
    out(f"  >> 开始采样 n={n}（N_MIN={N_MIN}）...")
    results = engine.rollout(n_samples=n)
    for cid, r in results.items():
        out(f"\n  ---- 候选 {cid}「{r['title']}」 ----")
        out(f"    话术: {r['message']}")
        out(f"    采样: samples={r['samples']}, successes={r['successes']}")
        out(f"    成功率={r['rate']}  95%CI=[{r['ci95_low']}, {r['ci95_high']}]"
            f"  校准状态={r['calibration_status']}")
        out(f"    主线硬闸: passed={r['gate_passed']} mainline_impact={r['mainline_impact']}"
            f" {r['gate_reasons']}")
        out(f"    环境噪声均值 load={r['env_noise_summary']['load_mean']},"
            f" 手机不在身边率={r['env_noise_summary']['device_off_rate']}")
        out(f"    她看完这条话术的信念后验: {r['belief_after_message']}")
        out(f"    前 5 条样本（看抽样过程，不是一个定论数字）:")
        for s in r["sample_trace_head"]:
            out(f"      #{s['i']} load={s['schedule_load']} device={s['device']} "
                f"抽中={s['sampled_y']}({s['outcome_label']}) mode={s['mode']} "
                f"success={s['success']} 她回:\"{s['rendered']}\"")

    out("\n【第五步·输出四项】方向 / 分析 / 操作 / 概率")
    report = engine.report(results)
    out("-- 方向 --")
    out(json.dumps(report["direction"], ensure_ascii=False, indent=2, default=str))
    out("-- 操作 --")
    out(json.dumps(report["operation"], ensure_ascii=False, indent=2, default=str))
    out("-- 概率（全字段：样本/区间/校准/判据） --")
    out(json.dumps(report["probability"], ensure_ascii=False, indent=2, default=str))
    out("-- 分析（判据注册与事后记账） --")
    out(f"  判据注册于推演前: {report['analysis']['criterion_registered_before_rollout']}")
    out(f"  事后记账（只数 k/N）: {report['analysis']['bookkeeping_after_rollout']}")
    out(f"  逐候选她的信念迁移: {json.dumps(report['analysis']['per_candidate_belief_shift'], ensure_ascii=False)}")

    out("\n【口径自证 attestations】")
    out(json.dumps(report["attestations"], ensure_ascii=False, indent=2, default=str))

    out("\n" + "=" * 78)
    out("端到端五步跑完：建模→载入→挂动作→推演→四项输出。无 torch，纯标准库。")
    out("=" * 78)

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text(_buf.getvalue(), encoding="utf-8")
    print(f"\n[日志已落盘] {LOG_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

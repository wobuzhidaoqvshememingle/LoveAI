# -*- coding: utf-8 -*-
r"""test_next_step_predictor_real.py —— P0-2 预测下一步行为 真跑演示。

运行（工程根目录）：
    & .venv\Scripts\python.exe test_next_step_predictor_real.py

零假数据铁律：
  · 全部概率来自 services.adversarial_engine.AdversarialEngine 的真实蒙特卡洛采样；
  · 本脚本只组装真实输入 + 打印输出 + 对关键字段做硬断言；
  · 任何"编造数字"都会被断言拦下（ci95_low<=rate<=ci95_high、samples>=N_MIN 等）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

#：确保从工程根目录 import services
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.next_step_predictor import NextStepPredictor
from services.adversarial_engine import N_MIN


# --------------------------------------------------------------------------- #
# 真实输入：一段候选回复/话术 + 情境（最近聊天历史）+ 画像
# --------------------------------------------------------------------------- #
#：画像——回避型（avoidance 高 / anxiety 低），与 TwinSimPipeline.derive_persona_spec 对齐
OPPONENT_PERSONA = {
    "person_id": "她",
    "attachment": {
        "type": "回避型",
        "avoidance_score": 72,
        "anxiety_score": 30,
    },
    "psychology": {"overall_health": "一般", "dark_triad_tendencies": {}},
    "communication": {"pattern": "短直、低卷入"},
    "conflict_style": {"primary": "cold_war"},
}

#：情境——最近 6 条聊天记录（me=我发的，her=她回的）
#   设定：上周末我约她吃饭她答应了一半但说"看情况"，今天我想发一条低压邀约
OBSERVED_HISTORY = [
    {"who": "me",  "text": "周末有空吗？想约你吃个饭，你上次说想吃那家日料。", "ts": "2026-10-25T19:20:00"},
    {"who": "her", "text": "看情况吧，最近挺忙的。",                              "ts": "2026-10-25T21:03:00"},
    {"who": "me",  "text": "行，那你先忙，不着急。",                              "ts": "2026-10-25T21:15:00"},
    {"who": "her", "text": "嗯。",                                              "ts": "2026-10-26T09:40:00"},
    {"who": "me",  "text": "今天降温了，你那边冷不冷？",                          "ts": "2026-10-27T18:00:00"},
    {"who": "her", "text": "还行，多穿点。",                                      "ts": "2026-10-27T18:42:00"},
]

#：候选话术——我下一步打算发的（低压、不逼、给她台阶）
CANDIDATE_SCRIPT = {
    "title": "低压邀约（给台阶版）",
    "message": "周末我不加班，如果你那天刚好有空，一起吃个日料？没空也完全没事，我就是顺手问一下。",
    "mainline_impact": 0.0,   #：不伤主线
    "reward": {"affection": 0.3, "trust": 0.1},
}


def main() -> int:
    print("=" * 78)
    print("P0-2 预测下一步行为 —— 真跑演示（AdversarialEngine 蒙特卡洛 + Wilson CI）")
    print("=" * 78)

    predictor = NextStepPredictor(opponent_persona=OPPONENT_PERSONA, seed=20261028)
    result = predictor.predict(
        observed_history=OBSERVED_HISTORY,
        candidate_script=CANDIDATE_SCRIPT,
        our_goal="把关系从暧昧推进到稳定邀约",
        n_samples=80,
    )

    # --- 打印五大规格字段 ---
    fea = result["feasibility"]
    print("\n【1. 可行性百分率（总体成功率）】")
    print(f"  最佳话术 cid={fea['best_cid']}: {fea['best_message']}")
    print(f"  成功率 = {fea['overall_success_rate']*100:.1f}%  "
          f"(Wilson 95% CI [{fea['ci95_low']*100:.1f}%, {fea['ci95_high']*100:.1f}%])")
    print(f"  samples={fea['samples']}  successes={fea['successes']}  "
          f"calibration={fea['calibration_status']}")
    print(f"  主线硬闸: {'通过' if fea['gate_passed'] else '否决'}  reasons={fea['gate_reasons']}")

    good = result["good_outcomes"]
    print("\n【2. 好的可能（什么情况会成）】")
    print(f"  {good['summary']}")
    for b in good["buckets"]:
        print(f"    - {b['y']} {b['label']}: {b['count']}/{fea['samples']} = {b['pct']*100:.1f}%"
              f"  典型回应: {b['typical_render']!r}")

    bad = result["bad_outcomes"]
    print("\n【3. 坏的可能（什么情况会翻车）】")
    print(f"  {bad['summary']}")
    for b in bad["buckets"]:
        print(f"    - {b['y']} {b['label']}: {b['count']}/{fea['samples']} = {b['pct']*100:.1f}%"
              f"  典型回应: {b['typical_render']!r}")

    cur = result["current_situation"]
    print("\n【4. 当前局面】")
    print(f"  阶段: stage={cur['stage']} ({cur['stage_label']})")
    print(f"  对方情绪: ps_series={cur['her_emotion']['ps_series']}  trend={cur['her_emotion']['trend']}"
          f"  latest_ps={cur['her_emotion']['latest_ps']}  n_observed={cur['her_emotion']['n_observed_replies']}")
    rs = cur["relation_state"]
    print(f"  关系状态: P={rs['P']}  M={rs['M']}  A={rs['A']}")
    print(f"  对手信念(她眼里的我): {cur['opponent_belief']}")
    dp = cur["direction_probability"]
    print(f"  方向概率: P后撤={dp['P后撤有效']}  P升温={dp['P升温']}  P维稳={dp['P维稳']}")
    print(f"  方向证据: {dp['evidence']}")
    print(f"  罗盘 verdict: {cur['verdict']}")

    rec = result["recommendation"]
    print("\n【5. 建议（该怎么做）】")
    print(f"  最佳话术: {rec['best_message']}")
    print(f"  推荐技巧: {rec['recommended_tech'][:5]}")
    print(f"  禁忌技巧: {rec['forbidden_tech'][:5]}")
    print(f"  选样规则: {rec['why']}")

    print("\n【引擎 attestations（透传）】")
    print(json.dumps(result["engine_attestations"], ensure_ascii=False, indent=2))

    # --- 硬断言（零假数据自检） ---
    print("\n" + "=" * 78)
    print("断言自检 ...")
    assert fea["samples"] >= N_MIN, f"samples={fea['samples']} < N_MIN={N_MIN}"
    assert 0.0 <= fea["ci95_low"] <= fea["overall_success_rate"] <= fea["ci95_high"] <= 1.0
    assert fea["successes"] <= fea["samples"]
    assert good["rate_with_ci"]["samples"] == fea["samples"]
    assert bad["rate_with_ci"]["samples"] == fea["samples"]
    #：好桶 + 坏桶 + 中性桶 = 总样本
    good_n = sum(b["count"] for b in good["buckets"])
    bad_n = sum(b["count"] for b in bad["buckets"])
    neutral_n = bad["rate_with_ci"]["neutral_count"]
    assert good_n + bad_n + neutral_n == fea["samples"], \
        f"Y桶和={good_n+bad_n+neutral_n} != samples={fea['samples']}"
    #：成功率 = 好桶占比（按引擎判据 success_y=Y1/Y2）
    assert abs(good["rate_with_ci"]["rate"] - fea["overall_success_rate"]) < 1e-6, \
        f"good_rate={good['rate_with_ci']['rate']} != feasibility.rate={fea['overall_success_rate']}"
    print("  [OK] 全部断言通过：samples>=N_MIN、ci95 包住 rate、Y 桶和=样本数、成功率一致。")

    #：落盘一份 JSON 供上级核对
    out_path = ROOT / "next_step_predictor_real_output.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2, default=str)
    print(f"  [OK] 完整输出已落盘: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

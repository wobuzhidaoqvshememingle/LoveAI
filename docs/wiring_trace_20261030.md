# LoveAI v2 #38/#43 接线冒烟记录（2026-10-30）

- 执行环境：`F:\LoveAI_Portable\LoveAI-v2\.venv\Scripts\python.exe`（Python 3.14.7）
- 冒烟脚本：`services/_verify_wiring_20261030.py`
- 运行命令：`python services\_verify_wiring_20261030.py`
- 退出码：0，stderr 无 warning

## 关键结论数字

| 项 | 实际值 |
|---|---|
| 最终 recommended_ids（对抗过滤后） | `["safe", "retreat"]` |
| 最终回复风格（战术库补齐后） | `["safe", "retreat", "push"]` |
| deception_risk 实际值 | `0.0`（data_sufficient=false：仅喂了 1 条消息，基线需 ≥3 个月数据，模块诚实降级） |
| 被对抗引擎剔除的策略 | `mirror`（reason=low_success_rate，rate=0.0，ci95_low=0.0） |
| 补位 | safe 已在保留集中，无需补位；不足 3 条由战术库补齐逻辑补 push |
| 情绪识别 | label=confused，intensity=2，confidence=0.6 |
| glide 首选动作 | glide_probe（试探性邀约），q=1.8933，success_prob=0.709 |
| 对抗 rollout 样本数 | 40（引擎硬下限 N_MIN=40，<40 直接 RuntimeError，故未压到 10~15） |
| 注册指标数 | 11（10 个要求项 + message_ps 复用 relation_metrics.message_sentiment） |

## 冒烟 stdout JSON 原文

```json
{
  "user_message": "你今天怎么都不回我消息？是不是在跟别人聊天？",
  "registered_indicators": [
    "affinity",
    "current_stuck_point",
    "deception_risk",
    "direction_prob",
    "emotion_intensity",
    "emotion_label",
    "glide_confidence",
    "intimacy",
    "message_ps",
    "north_star",
    "personality_type"
  ],
  "emotion_analyzer_output": {
    "label": "confused",
    "intensity": 2,
    "confidence": 0.6,
    "keywords": [
      "怎么"
    ],
    "is_question": true
  },
  "glide_recommend_output": {
    "action_id": "glide_probe",
    "title": "试探性邀约",
    "confidence": 1.8933,
    "success_prob": 0.709
  },
  "deception_analyze_summary": {
    "data_sufficient": false,
    "risk_score": 0,
    "risk_level": "未知",
    "recommendation": "数据不足，需要至少3个月数据",
    "anomaly_count": 0
  },
  "adversarial_rollout": {
    "per_candidate": {
      "mirror": {
        "rate": 0.0,
        "ci95_low": 0.0,
        "gate_passed": true,
        "mainline_impact": 0.0,
        "gate_reasons": []
      },
      "safe": {
        "rate": 0.625,
        "ci95_low": 0.4703,
        "gate_passed": true,
        "mainline_impact": 0.0,
        "gate_reasons": []
      },
      "retreat": {
        "rate": 0.475,
        "ci95_low": 0.3294,
        "gate_passed": true,
        "mainline_impact": 0.0,
        "gate_reasons": []
      }
    },
    "removed": [
      {
        "strategy_id": "mirror",
        "reason": "low_success_rate",
        "rate": 0.0,
        "ci95_low": 0.0
      }
    ],
    "kept": [
      "safe",
      "retreat"
    ],
    "n_samples": 40
  },
  "final_recommended_ids": [
    "safe",
    "retreat"
  ],
  "final_reply_styles": [
    "safe",
    "retreat",
    "push"
  ],
  "game_state": {
    "stage": "stranger",
    "stage_name": "陌生人",
    "affinity": 0,
    "intimacy": 0,
    "trust": 0,
    "event": null,
    "dialogue_context": "当前关系阶段：陌生人\n好感度：0/100\n亲密度：0/100"
  }
}
```

## 过程中遇到并记录的兄弟代理模块问题（未改其文件，已按约定重试）

1. `boost_glide_planner.py` 进行中版本曾把 `feats.append(...)` 错误缩进到
   `if self.ucb_c > 0 and feats:` 块内，导致 `recommend()` 恒返回空列表（glide 输出空）。
   sleep 20s 重试后该模块自行修复，第三次冒烟已恢复正常输出 glide_probe。
2. `strategy_recommender.py` 读历史记录用 `h["selected_strategy"]`，而
   `data/strategy_history.json` 落盘字段为 `strategy_id`，触发 KeyError。
   未改推荐器；在 chat_assist 的 `_load_user_history()` 边界做浅拷贝字段适配
   （补 selected_strategy，不污染源数据）后通过。
3. `adversarial_engine.N_MIN=40` 硬约束：n_samples 低于 40 直接 RuntimeError，
   故合规最轻量为 40 样本（×3 候选 = 120 次纯 CPU 反应模型调用）。

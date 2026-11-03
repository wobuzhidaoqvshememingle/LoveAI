# R7-G7f-7：三层豆腐渣实锤修复（v4 真分配 + 报告落库）

- 日期：2026-11-03
- 问题：①recalc 走 v3 老引擎 llm_gateway=None；②to_legacy_scores_dict 7 core 全=psych、11 invest 全=(psych+behav)/2；③18 维部分死链 50 占位。

---

## 1. 备份与 SHA256

| 项 | 值 |
|---|---|
| affection_engine_v4.py 备份 | `.bak_20261103_g7f_v4recalc` |
| v4 改前 SHA256 | `55C5D8233E70A18D894E99260015CA6B690472ECFB8B1676D5FF960E1C837935` |
| v4 改后 SHA256 | `5C86BF70665F40887F72B180A13C0705BB7E0066A61DE383E3DBF44A9BEDD660` |
| 生产库改前快照 | `data\loveai.db.bak_20261103_g7f_v4recalc`，SHA256 `6FC4E3118BF910C5D793665D229F10E796C02F940AE00340D75CE0934E2AF764` |

---

## 2. B：to_legacy_scores_dict 重写（27 指标真分配 19 维）

`affection_engine_v4.py` `to_legacy_scores_dict()`：
- analyze() 返回值新增 `baseline_metrics` / `recent500_metrics`（双口径 27 指标挂载）。
- 每维由 2-3 个真实指标驱动，校准锚定中性 60（避免 v4 psych 偏低把维度拖到个位数），信号有界 ±20。

| 维度 | 指标来源（行号见 compute_hardcoded_metrics） |
|---|---|
| trust 信任 | active_report_ratio + memory_callback_count + repair_attempt_count |
| intimacy 亲密 | msg_length_avg_chars + self_disclosure_proxy + emoji_freq |
| emotional_value 情绪价值 | pos_msg_ratio + question_ratio + instant_reply_ratio |
| future_alignment | future_ref_count |
| chat_resonance 聊天共鸣 | instant_reply_ratio + topic_continuation_ratio + quote_reply_count（原 0，真喂） |
| thoughtfulness 体贴 | memory_callback_count + cost_care_mention |
| security 安全感 | boundary_violation_count(反) + active_report_ratio |
| physical_attraction | image_voice_ratio |
| humor 幽默 | emoji_freq + pos_msg_ratio |
| romance 浪漫 | future_ref_count + voice_call_count + night_active_ratio |
| common_interest 共同兴趣 | topic_continuation_ratio + shared_phrase_reuse + quote_reply_count |
| growth 成长 | future_ref_count |
| family 家庭 | future_ref_count（家庭规划代理，无独立家庭关键词指标，如实登记） |
| spending 消费 | cost_reciprocation_ratio + unidirectional_cost_flag(反) |
| lifestyle 生活方式 | night_active_ratio + topic_continuation_ratio |
| independence 独立 | talk_share 平衡 |
| respect 尊重 | complaint_ratio(反) + boundary_violation_count(反) |
| emotional_stability 情绪稳定 | complaint_ratio(反) + neg_msg_ratio(反) |

---

## 3. 蛋卷 19 维新分数表（实测，person_id=0d3d74cd）

```
common_interest       100.0   (topic_continuation=0.853)
emotional_stability    96.0   (complaint=0.0014, neg=0.0105)
chat_resonance         95.1   (instant_reply=0.408, topic_continuation=0.853)
intimacy               89.9   (msg_len=188, self_disclosure)
romance                76.2   (future_ref=27, voice_call=9)
future_alignment       76.0
independence           76.0   (talk_share=0.361)
growth                 72.0
family                 70.0
respect                64.6
humor                  56.6
thoughtfulness         56.0   (memory_callback=2, cost_care=16)
trust                  55.0   (active_report=0.0043)
emotional_value        53.0
security               45.5   (boundary_violation=7)
physical_attraction    44.0   (image_voice=0)
lifestyle              40.0
health                 39.6
spending               28.0   (reciprocation=0.167, her_cost=3)
```
19 维 / 18 个不同值（不再 7 维全等）；v3 get_total 加权 = **69.2**（vs v3 存储 67.7，+1.5，不崩盘）。

---

## 4. A2/C2/D2：affection_v4_report 表（v4 完整报告落库）

新建表 `affection_v4_report`（幂等，DDL 已在生产执行）：
- 字段：mode/trend/delta/confidence、baseline_psych/baseline_behav、recent_psych/recent_behav（**双口径**）、attachment_type/seriousness/priority/one_line_summary、protection_risks/top_positive/top_negative（JSON）、**scores_json（19维）**、**baseline_metrics_json + recent500_metrics_json（27指标双口径）**、full_json（整份 v4_result）。
- 落库方法：`AffectionEngineV4.persist_report(person_id, v4_result, scores)`。
- 生产实测：蛋卷报告 row id=1 已落库；chat_messages=24,489 红线不动；current_affection 未覆盖（保持 v3 温度 canonical，报告为诊断快照）。

---

## 5. 蛋卷一份完整 v4 报告示例

```
mode = hardcode_only (LLM 未注入时走真实硬编码指标)
trend = rising, delta = +15.9（近500条 vs 全量基线）
baseline: psych=39.2 / behavior=100.0 / health=39.6
recent500: psych=55.1 / behavior=80.6
（LLM 注入后另附 attachment_type / seriousness / priority /
 protection_risks / top_positive_signals / top_negative_signals / one_line_summary）
```

---

## 6. C：nontext 死链登记

- v4 `_fetch_messages` 已 LEFT JOIN nontext_annotations（G7d-v4），花钱/语音/引用/红包注解真实喂入（her_cost=3/voice_call=9/quote=5）。
- **卡点如实登记**：图片 OCR V2 依赖 AES key，image_voice_ratio=0、emoji_freq=0（蛋卷语料无 OCR/表情计数通道），physical_attraction/lifestyle 维因此偏低——非假装接上，待 OCR key 通后自动补齐。

---

## 7. 测试

- affection 相关全套：**103 passed, 0 failed**。
- 生产：仅新建表 + 1 行 INSERT，未改 current_affection / chat_messages；快照可回滚。

**交付：豆腐渣三层修复——27 指标真分配 19 维（18 不同值）、v4 双口径完整报告落 affection_v4_report、红线零变动。**

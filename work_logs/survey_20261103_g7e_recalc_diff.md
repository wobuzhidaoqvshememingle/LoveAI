# G7e-5 生产 recalc 判定 · 副本重算差异表（survey_20261103_g7e_recalc_diff.md）

- 日期：2026-11-03
- 工程：`F:\LoveAI_Portable\LoveAI-v2`
- 方法：复制生产库 `data\loveai.db` → 副本 `work_logs\_scratch\_g7e_copy.db`（11.76 MB），用**当前引擎代码**（`services.affection_engine.AffectionEngine`，即写生产 current_affection 的 v3 引擎）对蛋卷 `0d3d74cd` 跑 `recalculate_from_history()`；生产库全程 `mode=ro`，**未擅动生产 DB**。
- 脚本：`work_logs\_g7e_recalc.py`；留痕 `work_logs\_g7e_recalc_out.txt`

---

## 0. 实测结论（一句话）

**当前引擎代码重算蛋卷 = 67.9，对比生产存储值 67.8，净差 +0.1（亚噪声级）。**
唯一会动生产 recalc 值的 G7d 改动 = **拍板1「非文本稀释修复」（`_r7d_classify_type` 文本分母去稀释）**；其余 G7d 改动（N4 审计、v4 维度、语音断链 join、孤岛接线、boost/router、key 黑箱）均**只改代码/数据/接线，不改 v3 recalc 数值**。

---

## 1. 重算实测

| 项 | 值 |
|---|---|
| 生产 current_affection.total_score（mode=ro 读） | **67.8** |
| 副本用当前引擎 recalc 后 total_score | **67.9** |
| **净差（重算 − 存储）** | **+0.1** |
| recalc stage / scores_json 键 | 18 维主分 + r7b_b* 原始信号计数（B1–B13）+ r7d_* 非文本计数；18 维 WEIGHT_SUM / get_total 公式未动 |

### 逐维差值（仅列变化维；其余 16 维完全不变）

| 维度 | 生产存储 | 重算后 | Δ |
|---|---|---|---|
| chat_resonance | 0.353 | 0.000 | **−0.353** |
| intimacy（亲密） | 91.988 | 93.007 | **+1.019** |
| 其余 16 维（trust/respect/emotional_value/future_alignment/security/romance 等） | — | — | 0.000 |

> 加权后净值 +0.1（chat_resonance 权重低、intimacy 权重高，二者相抵后净 +0.1）。

---

## 2. 全量差异表：G7d 各改动分类

| G7d 改动 | 落点 | 是否动 v3 recalc 值 | 实测差值 | 说明 |
|---|---|---|---|---|
| **拍板1 非文本稀释修复** `_r7d_classify_type` | affection_engine（v3） | **✅ 会动** | **+0.1 净** | 文本派生比率（B1/B2/B4/B5/B6/B9/B10/B13）分母由「全部 received」改为「纯文本 received」；图片二进制串不再误计为「认真接话」。直接改 `_b_signals`→`_behavior_offsets`，故重算值变。观测到 chat_resonance −0.35、intimacy +1.02。 |
| N4 派生档位审计 `_audit_derived` | affection_engine（v3） | ❌ 纯代码（审计追加） | 0.000 | fix md 明载「不改 get_total 数值结果」；仅在 bonus 跨档 / health_offset 跳变≥5 时补写 affection_events + `affection_derived_snapshot`，首次调用只建快照。 |
| v4 非文本维度（her_cost/voice_call/quote_reply 等） | affection_engine_**v4** | ❌ 不改生产 v3 recalc | 0.000 | v4 是平行实验引擎；生产 current_affection 由 v3（affection_engine.py）写入。v4 新维度只影响 v4 评分，不回流 v3 recalc。 |
| 语音断链 join（60 条 asr → nontext_annotations） | nontext_processing / data | ❌ 不改 v3 recalc | 0.000 | v3 recalc 读 chat_messages.msg_type/content，**不读 nontext_annotations**；60 条 asr 行是数据新增，供 v4 维度与未来信号使用，不进 v3 总分。chat_messages 24,489 未动。 |
| 孤岛接线 批次1–3（psych_catalog / attribution_registry / realtime_feedback / tts） | analysis_orchestrator / 网关 / 输出域 | ❌ 纯运行时接线 | 0.000 | 接的是「每轮分析输出侧」（psych_theory 注入、registry 落库、realtime_feedback、tts），不碰好感 recalc。 |
| 拍板4 boost_glide_planner / free_model_router | 任务规划 / LLM 路由 | ❌ 纯代码 | 0.000 | 与好感 recalc 无关。 |
| key 黑箱化（openrouter.key） | data/secrets / config | ❌ 纯配置 | 0.000 | 不影响数值。 |

> 备注：r7d_* 扩展键（image/voice/video/emoji_recv 计数）按 fix md 惯例**落 scores_json 但不喂 get_total**（18 维键集合 / WEIGHT_SUM 未动），故它们本身不改变 total。

---

## 3. 待用户拍板项

| # | 改动 | 对生产 recalc 的影响 | 建议 |
|---|---|---|---|
| **P1** | 拍板1 非文本稀释修复 | 重算 67.8 → **67.9**（+0.1，亚噪声） | **二选一**：(a) 接受差值，择机对生产跑一次 recalc 使「存储值=当前引擎重算值」锁定 67.9（保持基准一致，安全）；(b) 不强制重跑，让 +0.1 在下次自然 recalc 时自然生效（存储暂留 67.8）。**推荐 (b)**——+0.1 在测量噪声内，G7d 又新增了非文本信号维度，建议攒到下一轮有实际新消息积累时再统一重算，避免为 0.1 单独动生产。**无论选哪项，本轮都未擅自动生产 DB。** |
| P2 | v4 维度 / 语音 asr 接线 | 不改生产 v3 recalc（+0） | 无需动作；属为未来 v4 切换/信号扩展铺路。 |
| P3 | N4 审计 / 孤岛接线 / boost/router | 不改值（+0） | 无需动作。 |

---

## 4. 红线核对（mode=ro，未变）

- integrity=ok；chat_messages=24,489；蛋卷 11,608；loyalty=28；nontext_annotations=139（=80 基线 + 60 asr）；orphan=0。
- 生产 current_affection 仍为 **67.8**（本次只读读取，未写）；+0.1 仅发生在副本 `_scratch\_g7e_copy.db`。

---

## 结论

G7d 全部改动中，**唯一会改变生产好感 recalc 数值的是拍板1 非文本稀释修复，实测净差仅 +0.1（67.8→67.9）**，由 chat_resonance −0.35 与 intimacy +1.02 加权相抵而来。N4 审计、v4 维度、语音断链 join、孤岛接线、boost/router、key 黑箱均为纯代码/数据/接线，不动 v3 recalc 值。建议：不强制重跑生产，待下一轮自然积累后统一重算（或由用户拍板是否现在锁 67.9）。生产 DB 全程未写。

---

## 5. G7f-1 生产 recalc 已执行（用户拍板，选 P1 方案 a）

- 日期：2026-11-03；用户授权"不用拍板直接干"，对生产跑 recalc 锁 67.9。
- 改前快照：`data\loveai.db.bak_20261103_g7f_recalc`，改前 SHA256 = `E88B52C74276E3F09146C2E6372501463DA4726FD4E235377B05C62AC1DBE23E`。
- 执行后（mode=ro 证据）：蛋卷 current_affection.total_score **67.8 → 67.9**（stage 6）。
- 红线核对零变动：chat_messages=24,489、蛋卷=11,608、loyalty=28、current_affection=28 行、integrity_check=ok。
- 全 28 person recalc Δ 在 ±0.6 内（最大 +0.6：wx_wxid_3quve2xkw54u22 62.6→63.2），无暴涨暴跌；新增 recalc 审计行 57。
- 改后 SHA256 = `A7AD64B7138AE78C2BD9C531CCBB2856F7663F51432CE2B3691BD9DAACFBD03A`。
- 可回滚：`Copy-Item data\loveai.db.bak_20261103_g7f_recalc data\loveai.db -Force` 即可还原改前状态。
- 详见 `work_logs\fix_20261103_g7f_recalc.md`。

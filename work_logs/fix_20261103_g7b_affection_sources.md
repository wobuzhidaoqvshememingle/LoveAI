# R7-G7b：好感度参考素材纳入（B1-B15 + 反信号框架）落地记录

- 日期：2026-11-03
- 依据：`work_logs\affection_sources_20261103.md`（31 条素材）+ `docs\功能需求文档.md` L5499-5544
- 前置：G7（口头甜对数饱和 + `_behavior_offsets()`）已落地；本轮在其框架上扩展
- 约束遵守：**18 维键集合 / get_total / get_stage / RELATION_BONUS / loyalty 轨全部未动**；新信号落 scores_json 的 `r7b_*` 扩展键（不在 WEIGHTS，不喂 get_total）；生产库 0 写入

---

## 1. 改动文件与 SHA256

| 文件 | G7 基线 SHA256 | G7b 改后 SHA256 | 备份 |
|---|---|---|---|
| `services/affection_engine.py` | `63A2F23F6D5E0A48BE27584515898371C45C8BE72F5E21088FD9486A4146BEE7` | `F293A316D2206D92A401053183A8316159579C6A84665A518DEA553433F3C78C` | `.bak_20261103_g7b` |
| `services/affection_reasoning.py` | `8E94BA573FB24A4DEA2BDF24AC7031E073CF89DB1E38774AC06ED0D7C714A192` | （本轮未改，同上） | `.bak_20261103_g7b` |
| `tests/test_affection_r7_philosophy.py` | G7 版 `EB427894…` | `481A2DDE867385E1A5BFCE4883B1222F0CD7A5615777EF533C4787A920E7554D` | — |

---

## 2. 每维度接线清单（维度 → 函数位置 → 接线链 → 权重/偏移）

新增函数：`AffectionEngine._b_signals(messages) -> (signals, offsets)`，在 `recalculate_from_history` 内、`_behavior_offsets` 之后接线。

| 维度 | 分工 | 函数/词典 | 接线链 | 分数效应（走既有18维，有界） |
|---|---|---|---|---|
| **B1 探索提问率** | 硬编码 | `_B_QUESTION_MARK`+含"你"疑问 | recalc→`_b_signals` | chat_resonance += clamp((rate-0.02)*100, -2~+5) |
| **B2 接话率/敷衍率** | 硬编码 | 短冷词 vs >15字认真接话 | recalc→`_b_signals` | chat_resonance += clamp((sub_rate-0.15)*20, -3~+4) |
| **B3 反问/抛新话题** | 硬编码 | 疑问句占比 | recalc→`_b_signals` | chat_resonance += clamp((rate-0.10)*30, -2~+4) |
| **B4 自我披露率** | 硬编码 | `_B_DISCLOSE`（我今天/我刚/我最近…） | recalc→`_b_signals` | trust += clamp((rate-0.03)*60, -2~+5)；intimacy += ×0.5 |
| **B5 单向倾诉(垃圾桶)** | 硬编码 | B4 命中且不反问你 | recalc→`_b_signals` | emotional_value -= clamp((rate-0.02)*40, 0~-4) |
| **B6 行动兑现** | 硬编码+LLM | `_B_ACT`（给你点了/我帮你/买了/送你/接你） | G7 investment 已接 | trust/security/ev 每条 +2.0/+1.5/+1.5（不变） |
| **B7 主动联系连续天数** | 硬编码 | received 开启会话按天去重 | recalc→`_b_signals` | trust += clamp((day_ratio-0.3)*10, 0~+5)；intimacy ×0.5 |
| **B8 吃醋/情绪波动** | LLM | `_B_JEALOUSY` 关键词 fallback | 只记录 `r7b_b8_jealousy`，**不计分**（fail-soft） | 0（LLM 通道接入后再加权） |
| **B9 专属昵称/梗** | 混合 | `_B_NICK`（亲爱的/笨蛋/猪头…） | recalc→`_b_signals` | intimacy += min(3, count/40) |
| **B10 无实质内容** | 硬编码 | `_B_LOW_SUBSTANCE`（在吗/吃了吗） | 只记录 `r7b_b10_low_substance` | 0（素材=制造连接动机，弱信号） |
| **B11 深夜/查岗** | 硬编码 | hour≥23或<6；`_B_CHECK` | recalc→`_b_signals` | security += clamp((night_rate-0.10)*8, -1~+3) |
| **B12 排他性** | LLM | `_B_EXCLUSIVE`（划清界限/不理别人） | 只记录 `r7b_b12_exclusive`，**不计分**（fail-soft） | 0 |
| **B13 行为一致性** | 硬编码 | 前段 vs 后段 疑问率+接话率差 | recalc→`_b_signals` | chat_resonance += clamp((q2-q1+s2-s1)*20, -3~+3) |
| **B14 反向形成/嘴硬** | LLM | 复用 G7 tsundere 硬词+软标记 | 只解释背离，**不直接加分**（素材要求） | 0 |
| **B15 细节记忆 follow-up** | LLM | 无离线硬编码（需 LLM 上下文比对） | 未接线，留 LLM 通道 | 0（fail-soft） |

### 反信号判别框架（主动 × 暴露 二维）

在 `_b_signals` 末尾：proactive = B7 活跃天数占比，exposure = B4 自我披露率。

| 主动 | 暴露 | 判定 | 处置 |
|---|---|---|---|
| ≥0.30 | <0.03 | **short_term（短择/养备胎）** | intimacy/trust 偏移 **×0.5** |
| <0.30 | ≥0.03 | **dustbin（情绪垃圾桶）** | emotional_value 偏移 **×0.5** |
| 其他 | | **genuine（真喜欢）** | 正常累加 |
| <100 条 | | insufficient | 全 0 不刷分 |

- 嘴甜无 B6 兑现 → 维持 G7 口头甜降权（本轮未重复改）。
- B14 嘴硬 + B1/B2/B4 同向走强 → 留 LLM 通道判"嘴硬型好感"，硬编码层不加分。

---

## 3. 蛋卷副本库验证对比（生产库 0 写入）

副本 `_scratch\_r7g7_copy.db` 逐字节拷贝，真实 `recalculate_from_history` 跑：

| 版本 | 总分 | stage | 说明 |
|---|---:|---|---|
| 生产实存（旧） | 73.9 | 7 热恋 | 基线 |
| G7（口头甜对数饱和） | 67.7 | 6 暧昧中 | 挤出口头甜水分 |
| **G7b（+B1-B15+框架）** | **67.8** | **6 暧昧中** | **净效应 +0.1，稳定不崩** |

蛋卷 r7b 信号实测：
```
r7b_b1_explore_rate  = 0.01   (她几乎不问你)
r7b_b4_disclose_rate = 0.01    (几乎不自我披露)
r7b_b5_dustbin_rate  = 0.01
r7b_b6_act           = 20
r7b_b7_active_day_ratio = 0.71 (她确实天天主动开口)
r7b_b11_night_rate   = 0.15
r7b_quadrant         = short_term   ← 高主动×低暴露=短择，intimacy/trust 偏移减半
```
**框架判定命中**：蛋卷天天主动开口（0.71）却从不问你（B1=1%）也不自我披露（B4=1%）——正是用户要识别的"嘴上主动、实际不投入"，框架正确降权，分数稳定在 67.8。

### 单测
- affection 全套：**73 passed, 0 failed**（3.3s）
  - 既有 56 + G7 9 + G7b 新增 8（B1/B4/B5/B6/B11/短历史/short_term 象限/genuine 象限）

---

## 4. 生产库处置建议（仍未动，待用户拍板）

- 生产库 `current_affection` 仍是旧 73.9；本轮代码只改打分逻辑，**未对生产库重跑 recalc**。
- 建议同 G7：备份 `loveai.db` 记 SHA256 → 副本库批量模拟全部 28 person → 用户知情 stage 7→6 → 重跑。
- LLM 维度（B8/B12/B14/B15）目前只记录信号不计分，不阻塞；待实时 LLM 分析通道接入后再加权。

**交付：B1-B15 接线清单（上表）+ 单测 73 绿 + 蛋卷 73.9→67.8 稳定 + 备份/SHA256 齐备。生产库 recalc 待用户决策。**

---

## 5. 生产库 recalc 执行结果（用户已拍板"不用拍板直接干"）

**备份**：`data\loveai.db.bak_20261103_g7b_recalc`
- 改前 SHA256：`44414FF5D17675A5A25BBEA0EEB444BE42D75C2D3DCC5F58D155E79D221D3038`（备份同源一致）
- 改后 SHA256：`F103B6111D89888544537DCB6E817F33D8064390251C0053B32383AAF1ECF0C4`
- size 11,759,616 bytes（前后一致）

### 5.1 执行前（副本库模拟全部 28 person，无异常）
- 蛋卷 73.9→67.8；其余 27 人 +0.7~+6.4，**无一人 |Δ|>10，无暴跌暴涨**。

### 5.2 生产库执行后验证（全部通过）
| 检查项 | 执行前 | 执行后 | 结果 |
|---|---|---|---|
| chat_messages 总数 | 24,489 | 24,489 | ✓ 零变动 |
| 蛋卷 chat_messages | 11,608 | 11,608 | ✓ 红线不动 |
| current_affection 行数 | 28 | 28 | ✓ |
| loyalty 行数 | 28 | 28 | ✓ 对齐 |
| 蛋卷 total_score | 73.9（stage 7） | **67.8（stage 6）** | ✓ 符合预期 |
| integrity_check | ok | ok | ✓ |
| recalc 审计行 | — | 29 行（event_type=recalc） | ✓ |

### 5.3 全部 28 person 新值表（生产库已落）
| person_id | 改前 | 改后 | Δ | stage |
|---|---:|---:|---:|---:|
| 0d3d74cd（蛋卷） | 73.9 | 67.8 | -6.1 | 6 |
| wx_m380546542 | 58.0 | 58.7 | +0.7 | 5 |
| wx_nimapi766492069 | 58.0 | 58.9 | +0.9 | 5 |
| wx_wxid_02crm7hn3zdr22 | 58.0 | 59.4 | +1.4 | 5 |
| wx_wxid_3ft55narw6xb12 | 58.0 | 60.3 | +2.3 | 6 |
| wx_wxid_3quve2xkw54u22 | 58.0 | 62.6 | +4.6 | 6 |
| wx_wxid_408erh478fc522 | 58.0 | 60.1 | +2.1 | 6 |
| wx_wxid_4606406061812 | 58.0 | 59.2 | +1.2 | 5 |
| wx_wxid_6bmv0d6wv4o721 | 58.0 | 62.0 | +4.0 | 6 |
| wx_wxid_6xznk6llu8e722 | 58.0 | 58.7 | +0.7 | 5 |
| wx_wxid_7pj0c8qx1yfw12 | 58.0 | 58.9 | +0.9 | 5 |
| wx_wxid_848vw6dccctn22 | 58.0 | 61.7 | +3.7 | 6 |
| wx_wxid_9gk0d9hjwwyk22 | 58.0 | 60.9 | +2.9 | 6 |
| wx_wxid_bcf6q0y58wxe22 | 58.0 | 60.3 | +2.3 | 6 |
| wx_weixin | 56.0 | 57.0 | +1.0 | 5 |
| wx_wxid_2rq0flwrddrl12 | 56.0 | 56.7 | +0.7 | 5 |
| wx_a332412901 | 54.0 | 54.7 | +0.7 | 5 |
| wx_mcdonalds888 | 54.0 | 55.0 | +1.0 | 5 |
| wx_wangtingting474921 | 54.0 | 56.6 | +2.6 | 5 |
| wx_wxid_0vs8a3vprun421 | 54.0 | 55.0 | +1.0 | 5 |
| wx_wxid_5o5f4gdnon5322 | 54.0 | 60.4 | +6.4 | 6 |
| wx_wxid_94je0jpjoyzz21 | 54.0 | 55.0 | +1.0 | 5 |
| wx_wxid_9v9ychyi0tpj22 | 54.0 | 55.1 | +1.1 | 5 |
| wx_wxid_be900vpamsag12 | 54.0 | 54.8 | +0.8 | 5 |
| wx_wxid_apz5038u0iqm22 | 52.0 | 53.0 | +1.0 | 5 |
| wx_wxid_by7aal0w0pir22 | 52.0 | 52.8 | +0.8 | 5 |
| wx_mmo9cq80_…weclaw | 50.0 | 51.0 | +1.0 | 5 |
| wx_wxid_9eqm4j7ocb7v12 | 50.0 | 50.8 | +0.8 | 5 |

**可回滚**：如需还原，用 `loveai.db.bak_20261103_g7b_recalc` 覆盖即可（改前 SHA256 `44414F…`）。

**生产库 recalc 已完成并验证。**

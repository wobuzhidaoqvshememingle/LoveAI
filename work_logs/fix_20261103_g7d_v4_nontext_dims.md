# R7-G7d-v4：affection_engine_v4 非文本注解补维度落地记录

- 日期：2026-11-03（用户点名续作，排在 N4 之后）
- 目标：v4 硬编码指标从 nontext_annotations **真实读表**补维度，非文本不再是 [占位符] 被丢。
- 约束遵守：改前备份+SHA256；数据真实（无金额/时长列时按计数代理并注明）；生产库不动。

---

## 1. 改动文件与 SHA256

| 文件 | 改前 SHA256 | 改后 SHA256 | 备份 |
|---|---|---|---|
| `services/affection_engine_v4.py` | `6AA5C1FB54EAA6DC0F9FBCF77FD140C65FC30F77DF9B72B832B1D131714565E8` | `51E81D7BA727007F0E4CB8A6563F8164A84700224548EBF26995E9F1A68F00A9` | `.bak_20261103_g7d_v4` |
| `tests/test_affection_r7_philosophy.py` | （+4 v4 用例） | — | — |

---

## 2. nontext_annotations 真实数据（蛋卷，共 80 行）

字段：`chat_message_id / media_type / category / text_content / emotion_score / confidence`。
category 分布：表情包47 / 图片16 / 红包4 / 引用回复3 / 转账2 / 语音2 / 系统消息4 / 行程位置卡片1 / 视频1。
**无独立金额列、无通话时长列**——金额在 text_content（"我给你发了一个红包"），故用**计数代理**（已注明）。

---

## 3. 补了哪几维（新指标键）

| 新指标 | 含义 | 方向 |
|---|---|---|
| `her_cost_send_count` | 她(received)发来的红包+转账次数=**为你花钱** | 正向行为投入 |
| `my_cost_send_count` | 我发她收的红包+转账次数（观察索取） | 观测 |
| `cost_reciprocation_ratio` | 花钱 reciprocation = her/(her+my) | 越接近1越双向 |
| `unidirectional_cost_flag` | 只我发她从不回（my>0 且 her=0）=**单向索取/赎买反信号** | 降权 |
| `voice_call_count` | 她发来的语音次数=行为投入（时长列缺失，计数代理） | 正向 |
| `quote_reply_count` | 她的引用回复次数=**对话质量** | 正向 |

加权（`_hardcode_to_scores` behav，全部有界）：
- her_cost +2.0/次（封顶+8）；voice +1.5/次（封顶+5）；quote +1.0/次（封顶+4）
- unidirectional_cost_flag −6（封顶−8）

---

## 4. JOIN 实现

`_fetch_messages` 改为：
```sql
SELECT cm.id, cm.direction, cm.content, cm.msg_type, cm.created_at,
       na.category AS ann_category, na.text_content AS ann_text
FROM chat_messages cm
LEFT JOIN nontext_annotations na ON na.chat_message_id = cm.id
WHERE cm.person_id=:pid ORDER BY cm.id ASC
```
- 每条消息带 `ann_category`/`ann_text`，`compute_hardcoded_metrics` 按 category 分类计数。
- **fail-soft**：注解表不存在（老库/单测库）时 try/except 退回纯 chat_messages 查询，不抛栈。

---

## 5. 副本验证（v4 自身基准，蛋卷 11,608 全量）

```
her_cost_send_count      = 1     # 她给你发过 1 个红包
my_cost_send_count       = 5     # 你发她 5 个
cost_reciprocation_ratio = 0.167 # 偏低但未单向
unidirectional_cost_flag = 0
voice_call_count         = 2
quote_reply_count        = 1
v4 hardcode scores: psych=39.2  behav=99.5  health=39.6
```
- 真实数据读通，花钱/通话/引用维度生效；behav 已近 clamp(100)，新维度小幅有界加分，**无暴涨暴跌**。

---

## 6. 单测

- affection 相关全套（含 v4 测试）：**103 passed, 0 failed**（4.1s，+v4 4 用例）
  - `test_cost_gift_positive`（她发红包/转账 → behav 加分）
  - `test_unidirectional_cost_anti_signal`（只我发不回 → flag=1、reciprocation=0）
  - `test_voice_and_quote_counted`（语音/引用计数）
  - `test_join_no_annotation_text_path_unchanged`（无注解纯文本口径不破坏）

---

## 7. 生产库

本轮**未动生产库**；v4 为只读分析引擎，下次 analyze 即走真实 JOIN。

**交付：补 6 维（花钱/reciprocation/单向反信号/语音/引用）+ LEFT JOIN fail-soft + 副本 behav 99.5 合理 + 单测 103 绿 + 备份/SHA256 齐备。**

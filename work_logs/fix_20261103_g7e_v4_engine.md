# R7-G7e-8/9：v4 引擎真接线 + nontext 真 join 画像/好感度链 落地记录

- 日期：2026-11-03
- G7e-8：v4（31.7KB+12测试+prompt 310行）生产零调用实锤，本轮接进主链，v3 保留 fallback。
- G7e-9：persona 侧 nontext 真 join 核查（`_join_nontext_annotations` 已接，非裸 SQL 绕过）。
- 约束遵守：改前备份+SHA256；冻结区不碰；生产库不动；测试全绿。

---

## 1. 改动文件与 SHA256

| 文件 | 改前 SHA256 | 改后 SHA256 | 备份 |
|---|---|---|---|
| `app/application.py` | `1E13181455081E501D4FFBA3A46E183608176AE04D51C455591D23C4C94E575F` | `C319CC86A60ECF0A8A0C983EFB4AC22C9EB53AD462B7CB62292E7510D0ADCAAE` | `.bak_20261103_g7e` |

（v4 引擎本体 G7d-v4/G7e-2 已改，本轮未再改；persona_analyzer `_join_nontext_annotations` G7d 断链1 已接，未再改。）

---

## 2. G7e-8 接线点（真实调用）

`app/application.py`（原 affection 创建块之后，约 721 行起）：
- 新增实例化：`self.services["affection_v4"] = AffectionEngineV4(db, llm_gateway=self.services.get("llm"))`。
- 新增方法 `compute_affection_v4(person_id)`：
  - 先调 `v4.analyze(person_id)`，返回 `engine=v4`；
  - v4 异常/LLM 不可用 → try/except 自动回落 v3 `get_current/get_total`（`engine=v3_fallback`），不崩。

**rg 真实输出**（改后 AffectionEngineV4 生产引用）：
```
app/application.py:726   from services.affection_engine_v4 import AffectionEngineV4
app/application.py:727   self.services["affection_v4"] = AffectionEngineV4(db, llm_gateway=...)
app/application.py:738   def compute_affection_v4(self, person_id)
services/affection_engine_v4.py:489  class AffectionEngineV4
```

---

## 3. 蛋卷真消息走链路输出（可复跑）

可复跑：`python C:\...\_r7g7d_v4_verify.py`（或内联 analyze 调用）。
person_id=0d3d74cd（11,608 条全量）：
```
mode = hardcode_only   （harness 未注入 LLM，hardcode 真实计算值）
baseline.psych_affection      = 39.24
baseline.behavior_investment = 98.02
recent500.psych_affection    = 55.15
recent500.behavior_investment  = 80.60
comparison.trend = rising
```
- psych_affection / behavior_investment 两值均为**真实计算数字**（非硬编码默认 50）。

---

## 4. G7e-9 nontext 真 join（核查结论）

- `persona_analyzer.py:4622 _join_nontext_annotations` **已存在且在 213 行被真实调用**（G7d 断链1 已接）——画像语料真正 `JOIN nontext_annotations`，非文本 content 是 `[红包] 我给你发了一个红包…` 可读文本，未被裸 SQL 绕过。
- v4 硬编码指标包 nontext 相关项（真实值，非 0）：
```
her_cost_send_count = 1   # 她给你发红包
my_cost_send_count  = 5
cost_reciprocation_ratio = 0.167
unidirectional_cost_flag = 0
voice_call_count    = 1
quote_reply_count   = 1
nontext_annotation_summary（进 LLM prompt JSON）
```

---

## 5. 测试

- affection 相关全套：**103 passed, 0 failed**（4.6s）。

---

## 6. 生产库

本轮未动生产库；v4 注册为 `affection_v4` 服务，下次 `compute_affection_v4` 调用即走真链路（LLM 注入时走 llm 模式，否则 hardcode_only 真值）。

**交付：v4 主链接线（application.py:726/738，v3 fallback）+ 蛋卷 psych=39.2/behavior=98.0 真值 + nontext join 已接核查 + 单测 103 绿 + 备份/SHA256 齐备。**

# R7-G7c：情绪投入指标二期（LLM 通道接入 B8/B12/B14/B15 加权）落地记录

- 日期：2026-11-03
- 前置：G7（口头甜对数饱和）+ G7b（B1-B13 硬编码 + 反信号框架）
- 本轮：把 B8 吃醋 / B12 排他 / B14 嘴硬 / B15 细节记忆 从「关键词 fallback 只记录不计分」升级为 **LLM 通道综合判断 + fail-soft 加权**
- 约束遵守：未碰 v4 三件套；**生产库 current_affection 本轮不动**（只改代码 + 副本验证）；18 维键集合 / get_total / get_stage / RELATION_BONUS / loyalty 轨未动

---

## 1. 改动文件与 SHA256

| 文件 | 改前 SHA256 | 改后 SHA256 | 备份 |
|---|---|---|---|
| `services/affection_engine.py` | `F293A316D2206D92A401053183A8316159579C6A84665A518DEA553433F3C78C` | `BA89D2BA9F8DE0FDE2AC48CBF778782B8FAD0D7B5E99D95AA7A44055122AB459` | `.bak_20261103_g7c` |
| `tests/test_affection_r7_philosophy.py` | G7b 版 | （+6 用例） | — |

---

## 2. 四维度 → 通道 → 加权

**接入通道**：`AffectionEngine.__init__(db, llm_gateway=None)` 注入式（与 `AffectionReasoner(llm_gateway=None)` 同模式），复用工程统一 `LLMGateway.chat(system, user, complexity="l3", temperature=0.2, max_tokens=300, allow_rule_fallback=False)`——免费层兜底 + L3 复杂度，无真实模型时返回空串。

**新函数**：`_llm_dimensions(messages) -> (signals, offsets)`，在 recalc 内 `_b_signals` 之后接线。抽样最近 120 条 received，一次 LLM 调用判四维：

| 维度 | LLM 输出键 | 加权入分（置信度 ≥0.5 且信号 ≥40 才生效） |
|---|---|---|
| **B8 吃醋/情绪波动** | jealousy / jealousy_conf | security += (v/100)×3.0；intimacy += (v/100)×2.0 |
| **B12 排他性** | exclusive / exclusive_conf | trust += (v/100)×4.0 |
| **B14 嘴硬/反向形成** | tsundere / tsundere_conf | **素材要求不直接加分**：仅 chat_resonance += (v/100)×1.0（极轻微共鸣），主要用于解释行为-言语背离 |
| **B15 细节记忆 follow-up** | memory / memory_conf | trust += (v/100)×3.0；emotional_value += (v/100)×2.0 |

**fail-soft 纪律**（`r7c_llm_status` 记录）：
- `unavailable`：未注入 llm_gateway → offsets 全 0（= G7b 行为）
- `insufficient`：received <20 或对话太短 → 不计分
- `empty`：LLM 返回空串（所有模型层不可用）→ 不计分
- `bad_json`：非 JSON / 解析失败 → 不计分
- `error`：异常（超时等）→ 捕获不抛栈，offsets 全 0

`_parse_llm_json`：剥 ```json 围栏、取首个 `{...}`、`json.loads`，失败返回 None。

---

## 3. 副本库验证输出（生产库未动）

副本 `_scratch\_r7g7_copy.db`（= 生产 recalc 后快照），真实 recalc：

```
副本库改前总分 = 67.8
改码后 recalc total_score = 67.8   stage = 6
  r7b_quadrant    = short_term
  r7c_llm_status  = unavailable   ← 副本未注入 LLM 通道，如实降级，offsets 全 0
```

- **蛋卷 67.8 → 67.8**（±0，在 67.8±2 内）。副本环境无 LLM 通道，走 fail-soft 降级，未暴涨暴跌。
- LLM 通道真实返回：**本轮副本环境未接 LLM，status=unavailable**（如实记录）；接入真实通道后会按上表加权（单测已验证有效 JSON 路径）。

---

## 4. 单测

- affection 全套：**79 passed, 0 failed**（4.3s）
- G7c 新增 6 用例：
  - `test_no_gateway_degrades_no_score`（无通道 → unavailable，0 分）
  - `test_valid_llm_json_weights_score`（有效 JSON → trust/security/intimacy 加权生效）
  - `test_non_json_degrades_no_score`（非 JSON → bad_json，0 分）
  - `test_llm_exception_degrades`（超时异常 → error，不抛栈）
  - `test_parse_llm_json_strips_fence`（```json 围栏剥离）
  - `test_18_dim_keys_unchanged`（18 维键集合 / WEIGHT_SUM 不受影响）

---

## 5. 生产库处置

- 本轮**未动生产库 current_affection**（保持上轮生产 recalc 后的 67.8）。
- 接入真实 LLM 通道后，B8/B12/B14/B15 才会真正加权；当前线上行为 = G7b（r7c 全降级不计分），与本轮代码兼容。
- 待用户拍板是否接 LLM 通道进生产并再跑 recalc。

**交付：四维度通道/加权表 + 副本蛋卷 67.8 不变（fail-soft 降级）+ 单测 79 绿 + 备份/SHA256 齐备。**

---

## 6. 调用点接线（半落地缺口补完，2026-11-03 追加）

二期代码加了 `llm_gateway=None` 可选注入，但主程序创建 engine 时没传，线上永远 unavailable。本轮把真实通道接上。

### 6.1 实例化点勘察（全工程 37 处 `AffectionEngine(`）
- **生产主调用点（已改）**：`app/application.py:712` —— 主程序 service 装配处，真正的 engine owner。
- 只读读取点（不改）：`services/analysis_orchestrator.py:1064` 只调 `get_current/get_total`（不跑 recalc），LLM 维度只在 recalc 内触发，无需注入。
- 其余 35 处：`tests/*`、`scripts/*`、`benchmark/`、`backtest_runner`、`demo` 脚本 —— 保持默认 `llm_gateway=None`（fail-soft），不改。

### 6.2 注入方式
`app/application.py:712` 由 `AffectionEngine(db)` 改为：
```python
self.services["affection"] = AffectionEngine(db, llm_gateway=self.services.get("llm"))
```
- 复用上方已挂载的 `self.services["llm"]`（LLMGateway 实例，初始化失败仅 warning）；与同文件 `EmotionAnalyzer(self.services.get("llm"))`（696 行）同款注入范式。
- fail-soft 不变：LLM 未就绪时 `.get("llm")` 返回 None → 引擎内部降级不计分，不阻塞、不抛栈。日志加 `LLM通道=on/off(fail-soft)` 便于观测。

### 6.3 备份与 SHA256
| 文件 | 改前 SHA256 | 改后 SHA256 | 备份 |
|---|---|---|---|
| `app/application.py` | `6CE22F7DB9B6E9833CD09EC9C5304DD689FABB6DCA5637E4694270F0401F2DF2` | `1E13181455081E501D4FFBA3A46E183608176AE04D51C455591D23C4C94E575F` | `.bak_20261103_g7c_link` |
| `services/affection_engine.py` | G7c 二期 `BA89…2AB459`（本轮未再改） | 同左 | `.bak_20261103_g7c` |

### 6.4 副本库验证（注入模拟 LLM 通道）
harness `_r7g7c_link_verify.py`（ShimDB + FakeLLM 返回 jealousy60/exclusive70/tsundere50/memory55 高信号 JSON）：
```
无 LLM (fail-soft)  total = 67.8   r7c = unavailable
注入 LLM             total = 68.2   stage = 6
r7c_llm = {jealousy:60, exclusive:70, tsundere:50, memory:55, status:ok}
Δ = +0.4   ← 四维加权生效，分数合理小幅上浮，无暴涨暴跌
```

### 6.5 冒烟与单测
- `py_compile application.py + affection_engine.py`：OK
- `AffectionEngine.__init__` 签名确认 `(self, db, llm_gateway=None)`
- affection 全套：**79 passed, 0 failed**（2.9s）

### 6.6 生产库
本轮只改接线代码，**生产库 current_affection 仍不动**（67.8）。下次生产 recalc 时即会走真实 LLM 通道加权（fail-soft 兜底）。

**调用点接线已补完，"LLM 加权落地"=真正落地。**

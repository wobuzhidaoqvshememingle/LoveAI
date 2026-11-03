# G7f 最终独立复验报告（acceptance_evidence_20261103_g7f_final.md）

- 日期：2026-11-03　工程：`F:\LoveAI_Portable\LoveAI-v2`　venv `.venv\Scripts\python.exe`
- 性质：对用户验收标准逐项核对（对不上即假接）；pytest 唯一执行命令；DB mode=ro；密钥扫描只读

---

## 逐项核对结果

| # | 验收标准 | 结论 | 证据 |
|---|---|---|---|
| 1 | recalc 脚本真调 `AffectionEngineV4`（非 v3）且 llm_gateway 非 None | **❌** | `work_logs\_g7e_recalc.py:26` 实为 `from services.affection_engine import AffectionEngine`（**v3**），`:28 AffectionEngine(db, llm_gateway=None)`。既非 V4，gateway 也为 None。不符。 |
| 2 | to_legacy_scores_dict core_dims 7 维不全等、invest_dims 11 维不全等、每维独立公式 | **✅** | `services\affection_engine_v4.py:820` 起重写：trust=active_report+memory_callback、intimacy=msg_length+self_disclosure+emoji、emotional_value=pos_msg+question+instant_reply 等，每维 2–3 个不同指标经 `blend()` 独立合成，非复制粘贴（docstring 明载替代「7 core 全=psych / 11 invest 全=(psych+behav)/2」豆腐渣）。 |
| 3 | affection_v4_report 表存在且蛋卷行非空 | **✅** | mode=ro：表存在；蛋卷 `0d3d74cd` 共 **2 行**，attachment_type/trend/one_line_summary 三列 2/2 全非空。 |
| 4 | DB 可查 ≥27 个指标历史值 | **✅** | `baseline_metrics_json` 与 `recent500_metrics_json` 各含 **34 个叶指标键**（total_messages/talk_share/initiate_rate/reply_delay_median_sec/instant_reply_ratio/msg_length_avg_chars…），≥27。 |
| 5 | GUI 真有依恋类型/Top信号/一句话总结组件 | **✅** | `app\widgets\main_window.py:2197 _apply_v4_report_panel`：渲染 `attachment_type`(:2229)、trend 升温/平稳/降温着色(:2230)、Top3 正/负信号(:2232-2233)、`one_line_summary`(:2234)。注：实际键名为 `top_positive`/`top_negative`（非 `top_positive_signals`），组件功能在。 |
| 6 | git log 有 g7f commit | （跳过） | 用户指定最后才 commit，本轮未查。 |

---

## pytest 全量复跑

```
2629 passed, 2 skipped, 110 warnings, 48 subtests passed in 1462.25s (0:24:22)
PYTEST_EXIT=0
```
- **0 failed / 0 error**，跑完 100%。2 skipped = C 编译链路环境性。
- **PASS**

## 密钥扫描（工作树文本 diff，只读）

- 范围：`git diff --unified=0` 排除 `.bak*`/`.db`/`data/*`/`.json`/`.csv`/`.log`，共 **978 行文本 diff**。
- 正则：`sk-or-/sk-ant-/sk-[20+]/-----BEGIN/api_key=≥16/手机号/身份证`。
- 结果：**SECRET_SCAN=CLEAN**，无命中。

---

## 结论

- 5 项用户验收标准：**4 项 ✅（2/3/4/5），1 项 ❌（#1）**。
- **#1 不符需修复**：被指向的 `work_logs\_g7e_recalc.py` 是 G7e 时期 v3 引擎脚本（`AffectionEngine` + `llm_gateway=None`），并未真调 `AffectionEngineV4` 且 gateway 为 None。若验收要求 recalc 走 V4+注入 gateway，需另起 V4 重算脚本；当前脚本对不上「V4 真接」标准。
- pytest 2629/2/0、密钥扫描 CLEAN，其余工程质量项通过。生产 DB 未在本轮验收中写入（mode=ro 只读）。

# G7d 最终全量只读验收报告（acceptance_evidence_20261103_g7d_final.md）

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv `.venv\Scripts\python.exe`；主库 `data\loveai.db`（`mode=ro` 只读连接）
- 本轮范围：拍板4项 + N1–N5 + 语音断链 + 孤岛接线3批；涉及 affection_engine/game_system/background_scheduler/analysis_orchestrator/llm_gateway/free_model_router/boost_glide_planner/hf_ssh_channel/nontext_processing/persona_analyzer/portrait_service/service_facade/affection_engine_v4 + ps1×2 + 新测试
- 验收脚本：`work_logs\_g7d_final_verify.py`（输出 `_g7d_final_verify_out.txt`）；探活留痕 `_g7d_final_probe.txt`；pytest 日志 `_g7d_final_pytest.log`
- 约束：全程只读（mode=ro 连库、pytest 唯一执行命令），未写 DB/代码、未跑 GUI

---

## 总览：全部 PASS

| # | 验收项 | 结果 |
|---|---|---|
| 1 | 全量 pytest（硬门槛） | **PASS** 2629 passed / 2 skipped / 0 failed（跑完全程 100%） |
| 2 | 改后 SHA256 前缀核对（12 文件） | **PASS** 全命中 |
| 3 | DB mode=ro 红线 + nontext asr | **PASS** |
| 4 | 冻结区零漂移（wechat×17/knowledge；boost 例外） | **PASS** |
| 5 | 探活只读重跑 overall=ok | **PASS** |
| 6 | git 状态干净（无 D 删除；ps1×2 在位） | **PASS** |

---

## 1. 全量 pytest（硬门槛）

```
2629 passed, 2 skipped, 110 warnings, 48 subtests passed in 433.68s (0:07:13)
```
- **跑完全程到 100%，0 failed**。G7c 2617 → G7d 首轮 2621 → 本轮 2629（+8，N4/断链/孤岛批次新测试）。
- 2 skipped = C 编译链路未接入（环境性，历轮一致）。
- **PASS（硬门槛达成）**

## 2. 改后 SHA256（实算前缀）

| 文件 | 实算前缀…后缀 | 期望前缀 | 结果 |
|---|---|---|---|
| services/affection_engine.py | `08A137C7…9EDC1A` | 08A1 | PASS |
| services/game_system.py | `C27A8884…237895` | C27A88 | PASS |
| app/background_scheduler.py | `E6A7C16D…4781FC0` | E6A7C1 | PASS（位于 app/ 非 services/） |
| services/analysis_orchestrator.py | `9EAF8821…92140A` | 9EAF8821 | PASS |
| services/llm_gateway.py | `64B78CCF…1FECE5` | 64B78CCF | PASS |
| services/hf_ssh_channel.py | `FF008DDA…E01D65` | FF008DDA | PASS |
| services/nontext_processing.py | `98DA71D4…A26566` | 98DA71D4 | PASS |
| services/persona_analyzer.py | `47DFBEE5…F99EEC` | 47DFBEE5 | PASS |
| services/portrait_service.py | `D49DDAAC…7F9EC7` | D49DDAAC | PASS |
| app/service_facade.py | `8A7704F1…1F47A5` | 8A7704F1 | PASS |
| services/boost_glide_planner.py | `70BAADFA…78F3A2` | 70BAADFA | PASS |
| services/free_model_router.py | `E8C83A3F…391215` | E8C83A3F | PASS |

- 12/12 前缀命中。`app/background_scheduler.py` 实际路径为 `app/`（任务清单写 services/，已据实定位核对）。

## 3. DB mode=ro 红线

| 项 | 实算 | 期望 | 结果 |
|---|---|---|---|
| integrity_check | ok | ok | PASS |
| chat_messages | 24,489 | 24,489（语音/画像不碰聊天行） | PASS |
| 蛋卷 0d3d74cd | 11,608 | 11,608 | PASS |
| 蛋卷 current_affection.total_score | 67.8 | 67.8 | PASS |
| loyalty | 28 | 28 | PASS |
| nontext_annotations 总数 | 139 | 80 + asr≈60 | PASS |
| nontext source='asr' | 60 | ~60 | PASS |
| nontext 孤儿引用 | 0 | 0 | PASS |
| asr 行内容抽查 | id1862「语音转写 [激动] 我受到了方便…」/ id1863「[激动] 我吃了几口烤豆面…」/ id1864「[平静] 讀定认有电…」 | label=语音转写[情绪]、text 为真实转写 | PASS |

- 语音回填只写 nontext_annotations、画像只写 person_photos（`assets/portraits/`），聊天行 24,489 与蛋卷 11,608 未动。

## 4. 冻结区

- `services/wechat_*.py` = 17，mtime 全部早于今日 11:30（无新改动）——**零漂移**。
- `knowledge/` 在位未碰。
- `services/boost_glide_planner.py` = 用户拍板解冻唯一例外（哈希见 §2）。
- `services/affection_engine_v4.py` 本轮经 `fix_…_v4_nontext_dims` 改动（git 显示 M，属预期拍板批次，非意外漂移）。
- **PASS**

## 5. 探活只读重跑（留痕 _g7d_final_probe.txt）

```
overall = ok   (ok=5 / degraded=2 / fail=0)
```
- 核心 ollama+sqlite 均 ok；l3_api_key / voice_deps degraded（非核心，自由回落）。
- **PASS**

## 6. git 状态干净性（F:\Git\cmd\git.exe）

- **无任何 `D`（deleted）跟踪条目**——.bak 删除（未跟踪/gitignored）零噪声。
- 跟踪 M 均为本轮拍板批次预期文件：affection_engine / game_system / app/background_scheduler / analysis_orchestrator / llm_gateway / free_model_router / boost_glide_planner / hf_ssh_channel / nontext_processing / persona_analyzer / portrait_service / service_facade / affection_engine_v4 / test_affection_r7_philosophy / workbuddy_fixed.md。
- **ps1×2 在位**：`scripts/cybergf_watchdog.ps1`、`scripts/morning_verify.ps1` 均 M（N3 scripts 批）。
- 未跟踪仅 `assets/portraits/`（新画像产物）+ work_logs 验收/fix 文档；无意外 `.bak/.db/.csv` 入暂存。
- **PASS**

---

## 结论

G7d 最终全量通过只读验收：**pytest 2629/2/0 跑完全程（硬门槛达成）、12 文件改后前缀全命中、DB 红线全命中（聊天行 24,489/蛋卷 11,608/total 67.8 未动；nontext 139=80+60 asr，孤儿 0）、wechat×17/knowledge 零漂移、探活 overall=ok、git 无 D 删除且 ps1×2 在位**。可 commit。无回归、无误改。

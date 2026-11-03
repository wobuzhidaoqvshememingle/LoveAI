# G7c 独立只读验收报告（acceptance_evidence_20261103_g7c.md）

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv `.venv\Scripts\python.exe`；主库 `data\loveai.db`（`mode=ro` 只读连接）
- 本轮范围：pet_launcher（桌宠探活绝对路径 powershell）、startup_probe（l3_api_key 移出核心集 + 自由回落）、test_startup_probe（新）、affection_engine（G7c 二期）、application.py（llm_gateway 接线）；desktop-pet package.json 未改
- 验收脚本：`work_logs\_g7c_verify.py`（输出 `_g7c_verify_out.txt`）；探活留痕 `work_logs\_g7c_verify_probe.txt`
- 约束：全程只读，mode=ro 连库、pytest 唯一执行命令、探活只读函数；未写 DB/代码、未跑 GUI

---

## 总览：全部 PASS

| # | 验收项 | 结果 |
|---|---|---|
| 1 | 全量 pytest | **PASS** 2617 passed / 2 skipped / 0 failed |
| 2 | 改后 SHA256 全串 MATCH（5 文件） | **PASS** |
| 3 | .bak 链（g7c） | **PASS** |
| 4 | DB mode=ro 红线 | **PASS**（蛋卷 total=67.8） |
| 5 | 冻结区前缀零漂移 + v4 三件套未碰 | **PASS** |
| 6 | 探活复核 overall=ok | **PASS** |
| 7 | 功能抽查（pet_launcher/probe/application 接线） | **PASS** |

---

## 1. 全量 pytest

```
2617 passed, 2 skipped, 110 warnings, 48 subtests passed in 417.08s (0:06:57)
```
- 2617 = G7b 基线 2598 + G7c 新增 19（任务预估 +13，实算 +19）；**0 failed**。
- 2 skipped = C 编译链路未接入（环境性，历轮一致）。
- **PASS**

## 2. 改后 SHA256（实算）

| 文件 | 实算 | 期望 | 结果 |
|---|---|---|---|
| app/pet_launcher.py | `C2ACA366…ABC47837`（全串=给值） | C2ACA366D79B…ABC47837 | **PASS（全串）** |
| services/startup_probe.py | `51109870…FFF67E2`（全串=给值） | 51109870EEB3…FFF67E2 | **PASS（全串）** |
| tests/test_startup_probe.py | `2E940C66…CF01EF3D`（全串=给值） | 2E940C6656FD…CF01EF3D | **PASS（全串）** |
| services/affection_engine.py | `BA89D2BA9F8DE0FDE2AC48CBF778782B8FAD0D7B5E99D95AA7A44055122AB459` | 前缀 BA89 / 后缀 2AB459 | **PASS** |
| app/application.py | `1E13181455081E501D4FFBA3A46E183608176AE04D51C455591D23C4C94E575F` | 前缀 1E13 / 后缀 4E575F | **PASS** |
| desktop-pet-electron/package.json | `CF61FB922F5EE5F9D79D6F8EA78A333EC4C8FE58A8F413B144F96ACFE6AF3C25` | 前缀 CF61FB92（未改） | **PASS** |

## 3. .bak 链（g7c）

| .bak | 实算前缀/后缀 | 期望 | 结果 |
|---|---|---|---|
| services/affection_engine.py.bak_20261103_g7c | F293…3C78C（=G7b 改后） | F293…3C78C | PASS |
| app/application.py.bak_20261103_g7c_link | 6CE2…F2DF2（=R1 基线） | 6CE2…F2DF2 | PASS |
| app/pet_launcher.py.bak_20261103_g7c_devpetalive | 在位 | 改前 | PASS |
| services/startup_probe.py.bak_20261103_g7c_l3freefallback | 在位 | 改前 | PASS |
| tests/test_startup_probe.py.bak_20261103_g7c_probecontract | 在位 | 改前 | PASS |
| desktop-pet-electron/package.json.bak_20261103_g7c_version310 | 在位（未改，备份留痕） | — | PASS |

- affection_engine .bak = G7b 改后值（F293…3C78C），证明 G7c 二期改前基线正确；application .bak = R1 值，链闭合。

## 4. DB mode=ro 红线

| 项 | 实算 | 期望 | 结果 |
|---|---|---|---|
| integrity_check | ok | ok | PASS |
| chat_messages | 24,489 | 24,489 | PASS |
| 蛋卷 0d3d74cd | 11,608 | 11,608 | PASS |
| 蛋卷 current_affection.total_score | **67.8** | 67.8（G7b recalc 后，本轮未动） | PASS |
| loyalty | 28 | 28 | PASS |

## 5. 冻结区 + v4 三件套

- 冻结前缀零漂移：dual_track=5C1651DB、models/database=5BA75580、financial_analyzer=0AA4B213、persona_analyzer=39E22C5B、ocr_franken=F62E2B2F、data_pool=AA2739A2、wechat_preview_panel=181AB525、chat_retention=CEBAB776、registry=1223F25E、scam_patterns=6E35D568 —— **全部 MATCH**。
- settings_dialog.py 当前=`3E5610D1`（=R7 G6b 终值，G7c 未再动；注：非 R1 的 530F3D4C，属 R7 已登记改动）。
- v4 三件套 mtime（均为早前 10:22–10:25，本轮无新写入）：affection_engine_v4.py=10:24、services/prompts=10:22、test_affection_engine_v4.py=10:25 —— **未碰确认**。
- **PASS**

## 6. 探活复核（只读 probe_all_services，留痕 _g7c_verify_probe.txt）

```
overall = ok   (ok=5 / degraded=2 / fail=0)
  ollama ok ; sqlite_db ok ; free_router_sources ok ; l1_onnx_model ok ; playwright ok
  l3_api_key degraded ; voice_deps degraded
```
- 核心集 `_CORE_ITEMS={ollama, sqlite_db}` 两项均 ok → overall=ok。
- l3_api_key=degraded（**不在核心集**，未配 key 不拖垮主链路）——符合 G7c 自由回落设计。
- **PASS**

## 7. 功能源码抽查

| 抽查 | 证据 | 结果 |
|---|---|---|
| pet_launcher._list_dev_electron_pids 存在 + 绝对路径 powershell.exe | `app/pet_launcher.py:194 def _list_dev_electron_pids`；:210-214 用 `System32/WindowsPowerShell/v1.0/powershell.exe` 绝对路径（注释：venv 子进程 PATH 可能不含 System32，裸 powershell 会 FileNotFoundError 误判桌宠未存活） | PASS |
| startup_probe l3_api_key 移出核心集 | `services/startup_probe.py:35 _CORE_ITEMS={"ollama","sqlite_db"}`；:32 注释「G7c：l3_api_key 移出核心集——L3 云端 key 是可选增强」；l3_api_key 仍探测（:95/101/104）但只 degraded 不 fail | PASS |
| application.py llm_gateway 注入 | `app/application.py:687 from services.llm_gateway import LLMGateway`；:716 `db, llm_gateway=self.services.get("llm")` 注入（任务估 :712，实算 :716，行号漂移，注入在位） | PASS |

---

## 结论

G7c 独立验证轮全部通过：**pytest 2617/2/0 全绿、5 文件改后哈希全串 MATCH、.bak 链闭合、生产蛋卷 total=67.8 未动、冻结前缀零漂移、v4 三件套未碰、探活 overall=ok（核心 ollama+sqlite 均 ok，l3 自由回落 degraded）、pet_launcher/probe/application 接线源码确认**。无回归、无误改。蛋卷红线（chat_messages=11,608）保持。

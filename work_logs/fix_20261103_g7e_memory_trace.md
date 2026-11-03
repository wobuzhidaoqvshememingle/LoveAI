# G7e-13 Part A 桌宠新功能四项（记忆溯源/复盘路由/三通道兜底/重复计算治理）

工程：`F:\LoveAI_Portable\LoveAI-v2`　日期：2026-11-03
约束遵守：冻结区 `knowledge\`、`wechat_*.py`×17 未碰；affection/emotion 未回归。

---

## A1. 三级记忆溯源链（source_ref）

**文件**：`services/memory_service.py`
**备份**：`.bak_20261103_g7e_13`
**改动**：
- `long_term_memory` 表 `ALTER TABLE ADD COLUMN source_ref TEXT DEFAULT 'unattributed'`（老库兼容）。
- `add_memory(..., source_ref: str = "")`：新写入带出处；无出处降级标 `unattributed`（不拒绝写入，但展示可识别弱溯源）。
- 新增 `provenance_rank(source_ref)`（L1 消息ID `msg:`=2 / URL=1 / unattributed=0）与 `l1_wins(a,b)`：L2/L3 推断与 L1 原始证据冲突时以 L1 为准。

验证命令：
```powershell
.\.venv\Scripts\python.exe work_logs\_g7e_13_verify.py
```
真实输出：
```
=== A1 source_ref 落库 ===
    msg:1001 | 男生报备行程=在意
    unattributed | 无出处的推断句
   provenance_rank msg:1001 = 2 ; url = 1 ; unattributed = 0
```
sqlite 自查（生产库）：
```powershell
.\.venv\Scripts\python.exe -c "import sqlite3;[print(r) for r in sqlite3.connect('data/loveai.db').execute(\"SELECT id,source,source_ref FROM long_term_memory WHERE source_ref IS NOT 'unattributed' ORDER BY id DESC LIMIT 5\")]"
```

## A2. 复盘错处→修复路径路由表

**文件**：`services/self_review_loop.py`
**改动**：`REPAIR_PATH` 映射（好感度算不准→算法层调权；画像空→采集提取链；模块没接线→接线链；语气话术差→prompt 层；记忆召回不到→召回/索引层）；每条错处报告追加「建议修复路径」人工可读行，**不自动执行**。

真实输出：
```
=== A2 修复路径 ===
    归因/心理类答不准 -> 算法层调权（affection/权重参数）
```
`work_logs/self_review_20261103.md` 二、补足计划段每条带 `建议修复路径：…（人工确认后执行，本步不自动改）`。

## A3. 问题解决补足闭环（三通道兜底）

**文件**：`services/web_search_service.py`
**改动**：`WebSearchService.search_with_fallback(query)`：①原词直连 ②换搜索词（去疑问词缩成关键词）③本地 KB+关键词降级；逐一尝试落原因，三通道全失败才输出「三通道均未通」，绝不伪造。

真实输出（搜索器抛 network down）：
```
=== A3 三通道尝试 ===
   ok= False msg= 三通道均未通（原词/换词/本地降级），外网与本地均无可用资料，不伪造
   通道: {'channel': 'original_query', 'ok': False, 'reason': 'RuntimeError:network down'}
   通道: {'channel': 'rewrite_keyword', 'ok': False, 'reason': 'RuntimeError:network down', 'alt': '恋爱中男生报备说明'}
   通道: {'channel': 'local_degrade', 'ok': False, 'n': 0}
```

## A4. PTC 重复计算治理（persona TTL 缓存）

**文件**：`services/analysis_orchestrator.py`
**识别**：每条消息 `orchestrate()` 都重查 `persons` 表取 `soul_path`（persona 会话内基本不变）。
**优化**：`_load_persona_from_db` 加 60s TTL 缓存（`self._persona_cache`，按 person_id，TTL 过期或 clear 即失效）。

真实输出：
```
=== A4 TTL 缓存 ===
   两次结果相同: True 结果: {'_source': 'db', 'soul_path': 'soul/蛋卷.json'} 缓存存在: True
```

---

## 备份 / SHA256

| 文件 | 备份 | 改前 | 改后 |
|---|---|---|---|
| services/memory_service.py | `.bak_20261103_g7e_13` | `745D7BEC…` | `198FCA639AB30E05B9CF3B377E36F6BB00B2AA2CCDA9BAD574136DE4A68350FA` |
| services/self_review_loop.py | `.bak_20261103_g7e_13` | `0839789B…` | `0E7A1BC2E0C90A890D95CC5CCACDD7A2240D6C50155730BD257F47466462CA3B` |
| services/web_search_service.py | `.bak_20261103_g7e_13` | `1ACDEE59…` | `079268A30491BA06FB726866E2B7D00EB05A7681707AA630C0ADE57DDA8FB641` |
| services/analysis_orchestrator.py | `.bak_20261103_g7e_13`（本次 A4） | — | `6CD0A4B9F7F543D6E9C9906291B39F53F897E533479CEEAFA31FA13320B84214` |

**回归测试**：`pytest test_analysis_orchestrator test_commitment_model_integration test_dangerous_effects_combinations test_residual_prediction_refine test_memory_service` → **100 passed in 5.37s**。`py_compile` 四文件通过。

本 fix log：`work_logs/fix_20261103_g7e_memory_trace.md`。

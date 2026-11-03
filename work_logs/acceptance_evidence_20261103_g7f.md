# G7f 最终验收报告（acceptance_evidence_20261103_g7f.md）

- 日期：2026-11-03
- 工程：`F:\LoveAI_Portable\LoveAI-v2`；venv `.venv\Scripts\python.exe`（3.14.7）
- 范围：G7f 改动（affection_engine 双层婚姻模型+双向状态机+recalc 防回退 / web_search_service Bing CN / service_facade get_affection_v4 / main_window v4 顶栏后台线程 / nontext_processing 语音 enrich / memory_service·analysis_orchestrator·self_review_loop G7e-13 Part A）
- 约束：pytest 唯一执行命令；密钥扫描只读；fix md 只读

---

## 总览：全部 PASS

| # | 验收项 | 结果 |
|---|---|---|
| 1 | 全量 pytest | **PASS** 2629 passed / 2 skipped / 0 failed（872s） |
| 2 | 工作树密钥扫描 | **PASS** CLEAN（606 行文本 diff 无命中） |
| 3 | fix md 证据完整性（5 份在档） | **PASS** 4 份全要素 + 1 份零成功勘察档（如实标注） |

---

## 1. 全量 pytest

```
2629 passed, 2 skipped, 110 warnings, 48 subtests passed in 872.38s (0:14:32)
PYTEST_EXIT=0
```
- **0 failed / 0 error**，跑完 100%。G7e 收口基线 2629/2/0 → G7f 维持 2629/2/0（G7f 新增/替换 affection 测试后总数持平，无回归）。
- 2 skipped = C 编译链路未接入（环境性，历轮一致）。
- **PASS**

## 2. 密钥扫描（工作树文本 diff，只读）

- 范围：`git diff --unified=0` 排除 `*.bak*` / `*.db` / `data/*` / `*.json` / `*.csv` / `*.log`，共 **606 行文本 diff**。
- 正则：`sk-or-` / `sk-ant-` / `sk-[A-Za-z0-9]{20,}` / `-----BEGIN` / `api_key=…(≥16)` / 手机号 `1[3-9]\d{9}` / 身份证 `\d{17}[\dXx]`。
- 结果：**SECRET_SCAN=CLEAN**，无真密钥、无 BEGIN 私钥、无手机号/身份证明文入 diff。
- **PASS**

## 3. fix md 证据完整性逐项

> 任务清单列 6 份（recalc/search/image_ocr/marriage_status/gui_block/gui）；目录实存 **5 份**——`gui` 无独立文件（v4 顶栏接线属 G7e service_facade，GUI 阻塞修复已并入 `fix_20261103_g7f_gui_block.md`）。

| fix md | 复跑命令 | 真实输出 | SHA256 | 备份路径 | 结论 |
|---|---|---|---|---|---|
| g7f_recalc.md | ✅ rollback powershell + SQL | ✅ §2/§3 表+SQL 结果 | ✅ DB pre/post | ✅ `data\loveai.db.bak_20261103_g7f_recalc` | **✅** |
| g7f_search.md | ✅ `_g7f_e2e.py` | ✅ bing_cn 8 条真实结果 | ✅ pre/post | ✅ `web_search_service.py.bak_…g7f_search` | **✅** |
| g7f_image_ocr.md | ⚠️ 勘察命令内联 | ✅ blob 扫描实况 | ❌ N/A | ❌ N/A | **⚠️ 零成功勘察档**（如实载明：聊天图片无 DB blob、hardlink 索引不覆盖蛋卷、V2 AES key 不可得；本轮**未改源码**故无 SHA/备份，非缺失） |
| g7f_marriage_status.md | ✅ get_display 调用 | ✅ 双层+双向状态机 JSON 输出 | ✅ affection_engine pre/post（含 bidir 改后 `D53A3C99…`） | ✅ `.bak_g7f_status` + `.bak_g7f_bidir` | **✅** |
| g7f_gui_block.md | ✅ `python main.py` + gui_stderr 日志 | ✅ 时间戳（18.5s 秒开）+ 截图引用 | ✅ main_window pre/post | ✅ `main_window.py.bak_…g7f_gui_block` | **✅** |

- 4 份全要素 ✅；image_ocr 为诚实「卡 V2 key、0 成功」勘察档，证据要素因零源码改动而 N/A，已如实标注，非伪造缺失。
- **PASS（含 1 份如实标注的勘察档）**

---

## 备注（生产口径，依 marriage_status §A 硬证据）

- G7f-1 recalc 真写生产：`affection_events id=91 recalc 67.8→67.9`；其后 live decay 任务 `id=119 沉默20天 67.9→67.8`。故生产现值 67.8 为引擎运行时漂移，非 recalc 失败，无需重跑。
- 蛋卷双层模型锚定 `relationship_status='已婚'`，`get_display` = 已婚·平稳日常期（67.8）；recalc UPDATE 只列 `relationship_stage`，不刷人工锚点。

## 结论

G7f 通过验收：**pytest 2629/2/0 跑完全程、密钥扫描 CLEAN、5 份 fix md 中 4 份证据全要素、1 份为零成功勘察档如实标注**。生产 DB 未在本轮验收中写入（recalc/婚姻锚定为修复方执行，红线聊天行 24,489/蛋卷 11,608 未动）。

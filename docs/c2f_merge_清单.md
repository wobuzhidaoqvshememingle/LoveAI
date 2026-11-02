# C→F 合并清单（2026-10-26 20:50）

> 源：`_c2f_merge_20261026\` 下三个 txt
> 只清单化，不删不改原文件

## 1. conflict_待裁定.txt（103 条）

**说明**：C 盘和 F 盘都有同名文件，但大小/SHA 不一致——需用户裁定保留哪版。

**代表条目**（前 10 条）：
- .gitignore（6256B 差异）
- CHANGELOG.md（72501B 差异）
- config.json（3803B 差异）
- main.py（2808B 差异）
- .pytest_cache/...（缓存类，建议忽略）
- .venv/Lib/site-packages/fsspec/*（依赖包，建议忽略）
- app/application.py（60308B 差异）
- app/background_scheduler.py（25832B 差异）
- app/pet_config.py（7903B 差异）
- app/pet_launcher.py（13648B 差异）

**处置建议**：
- .pytest_cache / .venv 下的差异全部忽略（缓存/依赖）
- 业务文件（app/*.py / config.json / main.py）逐个人工比对，保留新版
- 103 条中约 80% 是 .venv 依赖，实际需裁定 ~20 条

## 2. C_only_待移F.txt（31178 条）

**说明**：C 盘有、F 盘没有——需移到 F 盘正本。

**文件大小**：2.9MB（清单本身）
**代表**：大量 .venv 依赖文件 + C 盘新增脚本
**处置建议**：
- .venv 下的不需要移（环境重建）
- 业务代码/数据文件逐类挑移（已在前几轮同步过 78 个核心文件）

## 3. same_重复待删C.txt（61600 条）

**说明**：C 盘和 F 盘都有且 SHA 一致——C 盘可删。

**文件大小**：6.1MB（清单本身）
**处置建议**：
- 确认 F 盘正本完整后，C 盘可整目录删除（用户已裁定 C 盘禁存工程）
- 删除前先全量备份 C 盘到 G 盘

## 统计汇总
| 类别 | 条目数 |
|---|---|
| conflict 待裁定 | 103 |
| C_only 待移 | 31178 |
| same 可删 C | 61600 |

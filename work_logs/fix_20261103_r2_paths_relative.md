# F-R2-12 soul_path/personality_path 绝对路径修复（2026-11-03，Act 已完成）

> 本文覆写 F 代理「仅勘察未修改」的初版报告，记录实际执行。
> 所有权：`app/service_facade.py`、`app/widgets/main_window.py`（仅 :1747 读取点一处）、
> `data/loveai.db` 蛋卷行迁移。`llm_gateway.py`/冻结区未碰；未跑 GUI、未跑全量 pytest。

## 问题
DB `persons.soul_path` 写死绝对路径 `F:\LoveAI_Portable\LoveAI-v2\data\persons\0d3d74cd\SOUL.md`，
目录迁移/换盘符/打包后失效。读取点直接 `os.path.exists(abs)/open(abs)`，不走 runtime_paths。

## 修复方案（三处同步上线，缺一不可）
**相对根选择（重要取舍）**：SOUL 文件落在 `runtime_paths.writable_data_dir()/persons/<pid>/`（可写目录）。
相对路径**以 `writable_data_dir()` 为根**，而**不是** `runtime_paths.resolve()`（后者相对 app_root）。
原因：冻结便携态 `app_root()=_MEIPASS`（只读 `_internal`），可写 data 在 `install_dir\data` 或
`%LOCALAPPDATA%\LoveAI`；若存 `data\persons\...` 再按 app_root 解析，冻结态会指向只读 _internal 而找不到文件。
因此写入点存 `persons\<pid>\SOUL.md`，读取点 `os.path.join(writable_data_dir(), rel)` 解析回绝对。

1. **写入点** `app/service_facade.py`（update_person_profile 内）：
   仍写文件到绝对路径，但 DB 改存相对值 `os.path.join("persons", pid, "SOUL.md")`。
2. **读取点1** `app/service_facade.py`（原 :1450-1455）：
   读到的 soul_path 若非绝对，先 `os.path.join(_rp.writable_data_dir(), rel)` 解析回绝对再 exists/open；
   绝对路径原样保留（兼容旧数据）。
3. **读取点2** `app/widgets/main_window.py:1746-1752`：同上解析（try/except 包裹导入）。

> 排查：`analysis_orchestrator.py:1201` 只透传 soul_path 字符串、`service_facade.py:6502` 只拼进文本，
> 均不 open；`digital_twin.py` 自己用 person_dir 拼路径不读 DB。迁移不影响这几处。

## DB 迁移（短事务 BEGIN IMMEDIATE + busy_timeout=5000）
蛋卷（id=0d3d74cd）两列剥除 `<writable_data_dir()>\` 前缀：
| 列 | 迁移前 | 迁移后 |
|---|---|---|
| soul_path | `F:\LoveAI_Portable\LoveAI-v2\data\persons\0d3d74cd\SOUL.md` | `persons\0d3d74cd\SOUL.md` |
| personality_path | `F:\LoveAI_Portable\LoveAI-v2\data\persons\0d3d74cd\personality.json` | `persons\0d3d74cd\personality.json` |

（personality_path 无运行时代码写非 NULL，系蛋卷历史遗留；本次一并迁移为相对，避免残留硬编码 F:\。）
迁移脚本：`work_logs/_migrate_paths_r2.py`。

## 备份与 SHA256
- DB：迁移前基线 `loveai.db` = `79A5FBF78B6438C3E4628D05C674CF039F9732C51F572B744C50B000D201EC04`
  （与 F 代理记录一致）。备份 `data\loveai.db.bak_20261103_r2_paths`（sqlite backup API 一致性快照）。
  迁移后 `loveai.db` = `EB9D0D7E21F9BF075A17A76EA0852F176CCCB1CD5BB18A92B17687EF1E0BB005`。
- `app/service_facade.py`：before（F-R2 后）`8DDE776F73A15B3EF364BCC432EA27BFC5FA6B59E3482EFD62AE583908367597`
  → after `453E6D00784668B5701514B33AECBAB27BAB794E9277450B8C196FA2AFAA0124`；
  备份 `app\service_facade.py.bak_20261103_r2_paths`。
- `app/widgets/main_window.py`：before `A90ECF504338671BB7336DB4CC3F6816413F3B98B92560257A55996B09C6060A`
  → after `5D75CC769BADAE63E7A15CCC10176D13B3E0627E72CA00486FDC8AC31D755D5A`；
  备份 `app\widgets\main_window.py.bak_20261103_r2_paths`。

## 验证输出（`work_logs/_verify_paths_r2.py`）
```
DB soul_path        = 'persons\\0d3d74cd\\SOUL.md'
DB personality_path = 'persons\\0d3d74cd\\personality.json'
resolved soul abs = F:\LoveAI_Portable\LoveAI-v2\data\persons\0d3d74cd\SOUL.md
soul exists: True | pers exists: True
SOUL.md opened OK, len = 1315 | head: # 蛋卷 - 人物灵魂档案
write-point relative = 'persons\\0d3d74cd\\SOUL.md' | matches DB: True
VERDICT: PASS
```
- `py_compile app/service_facade.py app/widgets/main_window.py` → OK。
- SELECT 确认蛋卷两列已为相对路径；读取解析回绝对后 exists=True、open 成功（内容正确）。

## 取舍说明
- 相对根取 `writable_data_dir()` 而非 `runtime_paths.resolve()`（后者相对只读资源根 app_root），
  因为 SOUL 文件是可写产物，冻结态落在 install_dir/data 或 LOCALAPPDATA，不在 _internal。
- 旧绝对路径数据仍兼容：读取点 `os.path.isabs` 判断为真则原样使用，不会误拼。
- 辅助脚本：`work_logs/_migrate_paths_r2.py`、`_verify_paths_r2.py`、`_backup_db_r2_paths.py`、`_probe_paths.py`。

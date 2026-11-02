# fix_20261103_r3_sidecard_unify — R3 补项 #4 persona_extraction 双文件并存统一

- 日期：2026-11-03
- 范围：`data/persons/<pid>/persona_extraction.json`（旧快照，occupation/birthday=null，500 条口径）与 `persona_extraction_full.json`（新快照，有值，11,608 全量口径）并存；担心运行时代码读旧文件拿到 null 画像。
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`

## 1. 读侧清单（grep 全仓，排除 .venv / data / dist / build / __pycache__ / backups / _archived_baks）

| 文件:行 | 读/写 | 目标文件 | 用途 |
|---|---|---|---|
| `services/chat_importer.py:756` | 写（"w"） | persona_extraction.json | 导入后画像快照写出（`_run_post_import_persona`）——**写点，非读点** |
| `services/chat_importer.py:695` | 内存 dict | — | `import_file()` 返回值 key `"persona_extraction"` |
| `app/widgets/settings_dialog.py:970` | 内存 dict | — | `result.get("persona_extraction")` 导入完成弹窗摘要，**非磁盘读** |
| `_rerun_persona_full.py:69` | 写（"w"） | persona_extraction_full.json | 一次性重跑脚本写全量快照——**写点** |
| `_run_persona_extraction.py:89` | print | — | 仅打印标题，无 I/O |
| `work_logs/_verify_final.py:7` | 读 | persona_extraction_full.json | work_logs 验收脚本，**非运行时** |

补充确认：
- 侧卡 UI / 运行时画像读取的是 **`persona_profile.json`**（`app/service_facade.py:3564`；`services/digital_twin.py:182-184`；`services/persona_analyzer.py:2120`；`services/strategy_advisor.py:1519`；`services/suspicion_chain.py:760`），从不读 `persona_extraction*.json`。
- glob/listdir 扫描 `data/persons/` 目录后再挑 `persona_*` 文件的读点：**0 个**。

**结论：运行时代码无人读旧文件 `persona_extraction.json`。**

## 2. 受影响目录（data/persons 共 516 个 person 目录）

- 含旧 `persona_extraction.json`：**3 个** = `0d3d74cd`（蛋卷）、`e2e_p03_alice`、`e2e_p03_bob`
- 含 `persona_extraction_full.json`：**1 个** = `0d3d74cd`
- **双文件并存：仅 1 个 = `0d3d74cd`**
- old-only：`e2e_p03_alice`（1297 B）、`e2e_p03_bob`（1275 B）——e2e 测试产物，无 full 对照、无"并存 null 画像"风险、导入时会重生成，**本次不动**。

## 3. 判定与处置方式

铁律分支判定：**无人读旧文件（仅遗留产物）→ 不动代码；旧文件备份后归档删除。**

采用原子改名归档（备份与删除一步完成，可逆）：

```
data/persons/0d3d74cd/persona_extraction.json
  → data/persons/0d3d74cd/persona_extraction.json.bak_20261103_r3_sidecard
```

- 代码改动：**0 处** → 无代码级 `.bak_20261103_r3_sidecard`，无需 `py_compile`（未改代码）。
- 写侧 `chat_importer.py:756` **保留不动**：e2e 断言导入后写出 `persona_extraction.json`（见 `fix_20261103_r1_gui_import.md:89`）；且 R2 已修 `all_messages=` 传参，今后即使重生成也是**有值**快照；又无人读，无 null 画像风险。

## 4. SHA256

- 旧快照（改名前 = 改名后，内容逐字节未动）：
  - `persona_extraction.json` → `.bak_20261103_r3_sidecard`
  - **SHA256 = `b15c62e06276fb982cd3bd9aee93882dd10aed769fb216cb50c4e0b4589305d3`**（1461 B）
- full（保留不动）：
  - `persona_extraction_full.json`
  - **SHA256 = `fd1b114a6af540060f2131b542e40e2125b4b633a8104f771273ff1e4491d18c`**（1899 B）

## 5. 处置前旧文件内容摘要（存档备查）

`persona_extraction.json.bak_20261103_r3_sidecard`：
- `person_id=0d3d74cd`，`msg_count=500`（旧 500 条口径）
- top_keys: `person_id, msg_count, received_count, six_layer, family, occupation_birthday`
- `occupation_birthday`: `occupation=None`、`birthday=None`、`user_birthday=None` —— 即担心的 null 画像旧快照。

## 6. 验证输出

- 改名后实测：`old_exists=False`，`bak_exists=True`；`.bak` 的 SHA256 = `b15c62e0…` 与改名前逐字节一致（内容未动）。
- full 仍在：`persona_extraction_full.json exists=True`。
- full 字段验证：`total_messages=11608`；`occupation='学生（专升本在读）'`；`birthday='10月（具体日期未提及）'`；`user_birthday='10月5号'` —— **均有值** ✅
- 读侧残留终扫：`open(…persona_extraction…)` 匹配仅剩 `_rerun_persona_full.py:69` 以 "w" 写 full；字符串 `"persona_extraction.json"` 仅剩 `services/chat_importer.py:756` 写点 —— **无任何读引用残留** ✅
- 蛋卷 11,608 条消息数据（DB / full）未删未动 ✅

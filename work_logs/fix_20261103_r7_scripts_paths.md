# R7 组 G4 — Item 1：scripts 硬编码路径统一修复日志

- 日期：2026-11-03
- 范围：`LoveAI-v2\scripts\` 下把写死的 `Path(r"F:\LoveAI_Portable\LoveAI-v2\...")` 改成 `Path(__file__).resolve().parents[1]` 推导（与 R4-9 loveai_gpt 同口径）。
- 锚点推导：脚本位于 `LoveAI-v2\scripts\x.py`，`__file__.resolve().parents[1]` = `LoveAI-v2`（工程根），与原写死的 `F:\LoveAI_Portable\LoveAI-v2` 完全等价。
- 约束遵守：只改 scripts 路径；`oneoff\` 目录直接归档**未碰**；冻结区（.venv / vendor / node_modules）**未碰**；每个文件先备份 `.bak_20261103_r7_scripts` + 记录原始 SHA256。

## 一、改动文件清单（10 个，全部 Python）

| # | 文件（scripts\） | 原硬编码 | 改法 | 备份文件（.bak_20261103_r7_scripts） |
|---|---|---|---|---|
| 1 | `_free_pool_snapshot.py` | `ROOT = r"F:\LoveAI_Portable\LoveAI-v2"` | `ROOT = str(Path(__file__).resolve().parents[1])`（新增 `from pathlib import Path`） | 同名 + `.bak_20261103_r7_scripts` |
| 2 | `_inspect_state_db.py` | `DB = r"...\data\free_router\router_state.db"` | `DB = str(Path(__file__).resolve().parents[1] / "data" / "free_router" / "router_state.db")`（新增 Path import） | 同名 + `.bak_20261103_r7_scripts` |
| 3 | `_wire_openrouter.py` | `CFG = r"...\config.json"` | `CFG = str(Path(__file__).resolve().parents[1] / "config.json")`（新增 Path import） | 同名 + `.bak_20261103_r7_scripts` |
| 4 | `check_c1c18_status.py` | `PROJ = Path(r"...\LoveAI-v2")` | `PROJ = Path(__file__).resolve().parents[1]`（已有 Path import） | 同名 + `.bak_20261103_r7_scripts` |
| 5 | `clean_training_data.py` | `PROJ = Path(r"...\LoveAI-v2")` | `PROJ = Path(__file__).resolve().parents[1]`（已有 Path import） | 同名 + `.bak_20261103_r7_scripts` |
| 6 | `cybergf_sd_batch_gen.py` | BASE_IMG/OUT_DIR 在 LoveAI-v2 下；COMFY_INPUT/OUTPUT_DIR 在 `F:\LoveAI_Portable\ComfyUI` | `PROJ = Path(__file__).resolve().parents[1]`；LoveAI-v2 内路径用 `PROJ / ...`；ComfyUI 与 LoveAI-v2 同级，用 `PROJ.parent / "ComfyUI" / "input|output"`（新增 Path import） | 同名 + `.bak_20261103_r7_scripts` |
| 7 | `migrate_xml_garbage_20261102.py` | `DB = r"...\data\loveai.db"` | `DB = str(Path(__file__).resolve().parents[1] / "data" / "loveai.db")`（新增 Path import） | 同名 + `.bak_20261103_r7_scripts` |
| 8 | `smoke_five_modules.py` | `DATA` / `SMOKE_DIR` 写死 LoveAI-v2\data | `PROJ = Path(__file__).resolve().parents[1]`；`DATA = PROJ/"data"/"training"/"all_training_cleaned.jsonl"`；`SMOKE_DIR = PROJ/"data"`（已有 Path import；第 11 行本就用 `parent.parent` 推导，未动） | 同名 + `.bak_20261103_r7_scripts` |
| 9 | `verify_night_shift.py` | `PROJ = Path(r"...\LoveAI-v2")` | `PROJ = Path(__file__).resolve().parents[1]`（已有 Path import） | 同名 + `.bak_20261103_r7_scripts` |
| 10 | `write_bugfix_report.py` | `PROJ = Path(r"...\LoveAI-v2")` | `PROJ = Path(__file__).resolve().parents[1]`（已有 Path import） | 同名 + `.bak_20261103_r7_scripts` |

> 说明：第 6 项 ComfyUI 不在 LoveAI-v2 内而在其父目录（LoveAI_Portable）下，故用 `PROJ.parent / "ComfyUI"` 推导，仍是从脚本位置推导、不再写死盘符，语义与原路径一致。

## 二、SHA256 证据（改动前 / 改动后）

| 文件 | 改动前 SHA256 | 改动后 SHA256 |
|---|---|---|
| `_free_pool_snapshot.py` | `FD449DB6437617451C902CE9E2DD8E4745B6B64F51E83A2F4E1B59C2A3D6184F` | `34FC37CF0111CB8E77DA740426A08C4D53393F1DCAD96C1EA56409DF91CF0600` |
| `_inspect_state_db.py` | `D5A284BA20FFE3256EC02A5BA485CF8055AF83ACA65791DEBE749571F64C3AAE` | `437AFF603A00B906154E505EFC105936037030C3E50F0EC3BDBCF999A1E58E45` |
| `_wire_openrouter.py` | `54CA6BDAFE61B7F01A85CCA1C1D909AA8B57982AE311A5CA2276590C218EF5FF` | `E128C560B825E41DAC9F5A0BA64D9B6601D3169EA41E95C3599E9CA185014D9B` |
| `check_c1c18_status.py` | `1A33C7410E8AE228CE3AF2C6FF3934FE262A554D380816B448BAA23D1AE4B826` | `69F4B2C53E3EF2F8108928D64E0A51138F9BAEEB25D76CA2CA551FC19DBD3B02` |
| `clean_training_data.py` | `40707BDFD6253E2752727233305C49954F6C5A36F4584B999DED43F84CFEA5D1` | `50C44CA9A9C75174E78EB734718BF5EE99582B029690217914C23BFA6C387803` |
| `cybergf_sd_batch_gen.py` | `7EBC4CBC5EC796A47C0A9059EBE717D09CCA43EFEF09D10F678C7521BB3D9271` | `9DC7BE189710E658FEC2FF83022F0C4A97802EE873F58EBD02278ADCB59D8FBF` |
| `migrate_xml_garbage_20261102.py` | `36478D980980702B9F810159D8A98BB089540D2ACB4280E2E571ACFBA788C144` | `319A1192B9D1F629F3143F341419D1B89C97569F1CEAD8EAB9B46E1DFE6287A8` |
| `smoke_five_modules.py` | `5A609D22027EB8366B370073F5AF919B6863C8941944B4E4DFB64D7346EAF2E5` | `CD1723C0720753550E549F7059F068812EB51C0E3EE8B86DADA5AADEF06E85CF` |
| `verify_night_shift.py` | `461B666BBF44062B0C3943FAFFFF264F93420B67D7D846E218D29896D00F027A` | `55620567F9744B75D01FC07D278F0210E5FC6A0586224FCA022EA81D7231239D` |
| `write_bugfix_report.py` | `4D97D1F626EE28A989225D34D4A526C6ADB8A0300C6060E0B7E996BD4218F817` | `26A89C092DFDCE53322FB78DEDA186CB9C60C9B309C0A60B2E737FC837A2B55F` |

## 三、验证证据

1. **改后复 grep**：`scripts\*.py` 内已无 `F:\` / `LoveAI_Portable` 写死路径（仅剩 cybergf 第 19 行的注释说明，以及 `oneoff\` 目录——后者按要求归档未动）。
2. **py_compile 全量验证**（Python 3.13.16）：10/10 全部通过，`PASS=10 FAIL=0`。
   - OK `_free_pool_snapshot.py` / `_inspect_state_db.py` / `_wire_openrouter.py` / `check_c1c18_status.py` / `clean_training_data.py` / `cybergf_sd_batch_gen.py` / `migrate_xml_garbage_20261102.py` / `smoke_five_modules.py` / `verify_night_shift.py` / `write_bugfix_report.py`
3. **锚点解析核对**：用脚本位置模拟 `Path(__file__).resolve().parents[1]` 实跑 = `F:\LoveAI_Portable\LoveAI-v2`，与原写死路径逐字符相等（MATCH=True）。
4. **派生目标存在性核对**：config.json、data\loveai.db、data\free_router\router_state.db、data\training\all_training_cleaned.jsonl、cybergf 基准图、ComfyUI\input、ComfyUI\output —— 7 个派生路径全部 `exists=True`。

## 四、本次未改（已勘察并说明，请上级知悉）

| 文件 | 原因 |
|---|---|
| `scripts\oneoff\_test_engine.py`、`scripts\oneoff\_test_sched.py` | `oneoff\` 为归档目录，按用户死命令**直接归档不改**。 |
| `scripts\cybergf_watchdog.ps1`、`scripts\morning_verify.ps1` | PowerShell 脚本，仍含 `F:\LoveAI_Portable\...` 写死路径；本次统一口径是 Python `Path(__file__)` 且验证手段为 `py_compile`（不适用 .ps1）。建议后续单开任务用 `$PSScriptRoot` 锚点处理，本轮未改以免越界。 |
| `scripts\collect_payload.py`（第 70 行 `r"E:\LoveAI_build\portable_models\models"`） | 这是构建机 `E:\` 路径，且已用 `os.environ.get("LOVEAI_PORTABLE_STORE", ...)` 做环境变量覆盖，非运行时 `F:\LoveAI_Portable` 路径，不在本次统一范围。 |

## 五、结论

- 10 个 scripts Python 脚本的写死盘符路径已全部改为 `__file__` 相对推导，等价、可移植。
- 10 个原始文件均已备份为 `.bak_20261103_r7_scripts`，改动前后 SHA256 见上表。
- py_compile 10/10 通过；锚点与派生目标存在性已实跑核对。

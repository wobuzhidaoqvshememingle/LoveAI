# G7d-N3 scripts 域硬编码路径补漏修复日志

- 日期：2026-11-03
- 工程：`F:\LoveAI_Portable\LoveAI-v2`
- 范围：`scripts\` 下所有 `.py/.ps1/.bat`（含子目录，**排除 `oneoff\`**）中的 `F:\LoveAI_Portable` / `F:/LoveAI_Portable` 硬编码。
- 口径：Python 用 `Path(__file__).resolve().parents[1]`；PowerShell 用 `$PSScriptRoot` 相对推导。`oneoff\` 归档不动；冻结区/v4 不碰。

## 一、重扫结果（残留数）

R7 G4 已统一 10 个 `.py`。本轮**全量重扫**（`.py/.ps1/.bat`，递归，排除 `oneoff\`）发现残留 **2 个文件 / 5 处**，均为 PowerShell（G4 当时因验证手段为 py_compile 未触及）：

| 文件 | 行 | 原硬编码 |
|---|---|---|
| `cybergf_watchdog.ps1` | 2 | `$python = "F:\LoveAI_Portable\ComfyUI\venv\Scripts\python.exe"` |
| `cybergf_watchdog.ps1` | 3 | `$script = "F:\LoveAI_Portable\LoveAI-v2\scripts\cybergf_sd_batch_gen.py"` |
| `cybergf_watchdog.ps1` | 4 | `$logDir = "F:\LoveAI_Portable\LoveAI-v2\scripts\logs"` |
| `cybergf_watchdog.ps1` | 37 | `-WorkingDirectory "F:\LoveAI_Portable\ComfyUI"` |
| `morning_verify.ps1` | 7 | `$proj = "F:\LoveAI_Portable\LoveAI-v2"` |

> `.py` / `.bat` 重扫残留 = 0（G4 的 10 个 `.py` 已干净）。

## 二、改法（PowerShell `$PSScriptRoot` 推导）

`$PSScriptRoot` = `...\LoveAI-v2\scripts`；`Split-Path $PSScriptRoot -Parent` = `...\LoveAI-v2`（工程根）；再 `-Parent` = `...\LoveAI_Portable`（便携根）。

### cybergf_watchdog.ps1（原 2-4 行 → 新 2-7 行；37 行 WorkingDirectory）
```powershell
# 从脚本位置推导，不再写死盘符（与 R7 路径统一同口径）
$proj = Split-Path $PSScriptRoot -Parent          # LoveAI-v2（scripts 的上一级）
$portable = Split-Path $proj -Parent              # LoveAI_Portable（LoveAI-v2 的上一级）
$python = Join-Path $portable "ComfyUI\venv\Scripts\python.exe"
$script = Join-Path $PSScriptRoot "cybergf_sd_batch_gen.py"
$logDir = Join-Path $PSScriptRoot "logs"
```
```powershell
Start-Process ... -WorkingDirectory (Join-Path $portable "ComfyUI") ...
```

### morning_verify.ps1（原 7 行）
```powershell
$proj = Split-Path $PSScriptRoot -Parent   # scripts\ 的上一级 = LoveAI-v2（不再写死盘符）
```

## 三、备份 + SHA256（改前 / 改后）

| 文件 | 备份（.bak_20261103_g7d） | 改前 SHA256 | 改后 SHA256 |
|---|---|---|---|
| `cybergf_watchdog.ps1` | `cybergf_watchdog.ps1.bak_20261103_g7d` | `4D0C2DADB89E9DB312F30ECC22587211F63DF8364744B231828E9EC145CB9AE8` | `93D1132E4E7EB79AF5CE8635BDAD9CF7D426A69DF986F1E08A3D5C6C9CD8A4CB` |
| `morning_verify.ps1` | `morning_verify.ps1.bak_20261103_g7d` | `951E91A7BA31DC1038E998CC2A72FC2D32CDE70265983809052EA9567636FC5C` | `73DA01E0E2B95E042ABF4A647463A9F89F6226F0C1D7C8068ADF2C85F8191798` |

## 四、验证证据

1. **改后复扫**：`scripts\` 全量 `.py/.ps1/.bat`（排除 `oneoff\`、排除 `.bak`）已无 `F:\LoveAI_Portable` / `F:/LoveAI_Portable` → **NONE - clean**。
2. **PowerShell 语法解析**（`[Language.Parser]::ParseFile`）：`cybergf_watchdog.ps1` **PARSE OK**；`morning_verify.ps1` **PARSE OK**。
3. **派生路径实跑核对**（以 `$PSScriptRoot=F:\LoveAI_Portable\LoveAI-v2\scripts` 模拟）：
   - proj = `F:\LoveAI_Portable\LoveAI-v2`（exists True）
   - portable = `F:\LoveAI_Portable`（exists True）
   - python = `...\ComfyUI\venv\Scripts\python.exe`（exists True）
   - script = `...\scripts\cybergf_sd_batch_gen.py`（exists True）
   - logDir = `...\scripts\logs`（exists True）

## 五、未碰（说明）

- `scripts\oneoff\`：归档目录，按要求不动。
- `scripts\collect_payload.py` 第 70 行：`E:\LoveAI_build\...` 构建机路径且已 `os.environ.get("LOVEAI_PORTABLE_STORE", ...)` 覆盖，非 `F:\LoveAI_Portable` 运行时路径，不在本次范围。
- 冻结区 / v4 已提交文件未碰。

## 六、结论

- 本轮补漏修复 **2 个 PowerShell 脚本 / 5 处**硬编码路径，全部改为 `$PSScriptRoot` 相对推导。
- 至此 `scripts\`（排除 `oneoff\`）已具备「无 `F:\LoveAI_Portable` 写死路径」状态。
- 2 个文件均已备份 `.bak_20261103_g7d`，改前/改后 SHA256 见上表；语法解析通过、派生路径实跑存在。

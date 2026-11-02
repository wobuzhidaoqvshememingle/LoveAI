<#
  文件名：_copy_to_usb.ps1
  用途 ：把 LoveAI 全部相关资产（工程本体 + 全部备份/归档 + 发行包 + 运行数据 + 文档）
         便携整合到 U 盘，使工程可在任意机器（含网吧机）直接读取使用。

  用法：
    1) 只看清单、不拷贝（不必插 U 盘）：powershell -NoProfile -ExecutionPolicy Bypass -File .\_copy_to_usb.ps1 -DryRun
    2) 正式拷贝（核心包）：              powershell -NoProfile -ExecutionPolicy Bypass -File .\_copy_to_usb.ps1
    3) 指定盘符：                        ... -File .\_copy_to_usb.ps1 -Drive H
    4) 连冗余产物一起带（+约 77 GB）：   ... -File .\_copy_to_usb.ps1 -Full

  保险：
    * 正式拷贝前硬检查 U 盘就绪（No Media / 0 字节 / 介质未加载）→ 直接退出，绝不产生半成品
    * 每个源目录独立处理，单项不存在只提示跳过，不影响其它项
    * 体积与文件数一律以 robocopy 汇总行为准（避开 Get-ChildItem 的 260 字符长路径截断）
    * 拷完自动对账（源 vs 目标 文件数 + 字节数），写出 MANIFEST.txt
    * 只新增、不删除
#>
[CmdletBinding()]
param(
  [string]$Drive = 'G',
  [switch]$DryRun,
  [switch]$Full
)

$ErrorActionPreference = 'Continue'
$src  = 'C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2'
$root = "${Drive}:\LoveAI"
$TS   = Get-Date -Format 'yyyyMMdd_HHmmss'
$NULLDST = Join-Path $env:TEMP '_robocopy_null_target'

# ================= 待整合清单 =================
# n=名称  s=源路径  d=目标目录  f=文件过滤(可选)  xd=排除目录(可选)
$CORE = @(
  @{ n='工程本体（含全部 .bak 备份/历史归档/_inventory）'; s=$src;                   d="$root\LoveAI-v2"; xd=@("$src\.venv","$src\.venv-liveportrait","$src\.pytest_cache") },
  @{ n='发行安装包（r3386/r3387/r3388 全版本）';            s='F:\LoveAI_release';     d="$root\release" },
  @{ n='数据库备份（VACUUM 前后两份 .db）';                 s='F:\LoveAI_backups';     d="$root\backups" },
  @{ n='运行数据目录（原始，含其自带 backups）';            s='D:\亲密关系智能体';     d="$root\data\亲密关系智能体" },
  @{ n='历史版本 LoveAI-v2.0 最终版';                       s='F:\LoveAI-v2.0-最终版'; d="$root\legacy\LoveAI-v2.0-最终版" },
  @{ n='桌宠回滚源与技能临时产物';                          s='E:\Temp\skill_runs';    d="$root\extras\skill_runs" }
)

$EXTRA = @(
  @{ n='[冗余] gate4 运行树 C 盘';         s='C:\LoveAI_gate4';            d="$root\redundant\C_LoveAI_gate4" },
  @{ n='[冗余] gate4 运行树 E 盘';         s='E:\LoveAI_gate4';            d="$root\redundant\E_LoveAI_gate4" },
  @{ n='[冗余] 验收安装树 verify31';       s='D:\LoveAI_verify31';         d="$root\redundant\LoveAI_verify31" },
  @{ n='[冗余] 验收安装树 verify32';       s='D:\LoveAI_verify32';         d="$root\redundant\LoveAI_verify32" },
  @{ n='[冗余] 验收安装树 verify33';       s='D:\LoveAI_verify33';         d="$root\redundant\LoveAI_verify33" },
  @{ n='[冗余] 验收安装树 verify34';       s='D:\LoveAI_verify34';         d="$root\redundant\LoveAI_verify34" },
  @{ n='[冗余] 构建工作目录 LoveAI_build'; s='E:\LoveAI_build';            d="$root\redundant\LoveAI_build" },
  @{ n='[冗余] 历史归档 20261009';         s='E:\LoveAI_archive_20261009'; d="$root\redundant\LoveAI_archive_20261009" },
  @{ n='[冗余] v3.1.0 分卷包副本';         s='E:\LoveAI_release_v31';      d="$root\redundant\LoveAI_release_v31" },
  @{ n='[冗余] v3.1.0 exe 副本';           s='D:\LoveAI_pack31';           d="$root\redundant\LoveAI_pack31" },
  @{ n='[冗余] v3.1.0 残卷';               s='E:\LoveAI_verify';           d="$root\redundant\LoveAI_v31_parts" }
)

$ITEMS = if ($Full) { $CORE + $EXTRA } else { $CORE }

# ---- 用 robocopy /L 取准确统计（不受 260 字符路径限制） ----
function Get-RcStat([string]$p, $xd = $null) {
  $c = 0; $b = [int64]0
  if (-not (Test-Path -LiteralPath $p)) { return [pscustomobject]@{ Count=0; Bytes=[int64]0 } }
  $gsArgs = @($p, $NULLDST, '/L', '/E', '/NFL', '/NDL', '/R:0', '/W:0', '/BYTES')
  if ($xd) { $gsArgs += '/XD'; $gsArgs += $xd }
  $o = & robocopy @gsArgs 2>&1
  foreach ($ln in $o) {
    $s = [string]$ln
    if ($s -match '^\s*(Files|文件)\s*[:：]\s*(\d+)')  { $c = [int]$Matches[2] }
    if ($s -match '^\s*(Bytes|字节)\s*[:：]\s*(\d+)')  { $b = [int64]$Matches[2] }
  }
  return [pscustomobject]@{ Count=$c; Bytes=$b }
}

Write-Host ("=" * 78)
Write-Host "LoveAI 便携整合 -> ${root}"
Write-Host ("=" * 78)

# ================= 1) 生成并打印清单 =================
$plan = @()
$needBytes = [int64]0
Write-Host "正在统计各源目录体积（robocopy 列表模式）..."
foreach ($it in $ITEMS) {
  if (-not (Test-Path -LiteralPath $it.s)) {
    $plan += [pscustomobject]@{ 名称=$it.n; 文件数=0; GB=0.0; 状态='源不存在·跳过' }
    continue
  }
  $st = Get-RcStat $it.s $it.xd
  $needBytes += $st.Bytes
  $plan += [pscustomobject]@{ 名称=$it.n; 文件数=$st.Count; GB=[math]::Round($st.Bytes/1GB,2); 状态='待拷' }
}

Write-Host ""
Write-Host "---- 清单 ----"
$plan | Format-Table -AutoSize 名称,文件数,GB,状态 | Out-String -Width 200 | Write-Host
Write-Host ("合计需要 ≈ {0:N2} GB" -f ($needBytes/1GB))

if ($DryRun) {
  Write-Host ""
  Write-Host "[DryRun] 仅打印清单，未拷贝任何文件。去掉 -DryRun 即正式执行。" -ForegroundColor Cyan
  exit 0
}

# ================= 2) U 盘就绪硬检查 =================
if (-not (Test-Path -LiteralPath "${Drive}:\")) {
  Write-Host "[STOP] 盘符 ${Drive}: 不存在。请插稳 U 盘后重跑。" -ForegroundColor Red
  exit 2
}
$di = New-Object System.IO.DriveInfo("${Drive}:")
if (-not $di.IsReady) {
  Write-Host "[STOP] ${Drive}: 存在但【未就绪】——介质未加载（卷 0 字节 / 无文件系统）。" -ForegroundColor Red
  Write-Host "       解决：拔下 U 盘 -> 等 10 秒 -> 直插笔记本机身 USB 口（勿用扩展坞/Hub）-> 重跑本脚本。" -ForegroundColor Yellow
  exit 2
}
Write-Host ("U 盘 OK：卷名='{0}'  可用={1:N1} GB  格式={2}" -f $di.VolumeLabel, ($di.AvailableFreeSpace/1GB), $di.DriveFormat)

if ($needBytes -gt $di.AvailableFreeSpace) {
  Write-Host "[STOP] U 盘空间不足，已停止（未拷贝任何文件）。" -ForegroundColor Red
  exit 3
}

# ================= 3) 建目录 =================
foreach ($p in @("$root", "$root\release", "$root\backups", "$root\data", "$root\docs", "$root\legacy", "$root\extras")) {
  New-Item -ItemType Directory -Force -Path $p | Out-Null
}

# ================= 4) 逐项拷贝 + 对账 =================
$results = @()
$logFile = "$root\_copy_loveai_$TS.log"
"LoveAI 便携整合日志  $TS" | Out-File -LiteralPath $logFile -Encoding UTF8

foreach ($it in $ITEMS) {
  if (-not (Test-Path -LiteralPath $it.s)) {
    Write-Host ("[跳过] {0}  （源不存在）" -f $it.n) -ForegroundColor DarkYellow
    $results += [pscustomobject]@{ 名称=$it.n; 状态='跳过·源不存在'; 源文件数=0; 目标文件数=0; 一致='-' }
    continue
  }

  Write-Host ("[拷贝] {0}" -f $it.n)
  Write-Host ("        {0}  ->  {1}" -f $it.s, $it.d)

  $rcArgs = @($it.s, $it.d, '/E', '/R:3', '/W:2', '/MT:8', '/NP', '/NFL', '/NDL', '/BYTES', "/LOG+:$logFile")
  if ($it.xd) { $rcArgs += '/XD'; $rcArgs += $it.xd }
  if ($it.f)  { $rcArgs += $it.f }

  $rcOut = & robocopy @rcArgs 2>&1
  $rc = $LASTEXITCODE
  $sf = 0; $sb = [int64]0
  foreach ($ln in $rcOut) {
    $s = [string]$ln
    if ($s -match '^\s*(Files|文件)\s*[:：]\s*(\d+)') { $sf = [int]$Matches[2] }
    if ($s -match '^\s*(Bytes|字节)\s*[:：]\s*(\d+)') { $sb = [int64]$Matches[2] }
  }

  # 目标侧复核：同样排除项，保证可比
  $chkArgs = @($it.d, $NULLDST, '/L', '/E', '/NFL', '/NDL', '/R:0', '/W:0', '/BYTES')
  if ($it.xd) { $chkArgs += '/XD'; $chkArgs += $it.xd }
  if ($it.f)  { $chkArgs += $it.f }
  $chkOut = & robocopy @chkArgs 2>&1
  $df = 0; $db = [int64]0
  foreach ($ln in $chkOut) {
    $s = [string]$ln
    if ($s -match '^\s*(Files|文件)\s*[:：]\s*(\d+)') { $df = [int]$Matches[2] }
    if ($s -match '^\s*(Bytes|字节)\s*[:：]\s*(\d+)') { $db = [int64]$Matches[2] }
  }

  $same = ($sf -eq $df) -and ($sb -eq $db)
  Write-Host ("        rc={0} | 源 {1} 文件 / {2:N0} B | 目标 {3} 文件 / {4:N0} B | 一致={5}" -f $rc, $sf, $sb, $df, $db, $same) `
             -ForegroundColor $(if ($same) { 'Green' } else { 'Yellow' })
  $results += [pscustomobject]@{ 名称=$it.n; 状态=("rc={0}" -f $rc); 源文件数=$sf; 目标文件数=$df; 一致=$same }
}

# ================= 5) 已改好路径的文档单独归拢 =================
$docSrc = Join-Path $src 'docs\交接与需求'
if (Test-Path -LiteralPath $docSrc) {
  Write-Host "[文档] 交接/需求文档 -> $root\docs"
  robocopy $docSrc "$root\docs" *.md /R:1 /W:1 /NP /NFL /NDL "/LOG+:$logFile" | Out-Null
  $deskLog = Join-Path ([Environment]::GetFolderPath('Desktop')) 'LoveAI需求日志_全量合并.md'
  if (Test-Path -LiteralPath $deskLog) { Copy-Item -LiteralPath $deskLog -Destination "$root\docs" -Force }
}
Copy-Item -LiteralPath $PSCommandPath -Destination "$root\docs" -Force -ErrorAction SilentlyContinue

# ================= 6) MANIFEST + 汇总 =================
$mf = @()
$mf += "LoveAI 便携整合 MANIFEST"
$mf += "生成时间：$TS"
$mf += "源机：Windows ；工程根 = $src"
$mf += "目标：$root"
$mf += ""
$mf += "== 拷贝结果（源/目标 均以 robocopy 统计，含长路径）=="
foreach ($r in $results) {
  $mf += ("{0,-46} {1,-14} 源={2,7} 目标={3,7} 一致={4}" -f $r.名称, $r.状态, $r.源文件数, $r.目标文件数, $r.一致)
}
$mf += ""
$mf += "== 目标顶层体积 =="
foreach ($d in Get-ChildItem -LiteralPath $root -Directory -Force -ErrorAction SilentlyContinue) {
  $st = Get-RcStat $d.FullName
  $mf += ("{0,-26} {1,8} 文件  {2,10:N2} GB" -f $d.Name, $st.Count, ($st.Bytes/1GB))
}
$mf += ""
$mf += "== 使用提示 =="
$mf += "1) 免安装打包版（自带运行时）：$root\LoveAI-v2\dist\LoveAI\LoveAI.exe —— 拷到任意机器可直接双击运行。"
$mf += "2) 源码版需 Python 环境：两个 .venv 均写死本机沙箱运行时路径，未随盘（已排除），换机需重建环境。"
$mf += "3) 数字人（LivePortrait）需 CUDA 且可用显存 >= 3.2 GB；普通网吧机通常跑不动，2D 桌宠不受影响。"
$mf += "4) 文档路径已改写为占位符（<工程根> / <D盘> / %USERPROFILE% 等），换机阅读不再指向本机绝对路径。"
$mf += "5) 微信相关路径（E:\xwechat_files、F:\Weixin 等）按用户要求原样保留，未做任何改动。"

$mf -join "`r`n" | Out-File -LiteralPath "$root\MANIFEST.txt" -Encoding UTF8

Write-Host ""
Write-Host ("=" * 78)
Write-Host "完成。清单：$root\MANIFEST.txt"
Write-Host ("=" * 78)
Write-Host "== 目标顶层体积 =="
Get-ChildItem -LiteralPath $root -Force | ForEach-Object {
  if ($_.PSIsContainer) {
    $st = Get-RcStat $_.FullName
    Write-Host ("  {0,-26} {1,8} 文件  {2,10:N2} GB" -f $_.Name, $st.Count, ($st.Bytes/1GB))
  } else {
    Write-Host ("  {0,-26} {1,8} B" -f $_.Name, $_.Length)
  }
}
Write-Host "结束时间：$([DateTime]::Now)"

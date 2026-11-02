# 能力①前置体检：本机能不能跑本地 LivePortrait 驱动
# 只读检查，不启动任何进程。退出码：0 可跑；2 内存不足（含确切数字）；3 链路文件缺失
# 用法： powershell -NoProfile -ExecutionPolicy Bypass -File dh_preflight.ps1
param(
  [int]$NeedMB = 2500
)

$ErrorActionPreference = 'Stop'
$ok = $true

$root = 'C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2'
$dpe  = Join-Path $root 'desktop-pet-electron'
$venv = Join-Path $root '.venv-liveportrait\Scripts\python.exe'
$driver = Join-Path $dpe 'digital-human\local\driver.py'
$lp   = Join-Path $dpe 'digital-human\local\LivePortrait'

Write-Host '=== 能力① 前置体检 ==='
$cs = Get-CimInstance Win32_OperatingSystem
$totalMB = [math]::Round($cs.TotalVisibleMemorySize/1024, 0)
$freeMB  = [math]::Round($cs.FreePhysicalMemory/1024, 0)
Write-Host ("内存   : 总 {0} MB / 可用 {1} MB（门槛 {2} MB）" -f $totalMB, $freeMB, $NeedMB)

$gpu = (Get-CimInstance Win32_VideoController | Select-Object -First 1)
if ($gpu) { Write-Host ("GPU    : {0}  驱动 {1}" -f $gpu.Name, $gpu.DriverVersion) }

$checks = @(
  @{ n='venv python'; p=$venv },
  @{ n='driver.py';   p=$driver },
  @{ n='LivePortrait 目录'; p=$lp }
)
foreach ($c in $checks) {
  if (Test-Path -LiteralPath $c.p) { Write-Host ("{0,-18}: OK  {1}" -f $c.n, $c.p) } else { Write-Host ("{0,-18}: 缺失 {1}" -f $c.n, $c.p); $ok = $false }
}
if (Test-Path -LiteralPath $lp) {
  $py = (Get-ChildItem -LiteralPath $lp -Recurse -Filter *.py -File -ErrorAction SilentlyContinue | Measure-Object).Count
  $pth = Get-ChildItem -LiteralPath $lp -Recurse -Filter *.pth -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum
  $onnx = Get-ChildItem -LiteralPath $lp -Recurse -Filter *.onnx -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum
  Write-Host ("权重   : .py={0}  .pth={1} 个/{2} B  .onnx={3} 个/{4} B" -f $py, $pth.Count, $pth.Sum, $onnx.Count, $onnx.Sum)
}

$photo = Join-Path $dpe 'digital-human\local\assets\master.png'
Write-Host ("驱动源图: {0}  {1}" -f $(if (Test-Path -LiteralPath $photo) {'OK'} else {'缺失'}), $photo)

# 上次真实失败点
$lastErr = Join-Path $dpe 'digital-human\local\last_run.log'
if (Test-Path -LiteralPath $lastErr) { Write-Host ("上次驱动日志: {0}" -f $lastErr) }

if (-not $ok) { Write-Host '结论：链路文件缺失，先补齐再谈驱动。'; exit 3 }
if ($freeMB -lt $NeedMB) {
  Write-Host ("结论：可用内存 {0} MB < 门槛 {1} MB —— 本地 CPU 驱动会死在 spade_generator（DefaultCPUAllocator: not enough memory）。" -f $freeMB, $NeedMB)
  Write-Host '两条出路（任一）：① 关掉占内存的应用与 Doubao 宿主，把可用内存抬到门槛以上再跑；② 腾出显存后走 GPU 路径——本机 torch 已是 2.6.0+cu124、CUDA 可用，不需要再装 CUDA 版 torch（cu118 系）；GTX1050 只有 4096 MiB，历史驱动峰值约 3041 MB，先把占卡进程清掉再跑。'
  exit 2
}
Write-Host '结论：内存达标，可以尝试本地 CPU 驱动（仍建议先小步单帧试跑）。'
exit 0

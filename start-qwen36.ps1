<#
qwen3.6-colibri 本地推理服务启动脚本（磁盘/内存/显存三级调度）
------------------------------------------------------------------
用法:
    powershell -ExecutionPolicy Bypass -File start-qwen36.ps1            # 默认配置启动
    powershell -ExecutionPolicy Bypass -File start-qwen36.ps1 -Mode cpu    # 强制纯 CPU（排障用）
    powershell -ExecutionPolicy Bypass -File start-qwen36.ps1 -GpuChain 0  # 显存只做专家热层（dense 全留 CPU）
    powershell -ExecutionPolicy Bypass -File start-qwen36.ps1 -GpuChain -1 # 完全关闭 Vulkan
    powershell -ExecutionPolicy Bypass -File start-qwen36.ps1 -GpuChain 4  # 4 层 dense 上卡（本机实测会 TDR，别用）

关键点（踩过的坑，别改回去）:
  1) qwen36 这个架构在 coli 启动器里 **不认 --ram**（只有 deepseek/kimi/glm53/olmoe/mimo 认），
     内存层大小必须用 --cap <每层缓存槽数> 直接传，否则永远是默认 8/layer。
  2) 【用户红线·2026-10-28】模型本体放 F:（机械盘冷源），C 盘不做模型存储。
     启动后自动预热一轮（bench），热数据驻留内存页缓存（Windows Standby），
     解码期不碰盘；冷专家按需从 F: 流式读。C 盘只可能产生 OS 页缓存（在内存里），不留文件。
  3) GTX 1050 上 Vulkan 的 dense chain shader 会触发 TDR（驱动 2 秒超时 → device lost），
     实测两次都掉卡（事件 4101），且即使不掉卡也比纯 CPU 慢。默认 -GpuChain -1 关闭 Vulkan；
     -GpuChain 0 只开显存专家热层（实测 2.39 tok/s，仍慢于纯 CPU 的 4.05-4.21）。
#>
param(
    [ValidateSet('auto', 'vulkan', 'cpu')]
    [string]$Mode = 'cpu',       # 本机实测：Vulkan 参与反而更慢且会掉卡，默认纯 CPU
    [int]$Cap = 16,              # 每层专家缓存槽数（内存层）：cap=16 实测 4.23-4.32 tok/s，比 48 只慢 6% 但省内存（48→128 零收益，瓶颈是 CPU）
    [int]$GpuChain = -1,         # -1 = 关闭 Vulkan（默认）；0 = 只开显存专家热层；>0 = 上卡的 dense 层数
    [int]$Port = 8000,
    [string]$Model = ''          # 留空则自动选：C: 优先，回退 F:
)

$ErrorActionPreference = 'Stop'
$Root = 'F:\LoveAI_Portable\LoveAI-v2'
$PyCandidates = @(
    'C:\Users\87433\.workbuddy\binaries\python\versions\3.13.12\python.exe',
    'F:\tools\python\python.exe'
)
$Py = $PyCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $Py) { throw '找不到 Python 3 解释器' }

$Coli = Join-Path $Root 'tools\colibri\release\coli'
if (-not (Test-Path -LiteralPath $Coli)) { throw "找不到启动器: $Coli" }

if (-not $Model) {
    # 用户红线：模型本体在 F:，C 盘不做模型存储（删除了 C:\LoveAI_models 副本）
    $Model = Join-Path $Root 'models\qwen36_i4_gs64'
}
if (-not (Test-Path -LiteralPath (Join-Path $Model 'config.json'))) { throw "模型目录不可用: $Model" }

$Servedir = Join-Path $Model '.serve'
New-Item -ItemType Directory -Force -Path $Servedir | Out-Null
$OutLog = Join-Path $Servedir 'serve.out.log'
$ErrLog = Join-Path $Servedir 'serve.err.log'

# 已有的同名服务先停，避免端口/显存冲突
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
    Where-Object { $_.CommandLine -like "*coli*serve*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Get-Process qwen36 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

$env:PYTHONIOENCODING = 'utf-8'
$env:COLI_TIMERS = '1'
$disk = (Get-Item -LiteralPath $Model).PSDrive.Name

if ($Mode -eq 'cpu' -or $GpuChain -lt 0) {
    Remove-Item Env:COLI_VULKAN -ErrorAction SilentlyContinue
    Write-Host "[启动] 纯 CPU 模式 · 模型在 ${disk}: · cap=$Cap"
} else {
    $env:COLI_VULKAN = '1'
    $env:COLI_VK_DEV = '0'
    if ($GpuChain -gt 0) {
        $env:COLI_VK_CHAIN_LAYERS = "$GpuChain"
        Write-Host "[启动] Vulkan 模式 · 模型在 ${disk}: · cap=$Cap · GPU dense 层=$GpuChain"
    } else {
        # 0 = 只开显存专家热层，dense chain 全部留 CPU（本机 GTX 1050 上 chain shader 必触发 TDR）
        $env:COLI_VK_CHAIN = '0'
        Write-Host "[启动] Vulkan 专家热层模式（dense 全 CPU）· 模型在 ${disk}: · cap=$Cap"
    }
    $env:COLI_VK_CHAIN_ROWS = '64'
    $env:COLI_VK_CHAIN_ROWS_MAX = '256'
    $env:COLI_VK_TIER_STREAM_ROWS = '8'
}

$p = Start-Process -FilePath $Py `
    -ArgumentList @($Coli, 'serve', '--model', $Model, '--cap', "$Cap", '--port', "$Port") `
    -RedirectStandardOutput $OutLog -RedirectStandardError $ErrLog `
    -WindowStyle Hidden -PassThru

Write-Host "[启动] PID $($p.Id) · 日志 $ErrLog"
Write-Host '[等待] 服务就绪（首次加载约 1-3 分钟，取决于磁盘）...'

$ok = $false
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 3
    try {
        $h = (Invoke-WebRequest -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 2 -UseBasicParsing).Content | ConvertFrom-Json
        if ($h.status -eq 'ok') { $ok = $true; break }
    } catch { }
    if ($p.HasExited) { break }
}

if ($ok) {
    # 按需模式：服务已启动，清掉暂停/空闲标记，watchdog 重新接管守护
    Remove-Item "F:\系统精灵\syself\state\qwen_suspended.flag" -Force -ErrorAction SilentlyContinue
    Remove-Item "F:\系统精灵\syself\state\qwen_idle.flag" -Force -ErrorAction SilentlyContinue
    $m = (Invoke-WebRequest -Uri "http://127.0.0.1:$Port/v1/models" -TimeoutSec 3 -UseBasicParsing).Content | ConvertFrom-Json
    Write-Host "[就绪] $($m.data[0].id) · http://127.0.0.1:$Port/v1 · 调度器 capacity=$($h.scheduler.capacity) 队列上限=$($h.scheduler.max_queue)"
    Write-Host '[预热] 机械盘冷源：先跑一轮 bench 让热数据进内存页缓存（首次加载较慢属正常）...'
    $bench = Join-Path $Servedir 'bench_tps.py'
    if (Test-Path -LiteralPath $bench) {
        $b = & $Py $bench $Port 32 'warmup-F' 2>&1 | Out-String
        Write-Host $b.Trim()
    }
    Write-Host '[提示] 校验性能: python .serve\bench_tps.py 8000 32 标签'
} else {
    Write-Host '[失败] 服务未就绪，日志尾部:'
    Get-Content -LiteralPath $ErrLog -Tail 20 -ErrorAction SilentlyContinue
    exit 1
}

# cybergf watchdog: restart batch script if it dies
# 从脚本位置推导，不再写死盘符（与 R7 路径统一同口径）
$proj = Split-Path $PSScriptRoot -Parent          # LoveAI-v2（scripts 的上一级）
$portable = Split-Path $proj -Parent              # LoveAI_Portable（LoveAI-v2 的上一级）
$python = Join-Path $portable "ComfyUI\venv\Scripts\python.exe"
$script = Join-Path $PSScriptRoot "cybergf_sd_batch_gen.py"
$logDir = Join-Path $PSScriptRoot "logs"
$watchdogLog = Join-Path $logDir "watchdog.log"

function Log($msg) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $msg" | Out-File -FilePath $watchdogLog -Append -Encoding utf8
}

Log "Watchdog started"

while ($true) {
    # Check if cybergf batch script is running
    $running = Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like "*cybergf_sd_batch_gen*" }

    if (-not $running) {
        Log "Batch script not running, restarting..."
        $logFile = Join-Path $logDir "cybergf_batch_$(Get-Date -Format 'yyyyMMdd_HHmmss').log"
        Start-Process -FilePath $python -ArgumentList "-u `"$script`"" -RedirectStandardOutput $logFile -RedirectStandardError "$logFile.err" -WindowStyle Hidden
        Log "Restarted, log: $logFile"
        Start-Sleep -Seconds 30  # wait for it to initialize
    }

    # Check if ComfyUI is alive
    try {
        $resp = Invoke-WebRequest -Uri "http://127.0.0.1:8188/system_stats" -UseBasicParsing -TimeoutSec 5
    } catch {
        Log "ComfyUI not responding, restarting ComfyUI..."
        # Kill existing ComfyUI
        Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
            Where-Object { $_.CommandLine -like "*main.py*lowvram*" } |
            ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
        Start-Sleep -Seconds 5
        # Restart ComfyUI
        Start-Process -FilePath $python -ArgumentList "main.py --lowvram --port 8188" -WorkingDirectory (Join-Path $portable "ComfyUI") -WindowStyle Hidden
        Log "ComfyUI restarted, waiting 120s..."
        Start-Sleep -Seconds 120
    }

    Start-Sleep -Seconds 60  # check every minute
}

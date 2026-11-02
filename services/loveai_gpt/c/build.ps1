# build.ps1 - LoveAI-GPT C 编译脚本
# 产出: loveai_gpt_cli.exe (推理 CLI)
# C 训练 train.c 暂跳过（backward 为占位实现，训练走 Python 端）

$ErrorActionPreference = "Stop"
$cwd = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $cwd

# 找 gcc：优先 PATH，其次 C:\Users\87433\mingw64\bin
$gcc = Get-Command gcc -ErrorAction SilentlyContinue
if (-not $gcc) {
    $mingwGcc = "C:\Users\87433\mingw64\bin\gcc.exe"
    if (Test-Path $mingwGcc) {
        $env:PATH = "C:\Users\87433\mingw64\bin;" + $env:PATH
        $gcc = Get-Command gcc -ErrorAction SilentlyContinue
    }
}
if (-not $gcc) {
    Write-Host "ERROR: gcc not found. Install MinGW-w64 to C:\Users\87433\mingw64" -ForegroundColor Red
    exit 1
}

Write-Host "Using gcc: $($gcc.Source)"
& gcc --version | Select-Object -First 1

# 编译 loveai_gpt_cli.exe (推理 CLI，必出)
# 2026-10-27 落库：链入 rules/ 核心心理学/对话规则模块 + rules_integration.c 自检层
#   -I rules                  让 rules/*.h 可见
#   rules/state.c             全局对话状态生命周期
#   rules/fsm.c               8意图分类+槽位抽取
#   rules/emotion.c           情绪标签+强度+Gross五阶段
#   rules/attachment.c        依恋类型滑动推断
#   rules/gottman.c           四骑士输出侧硬约束
#   rules/repair.c            吵架后台阶检测
#   rules/repair_channel.c   修复通道升级(>5轮转语音)
#   rules/trust_gate.c        信任门控
#   rules_integration.c       rules_selftest() 自检入口
Write-Host "Compiling loveai_gpt_cli.exe (with rules integration)..."
& gcc -O2 -std=gnu11 -Wall -I rules -o loveai_gpt_cli.exe `
    generate.c tokenizer.c model.c `
    rules/state.c rules/fsm.c rules/emotion.c rules/attachment.c `
    rules/gottman.c rules/repair.c rules/repair_channel.c rules/trust_gate.c `
    rules_integration.c -lm -lshell32
if ($LASTEXITCODE -ne 0) { Write-Host "FAILED loveai_gpt_cli.exe" -ForegroundColor Red; exit 1 }

Write-Host "Build complete:" -ForegroundColor Green
Get-ChildItem loveai_*.exe | Format-Table Name, Length

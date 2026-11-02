# ============================================================
# 一键备份所有skill
# 用法：右键 -> 使用PowerShell运行，或者在PowerShell里执行
# 功能：把所有skill打包成zip，带时间戳，放到备份目录
# ============================================================

# 配置区
$skillsPath = "C:\Users\87433\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills"
$backupDir = "C:\Users\87433\Doubao\skills-backup"  # 备份目录，可以改成云盘目录

# 创建备份目录
if (-not (Test-Path $backupDir)) {
    New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
}

# 生成时间戳
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupFile = "$backupDir\skills-backup-$timestamp.zip"

Write-Output "========================================"
Write-Output "  Skill一键备份工具"
Write-Output "========================================"
Write-Output ""
Write-Output "源目录: $skillsPath"
Write-Output "备份到: $backupFile"
Write-Output ""

# 检查源目录
if (-not (Test-Path $skillsPath)) {
    Write-Output "错误：源目录不存在！"
    Write-Output "请检查路径: $skillsPath"
    pause
    exit 1
}

# 统计
$skillCount = (Get-ChildItem $skillsPath -Directory).Count
$fileCount = (Get-ChildItem $skillsPath -Recurse -File).Count
$totalSize = [math]::Round(((Get-ChildItem $skillsPath -Recurse -File | Measure-Object -Property Length -Sum).Sum / 1MB), 2)

Write-Output "待备份内容："
Write-Output "  Skill数量: $skillCount 个"
Write-Output "  文件总数: $fileCount 个"
Write-Output "  总大小: $totalSize MB"
Write-Output ""

# 打包
Write-Output "正在打包..."
Compress-Archive -Path "$skillsPath\*" -DestinationPath $backupFile -Force

# 验证
if (Test-Path $backupFile) {
    $backupSize = [math]::Round((Get-Item $backupFile).Length / 1MB, 2)
    Write-Output ""
    Write-Output "✅ 备份成功！"
    Write-Output "  备份文件: $backupFile"
    Write-Output "  备份大小: $backupSize MB"
    Write-Output ""
    
    # 清理旧备份（只保留最近10个）
    $oldBackups = Get-ChildItem "$backupDir\skills-backup-*.zip" | Sort-Object LastWriteTime -Descending
    if ($oldBackups.Count -gt 10) {
        $oldBackups | Select-Object -Skip 10 | Remove-Item -Force
        Write-Output "已清理旧备份，保留最近10个"
    }
    
    Write-Output ""
    Write-Output "💡 提示：把 $backupDir 放到云盘同步目录（OneDrive/百度网盘），就能自动同步到其他电脑"
} else {
    Write-Output "❌ 备份失败！"
}

Write-Output ""
Write-Output "按任意键退出..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

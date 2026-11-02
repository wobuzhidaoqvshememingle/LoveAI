# ============================================================
# 一键恢复所有skill
# 用法：右键 -> 使用PowerShell运行，或者在PowerShell里执行
# 功能：从备份zip恢复所有skill到skill目录
# 注意：恢复前会自动备份当前skill，防止覆盖丢失
# ============================================================

# 配置区
$skillsPath = "C:\Users\87433\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills"
$backupDir = "C:\Users\87433\Doubao\skills-backup"  # 备份目录，和备份脚本一致

Write-Output "========================================"
Write-Output "  Skill一键恢复工具"
Write-Output "========================================"
Write-Output ""
Write-Output "恢复到: $skillsPath"
Write-Output "备份目录: $backupDir"
Write-Output ""

# 检查备份目录
if (-not (Test-Path $backupDir)) {
    Write-Output "错误：备份目录不存在！"
    Write-Output "请检查路径: $backupDir"
    pause
    exit 1
}

# 列出可用备份
$backups = Get-ChildItem "$backupDir\skills-backup-*.zip" | Sort-Object LastWriteTime -Descending

if ($backups.Count -eq 0) {
    Write-Output "错误：没有找到备份文件！"
    Write-Output "请先运行 backup-skills.ps1 进行备份"
    pause
    exit 1
}

Write-Output "可用备份（最新的在前）："
for ($i = 0; $i -lt [Math]::Min($backups.Count, 10); $i++) {
    $size = [math]::Round($backups[$i].Length / 1MB, 2)
    $date = $backups[$i].LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
    Write-Output "  [$i] $date  ($size MB)  $($backups[$i].Name)"
}
Write-Output ""

# 让用户选择
$selection = Read-Host "请输入要恢复的备份编号（默认0=最新的）"
if ([string]::IsNullOrWhiteSpace($selection)) {
    $selection = "0"
}
$index = [int]$selection

if ($index -lt 0 -or $index -ge $backups.Count) {
    Write-Output "错误：无效的编号！"
    pause
    exit 1
}

$selectedBackup = $backups[$index]
Write-Output ""
Write-Output "已选择: $($selectedBackup.Name)"
Write-Output ""

# 安全确认
$confirm = Read-Host "⚠️  恢复会覆盖当前skill目录，确定要继续吗？(y/N)"
if ($confirm -ne "y" -and $confirm -ne "Y") {
    Write-Output "已取消"
    pause
    exit 0
}

# 恢复前先备份当前skill
Write-Output ""
Write-Output "正在备份当前skill（防止覆盖丢失）..."
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$preRestoreBackup = "$backupDir\before-restore-$timestamp.zip"
Compress-Archive -Path "$skillsPath\*" -DestinationPath $preRestoreBackup -Force
Write-Output "当前skill已备份到: $preRestoreBackup"
Write-Output ""

# 清空当前skill目录（保留备份脚本）
Write-Output "正在清空当前skill目录..."
Get-ChildItem $skillsPath -Directory | Remove-Item -Recurse -Force
Get-ChildItem $skillsPath -File -Filter "*.md" | Remove-Item -Force
Write-Output "已清空"
Write-Output ""

# 解压备份
Write-Output "正在恢复备份..."
Expand-Archive -Path $selectedBackup.FullName -DestinationPath $skillsPath -Force
Write-Output ""

# 验证
$skillCount = (Get-ChildItem $skillsPath -Directory).Count
$fileCount = (Get-ChildItem $skillsPath -Recurse -File).Count
$totalSize = [math]::Round(((Get-ChildItem $skillsPath -Recurse -File | Measure-Object -Property Length -Sum).Sum / 1MB), 2)

Write-Output "✅ 恢复成功！"
Write-Output "  Skill数量: $skillCount 个"
Write-Output "  文件总数: $fileCount 个"
Write-Output "  总大小: $totalSize MB"
Write-Output ""
Write-Output "⚠️  请重启豆包，让新的skill生效"
Write-Output ""
Write-Output "按任意键退出..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

# shape-analyze.ps1 — 形状结构分析 v2.1（局部对比自适应 + 方向判定 + 圆度 + 文字行置信度）
# 用途：把图片分解为"前景像素块→连通区域→形状分类→布局→疑似文字行"，
#       纯文字推理模型不"看图"也能"看到"图片结构。与 image-param.ps1 互补。
# v2.1 准确率改进（取代全局阈值/Otsu）：
#   全局阈值无法分离"蓝块上的红字""暗底上的白字"——改用【局部对比】：
#   ①方向判定：图偏亮(均值>=128)→找比局部暗的像素（深色文字/物体）；图偏暗→找比局部亮的像素（亮文字/物体）
#   ②块均值：网格分 8×8 块预计算均值，像素与所在块均值比较，差异>15 才算前景
#   ③BFS 周长→圆度；文字行聚类加行高一致性+置信度；低对比提示
# 用法：powershell -File shape-analyze.ps1 -Path "C:\path\image.png" [-MaxRegions 20] [-GridMax 160] [-Contrast 15]
# 依赖：Windows 自带 System.Drawing（零第三方依赖）。只读不改原图。
param(
    [Parameter(Mandatory = $true)][string]$Path,
    [int]$MaxRegions = 20,
    [int]$GridMax = 160,
    [int]$Contrast = 15
)

Add-Type -AssemblyName System.Drawing

if (-not (Test-Path -LiteralPath $Path)) { Write-Output "ERROR: 文件不存在 $Path"; exit 1 }

try { $img = [System.Drawing.Image]::FromFile((Resolve-Path -LiteralPath $Path)) } catch { Write-Output "ERROR: 无法加载图片（格式不支持？）"; exit 1 }

$w = $img.Width; $h = $img.Height
$bmp = New-Object System.Drawing.Bitmap($img)
$img.Dispose()

# ---- 1. 降采样到网格 + 灰度 + 全局均值 ----
$scale = [math]::Max($w, $h) / $GridMax
$gw = [math]::Max(2, [math]::Floor($w / $scale))
$gh = [math]::Max(2, [math]::Floor($h / $scale))

$gray = New-Object 'int[,]' $gh, $gw
$sumL = 0.0
for ($gy = 0; $gy -lt $gh; $gy++) {
    $py = [math]::Min($h - 1, [math]::Floor($gy * $scale))
    for ($gx = 0; $gx -lt $gw; $gx++) {
        $px = [math]::Min($w - 1, [math]::Floor($gx * $scale))
        $c = $bmp.GetPixel($px, $py)
        $l = [int](0.299*$c.R + 0.587*$c.G + 0.114*$c.B)
        $gray[$gy, $gx] = $l
        $sumL += $l
    }
}
$totalPx = $gw * $gh
$meanL = $sumL / $totalPx

# ---- 2. 块均值（16×16 分块）+ 局部对比方向判定 ----
# 块越小局部性越强：大块跨色块边界会把"色块本身"误判为前景；小块内均值=色块本色，只分离块内文字/物体
$cw = [math]::Max(1, [math]::Floor($gw / 16)); $ch = [math]::Max(1, [math]::Floor($gh / 16))
$nBx = [math]::Ceiling($gw / $cw); $nBy = [math]::Ceiling($gh / $ch)
$blockSum = New-Object 'double[,]' $nBy, $nBx
$blockCnt = New-Object 'int[,]' $nBy, $nBx
for ($gy = 0; $gy -lt $gh; $gy++) {
    $by = [math]::Min($nBy - 1, [math]::Floor($gy / $ch))
    for ($gx = 0; $gx -lt $gw; $gx++) {
        $bx = [math]::Min($nBx - 1, [math]::Floor($gx / $cw))
        $blockSum[$by, $bx] += $gray[$gy, $gx]
        $blockCnt[$by, $bx]++
    }
}
$blockMean = New-Object 'double[,]' $nBy, $nBx
for ($by = 0; $by -lt $nBy; $by++) { for ($bx = 0; $bx -lt $nBx; $bx++) { $bcn = $blockCnt[$by, $bx]; $blockMean[$by, $bx] = $blockSum[$by, $bx] / [math]::Max(1, $bcn) } }

$mode = if ($meanL -ge 128) { '深色前景(偏亮图找暗像素)' } else { '亮色前景(偏暗图找亮像素)' }
$isFg = New-Object 'bool[,]' $gh, $gw
$fgCount = 0
for ($gy = 0; $gy -lt $gh; $gy++) {
    $by = [math]::Min($nBy - 1, [math]::Floor($gy / $ch))
    for ($gx = 0; $gx -lt $gw; $gx++) {
        $bx = [math]::Min($nBx - 1, [math]::Floor($gx / $cw))
        $bm = $blockMean[$by, $bx]
        if ($meanL -ge 128) { $fg = ($gray[$gy, $gx] -lt $bm - $Contrast) } else { $fg = ($gray[$gy, $gx] -gt $bm + $Contrast) }
        $isFg[$gy, $gx] = $fg
        if ($fg) { $fgCount++ }
    }
}

# ---- 3. 连通域分析（BFS 泛洪，坐标字符串编码避免数组拆包坑） ----
$label = New-Object 'int[,]' $gh, $gw
$curLabel = 0
$regionData = @{}
for ($gy = 0; $gy -lt $gh; $gy++) {
    for ($gx = 0; $gx -lt $gw; $gx++) {
        if ($isFg[$gy, $gx] -and $label[$gy, $gx] -eq 0) {
            $curLabel++
            $queue = New-Object System.Collections.Queue
            $queue.Enqueue("$gx,$gy")
            $label[$gy, $gx] = $curLabel
            $count = 0; $perim = 0
            $minX = $gx; $maxX = $gx; $minY = $gy; $maxY = $gy
            while ($queue.Count -gt 0) {
                $q = $queue.Dequeue()
                $pos = $q -split ','
                $x = [int]$pos[0]; $y = [int]$pos[1]
                $count++
                if ($x -lt $minX) { $minX = $x }; if ($x -gt $maxX) { $maxX = $x }
                if ($y -lt $minY) { $minY = $y }; if ($y -gt $maxY) { $maxY = $y }
                $nx1 = $x - 1; $nx2 = $x + 1; $ny1 = $y - 1; $ny2 = $y + 1
                if ($nx1 -ge 0) { if (-not $isFg[$y, $nx1]) { $perim++ } elseif ($label[$y, $nx1] -eq 0) { $label[$y, $nx1] = $curLabel; $queue.Enqueue("$nx1,$y") } } else { $perim++ }
                if ($nx2 -lt $gw) { if (-not $isFg[$y, $nx2]) { $perim++ } elseif ($label[$y, $nx2] -eq 0) { $label[$y, $nx2] = $curLabel; $queue.Enqueue("$nx2,$y") } } else { $perim++ }
                if ($ny1 -ge 0) { if (-not $isFg[$ny1, $x]) { $perim++ } elseif ($label[$ny1, $x] -eq 0) { $label[$ny1, $x] = $curLabel; $queue.Enqueue("$x,$ny1") } } else { $perim++ }
                if ($ny2 -lt $gh) { if (-not $isFg[$ny2, $x]) { $perim++ } elseif ($label[$ny2, $x] -eq 0) { $label[$ny2, $x] = $curLabel; $queue.Enqueue("$x,$ny2") } } else { $perim++ }
            }
            $regionData[$curLabel] = @{ count = $count; perim = $perim; minX = $minX; maxX = $maxX; minY = $minY; maxY = $maxY }
        }
    }
}
$bmp.Dispose()

# ---- 4. 过滤噪点 + 排序 ----
$regions = @()
foreach ($k in $regionData.Keys) {
    $r = $regionData[$k]
    if ($r.count -ge 3) {
        $regions += [PSCustomObject]@{
            Label = $k; Count = $r.count; Perim = $r.perim
            MinX = $r.minX; MaxX = $r.maxX; MinY = $r.minY; MaxY = $r.maxY
        }
    }
}
$regions = $regions | Sort-Object Count -Descending | Select-Object -First $MaxRegions

# ---- 5. 输出 ----
$out = @()
$out += "【形状结构情报】$((Split-Path $Path -Leaf))"
$out += "- 网格: ${gw}x${gh}（原图 ${w}x${h}）| 判定: 局部对比$mode | 对比阈值 ±$Contrast"
$fgPct = [math]::Round(100 * $fgCount / $totalPx, 1)
$out += "- 前景占比: ${fgPct}%"
if ($fgPct -lt 0.3) { $out += "- 低对比/近乎纯色画面：形状信息弱，建议走 OCR 或视觉通道" }

if ($regions.Count -eq 0) { $out += "- 无前景像素块（低对比/纯色画面，结构看 image-param 主色板）" }
foreach ($r in $regions) {
    $rw = $r.MaxX - $r.MinX + 1; $rh = $r.MaxY - $r.MinY + 1
    $ar = [math]::Round($rw / [math]::Max(1, $rh), 2)
    $areaPct = [math]::Round(100 * $r.Count / $totalPx, 1)
    $rectness = [math]::Round($r.Count / [math]::Max(1, ($rw * $rh)), 2)
    $perimV = [math]::Max(1, $r.Perim)
    $roundness = [math]::Round(4 * [math]::PI * $r.Count / ($perimV * $perimV), 2)
    if ($areaPct -gt 15) {
        if ($ar -gt 1.8) { $shape = '横条块（横幅/长条区）' } elseif ($ar -lt 0.55) { $shape = '竖条块（侧栏/竖区）' } else { $shape = '大方块（主区块）' }
    } elseif ($r.Count -le 12) {
        if ($roundness -ge 0.75) { $shape = '小块·近圆（圆点/圆形图标）' } else { $shape = '小块（文字笔画/图标元素）' }
    } else {
        if ($roundness -ge 0.75) { $shape = '中块·近圆（圆形图形/表盘/球体）' }
        elseif ($ar -gt 1.8) { $shape = '横条（分割线/标题带/长形物）' }
        elseif ($ar -lt 0.55) { $shape = '竖条（边线/竖排/条形物）' }
        else { $shape = '中块（矩形控件/卡片/物体轮廓）' }
    }
    $nx0 = [math]::Round($r.MinX / $gw, 2); $nx1 = [math]::Round($r.MaxX / $gw, 2)
    $ny0 = [math]::Round($r.MinY / $gh, 2); $ny1 = [math]::Round($r.MaxY / $gh, 2)
    $out += "  R$($r.Label): 位置(x $nx0-$nx1, y $ny0-$ny1) 面积${areaPct}% 宽高比$ar 矩形度$rectness 圆度$roundness 形状=$shape"
}

$textBlocks = $regions | Where-Object { ($_.MaxY - $_.MinY + 1) -le [math]::Floor($gh * 0.12) -and ($_.MaxX - $_.MinX + 1) -ge 1 }
$textRows = @()
if ($textBlocks.Count -gt 0) {
    $rows = $textBlocks | Sort-Object MinY
    $curY = -999; $rowMin = 0; $rowMax = 0; $rowN = 0; $rowHmin = 999; $rowHmax = 0
    foreach ($tb in $rows) {
        $htb = $tb.MaxY - $tb.MinY + 1
        if ([math]::Abs($tb.MinY - $curY) -gt 3) {
            if ($rowN -ge 2) {
                $consistent = ($rowHmax - $rowHmin) -le 2
                $conf = if ($rowN -ge 5 -and $consistent) { '高' } elseif ($rowN -ge 3) { '中' } else { '低' }
                $textRows += "y $([math]::Round($rowMin/$gh,2))-$([math]::Round($rowMax/$gh,2)) 共${rowN}块 置信${conf}（疑似文字行）"
            }
            $curY = $tb.MinY; $rowMin = $tb.MinY; $rowMax = $tb.MaxY; $rowN = 1; $rowHmin = $htb; $rowHmax = $htb
        } else {
            $curY = $tb.MinY; if ($tb.MaxY -gt $rowMax) { $rowMax = $tb.MaxY }; $rowN++
            if ($htb -lt $rowHmin) { $rowHmin = $htb }; if ($htb -gt $rowHmax) { $rowHmax = $htb }
        }
    }
    if ($rowN -ge 2) {
        $consistent = ($rowHmax - $rowHmin) -le 2
        $conf = if ($rowN -ge 5 -and $consistent) { '高' } elseif ($rowN -ge 3) { '中' } else { '低' }
        $textRows += "y $([math]::Round($rowMin/$gh,2))-$([math]::Round($rowMax/$gh,2)) 共${rowN}块 置信${conf}（疑似文字行）"
    }
}
if ($textRows.Count -gt 0) { $out += "- 疑似文字行: $($textRows -join ' | ')" } else { $out += "- 疑似文字行: 无（需精确文字→走屏幕理解OCR）" }

$out += ""
$out += "【给推理模型的读法】结合 image-param 色彩参数：深色结构看本形状情报（区块/线条/文字行位置），浅色块看主色板；要精确文字再走 OCR。"
$out -join "`n"

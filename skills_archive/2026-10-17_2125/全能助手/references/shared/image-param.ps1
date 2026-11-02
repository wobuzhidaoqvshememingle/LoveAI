# image-param.ps1 — 图像参数分析（无视觉模型的看图通道）
# 用途：把图片转成结构化"参数文本"（AI 语言），纯文字推理模型不"看图"也能理解图片内容。
#       属于能力适配层·图像理解双通道的 B 通道（A=视觉模型直接看图，B=参数分析+OCR）。
# 用法：powershell -File image-param.ps1 -Path "C:\path\image.png"
#       powershell -File image-param.ps1 -Path "C:\path\image.png" -TopColors 8
# 依赖：Windows 自带 System.Drawing（无需 pip/第三方库）。只读不改原图。
param(
    [Parameter(Mandatory = $true)][string]$Path,
    [int]$TopColors = 6,
    [int]$SampleStep = 4   # 像素取样步长（越大越快，统计精度略降）
)

Add-Type -AssemblyName System.Drawing

if (-not (Test-Path -LiteralPath $Path)) { Write-Output "ERROR: 文件不存在 $Path"; exit 1 }

try { $img = [System.Drawing.Image]::FromFile((Resolve-Path -LiteralPath $Path)) } catch { Write-Output "ERROR: 无法加载图片（格式不支持？）"; exit 1 }

$w = $img.Width; $h = $img.Height
$format = $img.RawFormat.ToString()
$bytes = (Get-Item -LiteralPath $Path).Length

# 复制为 Bitmap 以便 GetPixel 采样
$bmp = New-Object System.Drawing.Bitmap($img)
$img.Dispose()

# ---- 1. 基础参数 ----
$ratio = [math]::Round($w / $h, 3)
$out = @()
$out += "调用: image-param.ps1 -Path <图片> [-TopColors 8] [-SampleStep 4]"
$out += "【图像参数情报】$((Split-Path $Path -Leaf))"
$out += "- 尺寸: ${w}x${h}px | 宽高比 $ratio | 格式 $format | 文件大小 $([math]::Round($bytes/1KB,1))KB"

# ---- 2. 色彩统计（取样聚类主色 + 亮度/对比度 + 直方图三段） ----
$colorCount = @{}   # R,G,B -> count
$total = 0
$sumLum = 0.0; $sumLum2 = 0.0
$dark = 0; $mid = 0; $bright = 0
for ($y = 0; $y -lt $h; $y += $SampleStep) {
    for ($x = 0; $x -lt $w; $x += $SampleStep) {
        $c = $bmp.GetPixel($x, $y)
        $lum = 0.299*$c.R + 0.587*$c.G + 0.114*$c.B
        $sumLum += $lum; $sumLum2 += $lum*$lum
        if ($lum -lt 85) { $dark++ } elseif ($lum -gt 170) { $bright++ } else { $mid++ }
        # 主色聚类：量化到 8 级色阶（用 Floor 截断，PowerShell [int] 会四舍五入导致 256 溢出）
        $key = "$([math]::Floor($c.R/32)*32),$([math]::Floor($c.G/32)*32),$([math]::Floor($c.B/32)*32)"
        if ($colorCount.ContainsKey($key)) { $colorCount[$key]++ } else { $colorCount[$key] = 1 }
        $total++
    }
}
$n = $total
$avgLum = $sumLum / $n
$stdLum = [math]::Sqrt([math]::Max(0, ($sumLum2/$n) - ($avgLum*$avgLum)))
if ($avgLum -lt 85) { $lumTag = '偏暗' } elseif ($avgLum -gt 170) { $lumTag = '偏亮' } else { $lumTag = '适中' }
$out += "- 亮度均值: $([math]::Round($avgLum,0))/255 | 对比度(标准差): $([math]::Round($stdLum,0))"
$out += "- 直方图三段: 暗部 $([math]::Round(100*$dark/$n,1))% / 中间调 $([math]::Round(100*$mid/$n,1))% / 高光 $([math]::Round(100*$bright/$n,1))%  → 整体$lumTag"
$top = $colorCount.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First $TopColors
$palette = @()
foreach ($e in $top) {
    $rgb = $e.Key -split ','
    $r = [int]$rgb[0]; $g = [int]$rgb[1]; $b = [int]$rgb[2]
    $hex = ("#{0:X2}{1:X2}{2:X2}" -f $r, $g, $b)
    $palette += "$hex $([math]::Round(100*$e.Value/$n,1))%"
}
$out += "- 主色板: $($palette -join ' | ')"

# ---- 3. 结构参数（边缘密度近似：相邻采样点亮度差均值） ----
$edgeSum = 0.0; $edgeN = 0
for ($y = 0; $y -lt $h - $SampleStep; $y += $SampleStep) {
    for ($x = 0; $x -lt $w - $SampleStep; $x += $SampleStep) {
        $c1 = $bmp.GetPixel($x, $y); $c2 = $bmp.GetPixel($x + $SampleStep, $y)
        $l1 = 0.299*$c1.R + 0.587*$c1.G + 0.114*$c1.B
        $l2 = 0.299*$c2.R + 0.587*$c2.G + 0.114*$c2.B
        $edgeSum += [math]::Abs($l1 - $l2); $edgeN++
    }
}
$edge = $edgeSum / [math]::Max(1, $edgeN)
if ($edge -gt 30) { $edgeTag = '细节丰富/纹理多' } elseif ($edge -gt 12) { $edgeTag = '中等细节' } else { $edgeTag = '简洁/大色块' }
$out += "- 边缘密度: $([math]::Round($edge,1))  → 画面$edgeTag"

# ---- 3.5 像素测量（测量优先于目测）：主体占比 / 留白率 / 主色数量 ----
# 方法：降采样网格(~128px) + 主导背景色距离分割
#   背景色 = 量化主色板中占比最大的色 bin（最常见颜色，视为背景/底色）
#   主体   = 与背景色 RGB 欧氏距离 > 50 的像素（明显区别于背景的物体/图形/文字）
#   留白   = 与背景色 RGB 欧氏距离 < 25 的像素（接近背景色的空白/留空区域）
#   中间带(25~50) = 抗锯齿/过渡边缘，不计入主体也不计入留白
#   主色数量 = 主色板(8级量化)中占比 ≥ 2% 的色 bin 个数（结构化整数）
# 局限：本方法假设画面有明确主导背景色，适合 UI/扁平设计/单主体照片；
#       复杂多色照片（无单一主导色）的"主体/留白"判定会模糊，需结合边缘密度+主色板综合判断；
#       降采样到 ~128px 网格，细线条/小文字会被略微低估。
$bgBin = $colorCount.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1
$bgRgbParts = $bgBin.Key -split ','
# 用量化 bin 中心(floor*32+16)作背景参考，bin 内实际像素散布在 ±15 内
$bgR = [int]$bgRgbParts[0] + 16; $bgG = [int]$bgRgbParts[1] + 16; $bgB = [int]$bgRgbParts[2] + 16
$bgHex = ("#{0:X2}{1:X2}{2:X2}" -f [int]$bgRgbParts[0], [int]$bgRgbParts[1], [int]$bgRgbParts[2])

$GridMax = 128
$ms = [math]::Max($w, $h) / $GridMax
$mgw = [math]::Max(2, [math]::Floor($w / $ms))
$mgh = [math]::Max(2, [math]::Floor($h / $ms))
$mTotal = 0; $mSubject = 0; $mBlank = 0
for ($gy = 0; $gy -lt $mgh; $gy++) {
    $py = [math]::Min($h - 1, [math]::Floor($gy * $ms))
    for ($gx = 0; $gx -lt $mgw; $gx++) {
        $px = [math]::Min($w - 1, [math]::Floor($gx * $ms))
        $c = $bmp.GetPixel($px, $py)
        $dr = $c.R - $bgR; $dg = $c.G - $bgG; $db = $c.B - $bgB
        $dist = [math]::Sqrt($dr*$dr + $dg*$dg + $db*$db)
        $mTotal++
        if ($dist -gt 50) { $mSubject++ }
        elseif ($dist -lt 25) { $mBlank++ }
    }
}
$subjectPct = [math]::Round(100 * $mSubject / $mTotal, 1)
$blankPct = [math]::Round(100 * $mBlank / $mTotal, 1)
$mainColorCount = 0
foreach ($k in $colorCount.Keys) { if ($colorCount[$k] / $n -ge 0.02) { $mainColorCount++ } }
$out += "- 主体占比: ${subjectPct}%（前景主体面积/画面总面积，与背景色${bgHex}距离>50 的像素）"
$out += "- 留白率: ${blankPct}%（接近背景色${bgHex}的空白面积占比，距离<25 的像素）"
$out += "- 主色数量: ${mainColorCount} 种（8级量化主色板中占比≥2% 的色数）"

# ---- 4. EXIF 元数据（拍摄参数，若有） ----
$exif = @()
foreach ($prop in $bmp.PropertyItems) {
    $id = $prop.Id
    if ($id -eq 0x010F -or $id -eq 0x0110 -or $id -eq 0x829A -or $id -eq 0x8827 -or $id -eq 0x920A -or $id -eq 0x9003 -or $id -eq 0x0132) {
        try {
            if ($prop.Type -eq 2) { $val = [System.Text.Encoding]::ASCII.GetString($prop.Value).TrimEnd([char]0) }
            elseif ($prop.Type -eq 3) { $val = [System.BitConverter]::ToUInt16($prop.Value, 0) }
            elseif ($prop.Type -eq 5) { $val = [System.BitConverter]::ToUInt32($prop.Value, 0) / [System.BitConverter]::ToUInt32($prop.Value, 4) }
            else { $val = "type$($prop.Type)" }
            $exif += "$(switch ($id) {0x010F{'设备厂商'} 0x0110{'设备型号'} 0x829A{'曝光时间'} 0x8827{'ISO'} 0x920A{'焦距'} 0x9003{'原始时间'} 0x0132{'修改时间'} default {"$id"}})=$val"
        } catch {}
    }
}
if ($exif.Count -gt 0) { $out += "- EXIF: $($exif -join ' | ')" } else { $out += "- EXIF: 无（截图/导出图/已剥离）" }

# ---- 5. AI 使用提示 ----
$out += ""
$out += "【给推理模型的读法】按需取用：判断界面/截图→结合屏幕理解OCR取文字与坐标；判断图片内容→看主色板/亮度/边缘密度推风格；判断照片→看EXIF与构图参数。"

$bmp.Dispose()
$out -join "`n"

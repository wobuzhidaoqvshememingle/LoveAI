# morning_verify.ps1 — 通宵第二阶段（活G）明早自证脚本
# 覆盖第一阶段同名脚本。检查活A-F 产物/SHA1 + fallback 红线 + 进程状态。
# 运行：pwsh -NoProfile -ExecutionPolicy Bypass -File scripts\morning_verify.ps1
# 输出：每项 PASS/FAIL，最后 SUMMARY，exit 0=全过 / 1=有 FAIL

$ErrorActionPreference = "Stop"
$proj = Split-Path $PSScriptRoot -Parent   # scripts\ 的上一级 = LoveAI-v2（不再写死盘符）
$script:results = @()   # @{name; ok; msg}

function Check($name, $ok, $msg) {
    $script:results += [pscustomobject]@{ name = $name; ok = $ok; msg = $msg }
    $tag = if ($ok) { "PASS" } else { "FAIL" }
    Write-Output ("[{0}] {1}: {2}" -f $tag, $name, $msg)
}

function Sha1($path) {
    if (Test-Path -LiteralPath $path) {
        return (Get-FileHash -LiteralPath $path -Algorithm SHA1).Hash.ToUpper()
    }
    return ""
}

# ---------- 活A ----------
$a1 = "$proj\docs\bugfix_report_C1C18_20261027.md"
if (Test-Path -LiteralPath $a1) {
    $content = Get-Content -LiteralPath $a1 -Raw -Encoding utf8
    $rowCount = ([regex]::Matches($content, "\| C\d+ \|")).Count
    Check "活A bugfix报告存在且18项齐全" ($rowCount -eq 18) "rows=$rowCount sha1=$(Sha1 $a1)"
} else {
    Check "活A bugfix报告存在" $false "missing"
}

# ---------- 活B（2026-10-27 续跑修复后新 SHA1：wintypes/BITMAPINFO/ui_tree exit 三 bug 修复 + OCR 真实通道）----------
$b = "$proj\services\loveai_gpt\python\vision_collector.py"
if (Test-Path -LiteralPath $b) {
    $sha = Sha1 $b
    Check "活B vision_collector.py SHA1" ($sha -eq "0BA828E9D7013F37A8BAB6296A468ECF3483EC87") $sha
} else { Check "活B vision_collector.py 存在" $false "missing" }
$ut = "$proj\services\loveai_gpt\python\ui_tree.py"
if (Test-Path -LiteralPath $ut) {
    $sha = Sha1 $ut
    Check "活B ui_tree.py SHA1" ($sha -eq "A3B2A9727E0D5E23B506103B360A322A84F28B62") $sha
} else { Check "活B ui_tree.py 存在" $false "missing" }
$sr = "$proj\services\loveai_gpt\python\screen_read.py"
if (Test-Path -LiteralPath $sr) {
    $sha = Sha1 $sr
    Check "活B screen_read.py SHA1" ($sha -eq "C429C5D0C49D997D41C36D85056ED711F48D974C") $sha
} else { Check "活B screen_read.py 存在" $false "missing" }

# ---------- 活C ----------
$c = "$proj\services\loveai_gpt\python\wechat_db_export.py"
if (Test-Path -LiteralPath $c) {
    $sha = Sha1 $c
    Check "活C wechat_db_export.py SHA1" ($sha -eq "F492366ED81740DE92A052345A9910A6453AD50E") $sha
} else { Check "活C wechat_db_export.py 存在" $false "missing" }

# ---------- 活D ----------
$d = "$proj\services\loveai_gpt\python\real_data_smoke.py"
$dlog = "$proj\logs\real_data_smoke_out.txt"
if (Test-Path -LiteralPath $d) {
    $sha = Sha1 $d
    Check "活D real_data_smoke.py SHA1" ($sha -eq "7F4DF6E9DE0961F912E39AD4C72B2BF8631E0F5D") $sha
} else { Check "活D real_data_smoke.py 存在" $false "missing" }
if (Test-Path -LiteralPath $dlog) {
    $logtxt = Get-Content -LiteralPath $dlog -Raw -Encoding utf8
    Check "活D 运行日志含 ALL PASS" ($logtxt -match "ALL PASS") "log sha1=$(Sha1 $dlog)"
} else { Check "活D 运行日志存在" $false "missing" }

# ---------- 活E ----------
$e = "$proj\data\training\all_training_cleaned.jsonl"
$erep = "$proj\data\data_clean_report_20261027.md"
if (Test-Path -LiteralPath $e) {
    $sha = Sha1 $e
    $lines = (Get-Content -LiteralPath $e | Measure-Object -Line).Lines
    Check "活E cleaned 38104行 + SHA1" ($lines -eq 38104 -and $sha -eq "F67B4C3C3E1C82C4FAAA3836F77657C6A9F64602") "lines=$lines sha1=$sha"
} else { Check "活E cleaned 文件存在" $false "missing" }
Check "活E 清洗报告存在" (Test-Path -LiteralPath $erep) "sha1=$(Sha1 $erep)"

# ---------- 活F ----------
$f = "$proj\services\loveai_gpt\c\test_gpt_c_cfg.c"
$fexe = "$proj\services\loveai_gpt\c\test_gpt_c_cfg.exe"
if (Test-Path -LiteralPath $f) {
    $sha = Sha1 $f
    Check "活F test_gpt_c_cfg.c SHA1" ($sha -eq "EE2DE4983E2640332E3D820CABA05D3CF0F5FCA8") $sha
} else { Check "活F .c 存在" $false "missing" }
if (Test-Path -LiteralPath $fexe) {
    $sha = Sha1 $fexe
    Check "活F .exe SHA1" ($sha -eq "1C09550AA02D7740201D6DF3923575962781B9CE") $sha
} else { Check "活F .exe 存在" $false "missing" }

# ---------- 活F 收尾：D512/L8 权重导出（2026-10-27 续训至 step10000 后重导出，旧 step3000 版已备份 .bak_step3000）----------
$fbin = "$proj\models\loveai_gpt\weights_c_d512_l8.bin"
$fexp = "$proj\services\loveai_gpt\python\export_weights_v4_cfg.py"
if (Test-Path -LiteralPath $fbin) {
    $sha = Sha1 $fbin
    Check "活F D512/L8 权重导出 SHA1 (step10000)" ($sha -eq "EAA9280B36171541D0A94C2381792A5C8EE713D2") $sha
} else { Check "活F D512/L8 权重存在" $false "missing" }
if (Test-Path -LiteralPath $fexp) {
    $sha = Sha1 $fexp
    Check "活F export_weights_v4_cfg.py SHA1" ($sha -eq "B4B6B5C27C0B797CC78E5E1D3C6B643C62281206") $sha
} else { Check "活F export 脚本存在" $false "missing" }

# ---------- 红线 ----------
$fb = "$proj\models\loveai_gpt\weights_c_v4.bin"
if (Test-Path -LiteralPath $fb) {
    $sha = Sha1 $fb
    Check "红线 fallback weights_c_v4.bin 未变" ($sha.StartsWith("4EA9E82CD2823EA1")) $sha
} else { Check "红线 fallback 文件存在" $false "missing" }

# ---------- 子代理 P1-6/7/8/12 四任务产物（2026-10-27 交接加固） ----------
$p7 = "$proj\app\widgets\common\crisis_gender_panel.py"
$p7f = "$proj\app\service_facade.py"
$p7w = "$proj\app\widgets\main_window.py"
foreach ($t in @(
    @{n="P1-7 crisis_gender_panel.py"; p=$p7;  s="A89EECB4038F74A3635CB277BF76373619E0D2B1"},
    @{n="P1-7 service_facade.py";      p=$p7f; s="AD9ECCD8FED0D49C6BF3DFABA0F910A796F08D3B"},
    @{n="P1-7 main_window.py";         p=$p7w; s="425F5DB2938BDBB831FBF9A9E1E6E60CCF60FA19"}
)) {
    if (Test-Path -LiteralPath $t.p) {
        $sha = Sha1 $t.p
        Check $t.n ($sha -eq $t.s) $sha
    } else { Check $t.n $false "missing" }
}
$c1 = "$proj\desktop-pet-electron\renderer\js\app.js"
$c2 = "$proj\desktop-pet-electron\renderer\js\tts.js"
$c3 = "$proj\desktop-pet-electron\renderer\js\memory_continuity.js"
foreach ($t in @(
    @{n="P1-12 app.js";                    p=$c1; s="394634E736A1013A33072C997A314EEDDE6D025C"},
    @{n="P1-12 tts.js";                    p=$c2; s="90E9B414F20C6B3C874E52D845F48697DB91350A"},
    @{n="P1-12 memory_continuity.js";      p=$c3; s="868DC02751DB7C02BDD057A228350A4CF9494FDA"}
)) {
    if (Test-Path -LiteralPath $t.p) {
        $sha = Sha1 $t.p
        Check $t.n ($sha -eq $t.s) $sha
    } else { Check $t.n $false "missing" }
}
$d1 = "$proj\desktop-pet-electron\digital-human\config.json"
if (Test-Path -LiteralPath $d1) {
    $sha = Sha1 $d1
    Check "P1-6 digital-human config.json (mode=local)" ($sha -eq "770E31E043EFB62AA099FA0CBC81435E5A953A52") $sha
} else { Check "P1-6 digital-human config.json 存在" $false "missing" }
$b1 = "$proj\docs\交接与需求\_evidence_167812\verify_taskB_final.py"
$d2 = "$proj\docs\交接与需求\_evidence_167812\lp_frame_out.png"
foreach ($t in @(
    @{n="P1-8 verify_taskB_final.py";  p=$b1; s="47C97E48774BCA12A79903699CB5B1818D8ACF9E"},
    @{n="P1-6 lp_frame_out.png";       p=$d2; s="5C0611EF00F9276A359EC4E8ACA97B8ED9392E95"}
)) {
    if (Test-Path -LiteralPath $t.p) {
        $sha = Sha1 $t.p
        Check $t.n ($sha -eq $t.s) $sha
    } else { Check $t.n $false "missing" }
}

# ---------- 进程状态（只报告不动作） ----------
$alive = @()
foreach ($id in @(1900, 19812)) {
    $p = Get-Process -Id $id -ErrorAction SilentlyContinue
    if ($p) { $alive += "PID $id 存活($($p.ProcessName))" }
}
if ($alive.Count -eq 0) {
    Check "进程监工 PID1900/19812" $true "均不在运行（如实记录，未重启）"
} else {
    Check "进程监工 PID1900/19812" $false ($alive -join "; ")
}

# ---------- colibri 服务状态（只报告不判 FAIL；明早按需启停） ----------
$coli = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($null -ne $coli) {
    Check "colibri 服务 8000" $true "监听中 PID=$($coli.OwningProcess)"
} else {
    Check "colibri 服务 8000" $true "未监听（按需启停；重启命令见第三批报告 7.2）"
}

# ---------- 第四批产物（2026-10-28 巡盘加固；子任务1 franken_ocr + 子任务3 colibri + 深化） ----------
$fev = "$proj\docs\证据_franken_ocr识别_20261027.txt"
Check "第四批 franken_ocr 证据文件存在" (Test-Path -LiteralPath $fev) "sha1=$(Sha1 $fev)"
$fw = "$proj\tools\franken_ocr\models\unlimited-ocr.v0.7.0.int8.focrq"
if (Test-Path -LiteralPath $fw) {
    $sha256 = (Get-FileHash -LiteralPath $fw -Algorithm SHA256).Hash.ToUpper()
    Check "第四批 franken 重组权重 SHA256" ($sha256 -eq "573340710167697891BF52DFA4CBB5D0A02A68F3011C01F8EF83FD34622FB592") $sha256
} else { Check "第四批 franken 重组权重存在" $false "missing" }
$of = "$proj\services\loveai_gpt\python\ocr_franken.py"
Check "第四批 ocr_franken.py 存在" (Test-Path -LiteralPath $of) "sha1=$(Sha1 $of)"
$rep3 = "$proj\docs\第三批落库_ColibriMoE_20261027.md"
if (Test-Path -LiteralPath $rep3) {
    $t3 = Get-Content -LiteralPath $rep3 -Raw -Encoding utf8
    Check "第三批报告含端到端实测章节" ($t3 -match "端到端实测") "sha1=$(Sha1 $rep3)"
} else { Check "第三批报告存在" $false "missing" }
$rep4 = "$proj\docs\第四批落库_剩余任务_20261027.md"
Check "第四批总交付报告存在" (Test-Path -LiteralPath $rep4) "sha1=$(Sha1 $rep4)"

# ---------- 第五批对账产物（需求日志-代码双向对账 2026-10-28 凌晨场） ----------
$gap = "$proj\docs\需求日志对账缺口_20261028.md"
Check "对账缺口汇总文档存在" (Test-Path -LiteralPath $gap) "sha1=$(Sha1 $gap)"
$plan = "$proj\docs\对账缺口处理方案_20261028.md"
Check "对账缺口处理方案存在" (Test-Path -LiteralPath $plan) "sha1=$(Sha1 $plan)"
$shards = @("A","B","C","D")
foreach ($sh in $shards) {
    $sp = "$proj\docs\交接与需求\_对账_分片$sh.md"
    Check "对账分片$sh 存在" (Test-Path -LiteralPath $sp) "sha1=$(Sha1 $sp)"
}

# ---------- 自证清单 ----------
$g = "$proj\docs\通宵自证清单_20261027.md"
Check "活G 自证清单存在" (Test-Path -LiteralPath $g) "sha1=$(Sha1 $g)"

# ---------- 汇总 ----------
Write-Output ""
Write-Output "=== SUMMARY ==="
$fail = @($results | Where-Object { -not $_.ok })
$pass = $results.Count - $fail.Count
Write-Output ("{0}/{1} PASS" -f $pass, $results.Count)
if ($fail.Count -gt 0) {
    Write-Output "FAIL 项:"
    foreach ($r in $fail) { Write-Output ("  - {0}: {1}" -f $r.name, $r.msg) }
    exit 1
}
Write-Output "ALL PASS"
exit 0

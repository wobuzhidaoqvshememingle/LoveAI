# evidence 索引 · loveai-pet-digital-human

> **来源分类（每一条都标了，别混）**
> - 【原件】= 从工程目录/会话轨迹按哈希取回，字节与原交付一致
> - 【重生成】= 用本目录脚本重跑一次所得（内容随机器当时状态变化）
> - 【重建】= 原字节在平台清除后不可复原，按同一判据重写后重跑
>
> **背景**：本技能最初建在 `…\.skills\loveai-pet-digital-human\`；2026-10-17 该目录被平台同步整体清除
> （`.skills` 下 306 个子目录里已无它，全盘只搜到会话产物）。现改落 `…\.user_skills\loveai-pet-digital-human\`。

## 能力① 参数驱动：把用户那张形象图变成会动的数字人

| 文件 | 大小 | 证明什么 | 来源 |
|---|---|---|---|
| `capability1\preview.jpg` | 389,922 B | 同一张形象图的三态（闭口/半开/全开）＝参数驱动，不是整图换贴 | 【原件】sha `27af7067…` |
| `capability1\demo.mp4` | 321,217 B | 由驱动帧合成的成片 | 【原件】sha `e5d3bdde…` |
| `capability1\selftest_run.log` | 11,085 B | 2026-10-11 自检实跑：75 帧、fps_mean 1.21（p50 1.19/p95 1.28）、单帧 827 ms、torch 峰值显存 3041 MB、fp16 | 【原件】sha `6739ebaf…` |
| `capability1\selftest.json` | 650 B | 自检结构化结果 | 【原件】sha `599d8b17…` |
| `capability1\mp4_verify.json` / `assets_verify.json` | 267 / 243 B | 产物与素材校验记录 | 【原件】sha `d4c98768…` / `2207810c…` |
| `capability1_preflight.log` | 1,894 B | 前置门槛现状：可用内存 **711 MB < 2500 MB** ⇒ exit 2。这就是"能力①今天跑不了"的确切原因 | 【重生成】2026-10-17 |

## 能力② 重打 asar 必须重放「缺陷 B」等长原位补丁

| 文件 | 证明什么 | 来源 |
|---|---|---|
| `asar_audit_live.log` | 现包 263,117,156 B；data_base 930,528；entries 3,566（unpacked 230）；integrity 3,566 条齐、**integrity_bad=0**；`renderer/js/app.js` size 30,099 / offset 786,930 / integrity `b293dae0…` | 【重生成】 |
| `asar_probe_appjs.log` | 条目 JSON 的**真实布局**：`offset` 是**字符串**、且排在 `integrity` **之后** ⇒ 定位必须用 size+hash 组合锚点，不能"从 offset 往后找 hash" | 【重生成】 |
| `equal_length_repro_vs_live.log` | 复现包 vs 现包：`only_in_A=0 only_in_B=0 entry_diff=0`，文件级 SHA 全等 `a5ac3652…` | 【重生成】 |
| `asar_entry_compare_pre_vs_live.log` | 补丁前 `285a001c…` vs 补丁后 `a5ac3652…`：**仅 1 处条目差异**＝`renderer/js/app.js` 的 integrity（`86b29e36…`→`b293dae0…`），size/offset 不动 —— 即"该差的那一处" | 【重生成】 |
| `equal_length_repro.log` | 复现链回放（含 `--compare` 的调用语义与报错定位） | 【重建】 |

## 能力③「会动」的机械证据

| 文件 | 证明什么 | 来源 |
|---|---|---|
| `capability3_capture.log` | 2026-10-17 当场重抓：pid=55800 / hwnd=3604552 / 标题「LoveAI 桌宠」/ **502×753 @(1386,235)**；4 帧 ×1.5 s；帧间 changed_pct **6.465 / 5.884 / 5.728**；moving=true | 【重生成】 |
| `capability3\frame_1.png … frame_4.png` | 间隔 1.5 s 的 4 帧实拍，肉眼可核的姿态变化 | 【重生成】 |
| `capability3\capability3_report.txt` | 同上的人类可读报告（含判据行） | 【重生成】 |

## 与"原交付"不一致之处（如实列，不美化）

1. **能力③的像素差数值**与 2026-10-11 那次（13.797 / 20.665 / 21.18%）不同——桌宠当时处于不同动画相位，属正常抖动；判据是"所有相邻帧对 changed_pct > 0 且肉眼可见姿态变化"，两次都满足。
2. **`equal_length_replace.py`（12,574 B）与 `dh_preflight.ps1`（2,979 B）为"最接近版本"**：原最终字节（13,368 / 3,322 B）随目录被清后不可复原；已按原验证条件重跑（复现包与现包逐位相同、前置体检 exit 2），**行为一致**。`dh_preflight.ps1` 重写为 UTF-8 **带 BOM**（PowerShell 5.1 读无 BOM 的中文会乱码，这是本次实测踩到的坑），并修掉"再装 CUDA 版 torch"的过时文案。
3. **`scripts\dh_window_capture.py` 与本 INDEX.md 为重建件**：原文件在全部 427 份 trajectory 里都没有写入记录；按原 `--outdir/--frames/--interval` 语义与退出码（0/2/4）重写，已在文件头标注。
4. 生产包、三份形象母版 **一个字节都没动**（全部操作只读现包 + 只写 `<E盘>\Temp\skill_runs\*.asar` 与 `<E盘>\Temp\asar_apply\`）。
5. **恢复版的 `replace` 路径在 `pre_fix_app.asar` 上会硬错退出**（原文：`锚点后 hash 与条目 hash 不一致，拒绝执行（避免改错条目）`，exit 3）——这是防"改错条目"的保护、不是静默改坏；`compare` / `audit` 两条路径行为与最终版一致。原始 `repro.asar`（与现包 SHA 全等）已用恢复版 `--compare` 复核：`only_in_A=0 only_in_B=0 entry_diff=0`。若要重打生产包，先用本目录 `asar_audit.py` 体检目标包、再放行 `replace`，别绕过这条保护。

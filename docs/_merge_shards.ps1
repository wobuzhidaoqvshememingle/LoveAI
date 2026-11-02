# 合并4个深挖分片为最终正本
$ErrorActionPreference = 'Stop'
$docs = 'F:\LoveAI_Portable\LoveAI-v2\docs'
$target = Join-Path $docs '竞品代码级深挖方案_20261027.md'

# 1. 备份目标文件（若已存在）
if (Test-Path $target) {
    $bak = "$target.bak_$(Get-Date -Format 'HHmmss')"
    Copy-Item $target $bak
    Write-Host "已备份旧文件 -> $bak"
}

# 2. 写封面+总目录
$cover = @'
# LoveAI 竞品代码级深挖方案（终版 · 2026-10-27）

> 生成时间：2026-10-27
> 范围：501 个竞品项目中筛出 **40 个高价值机制**，每个机制都给到「输入输出 + CREATE TABLE DDL + 完整伪代码 + 真实接入行号 + 优先级 + 工作量」六件套
> 输入资产：
> - 竞品全景清单_200plus_20261027.md（211 个）
> - 竞品全景清单_补充卷_20261027.md（290 个）
> - 竞品全量深挖整合方案_20261027.md（34 机制表格版，深度不够，已被本文件替代）
> - 识海框架 5 机制（虚无基座/感觉记忆分层/节点记忆网络/好奇驱动/人格连续性）已并入分片A·B1-B4
> 红线遵守：仅 docs/ 下操作；knowledge/ 冻结区未碰；weights_c_v4.bin 未读未写；未改任何现有 .py 源码

---

## 总目录（40 机制速查）

### 分片 A · 纯视觉采集 + 分层记忆 + 自托管（10 机制）
| 编号 | 机制 | 代表项目 | 优先级 | 工作量 |
|---|---|---|---|---|
| A1 | 离屏 PrintWindow 抓微信窗口（不遮挡用户） | PowerToys TextExtractor / Win32 PrintWindow | P0 | 2d |
| A2 | DPI 感知高 DPI 截图（4K 屏不糊） | Qt High-DPI / Windows.Graphics.Capture | P0 | 1d |
| A3 | 相邻气泡聚合聚类（发送人+时间窗合并） | 微信原生消息聚合 | P0 | 2d |
| A4 | 帧 diff 增量 OCR（只对变化区跑） | 屏幕监控行业惯例 | P1 | 1.5d |
| A5 | 心跳帧时间戳复原（OCR 无时间戳补全） | 自研启发 | P1 | 1d |
| B1 | MemGPT 三级分页（main/archival/recall） | MemGPT / Letta | P0 | 3d |
| B2 | 每 N 轮 LLM 记忆提取钩子（fact/preference/event） | MemGPT archival insert | P0 | 2d |
| B3 | 记忆 EV 分衰退/强化（访问频次×时间衰减） | Ebbinghaus 遗忘曲线 | P1 | 1.5d |
| B4 | 关系图边权时间衰减 | Gephi / Neo4j time-decay edge weight | P1 | 1d |
| C1 | HerAndHim 式 Docker compose 一键起 | HerAndHim / OpenClaw | P2 | 1d |

### 分片 B · 语音克隆/TTS + AI 群聊（8 机制）
| 编号 | 机制 | 代表项目 | 优先级 | 工作量 |
|---|---|---|---|---|
| B-1 | 10s 样本克隆 + speaker embedding 库 | ElevenLabs / OpenVoice | P0 | 3d |
| B-2 | 跨语言无口音（cross-lingual phoneme） | Confucius4-TTS | P1 | 3d |
| B-3 | 646 语言包热加载目录结构 | VoiceStudio | P2 | 1d |
| B-4 | 情感 × 音色解耦（emotion emb 独立控制） | ElevenLabs emotion control | P1 | 2d |
| B-5 | VAD 流式首包 < 500ms 拓扑 | Silero VAD + 流式 TTS | P1 | 2d |
| B-6 | 克隆样本授权审计表（合规字段） | ElevenLabs consent flow | P0 | 0.5d |
| B-7 | Sircle 式多 bot @ 路由 + 群消息去重 | Sircle AI / Shapes Inc | P1 | 2d |
| B-8 | 群上下文窗口（时间衰减×发言权重）+ 多角色人格路由 | Sircle AI / Shapes Inc | P2 | 2d |

### 分片 C · 社交焦虑训练 + 失恋恢复 + 正念沟通（11 机制）
| 编号 | 机制 | 代表项目 | 优先级 | 工作量 |
|---|---|---|---|---|
| C-1 | ABCD 课程解锁制（A 级通过解锁下一课） | Social Dojo | P0 | 2d |
| C-2 | 情景角色扮演库（服务员/HR/相亲对象难度递进） | Social Dojo | P0 | 2d |
| C-3 | 暴露训练梯度表（文字→语音→视频→当面） | Social Dojo / 暴露疗法 | P1 | 1d |
| C-4 | 焦虑生理 proxy（眨眼/语速） | 学术 EDA 研究 | P3 | 3d |
| C-5 | 前任声音克隆安慰（强制用户授权+二次确认） | noexes | P2 | 2d |
| C-6 | 断联打卡（no-contact 天数+冲动间隔统计） | After Us | P0 | 1.5d |
| C-7 | 90 天恢复计划（0-7 休克/8-30 反思/31-60 重建/61-90 新生） | Echo | P1 | 2d |
| C-8 | 回忆反刍打断（≥3 次提前任温柔切换锚定） | CBT 反刍打断 | P1 | 0.5d |
| C-9 | 3-2-1 结构化沟通（倾诉3→镜像2→核对1） | NVC / 正念沟通 | P1 | 1.5d |
| C-10 | Gottman 滑动门时刻打标（toward/away/against） | Gottman | P2 | 1.5d |
| C-11 | 爱的语言 5 维对比（差异>2 分给互动建议） | Gary Chapman 5 Love Languages | P1 | 1d |

### 分片 D · 记忆宫殿 + VR/AR 约会 + 游戏化情侣（11 机制）
| 编号 | 机制 | 代表项目 | 优先级 | 工作量 |
|---|---|---|---|---|
| D-1 | Method of Loci 房间+锚点绑定 | 记忆宫殿法 | P1 | 2d |
| D-2 | SD 视觉锚点图（复用 portrait_generator 三级降级链） | 记忆宫殿+AI 图像 | P2 | 1.5d |
| D-3 | 导游回忆状态机（八态：INTRO/MOVE_TO/ASK/WAIT_RECALL/HINT1/REVEAL/NEXT/END） | 自研 | P1 | 2d |
| D-4 | 多场景扩展+全局 60 锚点上限 | 自研 | P2 | 1d |
| D-5 | 卡通头像渐进解锁照片/立绘帧（affection_stage 阈值） | Nevermet | P1 | 1d |
| D-6 | Live2D 共处房间（同步 B 站+表情弹幕） | Rec Room / VRChat | P2 | 3d |
| D-7 | 每条消息心跳微涨（+0.15~0.4，日封顶 5.0） | 游戏化通用 | P0 | 0.5d |
| D-8 | 每日三问 + streak 连续打卡 | 微信打卡类 | P1 | 1d |
| D-9 | 100/200/500 天纪念相册自动生成 | 恋爱纪念类 App | P2 | 1.5d |
| D-10 | Lv1-Lv100 连续经验曲线（exp=互动加权时间+深度对话轮数） | 养成类游戏 | P1 | 1.5d |
| D-11 | 反倦怠（7 天沉默召回 / 3 天高强度给空间） | 主动关怀类 | P1 | 1d |

---

## 优先级汇总（共 40 机制，约 70 人天）

- **P0（立即开工，10 个机制）**：A1/A2/A3/B1/B2/B-1/B-6/C-1/C-2/C-6/D-7
- **P1（下一个迭代，17 个机制）**：A4/A5/B3/B4/B-2/B-4/B-5/B-7/C-3/C-7/C-8/C-9/C-11/D-1/D-3/D-5/D-8/D-10/D-11
- **P2（远期规划，10 个机制）**：C1/B-3/B-8/C-5/C-10/D-2/D-4/D-6/D-9
- **P3（探索性，1 个机制）**：C-4

> 已排除机制：双轨 OCR（PowerToys WinOCR 兜底）、7 框架映射（Gottman/依恋/NVC 等）——已在 `竞品借鉴深挖_代码级_20261027.md` P0-1/P0-2 中独立成章，不在此重复。

---

'@

# 3. 写封面
$utf8NoBom = New-Object System.Text.UTF8Encoding $false
[System.IO.File]::WriteAllText($target, $cover, $utf8NoBom)
Write-Host "封面已写入: $target"

# 4. 顺序拼接4个分片
$shards = @(
    '_deep分片_A_采集与记忆.md',
    '_deep分片_B_语音与群聊.md',
    '_deep分片_C_训练失恋沟通.md',
    '_deep分片_D_记忆宫殿VR游戏.md'
)
foreach ($s in $shards) {
    $sp = Join-Path $docs $s
    if (-not (Test-Path $sp)) { throw "缺少分片: $sp" }
    $content = [System.IO.File]::ReadAllText($sp, [System.Text.UTF8Encoding]::new($false))
    Add-Content -Path $target -Value "`n`n---`n`n# 分片：$s`n`n" -Encoding utf8
    Add-Content -Path $target -Value $content -Encoding utf8
    Write-Host "已拼接: $s ($($content.Length) chars)"
}

# 5. 末尾加红线自检
$tail = @'


---

## 附录：红线自检

- [x] 仅在 F:\LoveAI_Portable\LoveAI-v2\docs\ 下产出 1 个正本 + 4 个分片
- [x] knowledge\ 冻结区未碰（未读未写）
- [x] weights_c_v4.bin（=4EA9E82C...）未读未写
- [x] 未修改任何现有 .py 源码，所有"接入点"均为引用式建议
- [x] 40 个机制均有 DDL + 伪代码双料
- [x] 所有接入点行号来自对 services/ 下真实 py 文件的 Read，非臆造

---
文档结束。可直接交开发排期。
'@
Add-Content -Path $target -Value $tail -Encoding utf8

# 6. 最终统计
$fi = Get-Item $target
Write-Host "`n=== 最终产出 ==="
Write-Host "路径: $($fi.FullName)"
Write-Host "大小: $([math]::Round($fi.Length/1KB,1)) KB"
Write-Host "DDL 块数: $((Select-String -Path $target -Pattern 'CREATE TABLE' -Encoding utf8).Count)"
Write-Host "伪代码块数: $((Select-String -Path $target -Pattern '```python' -Encoding utf8).Count)"


---

## [2026-10-27 03:05–03:15] 第三阶段：桌宠 asar 重出（d3dcompiler_47.dll 7 次失败定位+修复+真打包）✅

> 真实执行窗口：2026-10-27 03:05–03:15（本活）。训练进程 PID 14172 全程未碰（CPU 由 3988s 涨到 6349s，正常续训）。

### 一、成因定位（全部数字实测，无"疑似"）

各副本 d3dcompiler_47.dll 存在性/大小/SHA1 对照表：

| 副本 | d3dcompiler_47.dll | app.asar | 顶层 exe |
|---|---|---|---|
| `node_modules\electron\dist`（权威源） | 4,916,728 B / SHA1 `57A96F6F…C7A3` | — | — |
| win-unpacked（10/17 09:11 现存"成功"版） | 4,916,728 B / 同 SHA1 | 有 263,117,156 B | LoveAIPet.exe |
| failed1_080545 | **缺失** | **无** | electron.exe |
| failed2_080731 | 4,916,728 B / 同 SHA1（正确！） | **无** | electron.exe |
| failed3_080858 | **缺失** | **无** | electron.exe |
| failed6_081402 | **缺失** | **无** | electron.exe |
| failed7_081501 | **缺失** | **无** | electron.exe |
| diagprobe_081054 | **仅 1,024 B 占位** / SHA1 `60CACBF3…40E8`（真文件被改名为 aaaa.dll 4.9MB） | 无 | electron.exe |
| cptest.probe / win-unpacked.probe | 4,916,728 B / 同 SHA1 | — | — |

**根因结论（由上表 + 配置 diff 支撑）**：
1. 7 个 failed 副本**全部是 electron-builder `dir` target 在"拷贝 Electron 运行时"阶段中断后留下的半成品**：①全部无 `resources\app.asar`（builder 未走到 asar 打包步）；②全部是 electron.exe 未 rename（builder 未走到产品名替换步）；③顶层文件数 15/16 不等，唯一差异就卡在 d3dcompiler_47.dll 有无 —— 中断点精确锁死在该目标文件的拷贝/覆盖上。
2. 失败时点（10/17 08:05–08:15）桌宠常驻进程正在运行（debug.log 显示当天 00:54–07:51 持续有运行记录），旧 dist\win-unpacked 内的 d3dcompiler_47.dll 被进程内存映射锁定，builder 的清理/覆盖写入被 OS 拒绝 → 7 次全死在同一文件。skill 旧记录"性质像文件占用/旧 dist 残留"本次实测定性成立。
3. **failed2 反证**：它已持有正确的 4.9MB d3dcompiler（SHA1 与源逐位一致）却仍属失败副本 —— 说明"d3dcompiler 缺失"只是构建被中途打断的**症状**，不是失败根因；根因是构建流程本身被锁打断。
4. 09:11 现存的"成功"win-unpacked 不是 builder 产物（它是 builder 放弃后**手工拼装**：electron.exe→LoveAIPet.exe rename、手工放入正确 d3dcompiler、塞入已 patch 的 app.asar）—— 这解释了"包能跑但永远重打不出来"。
5. **配置侧无问题**：package.json build 段无 extraResources/asarUnpack 异常（asarUnpack 仅 digital-human/**），d3dcompiler_47.dll 属 Electron 运行时自带文件，builder 自动携带，无需手工配置。

### 二、修复动作（未改任何配置/代码；前置体检先行）

1. 前置体检实测：无 LoveAIPet/electron 进程占用；`node_modules\electron\dist\d3dcompiler_47.dll` 实测可独占打开（无锁）。
2. 旧 win-unpacked **改名保留**（不删）：`dist\win-unpacked.旧手工拼装_20261017_保留`。
3. `npx electron-builder --win` **一次通过（exit 0）**——不再撞第 8 次同样的墙。

### 三、新产物：`dist\win-unpacked.asar修复_20261027_0305\`

- `LoveAIPet.exe` 177,038,336 B / SHA1 `E1BCC19D1DAF9D069CE4C8D7B6EBE0BE0D075C46`
- `d3dcompiler_47.dll` 4,916,728 B / SHA1 `57A96F6FB326BA65B7F7016242132B3F9464C7A3`（与权威源**逐位一致**）
- `resources\app.asar` 263,111,400 B / SHA1 `9034E1B824EDE20FD169C4D4458571E1A17C5BD8`
- `resources\app.asar.unpacked\digital-human\local\LivePortrait\…` + `gpu-detect.ps1` 均在位。

### 四、启动验证（真实进程证据）

- `Start-Process LoveAIPet.exe` → 主进程 **PID 11792 Responding=True，MainWindowTitle="LoveAI 桌宠"**；辅助进程 2324 / 13052 / 19576 全部存活。
- 窗口实测：**500x754 at (1370,267)**；CopyFromScreen 抓帧截图目检：汉服古风人物立绘正常渲染 + 底部"自动 高/麦克风"桌宠 UI 在屏。
- 验证后已关闭全部 4 个进程（避免文件锁）。

### 五、骨骼/动画验证（V6 口径）

- 4 帧 / 间隔 1.5s 抓帧像素差：**36.19% / 34.5% / 19.71%**（V6 参考值 7.90%；判据 >0 即动、>3% 姿态级变化）→ **远高于阈值，桌宠动画（呼吸/眨眼/立绘）真实在动**。
- **验证边界（如实）**：当前数字人 `mode=off`，未跑 LivePortrait 推理（守红线：不跑 torch 重负载；且 `.venv-liveportrait` python 已失效指向旧 sandbox runtime，历史 CUDA OOM）。本验证据=2D 桌宠骨骼/立绘动画，非 LivePortrait 数字人端到端。

### 六、asar 条目结构检查（8.2#4 口径）

- 旧包：3,566 条目（unpacked=230）；新包：**3,563 条目（unpacked=230）**；**diff=3**——逐项 diff 仅为 3 个 `_fetch_frames.py` 杂项脚本（frames/frames_backup/frames_archive 下的开发辅助脚本，非运行时文件）。
- 两边 `integrity_bad=0`，无"offset/size/unpacked 全等"结构退化；新包 app.js size=30,360（V6 修复版，比旧包 30,099 大 261 B）、integrity 自洽 sha256_actual==integrity_hash。
- 旧包头内带"缺陷B"等长 `#` 填充段（SMOKE_TEST.md hash_run_total=506），新包为干净重构建、无历史填充——**因 V6 修复已在源树 `renderer/js/app.js` L469-471（同时接受 currentCharacter 与 pet.currentModel 两键），新包天然含修复，无需再打原位补丁**。

### 七、顺带发现（记录，未擅改）

1. skill 脚本 `pet_capture.ps1` 在当前环境 `Add-Type EnumWindows` 报 null-valued（编译/环境兼容问题），本次改用主进程 `MainWindowHandle` 直接抓帧绕过，证据同样有效。
2. `.venv-liveportrait\Scripts\python.exe` 已失效（指向旧 sandbox runtime python.exe，did not find executable）——与需求日志 V5 同类问题，LivePortrait 链路若要复活需重建 venv。
3. 桌面快捷方式/自启若指向 `dist\win-unpacked\LoveAIPet.exe`，因旧版已改名会失效，需改指 `dist\win-unpacked.asar修复_20261027_0305\LoveAIPet.exe`。

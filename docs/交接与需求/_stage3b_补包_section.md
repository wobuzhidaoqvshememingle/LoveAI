
---

## [2026-10-27 03:23–03:28] 第三阶段补包：P1-5 settings.json 统一进打包态（8.2#5 闭环）✅

> 接续上一段桌宠 asar 重出。源树已落地 main.js `app.setPath('userData', …loveai-desktop-pet)`（SHA1 `1A3F776E…BD3E`，备份 main.js.bak_统一_20261027），上一产物打包时此修复尚未进源树，两活不一致 → 本段在源树现状上重打一次，使打包态与 dev 态 settings.json 同源。

### 一、重打前置（同法，未撞第 8 次墙）
- 体检：无 LoveAIPet/electron 进程；`dist\win-unpacked` 不存在（上次产物已改名保留）；旧产物 `win-unpacked.asar修复_20261027_0305` 完整未动。
- `npx electron-builder --win` **exit 0 一次通过**。

### 二、新产物：`dist\win-unpacked.asar修复2_20261027_0323\`
- `LoveAIPet.exe` 177,038,336 B / SHA1 `E1BCC19D1DAF9D069CE4C8D7B6EBE0BE0D075C46`
- `d3dcompiler_47.dll` 4,916,728 B / SHA1 `57A96F6FB326BA65B7F7016242132B3F9464C7A3`（与权威源逐位一致）
- `resources\app.asar` 263,112,662 B / SHA1 `764DE3E2EBB242AF17A8C582BE9D15D200296BEF`（比上包 263,111,400 大 1,262 B = main.js 新增注释+setPath 行）
- **包内 main.js 解包实测**：`asar extract-file` 取出，SHA1 `1A3F776E…BD3E` 与源树逐位一致；L29 = `app.setPath('userData', path.join(app.getPath('appData'), 'loveai-desktop-pet'))`。

### 三、启动验证
- 主进程 **PID 19044 Responding=True，MainWindowTitle="LoveAI 桌宠"**；辅助进程 17952 / 19104 / 20088 全部存活。
- 窗口 502x754 at (1391,-13)。

### 四、骨骼/动画验证（同口径）
4 帧 / 1.5s 帧间像素差：**32.90% / 30.03% / 19.52%**（阈值 >0/>3%）→ 动画真实在动。

### 五、settings 统一生效验证（本段新增）
- **`%APPDATA%\LoveAIPet` 不存在**（打包态默认会落到这；修复未生效的话此处应被建出）——反证 setPath 已生效。
- `%APPDATA%\loveai-desktop-pet\` 下本次运行新建：`blob_storage`（03:24:23）、`Preferences`（03:24:33）——Electron userData 目录特征项，证明 userData 钉死到本目录。
- `settings.json`（547 B）被读写：window.x=1113 / y=-10 与本次窗口位置吻合，dev/打包同一份 settings.json 已打通。

### 六、边界与残留
- 验证实例 4 进程已全部关闭；训练 PID 14172 全程未碰（CPU 至 11625s）。
- `dist\_tmp_check_mainjs\main.js`（新包解出的实物证据）因句柄占用未能删除/进回收站，留作证据，无害。
- LivePortrait 数字人端到端仍未验（mode=off，守红线）。

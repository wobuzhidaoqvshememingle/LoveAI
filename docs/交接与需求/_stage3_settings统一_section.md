
---

## 第三阶段 · 子任务 8.2#5 dev/打包态 settings.json 统一（L522）

- 时间锚点：2026-10-27（凌晨续训窗口内，纯文件读写+轻量 node --check，未启 torch）
- 执行：子代理 s_000pmLuFaeN
- 状态：✅ 已落地（代码补丁 + 迁移 + 验证三件套齐全）

### 一、真实枚举（严格排除 node_modules/dist/.vscode/_c2f_merge/skills_archive/docs/digital-human/.venv/.bak）

| # | 路径 | 大小(B) | mtime | SHA1 | 角色 |
|---|---|---|---|---|---|
| 1 | C:\Users\87433\AppData\Roaming\Electron\settings.json | 547 | 2026-10-22 20:14:04 | 7FF3FB0EC7FE80797F74CCC24DCCCC98D7F3D148 | **dev 态真实 settings.json**（npm start 走 `electron electron/main.js` 不加载 package.json，appName 退回 "Electron"） |
| 2 | C:\Users\87433\AppData\Roaming\Electron\settings.json.mainagent_bak_20261017_181905 | 546 | 2026-10-11 01:46:19 | FCBF7AEF17EED245F748CA029AA2C0BDE6F43891 | dev 态历史备份（window.x=1032,y=69，与现网 x=1113,y=-10 仅窗口位置差） |
| 3 | C:\Users\87433\AppData\Roaming\loveai-desktop-pet\settings.json | 不存在（统一前） | — | — | 历史旧打包 userData，只剩 Cache/Local Storage/digital-human，**无 settings.json** |
| 4 | C:\Users\87433\AppData\Roaming\LoveAIPet\ | 整个目录不存在 | — | — | 新 productName 打包 userData，从未跑过打包态 |
| 5 | F:\LoveAI_Portable\LoveAI-v2\data\pet_shared.json | 323 | 2026-10-17 11:49:05 | FE25F226F8DFF489AB32D805F2BCDE284A534CA1 | 主程序投影共享配置（LOVEAI_PET_SHARED 注入） |
| 6 | F:\LoveAI_Portable\LoveAI-v2\config.json | 3804 | 2026-10-12 08:41:35 | 894A537579E2040582A96C10B3DA47DC128CF4CC | 主配置，pet 段为单一事实源 |
| 7 | F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\electron\settings-store.js | 4977 | 2026-10-10 20:30:32 | DF6135ADA1DB4BAA1B1EC99B0750A3F9EE4748E6 | JS 侧默认值 DEFAULT_SETTINGS 定义处 |
| 8 | F:\LoveAI_Portable\LoveAI-v2\app\pet_config.py | 8279 | 2026-10-23 21:07:53 | 265F2EE09300259AE4CBE16425BD6336781389B1 | Python 侧 _DEFAULT_PET 与投影/上行回写 |
| 9 | F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\electron\main.js | 4352（改前） | 2026-10-11 02:16:36 | B44BC8C2E992792C3001C6A560A891F2B250054E | 主进程入口（本次补丁点） |

注：`desktop-pet-electron\config.json`（689B）经核实是 LivePortrait local/cloud 数字人配置，与桌宠 settings 无关，**不在本次范围**。

### 二、架构事实（读代码确认）

- `electron/settings-store.js` L94：`storePath = path.join(app.getPath('userData'), 'settings.json')`。
- `app.getPath('userData')` 解析规则：dev 跑 `electron electron/main.js`（package.json 不被识别）→ appName 退回 `"Electron"` → `%APPDATA%\Electron\`；打包态用 productName=`LoveAIPet` → `%APPDATA%\LoveAIPet\`；历史旧打包用 name=`loveai-desktop-pet` → `%APPDATA%\loveai-desktop-pet\`。**三处互不相通**（与历史日志 M12 / REQ-713 描述完全吻合）。
- `main.js` 改前**未**调用 `app.setPath/setName`，故路径分裂真实存在。
- R3.3-76 共享通道：主程序拉起前写 `data/pet_shared.json`，经 env `LOVEAI_PET_SHARED` 注入桌宠；settings-store init 时 deepMerge 覆盖本地 userData 设置。

### 三、逐键 diff（共享键事实表）

| 键 | JS DEFAULT_SETTINGS | Python _DEFAULT_PET | 根 config.json pet 段 | pet_shared.json（投影） | 一致性 |
|---|---|---|---|---|---|
| window.width | 400 | 400 | 400 | 400 | ✅ |
| window.height | 600 | 600 | 600 | 600 | ✅ |
| window.opacity | 1.0 | 1.0 | 1.0 | 1.0 | ✅ |
| window.alwaysOnTop | true | true (always_on_top) | true | true | ✅ |
| window.x | null | None | null | null | ✅ |
| window.y | null | None | null | null | ✅ |
| pet.currentModel | 'cybergf' | 'cybergf' (model) | 'cybergf' | 'cybergf' | ✅ |
| pet.volume | 0.8 | 0.8 | 0.8 | 0.8 | ✅ |
| system.autoLaunch | false | false (auto_launch) | false | false | ✅ |
| window.immersive | （JS 默认未列） | false | false | false | ✅（共享投影追加，deepMerge 前向兼容） |
| app.version | — | — | 3.1.0 | 3.1.0 | ✅ |

JS-only 键（Python/config/shared 不涉及，属桌宠渲染层私有，不合并）：`pet.scale=0.15`、`pet.clickReaction=true`、`ws.url/enabled/reconnectInterval`、`behavior.affection/mood/satiety/idleInterval/randomTalkInterval`、`system.startMinimized`。
Python-only 键（主程序私有，不投影到桌宠）：`pet.enabled/lifecycle_tied/heartbeat_interval/heartbeat_timeout`。
命名风格差异（camelCase vs snake_case）由 `pet_config.build_shared_payload()` 显式映射，**非 bug，不合并**。

### 四、统一动作清单（事实性，未改任何业务数字）

1. **备份**：`desktop-pet-electron\electron\main.js.bak_统一_20261027`（SHA1=B44BC8C2...0054E，与原件逐位一致）。
2. **代码补丁**（main.js L13-29，在 require('./settings-store') 之前）：
   ```js
   app.setPath('userData', path.join(app.getPath('appData'), 'loveai-desktop-pet'));
   ```
   钉死 dev/打包共用 `%APPDATA%\loveai-desktop-pet\`（README L102 文档路径 + 历史打包目录已存在 digital-human 缓存）。
3. **迁移用户态**：Copy-Item `%APPDATA%\Electron\settings.json` → `%APPDATA%\loveai-desktop-pet\settings.json`（保留用户窗口位置 window.x=1113, y=-10）。源文件保留不删（历史备份）。
4. **未改业务值**：所有共享键四处一致，无需对齐；未触碰 weights_c_v4.bin / knowledge\ / services\boost_glide_planner.py / 训练进程 PID 14172。

### 五、验证输出（真跑）

- `node --check main.js` → exit=0（语法通过）。
- 4 份 JSON 全部 `ConvertFrom-Json` 解析 OK：loveai-desktop-pet\settings.json、Electron\settings.json、data\pet_shared.json、根 config.json。
- 迁移前后 SHA1 一致：src=7FF3FB0EC7FE80797F74CCC24DCCCC98D7F3D148，dst=7FF3FB0EC7FE80797F74CCC24DCCCC98D7F3D148。
- 补丁后 main.js SHA1 = **1A3F776EEDA2768CAC436245B2BBFBE8E524BD3E**；bak SHA1 = B44BC8C2E992792C3001C6A560A891F2B250054E。
- 补丁后 userData 解析路径 = `C:\Users\87433\AppData\Roaming\loveai-desktop-pet`，其中 settings.json 存在=True。
- 重跑 diff 结论：dev 与打包此后 `app.getPath('userData')` 返回同一目录，settings.json 物理同一份；共享键 diff 为空。

### 六、待拍板清单（不擅自改）

1. **旧 `%APPDATA%\Electron\settings.json` 是否删除**：本次保留作历史备份（547B），未删。用户确认后可手动删（删进回收站）。
2. **UPGRADE_NOTES.md L44 称"模型大小 slider 默认 1.0"，但 settings-store.js L26 `pet.scale=0.15` 仍是旧值**：文档与代码默认值不一致，是否要把 JS 默认 scale 提到 1.0？本次未动（怕影响现有帧动画比例）。
3. **productName=LoveAIPet 与 userData 钉死 loveai-desktop-pet 的命名错位**：exe 名仍叫 LoveAIPet，但配置目录叫 loveai-desktop-pet。是否要把 productName 也改成 loveai-desktop-pet 求一致？本次未动（重打 asar 是另一条任务 8.2#4，不混做）。
4. **`%APPDATA%\loveai-desktop-pet\` 里旧 Cache/GPUCache/Local Storage 等**：与新 userData 同目录复用，无需清理；如打包态首跑产生新缓存也在同目录。

### 七、bug 顺带发现（未修，仅记录）

- `pet_run_out.txt` L3 历史日志显示曾落到 `%APPDATA%\Electron\settings.json`，实证 dev 路径分裂根因（本次已修）。
- `desktop-pet-electron\config.json`（数字人配置）与 `desktop-pet-electron\config\characters.json`、`desktop-pet-electron\characters.json` 三个同名角色文件，characters.json 两份 size 均 3446B——属历史重复，本次不在范围，留待后续。

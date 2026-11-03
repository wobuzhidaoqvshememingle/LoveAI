# G7d 历史 .bak 删除清单存档（用户拍板，前置已满足）

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- 依据：v4 commit e8d1f7e(tag fix_20261103_v4) + G7c commit 573d157(tag fix_20261103_g7c)，git log 链完整、最新 tag 可回滚。
- 删除口径：只删 `.bak` 备份文件；**0 个被 git 跟踪**（本机无 git.exe，跟踪状态经解析 `.git\index` DIRC v2 校验；全部命中 `.gitignore` 的 `*.bak*` 规则，删除对 git 零影响）。

## 汇总

- 删除文件总数：**333**
- 删除总大小：**1438110854 字节（1371.5 MB）**
- 被 git 跟踪而**保留不删**的 .bak：**0**

## 已排除（不删）

- `backups\`（用户点名：历史备份集目录）
- `_archived_baks\`（专用归档夹，与 backups\ 同类；survey 建议保留，仅 5 个小文件，如需清除请单开指令）
- 依赖/产物/冻结区：`.git` `.venv` `.venv-liveportrait` `node_modules` `vendor_lightrag` `__pycache__` `.pytest_cache` `models` `models_local` `ollama_data` `ollama_runtime` `dist` `dist_bundle` `build` `browser_ai` `.state` `bpd_verification_output` `npd_verification_output`
- `scripts\*.bak_20261103_r7_scripts`（本次 R7 路径统一的现场回滚保险，保留至本批 R7 验收后再清）
- 活库 `data\loveai.db` / `-wal` / `-shm`（无 `.bak`，不在删除集；仅删其 `.bak*` 快照副本）

## 删除明细（按目录分组；绝对路径 + 字节）

### `(root)\` — 9 个, 0.03 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\.gitignore.bak_20261101_p18` | 6247 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\_rerun_persona_full.py.bak_20261103_r2_rerun` | 3186 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\config.json.bak_20261028_wx_on` | 4141 |
| 4 | `F:\LoveAI_Portable\LoveAI-v2\config.json.bak_20261103_r6_root` | 4238 |
| 5 | `F:\LoveAI_Portable\LoveAI-v2\config.json.bak_20261103_retention` | 4089 |
| 6 | `F:\LoveAI_Portable\LoveAI-v2\config.json.bak_二轮修复_20261031` | 4140 |
| 7 | `F:\LoveAI_Portable\LoveAI-v2\requirements.txt.bak_20261101_p2_7` | 3641 |
| 8 | `F:\LoveAI_Portable\LoveAI-v2\双击启动LoveAI.bat.bak_20261101_p01` | 2731 |
| 9 | `F:\LoveAI_Portable\LoveAI-v2\双击启动LoveAI.bat.bak_20261102_admin` | 3165 |

### `app\` — 35 个, 7.53 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\app\application.py.bak_20261102_B1` | 68894 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\app\application.py.bak_20261102_fixH4_application` | 66462 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\app\application.py.bak_20261102_p17` | 62519 |
| 4 | `F:\LoveAI_Portable\LoveAI-v2\app\application.py.bak_20261102_vision_app` | 66847 |
| 5 | `F:\LoveAI_Portable\LoveAI-v2\app\application.py.bak_20261103_g7c_link` | 72746 |
| 6 | `F:\LoveAI_Portable\LoveAI-v2\app\application.py.bak_20261103_r1_probe` | 72405 |
| 7 | `F:\LoveAI_Portable\LoveAI-v2\app\application.py.bak_20261103_retention_cfg` | 71403 |
| 8 | `F:\LoveAI_Portable\LoveAI-v2\app\background_scheduler.py.bak_20261102_04` | 24780 |
| 9 | `F:\LoveAI_Portable\LoveAI-v2\app\pet_launcher.py.bak_20261103_g7c_devpetalive` | 18092 |
| 10 | `F:\LoveAI_Portable\LoveAI-v2\app\pet_launcher.py.bak_p0fix_20261030` | 14052 |
| 11 | `F:\LoveAI_Portable\LoveAI-v2\app\pet_launcher.py.bak_p2_20261030` | 17071 |
| 12 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261028` | 285270 |
| 13 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261029` | 290017 |
| 14 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261030_wiringA` | 300094 |
| 15 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261030b` | 307882 |
| 16 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261101_p04` | 321709 |
| 17 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261101_p2_3` | 324679 |
| 18 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261102_fixH2_bridge_publish` | 327525 |
| 19 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261102_fixH3_servicefacade` | 326811 |
| 20 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261102_p04b` | 330915 |
| 21 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261102_p23` | 325055 |
| 22 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261103_is_active` | 331607 |
| 23 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261103_p1` | 331798 |
| 24 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261103_r2_affection` | 332366 |
| 25 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261103_r2_paths` | 332897 |
| 26 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261103_r7_g6b` | 333894 |
| 27 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_20261103_r7_loysrc` | 333576 |
| 28 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_import_time_20261030` | 307937 |
| 29 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_p08_api_key_skip_20261030` | 307937 |
| 30 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_p0fix_20261030` | 307937 |
| 31 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_p1fix_20261030` | 314238 |
| 32 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_p2_20261030` | 321077 |
| 33 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_router_fix_20261030` | 321905 |
| 34 | `F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py.bak_二轮修复_20261031` | 321905 |
| 35 | `F:\LoveAI_Portable\LoveAI-v2\app\tray.py.bak_20261103_r7` | 6148 |

### `app/qt3d_pet\` — 1 个, 0.01 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\app\qt3d_pet\pet_view.py.bak_20261102_fixH9_petview` | 10892 |

### `app/widgets\` — 28 个, 2.09 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\chat_overlay.py.bak_20261101_p15` | 22505 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\chat_overlay.py.bak_20261102_B2` | 22844 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\chat_overlay.py.bak_p2_20261030` | 13700 |
| 4 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\chat_overlay.py.bak_二轮修复_20261031` | 16198 |
| 5 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_20261030` | 93297 |
| 6 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_20261030b` | 106178 |
| 7 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_20261102_dock_fix` | 130415 |
| 8 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_20261102_fixH678_mainwin` | 123001 |
| 9 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_20261102_p02` | 119816 |
| 10 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_20261102_p04b` | 131791 |
| 11 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_20261102_vision_mainwin` | 125078 |
| 12 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_20261103_none_display` | 132382 |
| 13 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_20261103_r2_paths` | 133399 |
| 14 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_20261103_r5_onboarding` | 133772 |
| 15 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_20261103_r7_stageui` | 134340 |
| 16 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_router_fix_20261030` | 108489 |
| 17 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_vision_default_show` | 130343 |
| 18 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\main_window.py.bak_二轮修复_20261031` | 108489 |
| 19 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\onboarding.py.bak_20261102_fixH6_onboarding` | 7985 |
| 20 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\onboarding.py.bak_20261103_r5_onboarding` | 7938 |
| 21 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\settings_dialog.py.bak_20261102_fixH7_settings` | 67492 |
| 22 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\settings_dialog.py.bak_20261103_r1_import` | 67742 |
| 23 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\settings_dialog.py.bak_20261103_r7` | 72677 |
| 24 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\settings_dialog.py.bak_20261103_r7_g6b` | 77005 |
| 25 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\settings_dialog.py.bak_20261103_r7_persona` | 74600 |
| 26 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\status_bar.py.bak_p2_20261030` | 9858 |
| 27 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\wechat_preview_panel.py.bak_20261102_previewpanel` | 8943 |
| 28 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\wechat_preview_panel.py.bak_20261103_r6_wxpreview` | 12305 |

### `app/widgets/common\` — 1 个, 0.01 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\app\widgets\common\relationship_graph_widget.py.bak_r3379_deepen` | 12775 |

### `data\` — 45 个, 1340.79 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_final_wx_safe` | 3617 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_orig_还原` | 3805 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_original` | 3617 |
| 4 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_probe_l1` | 3619 |
| 5 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_probe_l2` | 3619 |
| 6 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_r1` | 3661 |
| 7 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_r2` | 3661 |
| 8 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_r2_bg_off` | 3619 |
| 9 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_r3` | 3619 |
| 10 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_r3_l1_cn` | 3620 |
| 11 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_round1_wx_safe` | 3633 |
| 12 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_vision` | 4138 |
| 13 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261102_visionmon` | 3635 |
| 14 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261103_g7d` | 3473 |
| 15 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261103_l1_cn` | 3619 |
| 16 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261103_r3_config` | 3619 |
| 17 | `F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261103_retention` | 3661 |
| 18 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261030` | 7299072 |
| 19 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261102_before_groupchat_purge` | 272793600 |
| 20 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261102_before_groupchat_purge-shm` | 32768 |
| 21 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261102_before_groupchat_purge-wal` | 0 |
| 22 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261102_fixH1_before_migration` | 24551424 |
| 23 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261102_fixH1_before_migration-shm` | 32768 |
| 24 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261102_fixH1_before_migration-wal` | 0 |
| 25 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261102_p04` | 962334720 |
| 26 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261102_p04-shm` | 32768 |
| 27 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261102_p04-wal` | 0 |
| 28 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_before_active_person_fix` | 5419008 |
| 29 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_g7b_recalc` | 11759616 |
| 30 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r1_occupation` | 10825728 |
| 31 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r2_loyalty` | 11554816 |
| 32 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r2_paths` | 11567104 |
| 33 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r2_user_birthday` | 11554816 |
| 34 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r3_dataops` | 11759616 |
| 35 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r3_dataops-shm` | 32768 |
| 36 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r3_dataops-wal` | 0 |
| 37 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r4_startup_probe` | 11759616 |
| 38 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r4_startup_probe-shm` | 32768 |
| 39 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r4_startup_probe-wal` | 0 |
| 40 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r5_financial_data` | 11759616 |
| 41 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r5_snapshots` | 11759616 |
| 42 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r6_financial_residual` | 11759616 |
| 43 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r7_nontext` | 11759616 |
| 44 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_nightmaintain_20261103_011418` | 5480448 |
| 45 | `F:\LoveAI_Portable\LoveAI-v2\data\pet_shared.json.bak_live2d_20261031` | 321 |

### `data/persons/0d3d74cd\` — 1 个, 0.00 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\data\persons\0d3d74cd\persona_extraction.json.bak_20261103_r3_sidecard` | 1461 |

### `desktop-pet-electron\` — 2 个, 0.00 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\characters.json.bak_ui_p0_20261030` | 3446 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\package.json.bak_20261103_g7c_version310` | 1656 |

### `desktop-pet-electron/config\` — 2 个, 0.01 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\config\characters.json.bak_live2d_20261031` | 3330 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\config\characters.json.bak_ui_p0_20261030` | 3446 |

### `desktop-pet-electron/renderer/css\` — 1 个, 0.01 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\renderer\css\style.css.bak_ui_p0_20261030` | 11873 |

### `desktop-pet-electron/renderer/js\` — 4 个, 0.08 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\renderer\js\app.js.bak_20261103_r7_sixthexpression` | 39360 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\renderer\js\app.js.bak_ui_p0_20261030` | 32057 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\renderer\js\atmosphere.js.bak_ui_p0_20261030` | 2695 |
| 4 | `F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\renderer\js\pet-frames.js.bak_idleloop_20261031` | 5865 |

### `docs\` — 14 个, 3.56 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\docs\LoveAI好感度与关系演化借鉴算法整合方案_20261031.bak.md` | 28059 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\docs\功能需求文档.md.bak_20261102_mobile` | 290252 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\docs\功能需求文档.md.bak_20261103_affection_philosophy` | 292581 |
| 4 | `F:\LoveAI_Portable\LoveAI-v2\docs\功能需求文档.md.bak_20261103_affection_sources` | 374004 |
| 5 | `F:\LoveAI_Portable\LoveAI-v2\docs\功能需求文档.md.bak_20261103_r4_doc` | 291911 |
| 6 | `F:\LoveAI_Portable\LoveAI-v2\docs\功能需求文档.md.bak_20261103_r5_doc` | 291934 |
| 7 | `F:\LoveAI_Portable\LoveAI-v2\docs\功能需求文档.md.bak_20261103_r5_registry` | 292366 |
| 8 | `F:\LoveAI_Portable\LoveAI-v2\docs\功能需求文档.md.bak_20261103_v4_upgrade` | 380636 |
| 9 | `F:\LoveAI_Portable\LoveAI-v2\docs\功能需求文档.md.bak_r3386` | 288011 |
| 10 | `F:\LoveAI_Portable\LoveAI-v2\docs\恋爱核心深挖_代码级_20261027.md.bak` | 219823 |
| 11 | `F:\LoveAI_Portable\LoveAI-v2\docs\恋爱竞品四维深挖_500个_20261027.md.bak` | 601224 |
| 12 | `F:\LoveAI_Portable\LoveAI-v2\docs\抖音恋爱AI项目算法借鉴笔记_20261031.bak.md` | 104070 |
| 13 | `F:\LoveAI_Portable\LoveAI-v2\docs\需求日志.md.bak` | 132165 |
| 14 | `F:\LoveAI_Portable\LoveAI-v2\docs\需求日志.md.bak_20261028_晚场` | 140988 |

### `docs/交接与需求\` — 5 个, 0.53 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\docs\交接与需求\LoveAI需求日志_融会贯通版.md.bak_20261028_soul` | 92873 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\docs\交接与需求\LoveAI需求日志_融会贯通版.md.bak_20261030_p1` | 106660 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\docs\交接与需求\LoveAI需求日志_融会贯通版.md.bak_五轮整编_20261030_031524` | 108227 |
| 4 | `F:\LoveAI_Portable\LoveAI-v2\docs\交接与需求\LoveAI需求日志_融会贯通版.md.bak_朋友军师+pipeline_20261030` | 135318 |
| 5 | `F:\LoveAI_Portable\LoveAI-v2\docs\交接与需求\LoveAI需求日志_融会贯通版.md.bak_补登C47-49_20261030` | 111860 |

### `gateway\` — 2 个, 0.00 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\gateway\probe_cherry.py.bak_20261028_cr` | 1882 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\gateway\test_cherry_studio.py.bak_20261028_cr` | 1375 |

### `gateway/app\` — 1 个, 0.01 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\gateway\app\main.py.bak_relimport_20261030` | 8846 |

### `gateway/app/providers\` — 2 个, 0.12 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\gateway\app\providers\registry.py.bak_20261103_r5_registry` | 62701 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\gateway\app\providers\registry.py.bak_20261103_r6_registry` | 63471 |

### `prompts\` — 1 个, 0.00 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\prompts\reply_style.txt.bak_20261028` | 1516 |

### `scripts\` — 5 个, 0.07 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\scripts\cybergf_sd_batch_gen.py.bak_114frames_20261101` | 9366 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\scripts\cybergf_sd_batch_gen.py.bak_20261101` | 22377 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\scripts\cybergf_sd_batch_gen.py.bak_fixseed_20261101` | 22378 |
| 4 | `F:\LoveAI_Portable\LoveAI-v2\scripts\morning_verify.ps1.bak_20261028` | 10625 |
| 5 | `F:\LoveAI_Portable\LoveAI-v2\scripts\seed_demo_data.py.bak_20261103` | 8148 |

### `services\` — 103 个, 5.15 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\services\adversarial_engine.py.bak_20261030` | 25360 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\services\affection_engine.py.bak_20261103_g7b` | 98160 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\services\affection_engine.py.bak_20261103_g7c` | 108109 |
| 4 | `F:\LoveAI_Portable\LoveAI-v2\services\affection_engine.py.bak_20261103_g7d` | 113923 |
| 5 | `F:\LoveAI_Portable\LoveAI-v2\services\affection_engine.py.bak_20261103_r2_loyalty` | 85528 |
| 6 | `F:\LoveAI_Portable\LoveAI-v2\services\affection_engine.py.bak_20261103_r4_audit` | 88416 |
| 7 | `F:\LoveAI_Portable\LoveAI-v2\services\affection_engine.py.bak_20261103_r5_stage_unq` | 88670 |
| 8 | `F:\LoveAI_Portable\LoveAI-v2\services\affection_engine.py.bak_20261103_r6_snapshot` | 89878 |
| 9 | `F:\LoveAI_Portable\LoveAI-v2\services\affection_engine.py.bak_20261103_r7_affphil` | 90451 |
| 10 | `F:\LoveAI_Portable\LoveAI-v2\services\affection_reasoning.py.bak_20261103_g7b` | 28923 |
| 11 | `F:\LoveAI_Portable\LoveAI-v2\services\affection_reasoning.py.bak_20261103_r7_affphil` | 28612 |
| 12 | `F:\LoveAI_Portable\LoveAI-v2\services\boost_glide_planner.py.bak_20261030` | 39058 |
| 13 | `F:\LoveAI_Portable\LoveAI-v2\services\boost_glide_planner.py.bak_20261103_g7d_unfreeze` | 43767 |
| 14 | `F:\LoveAI_Portable\LoveAI-v2\services\calibration_runner.py.bak_20261103_r7_counterexample` | 33863 |
| 15 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_20261029` | 9682 |
| 16 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_20261030` | 23573 |
| 17 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_20261030_wiringB` | 33155 |
| 18 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_20261101_p1234` | 58047 |
| 19 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_20261101_p2` | 58834 |
| 20 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_20261101_p2_3` | 63184 |
| 21 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_20261101_p2refactor` | 59866 |
| 22 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_20261102_p0` | 63616 |
| 23 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_20261103_r7_tutorialfollowup` | 72469 |
| 24 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_l2_hardcode_20261030` | 47059 |
| 25 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_p1fix_20261030` | 47133 |
| 26 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_assist.py.bak_二轮修复_20261031` | 50934 |
| 27 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_is_active` | 9614 |
| 28 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_p0` | 9697 |
| 29 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_r1_occupation` | 25631 |
| 30 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_r2_birthday` | 30466 |
| 31 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_r3_family` | 37281 |
| 32 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_r4_family_chain` | 38088 |
| 33 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_r4_nickts` | 37648 |
| 34 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_r7_persona` | 38276 |
| 35 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_smart_extract` | 17083 |
| 36 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_retention.py.bak_20261103_r2_retention_shortcircuit` | 11494 |
| 37 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_retention.py.bak_20261103_r3_ts_sep` | 12639 |
| 38 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_retention.py.bak_20261103_r6_retention` | 12974 |
| 39 | `F:\LoveAI_Portable\LoveAI-v2\services\config_service.py.bak_20261103_r5_onboarding` | 5435 |
| 40 | `F:\LoveAI_Portable\LoveAI-v2\services\data_pool.py.bak_20261103_r6_datapool` | 6204 |
| 41 | `F:\LoveAI_Portable\LoveAI-v2\services\deception_detector.py.bak_20261030` | 72901 |
| 42 | `F:\LoveAI_Portable\LoveAI-v2\services\deception_detector.py.bak_20261103_r2_deception` | 77890 |
| 43 | `F:\LoveAI_Portable\LoveAI-v2\services\deception_detector.py.bak_20261103_r3_enum` | 79085 |
| 44 | `F:\LoveAI_Portable\LoveAI-v2\services\deception_detector.py.bak_20261103_r7` | 79085 |
| 45 | `F:\LoveAI_Portable\LoveAI-v2\services\direction_compass.py.bak_20261030` | 33143 |
| 46 | `F:\LoveAI_Portable\LoveAI-v2\services\dogmaster_orchestrator.py.bak_20261101_p03` | 18815 |
| 47 | `F:\LoveAI_Portable\LoveAI-v2\services\dual_track.py.bak_20261103_r2_loyalty` | 6365 |
| 48 | `F:\LoveAI_Portable\LoveAI-v2\services\fault_router.py.bak_20261030_wiringC` | 11854 |
| 49 | `F:\LoveAI_Portable\LoveAI-v2\services\financial_analyzer.py.bak_20261103_r4_llm_schema` | 27745 |
| 50 | `F:\LoveAI_Portable\LoveAI-v2\services\free_model_router.py.bak_20261102_routetimeout` | 103940 |
| 51 | `F:\LoveAI_Portable\LoveAI-v2\services\free_model_router.py.bak_20261103_g7d` | 106172 |
| 52 | `F:\LoveAI_Portable\LoveAI-v2\services\free_model_router.py.bak_20261103_r7` | 104362 |
| 53 | `F:\LoveAI_Portable\LoveAI-v2\services\free_model_router.py.bak_p2_20261030` | 103839 |
| 54 | `F:\LoveAI_Portable\LoveAI-v2\services\free_model_router.py.bak_router_fix_20261030` | 105039 |
| 55 | `F:\LoveAI_Portable\LoveAI-v2\services\free_model_router.py.bak_二轮修复_20261031` | 103569 |
| 56 | `F:\LoveAI_Portable\LoveAI-v2\services\game_system.py.bak_20261029` | 7430 |
| 57 | `F:\LoveAI_Portable\LoveAI-v2\services\game_system.py.bak_20261103_p1` | 8676 |
| 58 | `F:\LoveAI_Portable\LoveAI-v2\services\game_system.py.bak_20261103_r2_affection` | 12404 |
| 59 | `F:\LoveAI_Portable\LoveAI-v2\services\game_system.py.bak_20261103_r5_audit_row` | 15628 |
| 60 | `F:\LoveAI_Portable\LoveAI-v2\services\game_system.py.bak_20261103_r6_dualscoring` | 16842 |
| 61 | `F:\LoveAI_Portable\LoveAI-v2\services\game_system.py.bak_20261103_r7_stage` | 14431 |
| 62 | `F:\LoveAI_Portable\LoveAI-v2\services\llm_gateway.py.bak_20261101_p02` | 84476 |
| 63 | `F:\LoveAI_Portable\LoveAI-v2\services\llm_gateway.py.bak_p2_20261030` | 84059 |
| 64 | `F:\LoveAI_Portable\LoveAI-v2\services\local_ai_scanner.py.bak_20261102_routetimeout` | 32849 |
| 65 | `F:\LoveAI_Portable\LoveAI-v2\services\memory_service.py.bak_20261028` | 61041 |
| 66 | `F:\LoveAI_Portable\LoveAI-v2\services\memory_service.py.bak_20261101_p2` | 74401 |
| 67 | `F:\LoveAI_Portable\LoveAI-v2\services\memory_service.py.bak_20261102_01` | 74579 |
| 68 | `F:\LoveAI_Portable\LoveAI-v2\services\memory_service.py.bak_20261102_02` | 75221 |
| 69 | `F:\LoveAI_Portable\LoveAI-v2\services\memory_service.py.bak_20261102_03` | 76941 |
| 70 | `F:\LoveAI_Portable\LoveAI-v2\services\memory_service.py.bak_p1fix_20261030` | 65667 |
| 71 | `F:\LoveAI_Portable\LoveAI-v2\services\mood_service.py.bak_20261103_r4_mood` | 18871 |
| 72 | `F:\LoveAI_Portable\LoveAI-v2\services\next_step_predictor.py.bak_20261103_r7_consequence3tier` | 16613 |
| 73 | `F:\LoveAI_Portable\LoveAI-v2\services\ocr_auto_router.py.bak_20261103_r2_ocr_router` | 6420 |
| 74 | `F:\LoveAI_Portable\LoveAI-v2\services\ocr_service.py.bak_float_score_20261030` | 16922 |
| 75 | `F:\LoveAI_Portable\LoveAI-v2\services\ocr_service.py.bak_p0fix_20261030` | 16929 |
| 76 | `F:\LoveAI_Portable\LoveAI-v2\services\ocr_service.py.bak_p2_20261030` | 17691 |
| 77 | `F:\LoveAI_Portable\LoveAI-v2\services\persona_analyzer.py.bak_20261103_r3_6layer` | 263348 |
| 78 | `F:\LoveAI_Portable\LoveAI-v2\services\persona_analyzer.py.bak_20261103_r6_persona` | 263580 |
| 79 | `F:\LoveAI_Portable\LoveAI-v2\services\persona_analyzer.py.bak_router_fix_20261030` | 262718 |
| 80 | `F:\LoveAI_Portable\LoveAI-v2\services\proxy_service.py.bak_20261028_cr` | 7527 |
| 81 | `F:\LoveAI_Portable\LoveAI-v2\services\relationship_graph.py.bak_20261102_fixH5_relationship_graph` | 36302 |
| 82 | `F:\LoveAI_Portable\LoveAI-v2\services\relationship_graph.py.bak_r3379_deepen` | 25653 |
| 83 | `F:\LoveAI_Portable\LoveAI-v2\services\runtime_paths.py.bak_router_fix_20261030` | 18568 |
| 84 | `F:\LoveAI_Portable\LoveAI-v2\services\safety_filter.py.bak_20261028` | 19119 |
| 85 | `F:\LoveAI_Portable\LoveAI-v2\services\safety_filter.py.bak_20261028_evasion` | 19729 |
| 86 | `F:\LoveAI_Portable\LoveAI-v2\services\safety_filter.py.bak_router_fix_20261030` | 24303 |
| 87 | `F:\LoveAI_Portable\LoveAI-v2\services\scam_patterns.py.bak_20261103_r6_scam` | 17201 |
| 88 | `F:\LoveAI_Portable\LoveAI-v2\services\script_library.py.bak_20261103_r7_presetskills` | 43539 |
| 89 | `F:\LoveAI_Portable\LoveAI-v2\services\startup_probe.py.bak_20261103_g7c_l3freefallback` | 12792 |
| 90 | `F:\LoveAI_Portable\LoveAI-v2\services\strategy_history.py.bak_20261030_wiringC` | 3372 |
| 91 | `F:\LoveAI_Portable\LoveAI-v2\services\strategy_recommender.py.bak_20261030` | 15758 |
| 92 | `F:\LoveAI_Portable\LoveAI-v2\services\task_engine.py.bak_20261030_wiringC` | 136603 |
| 93 | `F:\LoveAI_Portable\LoveAI-v2\services\task_engine.py.bak_20261102_fixH3_taskengine` | 140462 |
| 94 | `F:\LoveAI_Portable\LoveAI-v2\services\user_ability.py.bak_20261103_r7_devicefree` | 25161 |
| 95 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_db_reader.py.bak_20261030` | 31332 |
| 96 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_importer.py.bak_20261028_cr` | 41798 |
| 97 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_mobile_reader.py.bak_20261030` | 750 |
| 98 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_service.py.bak_20261101_p2` | 65420 |
| 99 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_service.py.bak_20261102_p04` | 66089 |
| 100 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_service.py.bak_20261102_switch_pid` | 65351 |
| 101 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_service.py.bak_p0fix_20261030` | 55042 |
| 102 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_service.py.bak_二轮修复_20261031` | 58343 |
| 103 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_vision_monitor.py.bak_20261102_debug` | 7521 |

### `services/bridges\` — 3 个, 0.03 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\services\bridges\__init__.py.bak_20261103_r7` | 5940 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\services\bridges\events.py.bak_20261103_r7` | 6035 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\services\bridges\relationship_task_bridge.py.bak_r3379_deepen` | 14523 |

### `services/evidence_engine\` — 1 个, 0.00 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\services\evidence_engine\engine.py.bak_20261103_r7` | 4543 |

### `services/loveai_gpt/c\` — 1 个, 0.00 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\c\auto_compare.py.bak_20261103_r3_paths` | 4921 |

### `services/loveai_gpt/data\` — 3 个, 0.01 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\data\_inspect_tok.py.bak_20261103_r3_paths` | 482 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\data\_smoke_tok.py.bak_20261103_r3_paths` | 813 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\data\validate_with_tokenizer.py.bak_20261103_r3_paths` | 8848 |

### `services/loveai_gpt/pipelines\` — 1 个, 0.00 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\pipelines\daily_retrain_workflow.json.bak_20261103_r3_paths` | 3375 |

### `services/loveai_gpt/python\` — 45 个, 0.22 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\_verify_franken_fallback.py.bak_20261103_r3_paths` | 2508 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\analyze_corpus.py.bak_20261103_r3_paths` | 3358 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\analyze_ocr_template.py.bak_20261103_r3_paths` | 917 |
| 4 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\analyze_ocr_template2.py.bak_20261103_r3_paths` | 1009 |
| 5 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\batch_generate_select.py.bak_20261103_r3_paths` | 3935 |
| 6 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\clean_legacy_chat.py.bak_20261103_r3_paths` | 1729 |
| 7 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\clip_dispatcher.py.bak_20261103_r3_paths` | 2434 |
| 8 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\daily_review.py.bak_20261103_r3_paths` | 795 |
| 9 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\deep_analysis.py.bak_20261103_r3_paths` | 3805 |
| 10 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\experience_log.py.bak_20261103_r3_paths` | 686 |
| 11 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\export_tokenizer_char.py.bak_20261103_r3_paths` | 601 |
| 12 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\export_weights.py.bak_20261103_r3_paths` | 774 |
| 13 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\export_weights_v4.py.bak_20261103_r3_paths` | 2856 |
| 14 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\export_weights_v4_cfg.py.bak_20261103_r3_paths` | 3600 |
| 15 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\full_chain_smoke.py.bak_20261103_r3_paths` | 4750 |
| 16 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\honcho_user_profile.py.bak_20261103_r3_paths` | 5220 |
| 17 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\infer_v3.py.bak_20261103_r3_paths` | 3241 |
| 18 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\inspect_data.py.bak_20261028_cr` | 2258 |
| 19 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\llm_router.py.bak_20261103_r3_paths` | 11838 |
| 20 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\merge_dedup.py.bak_20261028_cr` | 2697 |
| 21 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\ocr_franken.py.bak_20261103_r3_paths` | 8434 |
| 22 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\ocr_franken.py.bak_20261103_r5_focr` | 8465 |
| 23 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\ocr_franken.py.bak_20261103_r6_focr` | 9556 |
| 24 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\ocr_franken.py.bak_20261103_r6_focr_env` | 9701 |
| 25 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\real_data_smoke.py.bak_20261103_r3_paths` | 4846 |
| 26 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\relation_graph.py.bak_20261103_r3_paths` | 7743 |
| 27 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\skill_grown.py.bak_20261103_r3_paths` | 3372 |
| 28 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\teacher_generate.py.bak_20261103_r3_paths` | 3928 |
| 29 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_d512_l8_cont.py.bak_20261103_r3_paths` | 5462 |
| 30 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v2.py.bak_20261028_cr` | 4390 |
| 31 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v2.py.bak_20261103_r3_paths` | 4400 |
| 32 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v3.py.bak_20261028_cr` | 6095 |
| 33 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v3.py.bak_20261103_r3_paths` | 6105 |
| 34 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v4.py.bak_20261028_cr` | 6624 |
| 35 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v4.py.bak_20261103_r3_paths` | 6634 |
| 36 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v4_cont.py.bak_20261028_cr` | 5508 |
| 37 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v4_cont.py.bak_20261103_r3_paths` | 5518 |
| 38 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v4_cont2.py.bak_20261028_cr` | 5112 |
| 39 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v4_cont2.py.bak_20261103_r3_paths` | 5122 |
| 40 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v4_rpe.py.bak_20261028_cr` | 5250 |
| 41 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\train_v4_rpe.py.bak_20261103_r3_paths` | 5260 |
| 42 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\vector_memory.py.bak_20261103_r3_paths` | 8966 |
| 43 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\verify_named_pipe.py.bak_20261103_r3_paths` | 3447 |
| 44 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\vision_collector.py.bak_20261103_r3_paths` | 19006 |
| 45 | `F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\python\wechat_db_export.py.bak_20261103_r3_paths` | 11843 |

### `services/wechat_adapters\` — 3 个, 0.02 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_adapters\adapter_41.py.bak_no_autosend_20261030` | 10856 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_adapters\adapter_41.py.bak_p0fix_20261030` | 11088 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\services\wechat_adapters\base.py.bak_p0fix_20261030` | 1999 |

### `tests\` — 8 个, 0.05 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\tests\test_financial_analyzer.py.bak_20261103_r5` | 7518 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\tests\test_llm_gateway_v2.py.bak_20261103_r2_llm_test` | 9509 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\tests\test_model_gaps.py.bak_20261103_r2_llm_test` | 7081 |
| 4 | `F:\LoveAI_Portable\LoveAI-v2\tests\test_p0_wechat_window_check.py.bak_20261103_r1_wechat_test` | 2735 |
| 5 | `F:\LoveAI_Portable\LoveAI-v2\tests\test_safety_filter.py.bak_20261028` | 12556 |
| 6 | `F:\LoveAI_Portable\LoveAI-v2\tests\test_script_library.py.bak_20261103_r7_scenecount` | 2781 |
| 7 | `F:\LoveAI_Portable\LoveAI-v2\tests\test_startup_probe.py.bak_20261103_g7c_probecontract` | 6983 |
| 8 | `F:\LoveAI_Portable\LoveAI-v2\tests\test_wiring_groupA.py.bak_lambda_arity_20261030` | 8421 |

### `tools\` — 2 个, 0.01 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\tools\wechat_db_decryptor.py.bak_20261030` | 8565 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\tools\wechat_memory_dumper.py.bak_20261030` | 1262 |

### `ui\` — 3 个, 0.09 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\ui\chat_overlay.html.bak_ui_p0_20261030` | 12190 |
| 2 | `F:\LoveAI_Portable\LoveAI-v2\ui\index.html.bak_ui_p0_20261030` | 74781 |
| 3 | `F:\LoveAI_Portable\LoveAI-v2\ui\pet.html.bak_ui_p0_20261030` | 6514 |

### `work_logs\` — 1 个, 11.03 MB

| # | 绝对路径 | 字节 |
|---|---|---|
| 1 | `F:\LoveAI_Portable\LoveAI-v2\work_logs\loveai.db.bak_20261103_r2_deception` | 11567104 |


## 执行结果（删后核对）

- 实际删除：**333 / 333**，释放 **1,438,110,854 字节（1371.5 MB）**，错误 0。
- 删除前 git 跟踪校验：333 个候选中 **0 个被 git 跟踪**（全部命中 `.gitignore` `*.bak*`）→ 删除对 git 历史零影响。
- 删后复扫：范围内残留 .bak = **0**。
- 活库 `data\loveai.db` 完好（11.21 MB），未触碰 `-wal/-shm`。
- 保留项完好：`backups\`、`_archived_baks\`（含 cherry-studio.zip 34.5MB）、`scripts\*.bak_20261103_r7_scripts`（10 个现场回滚备份）。
- 关键跟踪文件完好：`main.py`、`config.json`、work_logs 三份报告均存在。
- git status：因被删文件全部 untracked/ignored，工作区跟踪集合无变化，无污染（本机无 git.exe，以上经 `.git\index` 解析 + 仅删除 .bak 文件集等效确认）。

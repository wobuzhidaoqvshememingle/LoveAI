
---

## [2026-10-27 06:1x] 四任务产物交叉核验（监工指令，只读核验，零改动）

对照 `_交接底稿_产物SHA1_20261027.txt` P1 段逐项实测 SHA1：

### 一致项（11/12 逐位一致 ✅）
| 文件 | 底稿/记录值 | 实测值 |
|---|---|---|
| app\widgets\common\crisis_gender_panel.py | A89EECB4038F74A3635CB277BF76373619E0D2B1 | 同左 ✅ |
| app\service_facade.py | FE315A67BFD3758D1A92E9C934E2714D59F162E1 | 同左 ✅ |
| app\widgets\main_window.py | 425F5DB2938BDBB831FBF9A9E1E6E60CCF60FA19 | 同左 ✅ |
| desktop-pet-electron\renderer\js\app.js | 394634E736A1013A33072C997A314EEDDE6D025C | 同左 ✅ |
| desktop-pet-electron\renderer\js\tts.js | 90E9B414F20C6B3C874E52D845F48697DB91350A | 同左 ✅ |
| desktop-pet-electron\renderer\js\memory_continuity.js | 868DC02751DB7C02BDD057A228350A4CF9494FDA | 同左 ✅ |
| desktop-pet-electron\digital-human\config.json（工程副本） | 770E31E043EFB62AA099FA0CBC81435E5A953A52 | 同左 ✅ |
| %APPDATA%\loveai-desktop-pet\digital-human\config.json（userData 副本） | 770E31E043EFB62AA099FA0CBC81435E5A953A52 | 同左 ✅（双副本逐位一致） |
| _evidence_167812\verify_taskB_final.py | 47C97E48774BCA12A79903699CB5B1818D8ACF9E | 同左 ✅ |
| _evidence_167812\lp_frame_out.png | 5C0611EF00F9276A359EC4E8ACA97B8ED9392E95 | 同左 ✅ |
| _evidence_167812\lp_min_infer_result.json | AA117DE6EEFA48D75FC4F6EE6918E1BD10DC9D5F（工作记录 L724） | 同左 ✅ |

### 差异项（1/12 ⚠️，如实上报，未改任何文件）
- `_evidence_167812\lp_min_infer.py`（4135B，mtime 05:29:21）
  - 工作记录 L724 登记值：`E3FDCC970EA90F613AD63D1D2590C980C10513F1`
  - 实测值：**`DE58640CFB644C0E8C8EEAB56D6E462D697E5C86`**
  - 两个完整 SHA1 完全不同。工作记录 L733 记载该脚本在补跑过程中经历"两次脚本级修正（calc_combined_lip_ratio 误用为 eye 输入、cv2.imwrite 不支持中文路径改 imencode+python 写）已记入"——推测：登记 SHA1 于修正前/中间版本，最终修正后未重算未更新记录。**非篡改迹象**（同批结果 JSON 与输出帧实测均一致，脚本功能已由产出帧证明）。
  - 建议（待拍板）：交接前由 D 补跑子代理重算该脚本 SHA1 并更新底稿/记录值；或判定以实测值 DE58640C… 为准。

### _evidence_167812\ 目录完整性（13 项全在 ✅）
app_check.mjs 31200B / crisis_gender_panel_offscreen.png 1966B / loveai_copy.db 7299072B / lp_frame_out.png 440362B / lp_min_infer.py 4135B / lp_min_infer_result.json 260B / **lp_selftest_run.log 2844B** / verify_taskA.py 3201B / verify_taskB.py 1398B / verify_taskB_final.py 1978B / verify_taskC.mjs 1617B / verify_taskC2.mjs 470B

红线：weights_c_v4.bin / knowledge\ / boost_glide_planner.py 未碰；本次为纯只读核验+本段记录。
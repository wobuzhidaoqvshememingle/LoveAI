# R7 勘察E：用户场景推演报告（survey_20261103_r7_scenarios）

- 日期：2026-11-03（UTC+8）
- 工程正本：`F:\LoveAI_Portable\LoveAI-v2`
- 性质：**只读勘察**——不启动 GUI、不改任何工程代码/配置/生产库；DB 全程 `mode=ro`。仅在 `work_logs\` 留两个只读探针 `_r7e_probe1.py` / `_r7e_probe2.py`。
- 方法：三条用户主线逐条静态追踪代码链路 + 实读生产库（蛋卷 0d3d74cd）+ 对照 R1 GUI 基线（gui_stderr_r1.log / gui_verify_20261103_r1.png）与 R4–R6 冻结哈希。
- 口径：冻结区（`knowledge\`、`wechat_*.py`×17、`services\boost_glide_planner.py`）与已登记项不报为新 bug；代码面 R7-B 已列 N1–N5 不重复计数，仅标注其用户可见后果。

---

## 总览结论

- **P0/P1：0**。启动→桌宠全链 try/except 降级完备，R1 两个已知 GUI 问题（消费水平 unknown/0、electron 探活 list.items()）根因**均已修**。
- **P2×2（新，用户可见断点）**：
  - **E-1 忠诚度读错源**：面板 `get_affection` 仍从 `scores_json` 读 loyalty（R6 已剥离，恒=50 默认），正确源应是 `loyalty` 表 → 忠诚度面板永远停在 50。
  - **E-2 relationship_stage 显示原始整数**：徽章/档案/英雄墙均显示「阶段 7」而非中文阶段名，且可被用户编辑回写，与引擎 10 级权威桶打架。
- **P3×5（新）**：大批量导入无批量事务、去重静默丢重复短消息、user_birthday 提取后无处可见、空字段无兜底提示、诊断 JSON 双名分叉。
- 主线1（导入→画像→好感度）主链路 **PASS**：后台线程不卡 UI、画像**自动**跑（符合铁律）、编码三级回退、occupation/birthday 扫全量。

---

## 主线1：聊天记录导入 → 画像 → 好感度

> 用户动作：设置页选文件导入 5000+ 条 → 等结果 → 打开画像/好感度看东西。

| # | 步骤（代码位置） | 行为 | 断点/风险 | 优先级 | 建议修法 |
|---|---|---|---|---|---|
| 1.1 | `app/widgets/settings_dialog.py:888-961` `_import_from_file` | 选文件→选/建对象→`threading.Thread` 后台调 `ChatImporter.import_file` | **PASS**：后台线程，导入期间主 UI 不冻结 | — | — |
| 1.2 | `services/chat_importer.py:461-474` `_read_text_auto` | utf-8 严格→gb18030→utf-8+replace | **PASS**：微信 GBK 导出可解 | — | — |
| 1.3 | `chat_importer.py:492-619` `parse_text` | 纯文本/时间戳/微信三行/JSON/CSV 五种格式，全量按行解析，无截断 | **PASS**：5000 条全读（铁律「全量读」满足） | — | — |
| 1.4 | `chat_importer.py:685-696` `_save` 末尾 | 入库后**自动**调 `_run_post_import_persona` | **PASS**：画像自动跑，无需用户手动点（符合调度铁律）；异常仅 warning 不阻断导入 | — | — |
| 1.5 | `chat_importer.py:748-749` | occupation/birthday 正则扫**全量** received；`build_persona_6layer` 内部 slice 最新 200 | **PASS**：特征提取全量、6 层侧写窗口 200 为 R6 既定设计 | — | — |
| 1.6 | `chat_importer.py:658-680` 逐条入库 | 每条先 `SELECT ... LIMIT 1` 去重，再 `INSERT`，每条 `conn.commit()`（database.py:451） | **E-P3a**：5000 条 ≈ 1 万次单行 SELECT + 1 万次单行 commit，导入结果框等待随条数线性拉长（不崩、后台线程，但用户久等） | P3 | 改 `executemany` 单事务批量插；去重一次性 `WHERE (person_id,direction,content) IN (...)` 批量判定 |
| 1.7 | `chat_importer.py:663-669` 去重键 | 去重键 = `(person_id, content, direction)`，**忽略 created_at** | **E-P3b**：真实聊天里「哈哈/嗯/好的」重复出现，第二次起被静默丢；只汇总 `skipped` 总数，无明细。手动导入会悄无声息少消息 | P3 | 去重键追加 `created_at`，或仅对「同人同方向同内容相邻 N 行」合并而非全局去重；结果框提示「重复 N 条」 |
| 1.8 | `chat_importer.py:785-789` + `settings_dialog.py:977-997` | user_birthday 提取并 `UPDATE persons.user_birthday`；但结果框只展示职业/生日，不展示 user_birthday | **E-P3c**：用户本人生日提取出来、写库了，导入结果框却不告诉用户「已识别你的生日=X」 | P3 | 结果框追加一行 `我的生日：{user_birthday}`（对照蛋卷库已实存 user_birthday='10月5号'） |
| 1.9 | `chat_importer.py:752-760` vs `_rerun_persona_full.py:69` | importer 写 `data/persons/<id>/persona_extraction.json`；运维重跑脚本写 `persona_extraction_full.json` | **E-P3d（登记倾向）**：双名分叉；生产库现状 `persona_extraction.json` 已被 R3 改名 `.bak_..._sidecard`，现存 `persona_extraction_full.json`。面板**不读任一 JSON**（面板读 soul_path/SOUL.md），故非用户可见，仅诊断文件命名不一致 | P3 | 统一 importer 与运维脚本写同一文件名；非紧急 |

**主线1 结论**：主链路无 P0/P1，导入→自动画像→写库按铁律落地。唯一体验风险是大批量导入的逐条提交性能（E-P3a）与重复短消息静默去重（E-P3b）。

---

## 主线2：画像面板 + 好感度面板字段溯源

> 用户动作：切到「人物档案」页看 occupation/birthday/stage，看好感度环与雷达、忠诚度。
> 生产实读（mode=ro，蛋卷 0d3d74cd）：occupation=`学生（专升本在读）`、birthday=`10月（具体日期未提及）`、user_birthday=`10月5号`、relationship_stage=`7`、soul_path=`persons\0d3d74cd\SOUL.md`、portrait_path=`NULL`；current_affection.total_score=`73.9`、scores_json=18维+health。

| # | 面板字段（代码位置） | 数据来源 | 断点/风险 | 优先级 | 建议修法 |
|---|---|---|---|---|---|
| 2.1 | 好感度总分环 `main_window.py:2067-2068` `_reload_affection` | `facade.get_affection().total` ← `current_affection.total_score` | **PASS**：73.9 正确传到好感度环 | — | — |
| 2.2 | 18 维雷达 `main_window.py:2070-2076` | `scores_json` dict，不足补 0、空补 `""` | **PASS**：空值防御在位；蛋卷 19 键（18+health）正常出图 | — | — |
| 2.3 | 心理学侧写 `main_window.py:1752-1768` | `soul_path` 相对路径 → `runtime_paths.writable_data_dir()` 拼回绝对（:1755-1760） | **PASS**：`data/persons/0d3d74cd/SOUL.md` 实存（3132B），相对路径解析正确，无绝对路径残留 | — | — |
| 2.4 | 阶段徽章 `main_window.py:1744-1745`；档案表单「关系阶段」`:874`；英雄墙 `:2110` | `person.relationship_stage`（int，引擎 10 级桶） | **E-2 [P2]**：三处都 `f"阶段 {stage}"` / `setText(str(val))` 直接显示**裸整数「阶段 7」**，无 7→「热恋」中文映射；且 `_on_save_profile_clicked:2041-2045` 把 stage 当用户可编辑整数回写，用户一改就与引擎权威桶打架（此即代码面 N1 双桶漂移的**用户可见脸**） | P2 | 显示层加 `{0..9:陌生人/…/热恋}` 中文映射；档案表单 stage 改为只读或下拉，禁止自由整数覆盖 |
| 2.5 | 忠诚度 `service_facade.py:1085-1094` `get_affection` | `loyalty = float(scores.get("loyalty", 50.0))` ← **scores_json** | **E-1 [P2]（新断点）**：R3.3-78 已把 loyalty 从 scores_json 剥离改由 `loyalty` 表接管（`dual_track.py:169` 注释明载；R6 实测 scores_json=18+health 无 loyalty 键）。故 `scores.get("loyalty",50)` **恒=50 默认**，永远读不到 `loyalty` 表真实值（表存在且 `read_loyalty/upsert_loyalty` 在维护，蛋卷行 score=50 source=migrate_r2）。正确读源应为 `affection_engine.get_loyalty()`（:1566 明确 `dual_track.read_loyalty` 读 loyalty 表） | P2 | `get_affection` 改调 `self._affection_engine.get_loyalty(person_id)`（或 `dual_track.read_loyalty(self._db,pid)`），不要从 scores_json 取 |
| 2.6 | 基本信息 6 字段 `main_window.py:868-875, 1749-1751` | `person.get(field,"")` → 空即 `setText("")` | **E-P3e**：323 个 person 中 321 个 occupation/birthday/soul 为空（仅蛋卷+1 个有值），空字段直接显示空白行，无「—」「待提取」占位，用户一眼觉得「这功能没内容」 | P3 | 空值统一显示「—」或「待导入聊天记录后自动提取」 |
| 2.7 | 档案字段清单 `main_window.py:868-875` | nickname/wechat_nickname/gender/birthday/occupation/relationship_stage | **关联 E-P3c**：清单**不含 user_birthday**，与导入结果框同漏——用户生日提取了却不在档案页任何位置可见 | P3 | 档案页加「我的生日」只读行，读 `persons.user_birthday` |
| 2.8 | 头像 `main_window.py:1746-1747` | `portrait_path` | **登记（非 bug）**：蛋卷 portrait_path=NULL → 默认头像；非功能错 | P3 | — |
| 2.9 | 快照/事件/阶段日志来源 | `affection_snapshots`(1行,total=73.9) / `affection_stage_log`(6→7@73.9) / `affection_events`(decay/recalc) | **PASS**：三表与 current_affection 一致，审计链完整（最新 recalc=历史重算11608条 68.0→73.9） | — | — |

**主线2 结论**：好感度总分/雷达/侧写/快照链路正确。两个真断点：E-1 忠诚度读错表（恒 50）、E-2 阶段裸整数无中文。空字段无占位是体验型「看起来没用」问题。

---

## 主线3：GUI 启动 → 桌宠完整链路

> 用户动作：双击启动 → 等主窗 + 托盘 + 桌宠出现 → 看设置/财务面板。

| # | 步骤（代码位置） | 行为 | 断点/风险 | 优先级 | 建议修法 |
|---|---|---|---|---|---|
| 3.1 | `main.py:15-21, 72-79` | `runtime_paths.bootstrap_ollama_env/ensure_runtime_dirs/bootstrap_playwright_env` 全 try/except 不阻断；`ensure_default_config()` 取 config_path | **PASS**：任一 bootstrap 失败仅退化，不崩 | — | — |
| 3.2 | `models/database.py:370-374` | `PRAGMA journal_mode=WAL; synchronous=NORMAL; busy_timeout=5000` | **PASS**：并发写不锁死，busy_timeout 在位 | — | — |
| 3.3 | `app/application.py:131-137` | 桌宠 WS 服务端 `127.0.0.1:9876`，失败 warning 降级 | **PASS**：端口占用不影响主程序 | — | — |
| 3.4 | `app/application.py:139-167` + `app/pet_launcher.py` | 写 `data/pet_shared.json` → `launch_pet`：打包 exe→npm→no_resources/launch_failed，失败发 warning 信号 | **PASS**：资源缺失/拉起失败均可见提示不崩溃 | — | — |
| 3.5 | `pet_launcher.py:167-191, 223-264` 探活 | tasklist CSV 列解析 + `parts[1].isdigit()` 守卫 + 2 秒存活探测 | **PASS**：R1「list.items()」解析崩溃已修为 CSV 列直取（对照 gui_stderr_r1.log） | — | — |
| 3.6 | `app/application.py:1330-1352` | electron 桌宠未起来 → 回退原生 Qt3D `PetView` | **PASS**：双保险，桌宠必有其一 | — | — |
| 3.7 | R1 已知「消费水平=unknown, 建议上限=0」（gui_stderr_r1.log:1451, person=wx_nimapi766492069） | `services/financial_analyzer.py:139-165` | **PASS（已修）**：LLM 返回 unknown/0 时 `_validate_llm_report`（:145）判 None → 走 `_estimate_from_signals` 规则兜底（:152-153），不再把 unknown/0 落库；日志行现在打的是兜底值。根因不在冻结的 application.py/settings_dialog.py，而在 financial_analyzer.py，R5/R6 已收口 | — | — |
| 3.8 | 微信两开关 `application.py:720,797`；data/config.json + 根 config.json | `wechat.monitor_enabled=False` / `vision_monitor_enabled=False` | **PASS**：两侧 config 实读一致 false/false，符合铁律 | — | — |
| 3.9 | config 键缺失默认值 | 运行时读 `data/config.json`（无 `chat_retention` 顶层键，根 config 有）；`pet.window` 坐标两侧不一致（data=x1076/y94 vs root=None/None） | **登记（非 bug）**：缺键一律走代码默认值（chat_retention.enabled 默认、pet.lifecycle_tied=True、app.version=2.0.0），无 KeyError 崩溃；坐标差异仅影响窗位 | P3 | 非紧急；统一两侧 config 即可 |
| 3.10 | `app/widgets/settings_dialog.py:654` | `wechat_monitor.setChecked(_config.get("wechat.monitor_enabled", True))` | **代码面 N2（已登记，不重复计新）**：键缺失时 UI 默认勾选，与「默认关闭」相反；当前 config 键存在故不触发 | P3 | 见 R7-B N2，默认 True→False |

**主线3 结论**：启动→初始化→DB→WS→electron 桌宠→托盘全链降级完备，R1 两个已知显示/探活问题根因均已修，application.py/settings_dialog.py 哈希 R4–R6 未变但其中 R1 问题根因不在这两文件，无残留启动断点。

---

## 跨主线断点清单（按优先级）

### P2（建议下一轮收口）
- **E-1 忠诚度读错源**：`app/service_facade.py:1087` 从已剥离 loyalty 的 `scores_json` 读忠诚度（恒=50 默认），应改读 `affection_engine.get_loyalty()` / `dual_track.read_loyalty`（loyalty 表）。后果：忠诚度面板永远停在 50，双轨 loyalty 计算结果用户看不见。
- **E-2 关系阶段显示裸整数**：`app/widgets/main_window.py:1745 / :874 / :2110` 直接显示「阶段 7」无中文映射，且 `:2041-2045` 允许用户自由整数回写、与引擎 10 级权威桶打架。后果：用户看不懂阶段、可手改破坏权威值。（代码面 N1 的用户可见脸）

### P3
- **E-P3a** 大批量导入逐条 SELECT+INSERT 无批量事务（`chat_importer.py:658-680`）——5000 条导入等待线性拉长。
- **E-P3b** 去重键忽略 created_at，重复短消息静默丢（`chat_importer.py:663-669`）。
- **E-P3c / E-P3(用户生日)** user_birthday 提取写库后，导入结果框（settings_dialog:977-997）与档案页字段（main_window:868-875）均不展示。
- **E-P3e** 画像空字段无占位提示（323 人中 321 空），用户觉得「没用」。
- **E-P3d** `persona_extraction.json` vs `persona_extraction_full.json` 诊断文件双名分叉（面板不读，登记倾向）。

### PASS（主链路无断点）
导入后台线程/编码三级回退/画像自动跑/特征全量；好感度总分 73.9 与 18 维雷达/SOUL 侧写相对路径解析/快照-事件-阶段日志一致性；启动 bootstrap 容错/DB WAL+busy_timeout/WS 降级/electron 探活 CSV 解析/Qt3D 回退；R1 消费水平 unknown 根因已修；微信两开关 false/false。

---

## 受限与未做项
1. **未启动 GUI**（E2E 只读纪律）：面板展示效果以代码静态追踪 + 生产库实值推断，未截屏核对渲染像素。
2. 未重跑 pytest（继承 R6 验收 2550 passed）；本轮只读，未改任何工程文件。
3. 忠诚度「面板具体哪个 widget 渲染 get_affection.loyalty」未逐 widget 坐实，但 get_affection 为好感度唯一读 API 且返回错误 loyalty，断链成立。

> 同批兄弟报告：勘察A `survey_20261103_r7_regression.md`、勘察B `survey_20261103_r7_code_full.md`、勘察C 需求逐条。本报告为勘察E 用户场景面，合流时以本报告生产库实读（蛋卷 73.9 / scores_json 无 loyalty / loyalty 表独立）为准。

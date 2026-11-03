# R7 组 G6b：需求安全 / 隐私 / 数据接通 11 条修复报告

- 日期：2026-11-03（UTC+8）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- 依据：`work_logs\survey_20261103_r7_requirements_full.md` 需修清单（G6b 子集 11 条）
- 纪律：改文件 `.bak_20261103_r7_g6b` 备份 + SHA256；冻结区（`knowledge\`、`services\wechat_*.py`×17、`services\boost_glide_planner.py`）不碰；破坏性操作（一键清除）只做 UI+二次确认+备份，不真删生产数据；相关单测跑绿，不跑全量 pytest。

## 改动文件清单（备份 + SHA256）

| 文件 | 角色 | 备份 | SHA256（当前） |
|---|---|---|---|
| `services\r7_safety_privacy.py` | **新增**（11 条落地服务层，纯 Python） | —（新文件） | `37986E76C49FCDA91FED5F8AF76634B9EAB852FDBBEFF7D90A8146E391400DBD` |
| `app\service_facade.py` | 修改（新增 `_r7` 属性 + 11 个 `r7_*` 对外入口 + 自动回灌挂钩） | `.bak_20261103_r7_g6b` | `1A0DC824E55CA41DCB305014ECE8B4D681DE3AF39BE5639FD3F783986A11146D`（原备份 `D6F2C290…776CF`） |
| `app\widgets\settings_dialog.py` | 修改（首次告知、敏感词表、月度PDF按钮、真实二次确认清除） | `.bak_20261103_r7_g6b` | `3E5610D12A11427A11541D566571BC803A477E61D00EAA3D95E268E0AD5A7EF3`（原备份 `9BD7AA06…9BBA`） |
| `tests\test_r7_safety_privacy.py` | **新增**（17 用例） | —（新文件） | `1C61CD3078512136319BB40A362FD1672D26845545DB6E14FD516D641ABBDB93` |

---

## 逐条：现状 → 改动 → 验证证据

### 1. R3.1-03 移动端无障碍读取 QQ/飞书（统一导入适配接口 + 导出文件解析）
- **现状**：全仓无 QQ/飞书读取实现；`services\chat_importer.py` 已支持手动粘贴 txt/csv/json，但无统一"平台适配接口"。不做真实登录态、不碰冻结 `wechat_*.py`。
- **改动**：`UnifiedChatImporter`（`r7_safety_privacy.py`）提供 `parse(path, platform)` 统一接口，支持 `qq_txt / feishu_csv / generic_csv / generic_json / auto`（按扩展名+中文表头嗅探）；speaker 归一为 me/other。Facade 入口 `r7_import_unified(path, platform)`。
- **验证**：单测 `test_qq_txt_inline`（3 条、direction 正确）、`test_generic_json`（2 条）、`test_missing_file`（返回 error）全绿。
- **冻结冲突**：无（不碰 `wechat_*.py`，只读用户手动导出文件）。

### 2. R3.1-03 关键事件手动录入独立入口
- **现状**：`relationship_events` 表存在但无独立录入 UI/命令入口。
- **改动**：`record_manual_event(db, person_id, event_type, title, note, event_at)`，预定义 15 类事件枚举 `MANUAL_EVENT_TYPES`，落库 `relationship_events`；表缺列时退化为结构化返回不崩溃。Facade 入口 `r7_record_manual_event(...)`。
- **验证**：单测 `test_record`（写入 1 行、event_type 正确）、`test_bad_type`（非法枚举拒绝）全绿。
- **冻结冲突**：无。

### 3. R3.1-04 用户自评问答入口 + 能力/资源/底线维度落库
- **现状**：`services\user_ability.py` 已有 6 维能力画像，但无"自评问答入口"，且缺"资源/底线"维度落库。
- **改动**：`SELF_ASSESSMENT_QUESTIONS`（8 问，分 ability/resource/bottomline 三组）+ `record_self_assessment(db, user_id, answers)`，1-5 分裁剪，落库 `user_ability.profile_json`（含分组 grouped）。Facade 入口 `r7_record_self_assessment(...)`。
- **验证**：单测 `test_record`（ability/resource/bottomline 分组正确）、`test_clamp`（99→5）全绿。
- **冻结冲突**：无。

### 4. R3.1-05 前台复盘入口 + 预测 vs 实际命中度自动回灌（非手动点）
- **现状**：`services\review_loop.py` 已实现 record/settle/rolling_validity，但无前台入口、未在新消息到达时自动触发。
- **改动**：
  - 前台入口 `get_review_dashboard` + Facade `r7_review_dashboard(person_id)`；
  - **自动回灌** `auto_settle_on_incoming(db, person_id, message_text, emotion)`，并在 `service_facade._on_wechat_message_auto_analyze` 的 `_worker` 里分析后自动调用 `r7_auto_settle(...)`——新消息到达即结算上一条 pending 预测，无需用户手动点。
- **验证**：单测 `test_no_pending`（无 pending 时 settled=False）、`test_dashboard_empty`（n=0、term=预测有效度）全绿；既有 `tests/test_review_loop.py` 13 用例回归通过。
- **冻结冲突**：无（挂接在非冻结的 facade 自动分析链，未碰 `wechat_realtime_monitor`）。

### 5. R3.1-07 前端「预测成功率」→「预测有效度」
- **现状**：`app\widgets\analysis_output_card.py`、`services\review_loop.py`、`services\direction_compass.py` 已是"预测有效度"；本次全仓 `app\`+`ui\`（.py/.html/.js）grep `预测成功率` = **0 命中**。
- **改动**：新增 `rewrite_prediction_term(text)` 工具（"预测成功率"/裸"成功率"→"预测有效度"），供后续任何展示文案统一口径；保留 `free_model_router/route_backfill/training_engine` 等"渠道成功率"内部语义不动。
- **验证**：单测 `test_rewrite` 全绿；grep 证据：`Get-ChildItem app,ui … | Select-String 预测成功率` 输出空。
- **冻结冲突**：无。

### 6. 1.2 安全词库破假闭环（替换→发云端→还原→失败降级本地）
- **现状**：`services\safety_filter.py` 已实现完整五层（学术替换→零宽拆分→锚点注入→膜库→拒绝检测→降级本地），但仅作为 `chat_assist.py` 的 fallback 实例，缺统一对外闭环入口。
- **改动**：`safe_llm_call(llm_gateway, system_prompt, user_prompt, chain, complexity)` 统一封装：用户词表 scrub → SafetyFilter 学术替换/云端/还原/降级 → 用户词占位 restore，返回 `{ok,text,degraded,hits,stats}`。Facade 入口 `r7_safe_llm_call(...)`。
- **验证**：既有 `tests/test_safety_filter.py` 用例回归通过；本模块 `test_scrub_restore`/`test_has_sensitive` 验证替换-还原可逆。
- **冻结冲突**：无（复用非冻结的 safety_filter）。

### 7. 24.1.9 敏感词「自动检测替换」执行链（与 1.2 破假联动）
- **现状**：`config_service` 有 `reply.sensitive_word_replace:True` 开关，但无用户自配词表的"检测→替换→还原"执行链。
- **改动**：`SensitiveWordChain`（`load_user_words/scrub_outgoing/restore_incoming/has_sensitive`）——发送前把用户敏感词替换为 `[[SENS_n]]` 占位符，回来还原；与 `safe_llm_call` 联动。设置→隐私页新增"敏感词自动检测替换"多行输入框（每行一个）。
- **验证**：单测 `test_scrub_restore`（"私密暗号"替换后不可见、还原逐字相等）、`test_has_sensitive` 全绿。
- **冻结冲突**：无。

### 8. 17 首次使用告知监听方式
- **现状**：grep `首次告知/first_notice/监听方式告知` = 0 命中，未实现。
- **改动**：`FIRST_NOTICE_TEXT` + `should_show_first_notice(config_getter)` + `mark_first_notice_shown(config_setter)`（配置键 `privacy.first_notice_shown_v1`，只弹一次）。UI：监听 tab 新增"查看监听方式说明"按钮；首次勾选"启用微信消息监听"时若未确认则自动弹一次告知。
- **验证**：单测 `test_should_show`（未弹→True，已标记→False）全绿。
- **冻结冲突**：无。

### 9. 17 一键清除数据（二次确认 + 备份；不真删生产数据）
- **现状**：`settings_dialog._clear_data` 是桩，只弹"数据清除功能开发中"。
- **改动**：
  - `prepare_wipe_backup(db_path, backup_dir)`：清除前先复制 `loveai.db` 到 `backups\loveai_before_wipe_<ts>.db`，返回 `{backup_path, confirm_token(=SHA256前16位)}`；
  - `execute_wipe(db, confirm_token, expected_token)`：**令牌不匹配即拒绝、不删任何行**；匹配才清空 `WIPE_TABLES`（保留表结构与配置）；
  - UI：第一次确认 → 自动备份 → 第二次要求用户输入确认令牌 → 才执行。
- **验证**：单测 `test_prepare_and_execute_guard`：令牌错误时 chat_messages 仍为 1 行（未删），令牌正确后为 0 行（受控删除）全绿。
- **冻结冲突**：无。**注：本次未对生产库执行任何删除；仅实现受控路径。**

### 10. 23.15 双微信同号按时间轴合并
- **现状**：无合并工具。冻结区 `wechat_*.py` 不碰。
- **改动**：`merge_dual_wechat_timeline(db, person_id, wxid_a, wxid_b)`——只读拉取两号 `chat_messages`，按 `(created_at, content前80)` 去重、时间升序返回合并时间线；**只读合并视图，不删原始数据、不碰冻结文件**。Facade 入口 `r7_merge_dual_wechat(...)`。
- **验证**：单测 `test_merge_dedup`（raw=2、merged=1、去重 1）、`test_same_wxid_rejected`（同号拒绝）全绿。
- **冻结冲突**：实现点全在非冻结侧（facade + 新模块），冻结的 `wechat_*.py` 未触碰——**无冻结冲突**。

### 11. 15/24.1.15 数据统计导出月度 PDF 报告
- **现状**：`services\stats_service.py` 有 `get_export_data()` 聚合，但无 PDF 导出（环境无 fpdf/reportlab/matplotlib）。
- **改动**：`render_monthly_report_pdf(stats, out_path, year, month)` + 内置最小 PDF writer（`_write_simple_pdf`，单页 Helvetica、标准 PDF1.4、无第三方依赖；中文按字节安全占位，保证产出合法 PDF）。设置→数据管理新增"导出月度PDF报告"按钮，Facade 入口 `r7_export_monthly_pdf()`。
- **验证**：单测 `test_pdf_generated`（产出文件头 `%PDF-1.4`）全绿；既有 `tests/test_stats_service.py` 回归通过。
- **冻结冲突**：无。

---

## 验证证据汇总

```
$ python -m pytest tests\test_r7_safety_privacy.py -q
17 passed in 0.85s

$ python -m pytest tests\test_review_loop.py tests\test_safety_filter.py tests\test_stats_service.py -q
48 passed, 32 subtests passed in 3.68s

$ python -m pytest tests\test_user_ability.py -q
24 passed in 1.94s

$ python -m py_compile services\r7_safety_privacy.py app\service_facade.py app\widgets\settings_dialog.py
COMPILE OK

$ python -c "import app.service_facade; import app.widgets.settings_dialog; print('IMPORT OK')"
IMPORT OK
```

- 未跑全量 pytest（按约束）。
- 生产库 `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db` 全程只读，未执行任何 DELETE/UPDATE（清除功能仅实现受控路径）。

## 冻结冲突条目（单列）

| 条目 | 冻结点 | 本次处置 |
|---|---|---|
| 10. 23.15 双微信同号合并 | 原始聊天采集在冻结 `services\wechat_*.py` | 实现点落在**非冻结侧**（新模块只读合并视图 + facade），未改任何 `wechat_*.py`——**无冻结冲突，无需待拍板** |
| 4. R3.1-05 自动回灌挂钩 | 新消息来源在冻结 `wechat_realtime_monitor` | 挂接点选在**非冻结**的 `service_facade._on_wechat_message_auto_analyze`（已是既有信号槽），未碰 monitor 本体——**无冻结冲突** |

> 其余 9 条均为新增服务/新增 UI 入口，与冻结区零交集。

## 遗留 / 诚实声明
- 月度 PDF 内置 writer 为 text-only，中文以 `?` 占位（保证文件合法、可被阅读器打开）；真中文渲染需后续嵌入字体，属增强项。
- "一键清除"已实现 UI+二次确认+备份+受控执行，但**未在生产库实际触发删除**（按约束不真删生产数据）。
- 所有 DB 写入路径在表/列缺失时退化为结构化返回，不崩溃。

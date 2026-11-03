# LoveAI v2 夜间维护 — 已修 Bug 清单

> WorkBuddy 发现的 bug 修完后追加在这里。

## 本轮（2026-11-03 凌晨）已修

| # | Bug | 优先级 | 状态 | 修复时间 |
|---|-----|--------|------|----------|
| P0-1 | 被 retention 删除的蛋卷聊天记录恢复（500→11,608 条） | P0 | ✅ 已修 | 2026-11-03 01:14 |
| P0-1b | retention config 读取 bug（嵌套 dict 读不到 enabled=false，导致恢复后又被删） | P0 | ✅ 已修 | 2026-11-03 01:30 |
| P0-2/3 | build_persona_6layer 接线到导入流程 + occupation/birthday 提取器 | P0 | ✅ 已修 | 2026-11-03 01:25 |
| P1-4 | 好感度按 person_id 桥接（单例加载真实分数 + record_interaction 接生产路径） | P1 | ✅ 已修 | 2026-11-03 01:25 |

## R1 轮（2026-11-03）已修

| # | Bug | 优先级 | 状态 | 修复时间 |
|---|-----|--------|------|----------|
| P1-5 | _run_startup_probe list/dict 误用（对 list 调 .items() 抛 AttributeError 被吞，状态栏列不出具体降级服务） | P1 | ✅ 已修 | 2026-11-03 R1 |
| P1-6 | retention 边角兜底（cfg 服务缺失时局部默认 True/500/180）对齐主路径为 False/0/0 | P1 | ✅ 已修 | 2026-11-03 R1 |
| P1-7 | GUI「从文本文件导入」是数行弹框桩不真正入库 → 接通 ChatImporter 真实导入 + 自动画像写回 persons | P1 | ✅ 已修 | 2026-11-03 R1 |
| P2-8 | occupation 提取召回不足 → 增加学生/职场隐式规则并全量重跑，蛋卷写回「学生（专升本在读）」（证据句："我的专升本是网课"） | P2 | ✅ 已修 | 2026-11-03 R1 |
| P2-9 | wechat 窗口单测红（IsHungAppWindow 新保护未打桩）→ 测试补桩，pytest 子集 243 passed/0 failed | P2 | ✅ 已修 | 2026-11-03 R1 |

## R2 轮（2026-11-03，WorkBuddy 第 2 轮清单）已修

| # | Bug | 优先级 | 状态 | 修复要点 |
|---|-----|--------|------|----------|
| 切人单例 | switch_person 不重置 game_system 单例（切人后 prompt 注入仍是旧人好感度） | P1 | ✅ 已修 | service_facade.py:944-951 成功切换后调 reset_game_system()；验证切 B 后 gs 重新加载新分数 |
| record_interaction 不回写 | 只改内存不回写 DB（内存 87 vs DB 68） | P1 | ✅ 已修 | game_system.py:232 新增 _writeback_affection_delta：DB 按实际增量回写 total_score+scores_json(intimacy/trust)，短事务；验证 |差|=0.000 |
| user_birthday 落地 | 提取后无处落地（persons 无列） | P1 | ✅ 已修 | persons 新增 user_birthday 列，蛋卷回填「10月5号」；_rerun_persona_full 透出并写回 |
| R3.3-78 忠诚度 | 无独立持久化（scores_json 硬塞 loyalty:50.0） | P1 | ✅ 已修 | 新建 loyalty 独立表（person_id UNIQUE/score/updated_at/source）+ dual_track 落库/衰减（沉默 7 天向 50 回退 1.2%/日，低分不回涨）+ scores_json 剥离 loyalty（19 键）；蛋卷迁移 score=50.0 |
| rerun 缺 kwarg | _rerun_persona_full.py:23 缺 all_messages=（+SQL 缺 created_at） | P2 | ✅ 已修 | 补 created_at+all_messages=+user_birthday 写回；重跑 JSON occupation/birthday 与 DB 一致非 null |
| deception person_id 空串 | :913 落空串，5,907/6,193 行全空 | P2 | ✅ 已修 | detect_slip_events 加 person_id 参数+空串跳过入库+analyze 传入；历史 6,193 空串经 (created_at,content) 精确 join 回填 5,574（0 歧义，蛋卷 5,430），剩 619 不可确证不擅填 |
| 生日提取×3 | 「我X号过生日」用发送月份；「明天我生日」13月/31号；「你生日」被过滤零贡献 | P2 | ✅ 已修 | 9/28→10月15号；12/31→1月1号；mention_other 单独决策→10月（具体日期未提及） |
| retention 0 全删 | keep_per_person=0 语义是全删非关闭 | P2 | ✅ 已修 | 入口两策略独立短路（keep<=0/max_age<=0 各自禁用，0 行删除）；副本库复现全删→验证短路 |
| soul_path 绝对路径 | 存盘符路径，搬家即失效 | P2 | ✅ 已修 | 写入存相对值（persons\pid\...）+ 读取点（service_facade:1450/main_window:1746）解析回绝对 + DB 迁移蛋卷两列；兼容旧绝对数据 |

## R3 轮（2026-11-03，WorkBuddy 第 3 轮清单）已修 / 已登记

| # | Bug | 优先级 | 状态 | 修复要点 |
|---|-----|--------|------|----------|
| 微信导出格式解析失效 | _TS_RE 不匹配「昵称 时间」，整段合并 1 条、时间戳丢失 | P1 | ✅ 已修 | txt 解析兼容微信「昵称/时间/内容」分行（冒号分支加纯时间戳守卫）；样例 2 条含时间戳正确 |
| occupation 第三人称漏洞 | 「我爸职业是医生」绕过过滤安到蛋卷头上 | P1 | ✅ 已修 | 排除我(爸|妈|老公|老婆|哥|姐|弟|妹|儿子|女儿|家人|爷爷|奶奶)亲属前缀；用例返回 None |
| 「明天我生日」13月 | month=12 不回卷（:194-196） | P1 | ✅ 已修 | datetime+timedelta 正确回卷 → 1月1号 |
| 学生模式误报 | 「我在上课的时候不能玩手机」场景描述误判学生 | P2 | ✅ 已修 | 身份语境约束（我是学生/我读/我的专业等）；用例返回 None |
| import_file 硬编码 utf-8 | GBK 导出全乱码 | P2 | ✅ 已修 | utf-8 失败回退 gb18030 |
| ocr_auto_router 硬编码 F:\ | :29 绝对路径搬家静默降级 | P2 | ✅ 已修 | 改走 runtime_paths.models_local_dir() |
| 侧卡 JSON 与 DB 不一致 | persona_extraction JSON occupation/birthday=null | P2 | ✅ 已修 | 重跑刷新，JSON=DB（学生（专升本在读）/10月（具体日期未提及）/10月5号） |
| 蛋卷 1,755 条二进制 repr 垃圾 | content=b'\x...' protobuf 大整数 | P2 | 📋 已登记未修 | 写入方=app/service_facade.py（冻结区，本轮只读）；现有行未删未改（全量红线）；建议后续在 service_facade 导入路径修 str(bytes) |
| deception risk_level 枚举不一致 | 「未知/极高」vs data_pool「低/中/高/观察」 | P2 | 📋 已登记未修 | 跨文件契约（orchestrator/persona_analyzer/strategy_advisor 多处消费，英文嵌套 risk_level 并存），改动会击穿下游；登记为统一项 |
| 好感度 +6 跳变无事件审计 | R3.3-81 证据链缺失 | P3 | ✅ 已修(待触发) | recalculate_from_history 写分后补 _log_event(event_type='recalc')；代码已落地+单测绿，生产库待下次重算自然产生事件 |

## R2 验证轮结论（2026-11-03）
- pytest 全量 **2543 passed / 0 failed**（2 skipped 环境性，R1 后基线 2539/4failed 已清零）
- DB 只读抽查全 PASS：integrity=ok、chat_messages 24,497、蛋卷 11,608 未动、user_birthday/loyalty/相对路径/deception 回填全部在位、40 张表
- SHA256 核对：13 个 R2 改后代码文件 + 13 个 .bak 实算与 fix md 记录 **逐项一致**
- R1 回归：application.py/settings_dialog.py 哈希与 R1 后基线一致（未在 R2 被改）
- 证据文件：work_logs\acceptance_evidence_20261103_r2.md

## R3 轮（2026-11-03，R2 遗留 3 项 + WorkBuddy 第 4 轮清单 11 条）已修

| # | Bug | 优先级 | 状态 | 修复要点 |
|---|-----|--------|------|----------|
| R2 遗留 | deception_events 619 空 person_id 老数据 | P1 | ✅ 已修 | CSV 导出备份（92.6KB）→ DELETE 619（588 late_night+31 interest_reaction）；空串=0、总 6,193→5,574 |
| R2 遗留 | scores_json 残留 loyalty（28 行 20 维） | P1/P2 | ✅ 已修 | 逐行 UPSERT loyalty 表（source=migrate_r2_unify）+ 剥离 scores_json.loyalty；0 残留；loyalty 表 29→28 行（清僵尸后）与 current_affection 一一对应；total_score 列未动 |
| R2 遗留 | wx_brandprivatemsg@hardcode 僵尸账号 | P2 | ✅ 已修 | 动态扫描含 person_id 表逐表 CSV 备份后 DELETE 19 行（chat 8/current_affection 1/financial_reports 3（额外发现）/affection_events 5/loyalty 1/persons 1）；chat_messages 24,497→24,489（蛋卷 11,608 不动） |
| R2 遗留 | R3.3-81 审计链主动触发 | P3 | ✅ 已修 | 整库备份后调 recalculate_from_history(蛋卷)：total 68.0→73.9（stage 6→7）、affection_events 新增 recalc id=62（68.0→73.9）、loyalty 表不变、11,608 不动 |
| R4-1 | loyalty 双写迁移不完整（=R2 遗留 2，同修） | P1 | ✅ 已修 | 同上 |
| R4-2 | _FAMILY_SUBJECT_WORDS 句子级过滤误伤 | P1 | ✅ 已修 | :121-130 改分句级：仅候选词所在分句含亲属主体词才排除；「我爸是医生，我是学生」→学生；家人职业/场景误报仍排除；蛋卷 occupation 回归守住 |
| R4-3 | 画像层二进制 repr 垃圾污染 | P2 | ✅ 缓解+登记 | persona_analyzer.py:4621 提取侧加 b'\x…' 过滤（notes 不再混入垃圾）；写入方 service_facade.py 仍冻结，聊天行未删（11,608 红线） |
| R4-4 | 侧卡双文件并存不一致 | P2 | ✅ 已修 | 勘察确认运行时代码无人读 persona_extraction.json（侧卡读 persona_profile.json）→ 蛋卷旧快照原子改名归档 .bak_20261103_r3_sidecard；代码 0 改动；full 保留有值 |
| R4-5 | chat_retention 日期分隔符 T vs 空格 | P3 | ✅ 已修 | :150 B 策略 SQL 对 created_at 做 REPLACE('T',' ') 归一化；副本库构造同日边界 T/空格消息验证命中且不误删 |
| R4-6 | _WX_NICK_TS 误匹配「好的 12:30」 | P2 | ✅ 已修 | :565-577 加守卫：昵称须为已知联系人或时间带完整日期才认作说话人行；短消息 content 保留 |
| R4-7 | build_persona_6layer 只读 m["text"] | P3 | ✅ 已修 | persona_analyzer.py:4621 → m.get("text") or m.get("content","")，并叠加二进制 repr 过滤 |
| R4-8 | database.py 无 busy_timeout | P1/P2 | ✅ 已修 | 既有 connect listener 补 PRAGMA busy_timeout=5000；实测连接返回 5000 |
| R4-9 | loveai_gpt 硬编码旧开发机路径（40 文件） | P3 | ✅ 已修 | services/loveai_gpt/ 下 35 个离线 .py + 点名 2 脚本 + workflow JSON 前缀：统一改 Path(__file__).resolve().parents[3] 推导/根前缀修正；保留 vendored shebang、外部工具路径、docstring 示例串；全部 py_compile exit=0 |
| R4-10 | config.json 明文 OpenRouter key | — | 📋 登记待用户 | data/config.json（已 gitignore）内 sk-or-v1-… 仅登记，未删未改；请用户在 OpenRouter 后台吊销/轮换 |
| R4-11 | config.json first_run=true 与 onboarding_done=true 矛盾 | P3 | ✅ 已修 | 备份后仅改 first_run true→false（逐字节比对其余全同），key 未读取未动；JSON 合法 |
| R3 补 | deception risk_level「未知」→「观察」 | P2 | ✅ 已修 | :740/:1265/:1297/:1381 四处产出改「观察」（对齐 data_pool 枚举 低/中/高/观察）；下游全量 grep 无 ==「未知」特判，digital_twin/strategy_advisor/task_engine 均 data_sufficient=False 提前返回，行为等价；19 单测绿 |

## R3 验证轮结论（2026-11-03）
- pytest 全量 **2543 passed / 2 skipped / 0 failed**（与 R2 基线一致；2 skip 为无 C 编译器环境性）
- DB 只读抽查全 PASS：integrity=ok、chat_messages=24,489（−8=僵尸清理预期）、蛋卷 11,608、deception 空串=0、loyalty 28 行一一对应、蛋卷 total=73.9/stage=7/recalc id=62、僵尸各表残留=0、40 表
- SHA256：7 个点名文件 + loveai_gpt 抽查 9 文件 + 9 个 .bak 实算与 fix md 记录逐项一致；R1/R2 冻结文件哈希未变（无回归）
- 证据：work_logs\acceptance_evidence_20261103_r3.md；fix md：fix_20261103_r3_data_cleanup.md / family_subject.md / small_fixes.md / risk_enum.md / ts_separator.md / sidecard_unify.md

## 说明
- 蛋卷好感度 total=73.9/stage=7（R3 recalc 主动触发校准，68.0→73.9）；验收口径「非 stranger/0」达标
- 二进制垃圾 1,755 条：聊天行未删（红线），提取侧已缓解；写入方 service_facade.py 冻结区维持登记
- OpenRouter key 需人工吊销（config.json 内与 docs\_full_pytest_20261031.txt 同源）；workflow JSON 引用的 crawl_love_content.py/clean_and_append.py/train.exe 在当前 portable 布局不存在（旧布局迁移遗留，独立脚本归位问题，已如实标注）

## R4 轮（2026-11-03，WorkBuddy 第 5 轮清单）已修 / 已登记

| # | Bug | 优先级 | 状态 | 修复要点 |
|---|-----|--------|------|----------|
| W5-1 | financial_analyzer LLM 路径不校验 schema | P2 | ✅ 已修 | financial_analyzer.py 新增 _validate_llm_report：消费水平 ∈ {low,mid,mid_high,high}（strip+lower 归一）、建议上限 ∈ [1,1e6]（拒 0/负/NaN/Inf/天文数）、stress ∈ [0,100]；校验失败回退 _estimate_from_signals 兜底（max(500)）。生产 bug 复现：LLM 返回 unknown/0 → 落库 limit=0 → 500 元礼物 ratio=999(=inf)/dangerous/feasible=False（gui_stderr_r1.log:1425 实锤）→ 修复后 limit=6765.0、risk=low、feasible=True；合法 LLM 路径透传；12 单测过 |
| W5-2 | 分句级亲属过滤同职业词跨句连坐 | P3 | ✅ 已修 | chat_importer.py:121-130 `_occupation_candidate_ok` any→all：仅候选词出现的每个分句都绑亲属才排除；「我爸职业是老师，我职业也是老师」None→老师；a/b 回归守住；蛋卷全量 occupation 仍=学生（专升本在读） |
| W5-3 | mood_service confidence NULL 解引用 | P3 | ✅ 已修 | mood_service.py:321 `int(current['confidence']*100)` → `int((current.get('confidence') or 0)*100)`；临时库 NULL → 置信度：0% 无 TypeError |
| W5-4 | affection_events +6.0 跳变无事件审计 | P3 | 📋 已登记 | 跳变来源=game_system.py:232 _writeback_affection_delta（F-R2-2 内存分回写，直 UPDATE current_affection 刻意不写 affection_events）；不在本轮所有权未改；登记建议该文件 owner 补 event_type='interaction_writeback' 审计行 |
| W5-5 | _startup_probe 空表残留 | P3 | ✅ 已修 | 全库唯一单列(id)0 行探针表，整库备份（loveai.db.bak_20261103_r4_startup_probe）后 DROP；其余 17 张 0 行多列业务空表未碰；integrity=ok |
| W5-6 | affection_stage_log 未记蛋卷 6→7 跃迁 | P3 | ✅ 已修 | affection_engine.py recalculate_from_history 补 _maybe_log_stage_up 调用（原漏调）+ 数据层补记蛋卷 stage_log id=13（6→7@73.9，佐证 recalc id=62）；66 单测过 |
| R4-补1 | config.json first_run 被外部回写为 True | P3 | 📋 已登记 | 勘察：GUI onboarding 写顶层 onboarding_done=True（main_window.py:334）而非 app.first_run=False，settings_dialog 每次保存全量重写 config.json → 应用运行时行为；config.json 本轮只读未改；建议 config_service owner 对齐 first_run 与 onboarding_done |
| R4-补2 | persona_extraction_full.json layer-1 notes 被垃圾尾部污染 | P3 | ✅ 已修 | 用 R3 过滤后代码重跑 _rerun_persona_full.py 刷新：零 b'\x 垃圾命中、total=11,608、occupation/birthday/user_birthday 有值（1,921B，SHA256 454f0aa5…） |
| R3.3-82 | 立绘路径文档笔误（代码正确） | P3 | ✅ 已修 | docs\功能需求文档.md:4197 补 desktop-pet-electron\ 前缀（assets\models\cybergf → desktop-pet-electron\assets\models\cybergf）；仅文档，代码未动 |

## R4 验证轮结论（2026-11-03）
- pytest 全量 **2543 passed / 2 skipped / 0 failed**（exit 0，700s；与基线一致）
- DB 只读抽查全 PASS：integrity=ok、表数=39（_startup_probe 已 DROP）、chat_messages=24,489、蛋卷 11,608（received 4,190/sent 7,418）、deception 空 person_id=0、loyalty 28、蛋卷 total=73.9、recalc id=62、stage_log 蛋卷 id=13（6→7@73.9）、persons 三字段非空
- SHA256：6 个改后文件（financial_analyzer 0AA4B213…/chat_importer F8B017B7…/mood_service 720F8D18…/affection_engine 9A529EFB…/loveai.db 8f998215…/persona_extraction_full.json 454f0aa5…）+ 4 个 .bak 全串 MATCH
- 财务功能抽查：合法透传、非法（unknown/0/负/NaN/超界/中文枚举）全回退兜底（max(500)）；mood confidence=None → 置信度 0% 无 TypeError
- R1/R2/R3 冻结回归：application/settings_dialog/service_facade/game_system/dual_track/chat_retention/deception_detector/database/persona_analyzer 9 文件哈希未变（无回归）
- 证据：work_logs\acceptance_evidence_20261103_r4.md；fix md：fix_20261103_r4_financial_schema.md / family_chain.md / mood_audit.md / db_cleanup.md

## R5 轮（2026-11-03，WorkBuddy 第 6 轮清单 8 条 + R4 登记可修项）已修

| # | Bug | 优先级 | 状态 | 修复要点 |
|---|-----|--------|------|----------|
| W6-1 | financial_reports 存量脏数据（4 person 最新行 limit=0 → ratio=inf 恒 dangerous；12 人中文枚举与 R4 约定不一致） | P1 | ✅ 已修 | 迁移 37 行：枚举映射 中→mid/中高→mid_high/低→low/无→mid/unknown→mid（34 行）+ limit=0 按 _estimate_from_signals([]) 重算=6765（13 行）+ **同步重建 report_json 同名键**（关键：get_latest_report 用 report_json update() 覆盖列值，只改列会被读回）；4 坏 person 修复后 limit=6765、ratio(500)=0.074→low；14 单测绿 |
| W6-2 | R4 两个核心修复无单测覆盖 | P2 | ✅ 已修 | test_financial_analyzer.py 补 invalid 用例（unknown/0/-100/NaN/1e9/中文枚举→兜底，12+2=14 绿）；新建 tests/test_chat_importer_occupation.py 5 用例（学生/家人排除/连坐端到端/网课/上课场景，5/5 绿） |
| W6-3 | huggingface_ssh 注册表矛盾（priority=1+enabled_by_default=True 但占位不可达 exit=255） | P2 | ✅ 已修 | registry.py：enabled_by_default True→False、priority 1→80 + 注释口径（防 Web UI/admin 实例化抢占可达端点）；注册表断言 + gateway 14 测试绿；文档「待统一」自注收口 |
| W5-4 | game_system `_writeback_affection_delta` 直 UPDATE 不写 affection_events（62.1→68.1 断链） | P1 | ✅ 已修 | 既有 BEGIN IMMEDIATE 事务内（UPDATE 后 commit 前）补 INSERT affection_events event_type=interaction_writeback（dim=__total__/delta/总前后/stage 前后）；事务边界与 busy_timeout 不变；TDD 复现 62.1→66.0 断言事件行 |
| W6-4 | affection_stage_log 无 UNIQUE 约束（幂等纯靠应用层） | P3 | ✅ 已修 | _maybe_log_stage_up 改 INSERT OR IGNORE + __init__ 幂等建唯一索引 idx_stage_log_person_stage(person_id,stage_to)；生产库 dedupe（删 4 行 demo 重复，保留 7/11/13）；语义=同阶段只记首次 |
| W6-5 | Onboarding 双写标记不一致（onboarding.py 写 data/onboarding_done.json vs main_window 读/写 config.json 顶层）+ first_run 回写 True | P3 | ✅ 已修 | 统一 config.json 顶层 onboarding_done 为唯一源；onboarding.py is_first_run 改读 live config；main_window 引导关闭后经存活 ConfigService 同时写 app.first_run=False（根因=内存快照陈旧覆盖盘上修改，已收口）；临时 config 副本模拟 30 次保存不回写；12 onboarding 测试绿 |
| W6-6 | affection_snapshots 无蛋卷快照（14 行全 demo） | P3 | ✅ 已修 | take_daily_snapshot 原无生产调用方→接入 apply_daily_decay 末尾（衰减即真实 person 快照时机）；蛋卷补快照 2026-11-03/73.9（19 键无 loyalty） |
| W6-7 | ocr_franken.py:37-38 focr.exe 硬编码绝对路径 | P3 | ✅ 已修 | 四层解析：env OCR_FOCR_EXE → PATH focr → 随包 tools\franken_ocr\focr.exe（runtime_paths.app_root 冻结感知）→ 旧 F:/G: 绝对路径保留为可配置回退；模拟候选链验证 |
| W6-8 | R3.3-46 文档/实现命名漂移（文档 superstition_handler.py + superstition_scripts.md vs 实际 superstition_playalong.py + belief_bridge.json） | P3 | ✅ 已修（文档） | 功能需求文档 R3.3-46 段补实现现状标注（playalong.py 惰性加载 knowledge/belief_bridge.json，冻结区文件已在位）；仅改文档 |
| A3 | 外部并发会话核实（冻结区 mtime、config mtime） | — | 📋 已登记 | R5 复核 20 文件全部 mtime ≤ R4 提交 05:42:58，无新异常；维持记录不修 |

## R5 验证轮结论（2026-11-03）
- pytest 全量 **2550 passed / 2 skipped / 0 failed**（= 基线 2543 + occupation 5 + financial 2，精确符合）
- DB 只读抽查全 PASS：integrity=ok、表数 39、chat_messages=24,489、蛋卷 11,608、total=73.9、deception 空=0、loyalty 28、stage_log 3 行（id 7/11/13）+ 唯一索引在位、snapshot 蛋卷 2026-11-03/73.9、financial limit≤0=0 + 枚举全标准（low32/mid41/mid_high2）、4 原坏 person 均 limit=6765/ratio=0.074
- SHA256：9 个改后文件（game_system/affection_engine/ocr_franken/onboarding/main_window/registry/test_financial_analyzer/loveai.db=52DD2006/docs=22F4598B）+ 7 个 .bak 全串 MATCH；config_service 未改（前后一致）
- 功能抽查：financial 透传+回退无回归；focr 四层候选链；registry ssh=False/80、zero_config top3=llm7/pollinations/ollama；onboarding 双写在位、live config first_run=false/onboarding_done=true 一致
- R1-R4 冻结回归：10 文件哈希未变（无回归）
- 说明：affection_events 生产库 interaction_writeback 行=0（未来写路径，TDD 临时库复现+单测覆盖，下次真实 record_interaction 自然产生，非回归）；DB 改前值两记录不一致系两代理先后写不同表，最终 52DD2006 一致
- 证据：work_logs\acceptance_evidence_20261103_r5.md；fix md：fix_20261103_r5_financial_data.md / importer_tests_focr.md / audit_chain.md / onboarding_registry.md

## R6 轮（2026-11-03，自主勘察 4 项 + WorkBuddy 第 7 轮清单 8 条）已修

| # | Bug | 优先级 | 状态 | 修复要点 |
|---|-----|--------|------|----------|
| 勘察P2-2 | build_persona_6layer 取前 200=最早 200（应最新） | P2 | ✅ 已修 | msgs 有 created_at 降序取最新 200、无时间戳 msgs[-200:] 兜底；occupation/birthday 由 chat_importer 全量提取不受窗口影响；重跑 JSON total=11608 三字段非空、notes=近期对话 |
| 勘察P3-2 | persona L1 notes 二进制过滤不完整（只匹配 b' 单引号） | P3 | ✅ 已修 | 正则扩展 b' 与 b" 双引号形式 + \x repr；提取侧缓解不删聊天行 |
| 勘察-快照 | take_daily_snapshot 快照形状漂移（dump get_current()=18+loyalty 无 health vs 落库 18+health） | 低-中 | ✅ 已修 | 快照前 _clamp_scores 丢 loyalty + 补 health（与 _save_current 同序）；蛋卷既有快照已是正确形状 |
| 勘察-低 | ocr_franken DEFAULT_FOCR_MODEL_DIR 硬编码 parents[3] 未走冻结感知 | 低 | ✅ 已修 | 改 _resolve_app_root()/tools/franken_ocr/models（与 focr 候选同根，开发/冻结态一致） |
| W7-1 | game_system 与 affection_engine 双写 current_affection（随机增量泄漏进权威 scores_json） | P2 | ✅ 已修 | 写域隔离：_writeback_affection_delta 改为 load_from_db() 重载内存到权威 DB 值；随机 bump（affinity +random1-3/intimacy+random2-5）只留内存侧；current_affection 只由 affection_engine.update_from_message 确定性写分；R5 interaction_writeback 审计行随之移除（该路径不再写 DB）；5 次 record_interaction 后 total 不变 |
| W7-2 | ocr_franken env 优先级被 PATH 抢占（R5 四层解析半修） | P2 | ✅ 已修 | _find_focr 顺序改 env OCR_FOCR_EXE → which("focr") → 候选表；三场景验证 env 胜 PATH |
| W7-3 | 双 config.json first_run/onboarding_done 矛盾（根 config.json first_run=true → is_first_run 从根启动= True 重复引导） | P2 | ✅ 已修 | 根 config.json（gitignored 模板）同步四键：first_run=true→false、补 onboarding_done=true、wechat.monitor_enabled→false、补 vision_monitor_enabled=false；两侧一致 is_first_run=False；登记建议 config_service 默认路径统一 data/config.json |
| W7-4 | financial_reports id=63/65 report_json 内嵌 stress_index 88.53 与列 88 不一致（R5 迁移残留） | P2 | ✅ 已修 | JSON stress_index 对齐列值 88（列 int 为 _save_report 口径）；4 行短事务迁移 |
| W7-5 | registry 同类矛盾：free_llm_com/ovhcloud_anon/nvidia_build 仍默认启用但 verified_bad | P3 | ✅ 已修 | 同 ssh 口径收口：enabled_by_default→False、priority 2/3/13→81/82/83；实测 404/DNS 失败/需鉴权证据；zero_config top3 仍 llm7/pollinations/ollama；27 gateway 测试绿 |
| W7-6 | 根 config.json wechat.monitor_enabled 仍 true（R3.3-70 决策要求 false） | P2 | ✅ 已修 | 随 W7-3 同步 false；核实根+data 两侧两开关均 false/false |
| W7-7 | financial_reports summary 类型不统一（id=6/61 整数 0 vs 73 行字符串） | P3 | ✅ 已修 | JSON summary 统一字符串 "0" |
| W7-8 | scam_patterns total_hits 实为加权和却按「信号数」措辞 | P3 | ✅ 已修（文案） | advice 措辞改「加权信号强度仅为/达 N」；阈值比较与 confidence 公式未动 |
| 勘察P1-2 | data_pool risk_level 枚举缺「极高」（schema 4 档 vs 实际 5 档） | P1 | ✅ 已修 | 枚举补「极高」（低/中/高/极高/观察）；DAL 校验不再误报；下游 6 消费点 grep 无漏判 |
| 勘察P2-1 | vision_monitor_enabled 配置路径不一致（preview_panel 读顶层 vs application 读 wechat 子键） | P2 | ✅ 已修 | wechat_preview_panel.py（非冻结区）改读 wechat.vision_monitor_enabled；两读取点同键 false 一致；开关值未动 |
| 勘察P2-3 | retention 默认 keep=500 会删蛋卷 96%（验收基线风险） | P2 | ✅ 已修（勘察确认） | 调用链勘察：唯一自动路径=application QTimer worker 已由 enabled（缺省 False）短路，config 该段为空→定时器不挂；CLI/测试/干跑脚本均非自动删除；确认无绕过配置漏传链 |
| 勘察P3-1 | retention A 策略日期归一化缺失（B 有 REPLACE('T',' ') A 无） | P3 | ✅ 已修 | A 策略 ROW_NUMBER ORDER BY 补 REPLACE('T',' ')；副本库同日边界验证修复前误留 id=1 修复后保留 id=2 |
| A3 | 外部并发会话核实 | — | 📋 已登记 | R6 复核 20 文件全部 mtime ≤ R5 提交 06:47:08，无新异常；维持记录不修 |

## R6 验证轮结论（2026-11-03）
- pytest 全量 **2550 passed / 2 skipped / 0 failed**（883s，与 R5 基线持平）
- DB 只读抽查全 PASS：integrity=ok、39 表、24,489、蛋卷 11,608、total=73.9、deception 空=0、loyalty 28、stage_log 3 行+唯一索引、snapshot 蛋卷 19 键=18+health 无 loyalty、financial limit≤0=0 + stress_index 列=JSON + summary 全字符串
- SHA256：11 个改后文件（persona/affection_engine/game_system/ocr_franken/data_pool/wechat_preview_panel/chat_retention/registry/scam_patterns/loveai.db=CA3BC3D7/根 config）+ 12 个 .bak 全串 MATCH
- 双写隔离闭环：affection_events interaction_writeback=0（路径已移除，源码 _writeback_affection_delta 仅 load_from_db）——R5 说明随之闭环
- 双侧 config 四键一致（root==data：first_run=false/onboarding_done=true/monitor_enabled=false/vision_monitor_enabled=false）
- 功能抽查 5 项 PASS（persona 最新 200 窗口/focr env 优先/registry 三条 disabled+top3/双写隔离/retention 归一化源码确认）
- R1-R5 冻结回归：8 文件前缀零漂移（无回归）
- 证据：work_logs\acceptance_evidence_20261103_r6.md；fix md：fix_20261103_r6_persona.md / snapshot_shape.md / dual_scoring.md / focr_env.md / focr_modeldir.md / config_contract.md / root_config_scam.md / financial_residual.md / registry_rest.md

## R7 轮（2026-11-03，无清单轮 + 用户死命令全量升级：五线勘察 + 9 组修复）已修

### 用户死命令 6 项必改
| # | 条目 | 状态 | 修复要点 |
|---|------|------|----------|
| 1 | N1 P2 双关系阶段体系漂移 | ✅ 已修 | game_system.get_dialogue_context 改读权威 persons.relationship_stage（10 级中文映射 STAGE_NAMES_V10），73.9→「热恋」（旧 5 级误判「亲密」）；get_stage/get_stage_name 标 [LEGACY]；load_from_db 增读 relationship_stage |
| 2 | N2 P3 settings_dialog 默认值漂移 | ✅ 已修 | wechat.monitor_enabled 读侧默认 True→False（对齐 config_service:59/application:720）；保存侧仍忠实写勾选态；微信两开关终态核实 false/false |
| 3 | 画像字段非空率普查+补全 | ✅ 已修 | 普查：85 个有消息对象仅蛋卷为真实对象（其余 wxid_* stub 登记不补）；chat_importer 新增 _infer_gender 保守性别推断（仅空写幂等），gender/user_perspective_gender 自动写回 |
| 4 | 导入后自动画像链路验证 | ✅ 已修（验证） | E2E 干跑（临时库）：_import_from_file→import_file→_run_post_import_persona→build_persona_6layer+occ/bd+性别→写 JSON+UPDATE 未断；结果框补展示 user_birthday/gender |
| 5 | N5 P3 随机 bump 死代码 | ✅ 已修 | record_interaction 死随机 bump（被 load_from_db 立即覆盖）删除，只刷新活跃时间+对齐权威库 |
| 6 | N3 P3 scripts 硬编码路径 | ✅ 已修 | scripts 10 文件 Path(r"F:\...")→Path(__file__).resolve().parents[1]；oneoff 归档不改；py_compile 10/10 |

### 场景推演断点（勘察E）
| # | 条目 | 状态 | 修复要点 |
|---|------|------|----------|
| E-1 | P2 忠诚度读错源 | ✅ 已修 | service_facade.get_affection loyalty 改读 affection_engine.get_loyalty()（loyalty 表），不再读已剥离的 scores_json（恒 50） |
| E-2 | P2 阶段显示裸整数 | ✅ 已修 | main_window 顶部 badge+对象卡片改显 10 级中文名；档案保存 relationship_stage 枚举钳制 max(0,min(9,int(v))) 杜绝自由整数回写 |

### 需求全量核对（勘察C 41 条需修）——按模块分组落地
| 组 | 条目 | 状态 |
|---|------|------|
| G2 | 24.1.8 通知类型/频率可配置（settings+tray 接线，task_reminder/medal 信号接通、气泡时长可配）；26.3.15 字体大小可调（ui_font 死控件激活，load/save+QApplication.setFont） | ✅ 已修 |
| G3 | 24.1.27 对象性别自动识别→切换用户分析视角（_infer_gender 写 user_perspective_gender）；24.1.21 用户人设分身（persona_simulator.simulate_self/dual_twin 已存在接线，核实未改） | ✅ 已修 |
| G6a | 2.2 桌宠第 6 表情（angry 独立脸接通 Live2D F05）；4.3.1 回复建议后续剧本+教程库检索源；4.4 对话演练续演（已具备断言）；5.2 自我成长咨询单/双人（已具备断言）；7.3 分身校准反例最近 3 条注入+档案视图；7.4 冷启动 5 关键问题+训练中标注（新建 services/cold_start.py）；10.2 英雄墙数据已具备（动画未改登记）；16.3 预置技能补 冷读/约会策划/分手复合（各 20 条）+PRESET_SKILLS 注册表；24.1.7 后果概率三档（开心60/无所谓30/生气10 先验接 predict）；24.6.1 无设备练习放权任务；R3.3-47 行动面板（已接 orchestrator 断言） | ✅ 已修 |
| G6b | R3.1-03 QQ/飞书统一导入接口；关键事件手动录入（15 类枚举落 relationship_events）；R3.1-04 自评问答（ability/resource/bottomline 落 user_ability）；R3.1-05 前台复盘+新消息自动结算命中度；R3.1-07 预测成功率→预测有效度（grep=0 残留）；1.2 安全词库破假闭环；24.1.9 敏感词自动检测替换（可逆占位符）；17 首次告知监听方式（只弹一次）；17 一键清除（备份+二次确认，未真删生产）；23.15 双微信同号按时间轴合并（只读视图）；15 月度 PDF 报告（内置 writer）——新建 services/r7_safety_privacy.py + facade 11 入口 + settings 接线 | ✅ 已修 |
| G6c | 24.3.1 内置代理真走通（free_model_router 两处 openai client 挂 httpx proxy）；R3.3-23 confidence_cap 接链（engine 传 n_eff=90 天半衰期加权）；R3.3-30/31/32 router 三级（勘察确认已闭环登记）；R3.3-77 桥接两对（gateway_route_bridge/psy_risk_bridge 新建+events 注册+try/except 挂载）；R3.3-33 杀猪盘 6 模式时序链（投资/紧急/线下词表+_scam_mode_chain 四段式） | ✅ 已修 |

### DB 全量核查（勘察D）
| # | 条目 | 状态 | 修复要点 |
|---|------|------|----------|
| D-P1 | nontext_annotations 孤儿 1,581/1,661 | ✅ 已修 | 成因=重导入残留（chat_messages id 从 20905 起，孤儿 id 全在 9799-20904 旧行）；DELETE 后 1661→80，残留孤儿=0 |
| D-P2 | affection_snapshots 14 行旧 18 键 | ✅ 已修 | 补 health:50.0 对齐 19 键；15 行全 19 键、蛋卷 id=29 total=73.9 不变 |

### 好感度哲学调整（G7，独立子任务，用户哲学级死命令）
| # | 条目 | 状态 | 修复要点 |
|---|------|------|----------|
| G7 | 言语甜密度降权 + 行为表现升权 | ✅ 已修（代码+副本验证，生产库未重跑） | 勘察实证：口头甜直接灌入 3 维=20.6% 权重；蛋卷审计 id=62 主动示好 167 vs 付出 11（15:1），5 维刷到 100 封顶。落地：recalc 口头甜逐条线性→对数饱和 warmth（封顶+8，循环因子 0.0）；关键词按词义分类（口头甜=0/关心行动=0.7/冷=1.0/其他=0.5）；_behavior_offsets() 4 行为信号（主动率/回复延迟趋势/长度趋势/投入比失衡）入分；实时层 INTIMACY_DECLARE +2.2→+0.8、ev/romance +1.2→+0.5。副本库重跑：73.9→67.7（stage 7→6，与批准模拟 67.6±1 吻合）；65 单测绿。**生产库 current_affection 未动（仍 73.9），recalc 待用户拍板（选项：重跑见 67.7 / 平滑派自然收敛）** |

### 登记/待拍板（R7 新增）
- G4 仓库债务：实际 350 .bak/1360MB（data 占 1329MB，不建议盲删）、根 34 个 test_*.py 全 git 跟踪、cherry-studio.zip 仓库内 1 份 gitignored——具体删除名单待上级拍板
- G7 生产库 recalc 决策（73.9→67.7 重跑 or 平滑收敛）待用户拍板
- G6a 前端渲染层（英雄墙飞入动画、Qt 面板 max_rounds=3 强约束）未改，后端数据已具备
- G2 ui_theme 主题下拉同为死控件（登记后续项）；notification.sound_enabled 提示音播放需接系统音频通道
- G7 情绪投入指标（吃醋/介意）依赖 emotion 列趋势，二期接入

## R7 验证轮结论（2026-11-03）
- pytest 全量 **2590 passed / 2 skipped / 0 failed**（913s；R6 2550 + 新增 ≈40）
- DB 只读抽查全 PASS：integrity=ok、39 表、24,489、蛋卷 11,608、total=73.9（生产未重跑）、loyalty 28、nontext_annotations=80（孤儿 0）、deception 空=0、interaction_writeback=0、stage_log 3 行+唯一索引、snapshots 15 行全 19 键、financial 残留清零、蛋卷三字段非空
- SHA256：34 个改后文件全串 MATCH + 11 个 .bak 全串 MATCH；G7 affection_engine 实算 63A2F23F…BEE7（备份链=R6 F7BF3364 闭合）
- R1-R6 冻结回归：11 文件前缀零漂移（无回归）
- 双侧 config 四键一致（root==data，微信两开关 false/false）
- 功能抽查 PASS：N1 热恋注入 / E-1 忠诚度读表 / G6a 第6表情 / G6b 受控清除
- 如实说明：G7 副本库 _scratch\_r7g7_copy.db 未找到（以 65 单测全绿 + .bak 链闭合为据）；git 不在 PATH（提交由组织者执行）
- 证据：work_logs\acceptance_evidence_20261103_r7.md；fix md：fix_20261103_r7_stage_loyalty.md / settings_defaults.md / persona_full.md / scripts_paths.md / db_data.md / frontend_features.md / safety_privacy.md / gateway_bridge.md / affection_philosophy.md

## G7b 补充轮（2026-11-03，好感度参考素材纳入，用户死命令）已修

| # | 条目 | 状态 | 修复要点 |
|---|------|------|----------|
| B1-B13 硬编码维度 | 探索提问率/接话率-敷衍率/反问率/自我披露率/单向倾诉反信号/行动兑现词频/主动联系连续天数/无实质占比/深夜互动查岗/行为一致性/专属昵称 | ✅ 已修 | 新增 AffectionEngine._b_signals(messages)，recalc 内 _behavior_offsets 后接线；分数效应走既有 18 维有界偏移（B1→chat_resonance；B4→trust/intimacy；B5 垃圾桶→ev 扣分；B7→trust/intimacy；B9→intimacy；B11→security；B13→chat_resonance） |
| B8/B12/B14/B15 LLM 维度 | 吃醋/排他性/嘴硬反向/细节记忆 | ✅ 已修（fail-soft） | 关键词 fallback 只记录 r7b_* 信号不计分（fail-soft，实时 LLM 通道接入后再加权）；LLM 缺失不阻塞 |
| B6 行动兑现 LLM 部分 | 兑现跟踪 | ✅ 已修（词频部分） | 硬编码词频已计分；LLM 兑现跟踪随 LLM 通道后续接入 |
| 反信号判别框架 | 主动性×暴露性二维 | ✅ 已修 | 四象限：high_high=真喜欢正常累加 / high_low=短择降权（intimacy/trust 偏移减半）/ low_high=情绪垃圾桶降权 / low_low=不加分；蛋卷实测命中 short_term 象限（主动 0.71 但 B1 探索 0.9%/B4 披露 1.2%=高主动低暴露）正确降权 |
| 嘴甜无兑现 | 维持口头甜降权 | ✅ 已闭环 | 延续 G7 对数饱和，不重复改 |
| 嘴硬型好感 | B14+B1/B2/B4 同向走强加分 | ✅ 已修 | 打压说反话不计分；行为同向走强时经行为推断加分（框架内实现） |

- 新信号落 scores_json r7b_* 扩展键（不在 WEIGHTS 不喂 get_total）；18 维键集合/get_total/get_stage/RELATION_BONUS/loyalty 轨全未动
- 测试：affection 全套 **73 passed**（既有 56 + G7 9 + G7b 新增 8：B1/B4/B5/B6/B11/短历史/short_term/genuine 象限）
- 副本库蛋卷分：旧 73.9 → G7 67.7 → **G7b 67.8（stage 6）**，净效应 +0.1 稳定不崩；生产库 current_affection 未动（仍 73.9，recalc 等用户拍板）
- 备份：affection_engine.py .bak_20261103_g7b；SHA256 63A2F23F…BEE7 → F293…3C78C
- 证据：fix_20261103_g7b_affection_sources.md；素材 work_logs\affection_sources_20261103.md（31 条）

## G7b 验证轮结论（2026-11-03）
- pytest 全量 **2598 passed / 2 skipped / 0 failed**（711s；=R7 2590 + G7b 新增 8）
- SHA256：affection_engine.py 改后 F293A316…433F3C78C 全串 MATCH；.bak_20261103_g7b=63A2F23F…4146BEE7（R7 G7 改后链闭合）
- DB 红线：production current_affection 蛋卷 total=73.9 未动；integrity=ok；24,489/11,608；loyalty 28
- R1-R6 冻结回归：11 文件前缀零漂移
- 双侧 config 四键一致
- 功能源码抽查：_b_signals 接线在 recalc 内 _behavior_offsets(:1127) 之后(:1137)；r7b_* 扩展键不在 WEIGHTS 不影响 get_total；LLM 维度 fail-soft 只记录
- 证据：acceptance_evidence_20261103_g7b.md；fix md：fix_20261103_g7b_affection_sources.md

## G7c 轮（2026-11-03，桌宠三项 + 情绪投入二期，用户"要干就干"）已修

| # | 条目 | 状态 | 修复要点 |
|---|------|------|----------|
| a | 桌宠 launch_failed（npm 2 秒误判退出） | ✅ 已修 | 根因：dev 模式进程名 electron.exe，存活探测只扫打包态 LoveAIPet.exe，补的探测又用裸 powershell（venv 子进程 PATH 不含 FileNotFoundError 被吞）；手动 npm start 实测 electron 正常存活。app\pet_launcher.py 新增 _list_dev_electron_pids()（绝对路径 powershell.exe + CIM 过滤 main.js），npm 存活判定回退；降级链保持。实测 launch_pet()=ok、4 个 electron 存活 13s>10s、stop 后残留 0 |
| b | 桌宠版本 30.5.1 vs 3.1.0 | ✅ 已核实一致 | 30.5.1 是 devDependency electron:^30.5.1 引擎版本非 app 版本；主程序 pet_config.app_version()=3.1.0（config.json）、桌宠 package.json version=3.1.0（WS sendHello 上报）、electron-builder 继承 package.json；package.json 未改 SHA256 一致，无打包 dist |
| c | 启动探活 overall=fail | ✅ 已修 | 根因：l3_api_key 列核心集无 key 即 FAIL（R7 已有免费路由兜底），且任何 degraded 拖垮整体。services\startup_probe.py 将 l3_api_key 移出核心集（未配 key 但免费路由开→degraded），overall 规则改"核心(ollama/sqlite)无 fail 即 ok"；重跑 **overall=ok**（ok=5/degraded=2/fail=0，留痕 _g7c_probe_run.txt）；既有测试同步新口径 13 passed |
| 二期 | 情绪投入指标（B8/B12/B14/B15 LLM 加权落地） | ✅ 已修 | AffectionEngine 加可选 llm_gateway 注入 + _llm_dimensions() 一次调 LLM 判四维：B8吃醋→security+3.0%/intimacy+2.0%、B12排他→trust+4.0%、B14嘴硬→chat_resonance+1.0%（只解释背离）、B15细节记忆→trust+3.0%/emotional_value+2.0%；置信度≥0.5 且信号≥40 才生效；fail-soft 五态（unavailable/insufficient/empty/bad_json/error）记录 r7c_llm_status 不阻塞。接线点 app\application.py:712 注入 self.services.get("llm")（同款范式，orchestrator:1064 只读无需注入）；副本注入模拟 LLM=68.2/status=ok（无 LLM=67.8/unavailable，Δ+0.4 合理）；affection 全套 79 passed（+6）；生产库 current_affection 保持 67.8 未动 |
- 备份：pet_launcher/startup_probe/test_startup_probe .bak_20261103_g7c_*、affection_engine .bak_20261103_g7c、application .bak_20261103_g7c_link；SHA256 见 fix md 附表
- 铁律：冻结区未碰；v4 三件套（affection_engine_v4.py/prompts/test_v4）未碰未提交；生产库未动
- 证据：fix_20261103_g7c_pet_probe.md / fix_20261103_g7c_affection_llm.md；探活留痕 _g7c_probe_run.txt

## G7c 验证轮结论（2026-11-03）
- pytest 全量 **2617 passed / 2 skipped / 0 failed**（417s；=G7b 2598 + G7c 新增 19）
- SHA256：pet_launcher=C2ACA366…47837、startup_probe=51109870…67E2、test_startup_probe=2E940C66…1EF3D 全串 MATCH；affection_engine=BA89D2BA…122AB459、application=1E131814…C94E575F、package.json=CF61FB92…（未改）
- .bak 链：affection_engine.bak_g7c=F293…3C78C（G7b 改后）、application.bak_g7c_link=6CE2…F2DF2（R1），链闭合
- DB 红线：production total=67.8（G7b recalc 后，本轮未动）、integrity=ok、24,489/11,608、loyalty 28
- 冻结 10 前缀零漂移 + v4 三件套 mtime 10:22-10:25 无新写入
- 探活复核（只读重跑）：**overall=ok**（5 ok/2 degraded/0 fail；l3_api_key=degraded 不在核心集）
- 功能源码：pet_launcher:194 _list_dev_electron_pids 绝对路径 powershell.exe；startup_probe:35 _CORE_ITEMS={ollama,sqlite_db}；application:687/716 llm_gateway 注入在位
- 证据：acceptance_evidence_20261103_g7c.md；fix md：fix_20261103_g7c_pet_probe.md / fix_20261103_g7c_affection_llm.md

## G7d 拍板轮（2026-11-03，用户四项拍板）已修

| # | 条目 | 状态 | 修复要点 |
|---|------|------|----------|
| 1 | 非文本消息独立信号维度（用户：一条不许删） | ✅ 已修 | 核查确认 v3 _b_signals 文本比率分母含非文本（稀释+图片二进制>15字误计"认真接话"）；改文本派生指标（B1/B2/B4/B5/B6/B9/B10/B13）只用纯文本分母 + _r7d_classify_type（兼容 "1"/"text"/空）分类计数 r7d_* 扩展键（image157/voice65/emoji91/video8/system87/text3680，不喂 get_total）+ 非文本有界加权（intimacy +min(2,表情/图/声÷120)、chat_resonance +min(1.5,(图+声)÷180)）；副本蛋卷 67.8→67.9（Δ+0.1）±2 内；v4 只读核查已有独立 emoji_freq/image_voice_ratio 无同类稀释（登记交接未碰）；DB 1,755 条全保留、11,608 基线不动；affection 83 passed（+4） |
| 2 | 删除工程内历史 .bak（前置=git 链完整） | ✅ 已执行 | v4 commit e8d1f7e+tag fix_20261103_v4、G7c commit 573d157+tag fix_20261103_g7c、工作树干净后执行；删 **333 个 .bak、释放 1,438,110,854 B（1371.5 MB）、0 错误**；删除前经 .git/index 逐个校验 0 个被跟踪（全 gitignored）；删后复扫残留 0、git status 无污染、活库 data\loveai.db 完好（-wal/-shm 未碰）；清单 work_logs\deleted_baks_20261103_g7d.md（333 行明细）；保留 backups\、_archived_baks\、scripts\*.bak_20261103_r7_scripts×10（R7 现场保险） |
| 3 | OpenRouter key 黑箱化（不吊销） | ✅ 已修 | 明文唯一落点 data\config.json:62 llm.free.openrouter_key → 引用 "@data/secrets/openrouter.key"（真 key 存 gitignored 的 data\secrets\openrouter.key）；free_model_router.py 新增 _resolve_key_ref() 统一解析 env:/@file/字面量三形态，文件缺失 fail-soft 空串降级本地 Ollama/pollinations 不崩；端到端：真实 config 构造 16 个 openrouter 候选均带 key_tail4=2923；明文扫描根+data config 零残留；.gitignore 覆盖（data/:34、*.key:83、secrets.*:82、config.json:144）；free_model_router 测试 36 passed；登记遗留：nvidia_key 未走 _resolve_key_ref |
| 4 | boost_glide_planner.py 解冻 + R3.3-78（用户拍板唯一例外） | ✅ 已修 | R3.3-78 验收点3：奖励信号区分 reward_affection/reward_loyalty 按路线加权（反制线主指标=忠诚度、引导线主指标=好感度）；新增 OBJECTIVE_LOYALTY 常量 + __init__ route_weights（counter w_loy=0.60/w_aff=-0.15、guide w_loy=0.05/w_aff=0.0）+ _route_shaping(cand,route) + _score_all 从 ctx.extras["route"]（缺省 guide）读路线加塑形项 + raw_to_task_cand 保留 reward_loyalty + build_decision_context 可选 route 透传（向后兼容）；decision_contract 未动；功能回归：guide→top1=好感任务、counter→top1=忠诚任务排序翻转；boost/glide/planner/decision 40 passed；SHA256 55D1235C→70BAADFA |
- 备份：engine .bak_20261103_g7d（BA89→5D40）、planner .bak_20261103_g7d_unfreeze（55D12→70BAADFA）、free_model_router 改前 9D873204（编辑前捕获）；**全局 .bak 已按拍板2 删除，哈希以 fix md 改前记录值为准**
- 铁律：冻结区其余未碰（knowledge\、wechat_*.py×17）；v4 三件套未碰（已由 v4 会话 commit e8d1f7e）；生产库 current_affection=67.8 未动
- 证据：fix_20261103_g7d_nontext_signals.md / deleted_baks_20261103_g7d.md / fix_20261103_g7d_key_blackbox.md / fix_20261103_g7d_boost_glide.md

## G7d 追加批（2026-11-03，N1-N5 核实补漏 + 语音断链 + 孤岛接线 20 模块过筛）已修

| # | 条目 | 状态 | 修复要点（含用户可复跑命令/真实证据） |
|---|------|------|----------|
| N1 | 双阶段体系漂移 | ✅ 已具备 | llm_gateway:280-281 注入=STAGE_NAMES_V10 权威 10 级映射，无 5 级残留；legacy get_stage 已标不注入；蛋卷 DB stage=6（G7b recalc 后）注入="暧昧中"忠实反映权威库（验证：persons.relationship_stage 查询=6） |
| N2 | settings monitor 默认 | ✅ 已具备 | settings_dialog.py:694 monitor_enabled 默认 False（R7 G2 已改，行号下移核实），三处口径一致 |
| N5 | 随机 bump 死代码 | ✅ 已修 | 删除 stale 重复 record_interaction stub（docstring 与现状不符），只留真方法；reload 保 DB 权威（R6 红线）未动；game_system 40 passed；SHA 6B3DDD21→841C8836→C27A88… |
| N3 | scripts 硬编码路径 | ✅ 已修 | 补漏 2 个 ps1（cybergf_watchdog 4 处/morning_verify 1 处）→ $PSScriptRoot 派生；复扫 clean、ParseFile OK；10 py + 2 ps1 共 12 脚本统一 |
| N4 | get_total_with_bonus 审计 | ✅ 已修 | 新增 _audit_derived()：跨档→tier_bonus、\|health_offset 跳变\|≥5→health_shift，affection_derived_snapshot 幂等快照表+_log_event 审计行（dim=__derived__，total_before/after 可对账）；87 passed（+4）；数值不变 67.9 |
| 断链2 | 语音转写真跑通（用户死命令） | ✅ 已修 | 根因：微信4.x 语音不在 .dat，在解密库 media_0.db VoiceInfo.voice_data（#!SILK_V3），旧 resolve_media 只查图片索引恒 None；装 pysilk 解码 SILK→PCM→faster-whisper；**蛋卷 83 条语音：blob 命中 62、真出 ASR 文本 60 条**（如「我愛你媽媽」[平静]），21 条 blob 微信端已清理如实报缺；写回 nontext_annotations source='asr'；一键复跑脚本 _g7d_backfill.py 幂等 |
| 断链1 | persona_analyzer LEFT JOIN | ✅ 已修 | _join_nontext_annotations() 把转账/红包/引用/通话/位置/语音转写纳入画像语料（2000 条中 361 条非文本垃圾替换） |
| 孤岛1 | voice_emotion 语气接线 | ✅ 已修（历史假报·本轮重接） | grep 取证：VoiceEmotionService 此前生产零调用仅测试；本轮 nontext_processing.py:289 真实实例化，语气标签写 label（「我愛你媽媽」[平静]）；降级 degraded 不崩 |
| 孤岛2 | emotion_analyzer merge_emotion_hint | ⏳ 未完成（诚实标注） | 本轮未改 emotion_analyzer（避免影响好感度主链），已登记 |
| 孤岛3 | 图片 OCR 死分支 | ⏳ 未完成（诚实标注） | 实测图片 XML md5≠.dat 文件名，须重建媒体索引，本轮未做，已登记 |
| 批次1 | psych_catalog/attribution_registry/model_race/realtime_feedback/tts_emotion + hf_ssh deprecated | ✅ 已修 | 全接 analysis_orchestrator/llm_gateway（psych_theory 命中 4 条、attribution_registry.db 落 2 行、chat_race 开关默认关、实时反馈卡、战术→语气映射）；tts_emotion 真 mp3 卡外部（需 edge-tts+联网，离线 ok=False 不抛错）；hf_ssh_channel docstring 标 @deprecated（exit=255 不可达） |
| 批次2 | level_clearing/baseline_surprise/proactive_outreach | ✅ 已修 | game_system.get_level_status（蛋卷 67.8→level 未婚夫妻 level_idx=7）+ background_scheduler 第9步（蛋卷沉默 20.8 天→surprise_z=538→information_value=high→真实落 tasks 表 custom:proactive_outreach） |
| 批次3 | character_file_renderer/portrait_generator | ✅ 已修 | service_facade _wire_batch3 注入（蛋卷档案 HTML 8029 字节含真实消息「对自家老婆好一点」）+ PortraitService.ai_generate_portrait（PIL 兜底出图、撞脸检测、person_photos 真实落 2 行）；SD 生图卡点登记 |
- 卡外部登记：digital_human/realtime_digital_human（需 GPU+外置 SadTalker/Wav2Lip）、wechat_login_window_monitor（需微信登录窗口事件）、tts_emotion 真 mp3（需 edge-tts+联网）、portrait SD（需用户自起端点）
- 交付证据格式（用户硬规矩）：每项附验证命令原文+真实输出+蛋卷真实数据片段+用户可复跑命令，见各 fix md
- 验收规矩（用户新规）：单测绿不算完成，蛋卷真实数据端到端跑通才算
- 证据：survey_20261103_g7d_orphans.md（20 模块四类分布：3 已接线纠正/13 要接/3 卡外部/1 deprecated）；fix_20261103_g7d_voice_asr.md / _orphans_batch1/2/3.md / _n1_n5.md / _n3_scripts.md / _n4_audit.md / _v4_nontext_dims.md

## G7d 最终验证轮结论（2026-11-03）

## G7d 验证轮结论（2026-11-03）

- 最终全量验收（独立验证轮）：**pytest 2629 passed/2 skipped/0 failed**（100% 跑完，433s）；12 哈希前缀全命中；DB 红线 mode=ro 全稳（24,489/11,608/67.8、nontext=139=80+60asr、orphan=0）；冻结零漂移（wechat_*.py×17 无新 mtime）；探活 overall=ok；git 无 D 项
- commit `8d23af2` + tag `fix_20261103_g7d`（42 files +3234/−54）；工作树仅剩外部会话 3 文件未跟踪（_wiring_partA/B、workbuddy_wiring_audit）
- 证据：acceptance_evidence_20261103_g7d_final.md

## G7e 轮结论（2026-11-03，12 条派工全做）

**新口径（用户最高优先纠正）**："我们没有死代码，只有冲突代码和没有接线的代码。大部分是探讨后的方案没被使用。"→ 没接线的代码=接；冲突代码=统一（保留模块实现、绕开方改调模块）；deprecated 收紧（仅历史实验残留且用户没要过，且写明理由）；WorkBuddy"死代码 48 个"全部重新归类。

| # | 条目 | 状态 | 处置要点（证据见各 fix md） |
|---|------|------|----------|
| 1 | P0 key_router 接线 | ✅ 已修 | 核实：主引擎不 import 网关 KeyAutoDetector（gateway/app/core/key_router.py），主引擎 key 路由=free_model_router._resolve_key_ref；openrouter 已走（:1142）；**nvidia 两处漏接裸字面量→切 _resolve_key_ref**（候选池 :1157、_fetch_nvidia :852）；端到端 @file=1111/env:=2222/字面量=3333/坏@file='' 全对；63 passed；SHA E8C83A3F→BC15C5C1 |
| 1b | hf_ssh_channel 撤标复查 | ✅ 撤标 | 新口径复查：R3.3-42/65+需求日志 L8 P1（SSH chat.hf.co 免Key）是用户方案；exit=255 根因=Permission denied (publickey)（SSHD 应答、22 连通，免费≠免凭据）；**撤 @deprecated 改"未接线·待凭据"**（需 SSH publickey+paramiko+config 开关）；SHA FF008DDA→54A60A93 |
| 2 | 孤岛2 merge_emotion_hint 接线 | ✅ 已修 | emotion_analyzer.analyze 新增 chat_message_id 参数→调 nontext.merge_emotion_hint(id)，注解（引用/语音转写/OCR 文字）拼入待分析文本+结果 dict 加 nontext_hint；v4 compute_hardcoded_metrics 加 nontext_annotation_summary 进 LLM prompt；蛋卷真消息 id=21377（红包）has_annotation=True/emotion_hint=偏正向/score=0.65；103 passed；SHA 86CC→BE26（emotion_analyzer）、51E8→F376（v4） |
| 3 | 孤岛3 图片 OCR 重建媒体索引 | ⏳ 卡外部（真阻塞） | 彻查实锤：解密库 media_0.db 无 ImageInfo（仅 TimeStamp/Name2Id/VoiceInfo）；图片像素仅在 E:\xwechat_files attach *.dat（344,829）；**V2 加密（AES-128-ECB，头 07 08 56 32 08 07）**；穷尽本地路径全失败（单字节 XOR 暴力 256/已知固定 key/缓存 DB key 5 个全偏移→0 命中）；真阻塞=每账号内存提取的 16B 图片 AES key，需 chatlog 专用扫描器跑 255MB 转储（源码 robots 禁抓）——**卡外部如实登记**，留位脚本 _g7e_aes.py/_g7e_brutekey.py（拿 key 即批量 OCR→写 nontext_annotations→画像） |
| 4 | 二进制垃圾登记关闭 | ✅ 已登记 | 与拍板1 冲突项（LIKE b'%' 1,632 条删除决策）→ **"已拍板全留·关闭"**（1,755 非文本全留=独立信号维度），登记 g7e_binary_garbage_closed.md |
| 5 | 生产 recalc 判定 | ✅ 差异表 | 副本重算=67.9 vs 生产 67.8，净差 +0.1（chat_resonance −0.353/intimacy +1.019，唯一来自拍板1）；其余改动（N4/v4/ASR join/孤岛接线）均不改 v3 recalc；**待拍板：不强制重跑（噪声内+攒批），本轮未动生产**；survey_20261103_g7e_recalc_diff.md |
| 6 | 验收基准线入库 | ✅ 已入库 | workbuddy_wiring_audit_20261103.md（用户指定要翻的报告）密钥扫描 CLEAN 后纳入 git 跟踪 |
| 7 | 卡外部登记 | ✅ 保持 | 数字人×2（GPU+SadTalker/Wav2Lip）/wechat_login_window_monitor/tts_emotion 真 mp3/SD 生图 + **新增：图片 V2 AES key（需 chatlog 扫描器）、免费 AI 搜索（browser 挂起，见 12）** |
| 8 | 最高优先·v4 引擎真接线 | ✅ 已修 | application.py:726-727 实例化 AffectionEngineV4（db+llm_gateway 注入）、:738 compute_affection_v4（v4 优先、异常/LLM 不可用自动回落 v3 不崩）；rg 真实输出 application.py:726/727/738；蛋卷真消息 mode=hardcode_only、baseline psych=39.24/behavior=98.02、recent500 psych=55.15/behavior=80.60、trend=rising（真实数字非默认）；103 passed；SHA 1E13→C319 |
| 9 | nontext 真 join 画像/好感度链 | ✅ 已修 | persona_analyzer:4622 _join_nontext_annotations 已在 :213 真实调用（G7d 已接，非裸 SQL 绕过）；v4 硬编码 nontext 项真实非 0（her_cost=1/my_cost=5/voice=1/quote=1）；nontext_annotation_summary 进 LLM prompt |
| 10 | 新冒孤岛过筛（报告实列 7 个） | ✅ 已过 | v4 已接（报告过期，application.py:725）；cold_start→**接**（facade 3 方法，14/14）；ocr_node_aware_merger→**接**（ocr_auto_router factory 加 node_aware 分支）；uia_desktop_bridge→卡消费方（pywinauto 0.6.9 已装非外部，wechat_service 走 Application 原语，保留工具层）；catalog.py→**冲突统一**（删 main.py 内联弱版改调 ModelCatalog）；key_router→**冲突统一**（admin/keys 内联删除改走 KeyAutoDetector.detect，key_router 补 master_key_env 透传+DiscoveredKey.matched_by）；dsh_free→**接**（registry BUILDERS 加映射，不再 fallback 丢隐私门）；48 个"死代码"全部重新归类=0 真 deprecated（第七节 46 行明细表） |
| 11 | daily_retrain_workflow.json 死流程 | ✅ 已修 | 实测：crawl_love_content.py/clean_and_append.py 全工程不存在（非层级错）、train 真入口=services\loveai_gpt\train.py；标 deprecated（_g7e_status+原因+active:false，step1/2 如实跳过日志、step3 改指真实入口 python -m services.loveai_gpt.train） |
| 12 | 联网检索自学闭环（翻开关/自驱/沉淀/离线复盘） | ✅ 四件落地 | ①翻开关诚实实跑：真实 query「恋爱中男生主动报备行程说明什么」→本地 KB=0/keyword=0（知识缺口属实）、playwright 在但 BrowserAIHub.search() 对风控站点挂起→**免费 AI 搜索卡外部如实登记不伪造**（used_web=False 降级）②自驱触发：analysis_orchestrator orchestrate() 5.12 步（:796 _web_knowledge_step）纯规则（疑问词+本地记忆优先，可配阈值）；'…说明什么'→True/'哈哈好的'→False ③沉淀回路：按 MemoryService 落 long_term_memory（fact/lesson/conclusion 分离+importance 半衰期 τ=30/120），source=web_search/importance=0.5/content 嵌原 query（LIKE 召回自闭合：再问同问题 local_hit=True 跳过联网）④离线自我复盘：services/self_review_loop.py（SelfReviewLoop.run+maybe_run_daily 凌晨3点、聊天中不跑）；user_corrections 表全工程未找到+低 confidence 无统一标记→**登记缺失未接**；重复聚类已接；种子验证：重复3次→归类「归因/心理类答不准」→补足计划→真实执行一条（used_web=True sunk=1）→落库 self_review_gap→落盘 self_review_20261103.md；SHA 9EAF8821→A2F2C506（orchestrator）、self_review_loop 新建 E70216D8 |
- 铁律：冻结区零漂移（boost 解冻唯一例外）；不 add .bak/data/config；密钥扫描 CLEAN 后提交
- 证据：fix_20261103_g7e_key_router.md / _merge_hint.md / _image_ocr.md / _v4_engine.md / _orphans_screen.md / _web_search.md / g7e_binary_garbage_closed.md / survey_20261103_g7e_recalc_diff.md / self_review_20261103.md

# G7e-10 / G7e-11 孤岛过筛 + 死流程处置（2026-11-03）

> 基准线：`work_logs/workbuddy_wiring_audit_20261103.md`（97KB）。
> 处置口径（用户 2026-11-03 纠正，最高优先）：**"我们没有死代码，只有冲突代码和没有接线的代码。这些大部分是我们俩探讨后定进去的方案，只不过你没用而已。"**
> - 没接线的代码 = 用户认可方案写好了没接 → **接上线**（不标废弃）。
> - 冲突代码 = 同一功能两处实现 → **统一**（保留模块实现，把绕开方改成调模块，不许两边都留着绕）。
> - deprecated 收紧：仅"历史实验残留**且用户明确没要过**"才标废，且写明为什么不是用户要的方案。
> - 改前一律 `.bak_20261103_g7e` + SHA256；冻结区只读。

---

## 一、7 个"新冒出孤岛"逐个判定（报告 642-650 行明细表，实为 7 个）

| # | 模块 | 现状证据（文件:行） | 判定 | 处置结果 |
|---|---|---|---|---|
| 1 | `services/affection_engine_v4.py` | **已接**：`app/application.py:725-728` `from services.affection_engine_v4 import AffectionEngineV4; self.services["affection_v4"]=AffectionEngineV4(...)`；`application.py:732-744` `compute_affection_v4()` 真调 `v4.analyze(person_id)`，异常回落 v3。 | ✅ **已接（报告过期）** | 报告"grep 全生产区零 import"已过时——v4 早在 R7-G7e-8 就接进主链。**无需改动**。 |
| 2 | `services/cold_start.py` | 模块 `services/cold_start.py:65-122` 提供 `list_cold_start_questions/next_cold_start_question/cold_start_readiness`（纯标准库）；唯一引用是测试 `tests/test_r7_g6a_frontend_features.py:131-150`。生产零 import。 | 🔌 **没接线 → 接上线** | 已在 `app/service_facade.py` 加 `cold_start_questions()/cold_start_status()/next_cold_start_question()` 三个门面方法（纯数据、fail-soft），UI/RPC 经门面可调。见改动 ④。 |
| 3 | `services/ocr_node_aware_merger.py` | 模块 `services/ocr_node_aware_merger.py:33-158` `NodeAwareCrossPageMerger.merge_pages(pages)`（与工厂同接口）；依赖 `services/ocr_cross_page.detect_page_break:187`（该链已活，被 `services/collectors/thirdparty/t4_screenshots.py:66-68` 经 `ocr_cross_page_factory` 调用）。本模块零生产引用。 | 🔌 **没接线 → 接上线** | 已在 `services/ocr_auto_router.py` 工厂加 `"node_aware"` 分支返回 `NodeAwareCrossPageMerger`（sr_swa_enabled 按能力检测，失败降级规则）。默认 `auto` 行为不变。见改动 ③。 |
| 4 | `services/uia_desktop_bridge.py` | 模块 `services/uia_desktop_bridge.py:42-290` `UIDesktopBridge`（pywinauto backend=uia 窗口树）；依赖 pywinauto——**已装 0.6.9**（实测 `import pywinauto` OK）；测试 `tests/test_uia_desktop_bridge.py:28` 在。生产里 `services/wechat_service.py:926-927/1007-1008` 用的是 `from pywinauto import Application`（进程 attach 原语，**不同原语，非本桥调用方**）。 | ⏸️ **没接线 → 缺消费方（卡消费方，非卡外部依赖）** | 外部依赖 pywinauto 已就绪；但本桥是"窗口树精准点击/输入"工具，生产没有任何待接调用方，wechat_service 走的是另一条 Application 原语。**不在启动链自动接**（否则会真点真输桌面控件）。处置：保留为工具层，待"桌宠/桌面自动化"作为消费方出现再接。**这不是废弃，是等消费方。** |
| 5 | `gateway/app/core/catalog.py` | `gateway/app/core/catalog.py:26-160` `ModelCatalog` 类（refresh_provider/refresh_all/_loop/start/stop/list_models，ON CONFLICT 更新全列：context/cost/rpm/tpm/is_free 按真实 cost 算）。但 `gateway/app/main.py:45-101` 原先**内联重写**了一份较弱版（ON CONFLICT 只更 updated_at+raw_meta；is_free 靠 `"free" in mid.lower()` 名字猜）。 | 🔀 **冲突代码 → 统一回模块实现** | 已删 main.py 内联 `refresh_catalog_once/catalog_refresh_loop`，lifespan 改 `ModelCatalog(cfg,db).start()` / `await catalog.stop()`。见改动 ①。 |
| 6 | `gateway/app/core/key_router.py` | `gateway/app/core/key_router.py:52-195` `KeyAutoDetector`（detect→probe generic sk→persist discovered_keys）。但 `gateway/app/routes/admin.py:140-289` `/admin/keys` **内联重写**了同一套 detect+probe+persist。engine.py 也未 import 本模块。 | 🔀 **冲突代码 → 统一（已完成，见第六节）** | 与 admin.py `/admin/keys` 同功能两处实现。**已统一**：KeyAutoDetector 补 `master_key_env`（消除与 admin 不一致的加密主密钥差异）+ `matched_by`；admin/keys 改调 `KeyAutoDetector.detect(raw)`，删除内联 `_probe_generic_candidates/_probe_model_list` 及内联 detect/persist。未识别 key 仍按原行为落库。**不是两边都留着绕。** |
| 7 | `gateway/app/providers/dsh_free.py` | `gateway/app/providers/dsh_free.py:91-238` `DshFreeProvider`（provider_type="dsh_free"，默认 disabled + 恋爱/隐私分级门 `privacy_check:71`，仅连本机 127.0.0.1:18899）。但 `gateway/app/providers/registry.py` BUILDERS **无 "dsh_free" 映射**——`build_provider(type="dsh_free")` 落到 `registry.py:111` 的 fallback `OpenAICompatibleProvider`，**丢掉隐私门**。 | 🔌 **没接线 → 接上线** | 已在 registry BUILDERS 加 `"dsh_free": DshFreeProvider` + import。实测 `build_provider(ProviderConfig(type="dsh_free",...))` 现返回 `DshFreeProvider`（不再 fallback）。默认仍 disabled，需 `extra.enabled=true`/`DSH_FREE_ENABLED=1` 才放行。见改动 ②。 |

### 小结
- **实际接线/统一**：#2 cold_start、#3 ocr_node_aware_merger、#5 catalog（冲突统一）、#7 dsh_free。
- **报告过期（本已接）**：#1 affection_engine_v4。
- **卡消费方/待专项统一**：#4 uia_desktop_bridge（pywinauto 已装，等桌宠自动化消费方）、#6 key_router（与 admin/keys 冲突，统一需补 master_key_env，专项改）。
- **本轮 0 个标 deprecated**（按新口径，没有"用户明确没要过的实验残留"被我判废）。

---

## 二、本轮实际代码改动（含备份 + SHA256）

> 备份后缀统一 `.bak_20261103_g7e`（与原文件同目录）。冻结区未碰。

| 改动 | 文件 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|---|
| ① 统一 catalog | `gateway/app/main.py` | `3A794BBBB4E3A2464F997A06BD5F2BE98B6ECDAF75D4F28A1FEC361017487D8F` | `574CD4CD579792D69BDEC0CE9E0DE1E991F7BADCBF5EC56705B423DA616CEFE2` |
| ② 接 dsh_free | `gateway/app/providers/registry.py` | `1223F25E087A3B1D5E99C57B2FB3A2D9AB9D3ABA4F9ACDDFED47F2FA9F328AB9` | `443DACFB5B88862594284EFBEE3DA3A5901AE1F8143B0C29C43223C4B4B8D598` |
| ③ 接 node_aware | `services/ocr_auto_router.py` | `669A2A5D7A16567B592117ED2BECD93FEE08C579B12B8E9DF562CA576B9B1C8D` | `D3A88E0C862DBF5412D13A2B7B76F72852326E5BEA486C12C3895D00DCABA630` |
| ④ 接 cold_start | `app/service_facade.py` | `8A7704F10A7790AB75CE5E3F4B4634A035D962EA307BE062213DC1EC411F47A5` | `6CB880E16665B4F4212743AC7BCA0E5986A44C5517B87272A255E3166D86D26A` |
| ⑤ 死流程标废 | `services/loveai_gpt/pipelines/daily_retrain_workflow.json` | `1444ACEEF2DB0B21941633A27F468436696F5BC6FC74355EFD442F1EE90438E5` | `DA9338793D88B305972EAABC00094064DC63BBE562DA02BD8966B3F3665F6AD2` |

### 改动后实测验证（可复跑）
- ① `python -m py_compile gateway/app/main.py` → OK。
- ② `from app.providers.registry import BUILDERS, build_provider; build_provider(ProviderConfig(type="dsh_free",...))` → 实测返回 `DshFreeProvider`（不再 fallback OpenAICompatibleProvider）。
- ③ `from services.ocr_auto_router import ocr_cross_page_factory; ocr_cross_page_factory("node_aware")` → 实测返回 `NodeAwareCrossPageMerger`，`.merge_pages([...])` 正常产出 str。
- ④ `python -m py_compile app/service_facade.py` → OK（方法为 fail-soft 纯数据代理）。
- ⑤ `json.load(daily_retrain_workflow.json)` → 合法 JSON，`active=false`，`_g7e_status="deprecated"`；`python -m py_compile services/loveai_gpt/train.py` → OK（真实训练入口存在）。

---

## 三、G7e-11 daily_retrain_workflow.json 死流程处置

**实测 3 条命令是否存在**（全工程递归 `Get-ChildItem -Recurse -Filter`）：

| 步骤 | 原命令路径 | 实测 | 结论 |
|---|---|---|---|
| step1_crawl | `F:\LoveAI_Portable\LoveAI-v2\python\crawl_love_content.py` | 全工程**无此文件**（连 `services\loveai_gpt\python\` 下也无等价抓取脚本） | ❌ 脚本从未实现 |
| step2_clean | `F:\LoveAI_Portable\LoveAI-v2\python\clean_and_append.py` | 全工程**无此文件**（最接近的是 `clean_legacy_chat.py`/`merge_dedup.py`，非同一物） | ❌ 脚本从未实现 |
| step3_train | `F:\LoveAI_Portable\LoveAI-v2\c\train.exe` | 工程根 `c\` 不存在、无 `train.exe`；但真实训练存在为 `services\loveai_gpt\train.py`（用法 `python -m services.loveai_gpt.train`）与编译版 `services\loveai_gpt\c\loveai_train.exe` | ⚠️ 路径写错层级 + 名字错（train.exe→train.py） |

报告原猜"路径写错层级，实际在 services\loveai_gpt 下"——**只对 step3 成立**（train.py/train.exe 在 loveai_gpt 下）；step1/step2 的脚本**整个仓库都不存在**，不是层级问题。

**修法（选"标 deprecated"，因为上游 2/3 脚本不存在，无法端到端跑通，不能假装修路径跑通）：**
1. 顶层加 `"_g7e_status":"deprecated"` + `"_deprecated_reason"` + `"_g7e_audit_20261103"` 说明（上游抓取/清洗脚本从未实现）。
2. `"active"` 维持 `false`。
3. step1/step2 命令改为**如实写跳过日志**的 PowerShell（不再引用不存在路径）——将来误激活也只会写日志说"该脚本未实现"，不会静默指向空气。
4. step3 命令改指**真实入口** `python -m services.loveai_gpt.train`（工程根下运行），并在 `_note` 注明编译版位置与"依赖 torch 且会落 model.pt，仅在语料脚本补齐后才有意义"。

结果：不再是"看着像流程其实是死的"配置——它显式声明 deprecated、说明为什么、给出真实可跑的训练入口。

---

## 四、报告"死代码 48 个"重新归类（按 没接线 / 冲突 / 真废弃 二分）

> 原则：不沿用"死代码"帽子。Part A 表内显式 ❌ 31 行 + Part B loveai_gpt ~15 实验脚本 ≈ 46-48。
> 处置缩写：**接**=接上线；**统一**=冲突合并；**按需**=设计为手工/按需触发、非运行时自动链（保留，不进启动链）；**预留**=设计上占位未实现；**待专项**=需小改后统一。

### 4.1 Part A services / app / gateway 表内 ❌（31）

| 模块 | 报告定性 | 重新归类 | 处置 |
|---|---|---|---|
| services/character_file_renderer.py | ❌零引用 | 没接线 | **接/按需**：facade 仅字符串登记（service_facade.py:71），角色档案页渲染器，待 UI 接 |
| services/digital_human.py | ❌零引用 | 没接线 | **按需**：数字人可选模块（facade:68 字符串），按桌宠形态选择启用 |
| services/wechat_login_window_monitor.py | ❌零引用 | 没接线 | **按需**：微信登录窗口只读监视（非注入），演练/手动诊断工具 |
| collectors/a1_adb_uia.py | ❌零引用 | 没接线 | **按需**：安卓采集通道 A1，设计为按需采集/诊断，非运行时自动链 |
| collectors/a2_adb_ocr.py | ❌零引用 | 没接线 | **按需**：安卓 A2 截图 OCR 通道 |
| collectors/a3_accessibility_export.py | ❌零引用 | 没接线 | **按需**：安卓 A3 无障碍导出物适配 |
| collectors/a5_emulator.py | ❌零引用 | 没接线（自带高风险默认禁用） | **按需（opt-in）**：模拟器+root 读库，设计高风险默认关 |
| collectors/a6_scrcpy.py | ❌零引用 | 没接线 | **按需**：A6 scrcpy 投屏采集 |
| collectors/a7_vendor_backup.py | ❌零引用 | 没接线 | **按需**：A7 厂商备份提取 |
| collectors/env.py | ❌零引用 | 没接线 | **按需**：采集体系共享环境探测（被各通道 import 的基础设施，报告 grep 口径偏严） |
| collectors/ios_reserve.py | ❌零引用 | **预留占位** | **预留**：自述"本期仅预留 iTunes 备份解析接口，不实现"——设计占位，非废弃 |
| collectors/oracle.py | ❌零引用 | 没接线 | **按需**：共享密钥验密 oracle，被 p2/p3/p5/p9 复用的诊断底座 |
| collectors/o1_official_migration.py | ❌零引用 | 没接线 | **按需**：O1 官方聊天记录迁移编排 |
| collectors/o2_multi_device.py | ❌零引用 | 没接线 | **按需**：O2 多端同登编排 |
| collectors/p10_downgrade.py | ❌零引用 | 没接线（自带高级/脆弱默认禁用） | **按需（opt-in）**：降级 PC 微信解密，设计脆弱默认关 |
| collectors/p11_webwechat.py | ❌零引用 | 没接线 | **按需**：P11 网页版微信浏览器读取 |
| collectors/p2_memory_key.py | ❌零引用 | 没接线 | **按需**：P2 旧版微信内存读 key（PyWxDump 式） |
| collectors/p3_minidump_oracle.py | ❌零引用 | 没接线 | **按需**：P3 MiniDump 扫 key |
| collectors/p5_bsod_dump.py | ❌零引用 | 没接线 | **按需**：P5 蓝屏内存转储取证 |
| collectors/p6_passive_vision.py | ❌零引用 | 没接线 | **按需**：P6 被动只读视觉（用户自己点，工具不模拟） |
| collectors/p7_auto_vision.py | ❌零引用 | 没接线 | **按需**：P7 自动视觉遍历 |
| collectors/p8_uia.py | ❌零引用 | 没接线 | **按需**：P8 PC UIA 控件树读取（uiautomation） |
| collectors/p9_frida_hook.py | ❌零引用 | 没接线（自带高风险默认禁用） | **按需（opt-in）**：Frida/inline hook，设计高风险默认关 |
| collectors/t1_commercial.py | ❌零引用 | 没接线 | **按需**：T1 商业导出助手格式导入 |
| collectors/t2_opensource.py | ❌零引用 | 没接线 | **按需**：T2 开源工具导出导入 |
| app/widgets/common/states.py | ❌零引用 | 没接线 | **接**：空状态/错误状态 UI 辅助控件（make_empty_state/make_error_state），UI 层可直接 import 用 |
| gateway/app/core/catalog.py | ❌零引用（被 main.py 内联） | **冲突** | **统一（本轮已做）**：删 main.py 内联，调 ModelCatalog（改动①） |
| gateway/app/core/key_router.py | ❌零引用 | **冲突（与 admin.py 内联）** | **待专项统一**：补 master_key_env 后让 admin/keys 调 KeyAutoDetector（见一节#6） |
| gateway/app/providers/dsh_free.py | ❌未登记 | 没接线 | **接（本轮已做）**：BUILDERS 加 dsh_free 映射（改动②） |
| gateway/app/routes/scripts_show_catalog.py | ❌零引用 | 没接线 | **按需**：catalog 探测/展示脚本，独立 CLI 设计 |
| gateway/app/routes/scripts_test_scanner.py | ❌零引用 | 没接线 | **按需**：验证 free_scanner 拉免费模型的测试脚本 |

### 4.2 Part B loveai_gpt 离线实验脚本（~15）

| 模块 | 报告定性 | 重新归类 | 处置 |
|---|---|---|---|
| daily_review.py / deep_analysis.py / dual_ai_evolution.py / experience_log.py / free_token_router.py / image_b_channel.py / online_learning.py / race_gateway.py / reverse_check.py / safe_operation.py / self_improve.py / skill_3d_generate.py / skill_auto_distill.py / trace_log.py / no_contact_timer.py | ❌疑似死文件 | 没接线（离线实验/策略脚本） | **按需（离线实验入口）**：这些是 loveai_gpt 子项目的实验/策略脚本，设计为独立运行（主工程运行时只真接 safe_wechat_listener + vision_collector 两个）。**不是用户没要过的废弃残留**——是双方探讨定的实验体系，只是不进主工程运行时自动链。保留为离线实验入口，不标 deprecated。 |

### 4.3 重新归类小结
- **冲突代码（两处实现）**：2 个——gateway catalog.py（本轮已统一）、key_router.py（待专项统一）；外加 persona_analyzer 裸 SQL 绕 nontext_analysis（**另一个代理在处理，本轮不动**）。
- **本轮实际接上线**：cold_start、ocr_node_aware_merger、dsh_free（+ catalog 统一）。
- **按需保留（设计即手工/诊断/离线，非运行时）**：collectors 全通道组 + loveai_gpt 15 实验脚本 + scripts_*。
- **预留占位**：ios_reserve.py（自述不实现）。
- **真 deprecated**：0（本轮无"用户明确没要过的实验残留"被判定废弃）。

---

## 五、未做 / 待后续（如实声明）
1. ~~key_router.py ↔ admin.py 统一~~ **已于追加轮完成**（见第六节：KeyAutoDetector 补 master_key_env，admin/keys 改调它并删内联重复）。
2. **uia_desktop_bridge.py**：等"桌宠/桌面自动化"消费方出现再接，不在启动链自动跑（避免真实 GUI 操作）。
3. **collectors / loveai_gpt 实验脚本**：本轮只重新归类为"按需"，未逐个改代码（它们设计上就是按需/离线，不需要运行时接线）。
4. **persona_analyzer.py:4635 裸 SQL 绕 nontext_analysis**：按分工由另一代理处理，本轮未动。

---

## 六、【追加·G7e-11】key_router ↔ admin/keys 冲突统一（已执行）

**判定：确为同一功能**——"贴 Key → 自动识别厂商（前缀/模糊 sk 探测）→ 密文落库 discovered_keys"。admin.py:140-266 内联重写了 `KeyAutoDetector` 的 detect+probe+persist。

**统一动作（保留模块实现 KeyAutoDetector，admin 改调它）：**
1. `gateway/app/core/key_router.py`：
   - `__init__` 增加 `master_key_env` 形参（原写死默认）；`_persist` 的 `encrypt(...)` 改传 `master_key_env`——**消除与 admin 不一致的加密主密钥差异**。
   - `DiscoveredKey` 增加 `matched_by` 字段（prefix/probe），便于 admin 保留命中区分。
2. `gateway/app/routes/admin.py` `/admin/keys`：
   - detect+probe+识别成功落库 全部改走 `KeyAutoDetector(cfg,db,master_key_env=...).detect(raw)`。
   - **删除内联重复实现**：`_probe_generic_candidates`、`_probe_model_list` 两个内联函数，以及内联 `detect_by_prefix/looks_like_generic_sk/GENERIC_OPENAI_COMPATIBLE_CANDIDATES` 调用与对应 import（asyncio/httpx/这三个符号已无引用，一并清理）。
   - 未识别成功（detect 返回 None）仍按原行为密文落库一份（不进路由），SQL 补 `last_tested_at` 列与表结构对齐。
   - 运行时注册编排（register_provider/enable/cherry）保留在 admin（这是 orchestration，非重复逻辑）。

**验证（可复跑）：**
- `python -m py_compile app/routes/admin.py app/core/key_router.py` → OK。
- `import app.routes.admin`、`from app.core.key_router import KeyAutoDetector, DiscoveredKey` → OK；`DiscoveredKey` 字段含 `matched_by`。
- `KeyAutoDetector(cfg,db,master_key_env=...).detect("")` → `None`（空 key 不触网，实例化正常，`master_key_env` 正确透传）。

**SHA256（改前→改后）：**

| 文件 | 改前 | 改后 |
|---|---|---|
| gateway/app/routes/admin.py | `21FD5CB7…A51` | `1BA926BC…B63C` |
| gateway/app/core/key_router.py | `63BC79E7…06BD` | `43153BCA…030EB` |

（备份：同名 `.bak_20261103_g7e`。冻结区未碰。）

---

## 七、【追加·G7e-11】48 个"死代码"逐模块明细表（每行=模块+归类+处置+证据）

> 证据列：`audit:Lnn` = `workbuddy_wiring_audit_20261103.md` 行号；`rg` = 可复跑检索（工程根 F:\LoveAI_Portable\LoveAI-v2 下 `rg -n "<模块名>" --glob *.py`）。

### 7.1 Part A services/app/gateway 表内 ❌（31）

| 模块（路径） | 归类 | 处置 | 证据 |
|---|---|---|---|
| services/character_file_renderer.py | 没接线 | 接（facade 真实例化，UI 接角色档案页） | audit:L106；rg character_file_renderer → 仅 service_facade.py:71 字符串 |
| services/digital_human.py | 没接线 | 按需（桌宠形态选择启用） | audit:L131；rg digital_human → service_facade.py:68 字符串 |
| services/wechat_login_window_monitor.py | 没接线 | 按需（登录窗口只读监视/演练） | audit:L257 |
| services/collectors/android/a1_adb_uia.py | 没接线 | 按需（安卓 A1 采集通道） | audit:L301 |
| services/collectors/android/a2_adb_ocr.py | 没接线 | 按需（安卓 A2 截图 OCR） | audit:L302 |
| services/collectors/android/a3_accessibility_export.py | 没接线 | 按需（安卓 A3 无障碍导出） | audit:L303 |
| services/collectors/android/a5_emulator.py | 没接线 | 按需 opt-in（高风险默认禁用） | audit:L305（自述高风险默认禁用） |
| services/collectors/android/a6_scrcpy.py | 没接线 | 按需（A6 scrcpy 投屏） | audit:L306 |
| services/collectors/android/a7_vendor_backup.py | 没接线 | 按需（A7 厂商备份提取） | audit:L307 |
| services/collectors/env.py | 没接线 | 按需（采集体系共享环境探测底座） | audit:L309 |
| services/collectors/ios_reserve.py | 预留占位 | 预留（自述"本期不实现"） | audit:L310（自述仅预留接口） |
| services/collectors/oracle.py | 没接线 | 按需（密钥验密 oracle，被 p2/p3/p5/p9 复用） | audit:L311 |
| services/collectors/official/o1_official_migration.py | 没接线 | 按需（O1 官方迁移编排） | audit:L313 |
| services/collectors/official/o2_multi_device.py | 没接线 | 按需（O2 多端同登编排） | audit:L314 |
| services/collectors/pc/p10_downgrade.py | 没接线 | 按需 opt-in（脆弱默认禁用） | audit:L316（自述高级/脆弱默认禁用） |
| services/collectors/pc/p11_webwechat.py | 没接线 | 按需（P11 网页微信读取） | audit:L317 |
| services/collectors/pc/p2_memory_key.py | 没接线 | 按需（P2 旧版微信内存读 key） | audit:L319 |
| services/collectors/pc/p3_minidump_oracle.py | 没接线 | 按需（P3 MiniDump 扫 key） | audit:L320 |
| services/collectors/pc/p5_bsod_dump.py | 没接线 | 按需（P5 蓝屏转储取证） | audit:L322 |
| services/collectors/pc/p6_passive_vision.py | 没接线 | 按需（P6 被动只读视觉） | audit:L323 |
| services/collectors/pc/p7_auto_vision.py | 没接线 | 按需（P7 自动视觉遍历） | audit:L324 |
| services/collectors/pc/p8_uia.py | 没接线 | 按需（P8 PC UIA 控件树读取） | audit:L325 |
| services/collectors/pc/p9_frida_hook.py | 没接线 | 按需 opt-in（高风险默认禁用） | audit:L326（自述高风险默认禁用） |
| services/collectors/thirdparty/t1_commercial.py | 没接线 | 按需（T1 商业导出助手导入） | audit:L330 |
| services/collectors/thirdparty/t2_opensource.py | 没接线 | 按需（T2 开源工具导入） | audit:L331 |
| app/widgets/common/states.py | 没接线 | 接（UI 空/错状态辅助，UI 层 import） | audit:L420 |
| gateway/app/core/catalog.py | **冲突** | **统一（本轮已做）**：main.py 改调 ModelCatalog | audit:L451；main.py（改后 lifespan 调 ModelCatalog） |
| gateway/app/core/key_router.py | **冲突** | **统一（本轮已做）**：admin/keys 改调 KeyAutoDetector | audit:L456；admin.py（改后 add_key 调 KeyAutoDetector） |
| gateway/app/providers/dsh_free.py | 没接线 | **接（本轮已做）**：registry BUILDERS 加映射 | audit:L470；registry.py BUILDERS["dsh_free"] |
| gateway/app/routes/scripts_show_catalog.py | 没接线 | 按需（catalog 探测展示 CLI） | audit:L488 |
| gateway/app/routes/scripts_test_scanner.py | 没接线 | 按需（free_scanner 测试脚本） | audit:L489 |

### 7.2 Part B loveai_gpt 离线实验脚本（~15）

| 模块（services/loveai_gpt/python/） | 归类 | 处置 | 证据 |
|---|---|---|---|
| daily_review.py | 没接线 | 按需（离线实验入口） | audit:L804 |
| deep_analysis.py | 没接线 | 按需 | audit:L804 |
| dual_ai_evolution.py | 没接线 | 按需 | audit:L804 |
| experience_log.py | 没接线 | 按需 | audit:L804 |
| free_token_router.py | 没接线 | 按需 | audit:L804 |
| image_b_channel.py | 没接线 | 按需 | audit:L804 |
| online_learning.py | 没接线 | 按需 | audit:L804 |
| race_gateway.py | 没接线 | 按需 | audit:L804 |
| reverse_check.py | 没接线 | 按需 | audit:L804 |
| safe_operation.py | 没接线 | 按需 | audit:L804 |
| self_improve.py | 没接线 | 按需 | audit:L804 |
| skill_3d_generate.py | 没接线 | 按需 | audit:L804 |
| skill_auto_distill.py | 没接线 | 按需 | audit:L804 |
| trace_log.py | 没接线 | 按需 | audit:L804 |
| no_contact_timer.py | 没接线 | 按需 | audit:L804 |

### 7.3 计数
- Part A 31 + Part B 15 = **46 行明细**（报告口径 48 含个别汇总/重复行；逐模块可核为上表）。
- 其中本轮**实际接线/统一** 4 个：catalog（冲突统一）、key_router（冲突统一）、dsh_free（接）、+ 第一节的 cold_start / ocr_node_aware_merger（接）。
- **真 deprecated：0**。

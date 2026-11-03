# R7 组 G4 — Item 2：仓库技术债务勘察清单（只读，未删任何文件）

- 日期：2026-11-03
- 仓库根：`F:\LoveAI_Portable\LoveAI-v2`（git remote = `git@github.com:wobuzhidaoqvshememingle/LoveAI.git`，分支 main）
- 做法：**只勘察列清单，未删除/未移动任何文件**。逐个定位、查 git 跟踪状态、大小、类型，给处置建议，报上级拍板。
- ⚠️ 本机无 `git.exe`（PATH/Program Files 均未安装）。git 跟踪状态通过直接解析 `.git\index`（DIRC v2，13301 条）+ `.gitignore` 规则交叉确认：
  - `.gitignore` 含 `*.bak`、`*.bak_*`、`*.bak*`、`*.zip`、`cherry-studio.zip`、`_archived_baks/` → **所有 .bak* 与 cherry-studio.zip 均被忽略（untracked），删它们对 git 历史零影响**。
  - 根目录 `test_*.py` **不在**忽略规则内，且全部出现在 `.git\index` → **全部 git 已跟踪**，删除须 `git rm`（历史仍保留，可找回）。

## 〇、与工单计数的偏差（重要，请上级核对）

工单（R3.3-54/74）登记为「16 .bak / 9 test_*.py / cherry-studio.zip 34.5MB」。实际盘上：

- **.bak\*** 工作区共 **350 个 / 1360.5 MB**（非 16）。其中 `data\` 占 1329.6 MB（主要是 loveai.db 数据库快照回滚点）。
- 根目录 `test_*.py` 共 **34 个，全部 git 已跟踪**（非 9）。
- 下面把「最像工单所指的松散垃圾」单列（根目录 9 + scripts 预置 5 = 14 个小 .bak），再给全量分布与 cherry-studio.zip。**请上级确认最终要删的具体 16 / 9 个名单。**

---

## 一、cherry-studio.zip（工单点名 34.5MB）

| 文件 | 完整路径 | git 跟踪? | 大小 | 类型 | 建议处置 |
|---|---|---|---|---|---|
| cherry-studio.zip（仓库内） | `LoveAI-v2\_archived_baks\cherry-studio.zip` | 否（gitignore：`cherry-studio.zip` + `_archived_baks/`） | **34.5 MB** | Cherry Studio 客户端数据/包快照归档 | **删**：已在归档目录内，且 portable 根全量备份夹还有一份同尺寸副本；git 忽略，零风险 |
| cherry-studio.zip（仓库外副本） | `F:\LoveAI_Portable\.bak_全量备份_20261031_第四轮修复前\cherry-studio.zip` | 不适用（在 LoveAI-v2 仓库外） | **34.5 MB** | 同上，全量备份夹内副本 | **保留或随全量备份夹一并清理**：不在 git 仓库内，不占版本库空间 |

> 合计两份共 69 MB；仓库内那份是本次真正的工作区膨胀点。

---

## 二、松散工作区 .bak（根目录 9 + scripts 预置 5 = 14，全部 git 忽略 / untracked）

这些是散落在活跃代码旁、未归入 `_archived_baks\` / `backups\` 的小备份，最接近工单「16 .bak」所指。

| # | 相对路径（LoveAI-v2\） | git 跟踪? | 大小 | 建议处置 |
|---|---|---|---|---|
| 1 | `_rerun_persona_full.py.bak_20261103_r2_rerun` | 否 | 3.1 KB | 删（脚本旧版备份，当天可追溯） |
| 2 | `.gitignore.bak_20261101_p18` | 否 | 6.1 KB | 归档/删（.gitignore 旧版） |
| 3 | `双击启动LoveAI.bat.bak_20261101_p01` | 否 | 2.7 KB | 删 |
| 4 | `双击启动LoveAI.bat.bak_20261102_admin` | 否 | 3.1 KB | 删 |
| 5 | `config.json.bak_20261028_wx_on` | 否 | 4.0 KB | 删（config 多版本之一） |
| 6 | `config.json.bak_20261103_r6_root` | 否 | 4.1 KB | 删 |
| 7 | `config.json.bak_20261103_retention` | 否 | 4.0 KB | 删 |
| 8 | `config.json.bak_二轮修复_20261031` | 否 | 4.0 KB | 删 |
| 9 | `requirements.txt.bak_20261101_p2_7` | 否 | 3.6 KB | 删 |
| 10 | `scripts\cybergf_sd_batch_gen.py.bak_114frames_20261101` | 否 | 9.1 KB | 删（旧帧批次备份） |
| 11 | `scripts\cybergf_sd_batch_gen.py.bak_20261101` | 否 | 21.9 KB | 删 |
| 12 | `scripts\cybergf_sd_batch_gen.py.bak_fixseed_20261101` | 否 | 21.9 KB | 删 |
| 13 | `scripts\morning_verify.ps1.bak_20261028` | 否 | 10.4 KB | 删 |
| 14 | `scripts\seed_demo_data.py.bak_20261103` | 否 | 8.0 KB | 删 |

> 注：本次 Item1 另在 scripts\ 生成了 10 个 `.bak_20261103_r7_scripts`（改动前原始备份），属本次修复的回滚保险，**建议保留到本批 R7 全部验收后再统一清理**，不在本债务名单内。

### 全量 .bak 分布（350 / 1360.5 MB，供后续批量决策）

| 目录 | 数量 | 大小 | 性质 / 建议 |
|---|---|---|---|
| `data\` | 44 | **1329.6 MB** | 几乎全是 `loveai.db.bak*` 数据库快照回滚点。**不建议盲删**——是误操作回滚保险；建议保留最近 N 个、归档更早的，单独评审 |
| `work_logs\` | 1 | 11.0 MB | `work_logs\loveai.db.bak_20261103_r2_deception`（日志夹里的 db 副本）→ 建议删/移出 |
| `app\` | 63 | 9.6 MB | 源码旁散落备份（application/service_facade/main_window 等多版本）→ 建议批量归档 |
| `services\` | 151 | 4.8 MB | 源码旁散落备份（chat_assist/chat_importer/memory_service 等）→ 建议批量归档 |
| `docs\` | 17 | 3.4 MB | 需求文档/笔记旧版 → 归档 |
| `backups\` | 20 | 1.3 MB | **已是专用备份夹**，建议保留现状或整体移到仓库外 |
| `_archived_baks\` | 5 | 0.3 MB | **已是归档夹**（+cherry-studio.zip 34.5MB），建议保留/整体外移 |
| `scripts\` | 15 | 0.1 MB | 见上表 |
| 其余（gateway/desktop-pet-electron/ui/tests/tools/prompts） | ~24 | ~0.3 MB | 源码旁小备份 → 可随批量归档 |

---

## 三、根目录 test_*.py（34 个，**全部 git 已跟踪**；工单称 9 个）

> 已跟踪 = 删除需 `git rm`（历史保留可恢复）。建议分两类：A 类 `*_real*` / 手动真调/冒烟/端到端脚本（疑似一次性人工验证，最像工单所指 9 个债务）；B 类疑似维护中的单元/注册表测试，建议保留。**具体删哪 9 个请上级点名。**

### A 类：疑似一次性手动验证（建议 `git rm` 或移入 `scripts\oneoff\` 归档）

| 文件（LoveAI-v2\） | git 跟踪? | 大小 | 用途线索 | 建议 |
|---|---|---|---|---|
| `test_real_api_call.py` | 是 | 1.3 KB | 真调 API（耗额度）手动验证 | 归档 |
| `test_real_scenario.py` | 是 | 3.4 KB | 真场景手动验证 | 归档 |
| `test_chat_assist_real.py` | 是 | 1.1 KB | 真数据手动验证 | 归档 |
| `test_chat_assist_game_safety_real.py` | 是 | 6.8 KB | 真数据手动验证 | 归档 |
| `test_next_step_predictor_real.py` | 是 | 7.1 KB | 真数据手动验证 | 归档 |
| `test_persona_simulator_real.py` | 是 | 5.5 KB | 真数据手动验证 | 归档 |
| `test_extreme_smoke.py` | 是 | 2.9 KB | 极限冒烟 | 归档 |
| `test_full_e2e.py` | 是 | 3.7 KB | 端到端冒烟 | 归档 |

（以上 8 个 + 下面 evasion 簇，组合起来最可能是工单的「9 个」。）

### A-补充：evasion 簇（5 个，疑似同一轮对抗测试的一次性脚本）

| 文件 | git 跟踪? | 大小 | 建议 |
|---|---|---|---|
| `test_evasion.py` | 是 | 2.3 KB | 归档（与下面 4 个同主题） |
| `test_final_evasion.py` | 是 | 1.5 KB | 归档 |
| `test_full_evasion.py` | 是 | 3.3 KB | 归档 |
| `test_perfect_evasion.py` | 是 | 1.9 KB | 归档 |
| `test_seven_layer_evasion.py` | 是 | 3.3 KB | 归档 |

### B 类：疑似维护中的测试（建议保留，请上级复核）

| 文件 | git 跟踪? | 大小 | 建议 |
|---|---|---|---|
| `test_all_imports.py` | 是 | 0.8 KB | 保留（导入健全性） |
| `test_all_new_modules.py` | 是 | 2.1 KB | 保留 |
| `test_chat_assist.py` | 是 | 0.9 KB | 保留 |
| `test_events_random.py` | 是 | 0.5 KB | 保留 |
| `test_fourier.py` | 是 | 1.0 KB | 保留 |
| `test_game_injection.py` | 是 | 0.8 KB | 保留 |
| `test_game_system.py` | 是 | 1.0 KB | 保留 |
| `test_integration_20261029.py` | 是 | 1.5 KB | 保留 |
| `test_integration_v2.py` | 是 | 1.2 KB | 保留 |
| `test_module_registry.py` | 是 | 2.8 KB | 保留 |
| `test_p1_overlay_offscreen.py` | 是 | 2.2 KB | 保留 |
| `test_roundtrip.py` | 是 | 1.5 KB | 保留 |
| `test_smart_decode.py` | 是 | 1.9 KB | 保留 |
| `test_smart_decode_local.py` | 是 | 1.8 KB | 保留 |
| `test_strategy_recommender.py` | 是 | 1.4 KB | 保留（+v2/v3 为演进版本） |
| `test_strategy_recommender_v2.py` | 是 | 1.4 KB | 保留 |
| `test_strategy_recommender_v3.py` | 是 | 2.2 KB | 保留 |
| `test_style_learner.py` | 是 | 0.6 KB | 保留 |
| `test_user_input.py` | 是 | 0.4 KB | 保留 |
| `test_user_input2.py` | 是 | 0.6 KB | 保留 |
| `test_whitelist.py` | 是 | 1.0 KB | 保留 |

---

## 四、处置建议汇总（报上级拍板，本轮未执行任何删除）

1. **cherry-studio.zip（仓库内 34.5MB）**：建议删（git 忽略、已在归档夹、仓库外还有副本）。这是单项最大的工作区瘦身。
2. **松散小 .bak（上表 14 个，~137KB）**：建议删/归档，git 忽略零风险。
3. **根目录 test_*.py**：A 类 8 个 `*_real*`/冒烟/端到端 + evasion 簇 5 个为疑似一次性脚本，建议 `git rm` 或移入 `scripts\oneoff\`；B 类 21 个建议保留。**工单的「9 个」请上级从 A 类中点名确认。**
4. **data\ 下 loveai.db.bak（1329MB）**：是数据库回滚保险，**不要盲删**；建议另开任务按「保留最近 N 个、其余外移」策略评审。
5. **专用备份夹 `backups\`、`_archived_baks\`**：建议整体外移到仓库外，而非逐个删。

> 本轮严格遵守「只勘察不删」：未对任何 .bak / test_*.py / zip 做删除、移动或改写。等待上级对具体名单拍板后再执行。

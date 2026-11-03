# G7d 独立只读验收报告（acceptance_evidence_20261103_g7d.md）

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv `.venv\Scripts\python.exe`；主库 `data\loveai.db`（`mode=ro` 只读连接）
- 本轮范围：四项拍板——affection_engine（_r7d_classify_type 文本分母）、free_model_router（_resolve_key_ref 三形态 key 解析）、boost_glide_planner（_route_shaping/OBJECTIVE_LOYALTY，用户拍板解冻）、data/config.json（key 黑箱化）；333 个 .bak 删除
- 验收脚本：`work_logs\_g7d_verify.py`（输出 `_g7d_verify_out.txt`）；pytest 日志 `work_logs\_g7d_pytest.log`
- 约束：全程只读，mode=ro 连库、pytest 唯一执行命令；未写 DB/代码、未跑 GUI

---

## 总览：全部 PASS

| # | 验收项 | 结果 |
|---|---|---|
| 1 | 全量 pytest（硬门槛） | **PASS** 2621 passed / 2 skipped / 0 failed（跑完全程 100%） |
| 2 | 改后 SHA256 MATCH（4 文件） | **PASS** |
| 3 | DB mode=ro 红线 | **PASS**（蛋卷 total=67.8 未动） |
| 4 | 冻结区（knowledge/wechat×17 零漂移；boost 解冻例外） | **PASS** |
| 5 | .bak 删除复核（git 无跟踪删除项） | **PASS** |
| 6 | key 黑箱化（无明文 + openrouter.key 被 gitignore） | **PASS** |
| 7 | 功能源码抽查（三处函数在位） | **PASS** |

---

## 1. 全量 pytest（硬门槛）

```
2621 passed, 2 skipped, 110 warnings, 48 subtests passed in 1000.52s (0:16:40)
```
- **跑完全程到 100%，0 failed**。G7c 基线 2617 → G7d 2621（+4）。
- DHG 环境曾在 54% 被预存慢/挂起测试阻塞未完成；本轮用同一策略跑完全量，**未复现阻塞**（54% 段顺利通过，全程 16:40 正常结束）。
- 2 skipped = C 编译链路未接入（环境性，历轮一致）。
- **PASS（硬门槛达成）**

## 2. 改后 SHA256（实算）

| 文件 | 实算 | 期望 | 结果 |
|---|---|---|---|
| services/affection_engine.py | `5D40ED6B97B0FA6A75515EFA03E7F45583AE04C02F6247C3AE45895F52914F79` | 前缀 5D40 / 后缀 4F79 | **PASS** |
| services/free_model_router.py | `E8C83A3FC12B2D356D818A0EAF4CF94733EA34BB773E040DF392099A99391215` | 前缀 E8C83A3F / 后缀 91215 | **PASS** |
| services/boost_glide_planner.py | `70BAADFA2D7518EFCCA0FAB5692717519F660CA916E7F273135A35B10378F3A2` | 前缀 70BAADFA | **PASS** |
| data/config.json（gitignored） | `053E7BDBB588C7111EB65AB40265D9F466FF1F45731861B9D294681866B90423` | 前缀 053E7BDB | **PASS** |

## 3. DB mode=ro 红线

| 项 | 实算 | 期望 | 结果 |
|---|---|---|---|
| integrity_check | ok | ok | PASS |
| chat_messages | 24,489 | 24,489 | PASS |
| 蛋卷 0d3d74cd | 11,608 | 11,608 | PASS |
| 蛋卷 current_affection.total_score | 67.8 | 67.8（四项均未动生产） | PASS |
| loyalty | 28 | 28 | PASS |

## 4. 冻结区

- `services/wechat_*.py` = **17 个**，全部 mtime 早于今日 11:00（无新改动）——**零漂移**。
- `knowledge/` 目录在位，未触碰。
- `services/boost_glide_planner.py` mtime=11:11（本轮改动）——**用户拍板解冻，为唯一例外**，哈希见 §2。
- v4 已 commit（最新 `573d157`，含早前 v4 e8d1f7e 链），无漂移。
- **PASS**

## 5. .bak 删除复核（git，F:\Git\cmd\git.exe）

```
git status --short：无任何 D（deleted）跟踪条目。
跟踪改动仅 3 个拍板文件 + test_affection_r7_philosophy.py + workbuddy_fixed.md：
  M services/affection_engine.py / services/boost_glide_planner.py / services/free_model_router.py
  M tests/test_affection_r7_philosophy.py / work_logs/workbuddy_fixed.md
其余为 work_logs 未跟踪产物（fix md / deleted_baks / 验收脚本）。
```
- 333 个 .bak 均为未跟踪（gitignored）文件，删除后**不产生任何跟踪删除变更**——符合「git status 干净（无 .bak 删除噪声）」。
- 活库 `data/loveai.db` 完好（§3 integrity=ok）。`work_logs/deleted_baks_20261103_g7d.md` 清单在位。
- **PASS**

## 6. key 黑箱化

| 项 | 证据 | 结果 |
|---|---|---|
| data/config.json 无 sk-or-v1- 明文 | `contains sk-or-v1- = False` | PASS |
| 根 config.json 无 sk-or-v1- 明文 | `contains sk-or-v1- = False` | PASS |
| data/secrets/openrouter.key 存在 | exists=True | PASS |
| openrouter.key 被 .gitignore 覆盖 | `git check-ignore -v` → `.gitignore:34:data/ data/secrets/openrouter.key` | PASS |

## 7. 功能源码抽查

| 函数 | 证据 | 结果 |
|---|---|---|
| affection_engine._r7d_classify_type（文本分母+分类计数） | 定义 `:1452 def _r7d_classify_type(msg_type, content)`；调用 `:1306`（过滤 text 入分母）、`:1382`（按 msg_type+content 分类计数） | PASS |
| free_model_router._resolve_key_ref（三形态解析） | 定义 `:1371 def _resolve_key_ref(raw)`；调用 `:1141 or_keys_raw = self._resolve_key_ref(or_keys_raw)` | PASS |
| boost_glide_planner._route_shaping / OBJECTIVE_LOYALTY | `:52 OBJECTIVE_LOYALTY="loyalty"`；`_route_shaping` 定义 `:541`、调用 `:360`；`:551/738-741` reward 取/写 OBJECTIVE_LOYALTY | PASS |

---

## 结论

G7d 四项拍板 + .bak 清理通过只读验收：**全量 pytest 2621/2/0 跑完全程（硬门槛达成，未复现 DHG 阻塞）、4 文件改后哈希 MATCH、DB 红线全命中（蛋卷 67.8 未动）、wechat×17/knowledge 零漂移（boost 解冻为唯一例外）、git 无 .bak 删除跟踪噪声、key 黑箱化（双 config 无明文 + openrouter.key 被 gitignore）、三处函数源码在位**。无回归、无误改。蛋卷红线（chat_messages=11,608）保持。

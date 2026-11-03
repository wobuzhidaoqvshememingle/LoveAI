# R6 配置契约组修复记录（P1 + P2 + P2/P3）

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- venv：`.venv\Scripts\python.exe`
- 唯一所有权文件：`services/data_pool.py`、`app/widgets/wechat_preview_panel.py`、`services/chat_retention.py`
- 约束遵守：config.json 只读未改；微信两开关值（wechat.monitor_enabled / wechat.vision_monitor_enabled）保持 false；未跑全量 pytest；未删任何生产聊天行（验证全部走临时副本库）。

---

## 项 1（P1，W6 勘察B P1-2）：data_pool deception risk_level 枚举缺「极高」

### 勘察结论
- `services/data_pool.py:42` 原枚举：`["低", "中", "高", "观察"]`，缺「极高」。
- `services/deception_detector.py` 实际产出 5 档：
  - `_level_and_recommendation`（:837-850）按 risk_score 输出 `低/中/高/极高`；
  - 数据不足分支（:740 / :1265 / :1297）输出 `观察`；
  - `RISK_TIER_ORDER`（:1421）= `("低","中","高","极高")`。
- 唯一写路径：`services/persona_analyzer.py:472` 经 `data_pool.write(profile,"deception_risk",deception_risk,owner=...)` 注入；`risk_level` 直接来自 `report.get("risk_level")`（:1039），可等于「极高」。
- 后果：代码产出「极高」时，DAL 枚举校验（data_pool.py:84-86）误报 `DAL 枚举校验失败` 警告（不阻塞写入，但契约失真、日志噪音）。
- 下游消费点 grep（均已正确处理「极高」，无漏判）：
  - `analysis_orchestrator.py:405` `if risk_level in ("高","极高")`
  - `analysis_orchestrator.py:1252` `...get("risk_level") in ("高","极高")`
  - `digital_twin.py:922` `if level in ("中","高","极高")`
  - `strategy_advisor.py:1068` `if level == "极高"`
  - `task_engine.py:2097` `if risk in ("高","极高") or deception in ("高","极高")`
  - `direction_compass.py:582` `if risk in ("4","5","高","极高")...`
  - `strategy_recommender.py:35` `if s in ("高","high","极高","4","5")`

### 修复（最小修，只加一档）
`services/data_pool.py:42`：
```python
# 修复前
"enum": {"risk_level": ["低", "中", "高", "观察"]},
# 修复后
"enum": {"risk_level": ["低", "中", "高", "极高", "观察"]},
```
- 未动嵌套 `unwarranted_attention.risk_level` 的英文子枚举（low/medium/high/critical，见 deception_detector.py:1241/1223）——按任务要求属 R2 登记遗留，本轮不扩大。
- 登记观察（不改）：`persona_analyzer.py:1020/1039` 在 data_sufficient=False 时回退写 `"未知"`，该值不在枚举内仍会触发 DAL 警告；但「未知」无任何下游 `==/in` 消费点（仅作兜底标记），且任务限定「只加一档」，故本轮不补，登记待后续。

### 验证
- 构造 5 档全量过 schema（捕获 warning 日志）：
  ```
  ALL_5_TIERS_WRITTEN
  final_level= 观察
  ```
  （低/中/高/极高/观察 全部写入，无 `DAL 枚举校验失败` 警告）。
- `pytest tests/test_data_pool.py` 通过（39 项子集全绿，见下）。

---

## 项 2（P2，勘察B P2-1）：vision_monitor_enabled 配置路径不一致

### 勘察结论
- `app/widgets/wechat_preview_panel.py:195` 原读顶层：`cfg.get("vision_monitor_enabled", False)`。
- `app/application.py:797` 读：`config.get("wechat.vision_monitor_enabled", False)`（:720 同口径读 `wechat.monitor_enabled`）。
- `data/config.json` 实际键（只读勘察）：
  - 顶层 `vision_monitor_enabled` = **不存在（MISSING）**；
  - `wechat` 子键存在：`['monitor_enabled','auto_switch_person','auto_save_images','monitor_interval_ms','vision_monitor_enabled']`；
  - `wechat.vision_monitor_enabled = False`，`wechat.monitor_enabled = False`（铁律保持）。
- 冻结区判定：冻结区 = `services/wechat_*.py`（17 个）+ `knowledge/boost_glide_planner.py`。本文件位于 `app/widgets/wechat_preview_panel.py`，**不在 services\ 下、不匹配 services\wechat_*.py** → **不在冻结区，可改**。
- 旧路径后果：顶层键不存在 → 恒返回 False；与 application.py 的 false 口径「同值但路径不一致」，一旦将来有人在顶层误配 True，两处会分叉。

### 修复
`app/widgets/wechat_preview_panel.py:194-195` 统一改读嵌套 `wechat.vision_monitor_enabled`：
```python
cfg = json.loads(cand.read_text(encoding="utf-8"))
# 与 app/application.py 对齐：统一读 wechat.vision_monitor_enabled（默认 False）
wechat_cfg = cfg.get("wechat", {}) or {}
return bool(wechat_cfg.get("vision_monitor_enabled", False))
```
- 未改 config.json；微信开关值保持 false。

### 验证（临时 config 副本，两读取点同键）
```
REAL config: app.py= False  panel.py= False  agree= True
TEMP copy (wechat.vision=True): panel reads= True
TEMP top-level vision_monitor_enabled present? False
```
- 真实 config 两处均 False 且一致（强制 false 语义不变）；
- 临时副本把 `wechat.vision_monitor_enabled` 置 True 时，panel 新路径读到 True（证明读的是嵌套键，而非缺失的顶层键）。

---

## 项 3（P2 勘察B P2-3 + P3-1）：chat_retention

### P2-3 调用链勘察结论（是否存在绕过配置按默认参数自动执行）
全仓 grep `run_chat_retention / chat_retention` 调用方：

| 调用点 | 是否自动执行 | 是否经配置短路 | 结论 |
|---|---|---|---|
| `app/application.py:266`（QTimer 周期 worker，:205-297） | 是（启动后 30s 首跑 + 每 interval_h） | **是**：:243 `enabled=_get_cfg("chat_retention.enabled", False)`；:249 `if not enabled: return`，定时器根本不挂；启用时 :268-269 显式传 `keep_per_person/max_age_days`（配置缺省=0，R2 已短路） | 主路径已短路 |
| `services/chat_retention.py:299`（`__main__` CLI） | 否（需手动 `python -m services.chat_retention [--apply]`） | 手动运维入口；无 `--apply` 即 dry_run=True | 非自动，不构成绕过 |
| `tests/test_chat_retention.py` | 否（单测，临时库） | 显式传参 | 测试 |
| `_dry_run_retention.py`（根目录脚本） | 否（手动） | 显式 `dry_run=True`、keep=500/max_age=180 | 手动 dry-run，不删 |
| `_verify_and_rerun.py:32-34` | 否 | 只读 config 打印 enabled，**不调用** run_chat_retention | 非删除路径 |

- `data/config.json` 实际 `chat_retention` 段 = `{}`（空），`enabled` 缺失 → application.py 默认 False → **定时器不挂，生产环境 retention 当前为关闭态**。
- **结论：不存在绕过配置、直接以默认 keep=500/max_age=180 自动执行删除的调用链。** run_chat_retention 的默认参数仅为「直接/手动调用」时的保守兜底；R2 的 `keep<=0 / max_age<=0` 各自禁用短路仍在（:126-127, :144, :198）。无需补传参。

### P3-1：A 策略 ROW_NUMBER 日期归一化
- B 策略（:150）R3 已加 `MAX(REPLACE(created_at,'T',' '))`；
- A 策略 ROW_NUMBER CTE（原 :242）用裸 `ORDER BY created_at DESC, id DESC`，未归一化。
- 字典串比较 `'T'(84) > ' '(32)`：同日同墙钟时间下，带 T 分隔的消息会被错判为「更新」，可能误删本应保留的空格分隔最新消息。

修复 `services/chat_retention.py:242`：
```sql
-- 修复前
PARTITION BY person_id ORDER BY created_at DESC, id DESC
-- 修复后
PARTITION BY person_id ORDER BY REPLACE(created_at, 'T', ' ') DESC, id DESC
```
并补注释说明与 B 策略对齐的原因。

### 验证（临时副本库，同日 T/空格边界）
- 构造 person P 两条同墙钟消息：id=1 `2026-11-03T10:00:00`、id=2 `2026-11-03 10:00:00`，keep=1。
- **修复后（当前代码）**：
  ```
  [after] P remaining: [(2, '2026-11-03 10:00:00')]
  PASS: A strategy kept id=2 (later write) regardless of T/space separator
  PASS: B strategy deleted old session Q (T/space mixed)
  OVERALL: PASS
  ```
  归一化后两条时间相等 → tie-break 落 id DESC → 保留后写入的 id=2，与分隔符无关。
- **修复前（.bak 对照）**：
  ```
  [OLD/bak] P remaining: [(1, '2026-11-03T10:00:00')]
  CONFIRMED BUG: old code kept id=1 (T-separator row) due to 'T'(84)>' '(32) string sort
  ```
  证明旧码确实因分隔符字典序误保留 id=1、误删 id=2；修复后行为正确（不误删后写入消息）。
- 生产库只读勘察：`chat_messages` 存在 T 分隔与空格分隔混存，归一化对线上无副作用（仅改排序 tie-break，不改阈值）。

---

## 备份与 SHA256

| 文件 | 状态 | SHA256 |
|---|---|---|
| `services/data_pool.py` | 修复后 | `AA2739A28394A92CDD3A210A6BA129303345E38247D9B40BC113EBA83192F4E8` |
| `services/data_pool.py.bak_20261103_r6_datapool` | 修复前备份 | `281BF20A3374274B3E4A19565AF55A61149C25D06570D4A040D7978D6953C075` |
| `app/widgets/wechat_preview_panel.py` | 修复后 | `181AB5259D541C174F7F3E67B85741676BFDF64E7B670BD2BF8E8AFF43FACEF5` |
| `app/widgets/wechat_preview_panel.py.bak_20261103_r6_wxpreview` | 修复前备份 | `04936E4B014AF79590B8072C768359EEDDE3AB2567A7371DA67C9D2690E02369` |
| `services/chat_retention.py` | 修复后 | `CEBAB7766C9C8A372995DF2E68D4A4F8A2FA209D6A8B1193C1AC0DC127BC3F5F` |
| `services/chat_retention.py.bak_20261103_r6_retention` | 修复前备份 | `1D786B1F1980C7193BE111D4E89FD75486070EA88BDA7B6F49106FADE71001E6` |

（chat_retention.py 修复前哈希 `1D786B1F...` 与 R3/R4/R5 验证记录中的基线一致，确认未被前序轮次改动。）

## 验证汇总
- `pytest tests/test_chat_retention.py tests/test_data_pool.py tests/test_deception_detector.py -q` → **39 passed in 2.11s**（未跑全量）。
- 5 档 risk_level 全量过 schema：无枚举警告。
- vision_monitor 两读取点同键、false 语义一致。
- A 策略同日 T/空格边界：修复前误留 id=1，修复后正确保留 id=2；B 策略旧会话整组删空。
- 验证脚本：`work_logs/_r6_verify_a_norm.py`（修复后）、`work_logs/_r6_verify_a_norm_before.py`（.bak 对照）。

## 登记遗留（本轮不改）
1. `deception_risk.risk_level="未知"`（persona_analyzer.py:1020/1039 兜底）仍不在枚举内 → DAL 警告；无下游消费，待后续轮次决定是否补枚举或改回「观察」。
2. `unwarranted_attention.risk_level` 英文子枚举（low/medium/high/critical）未纳入 data_pool 顶层契约校验（R2 遗留）。
3. `aita_diagnosis.py:150` 的 `deception_risk in ("高","high","4","5")` 未列「极高」，但其读取的 snap.deception_risk 实际为 dict 字符串化、该判断本就难以命中；与本契约组无直接耦合，登记待查。

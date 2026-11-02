# Fix 2026-11-03 r1：增强 occupation 提取器召回率 + 蛋卷全量重跑

## 背景与偏差说明

任务描述指向 `persona_analyzer.py` 的 `_extract_occupation_birthday`（约 :234）。
实际定位后发现：**该函数实际位于 `services/chat_importer.py:234`**，与 hint 给出的行号（:234 / :81）完全吻合，只是文件名笔误。
`persona_analyzer.py` 是心理画像分析器，不含 occupation 提取逻辑。本轮按真实代码位置修改 `services/chat_importer.py`。

蛋卷（person_id=`0d3d74cd`）：11,605 条消息（received 4,190 / sent 7,415，已排除空 content）。persons.occupation=NULL，birthday="10月（具体日期未提及）"。

## 改动文件与备份

| 项 | 路径 / 值 |
|---|---|
| 改动文件 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py` |
| 备份文件 | `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_r1_occupation` |
| 改前 SHA256 | `747C9A053C7B89E4F0EB509F5ADA588C873D691D761DA2ED46B3AB2A6136CCB0` |
| 改后 SHA256 | `4ACE1B0032DD5469B1EC5924AE0F018C212DCD25D80A1163632BD51BA0A606DA` |
| 备份 SHA256 | `747C9A053C7B89E4F0EB509F5ADA588C873D691D761DA2ED46B3AB2A6136CCB0`（与改前一致） |

## 新增规则清单（保守召回，防误报）

在 `_OCCUPATION_PATTERNS` 之后新增三组模块级常量与一个过滤函数，**只加规则，不动 birthday 与其它函数**：

1. `_STUDENT_SELF_PATTERNS`（学生/在校自述，高置信）：
   - `我在(上学|上课|读书|自习|考研|考公|考编|专升本|专插本)`
   - `我是(?:一|个|名)?(学生|大学生|本科生|专科生|研究生|博士生|应届生)`
   - `我(?:的)?(?:专升本|专插本|考研)(?:是|在|要|准备|网)`

2. `_IMPLICIT_WORK_PATTERNS`（职场隐式自述，必须抓具体机构/职业名词）：
   - `我在(...)(公司|单位|工厂|厂|集团|机构|医院|学校|律所|事务所)(上班|工作|干活)`
   - `我干(...)(这行|这一行)`
   - `做(...)(这行|这一行)(的)?`
   - `职业是(...)`

3. `_WORK_SCENE_WORDS`（加班/开会/出差/打卡/同事/领导/老板/客户/项目/工资/返工/送货/订单）：**仅作邻近增强参考，不单独判职业**（本轮代码未启用其增强逻辑，仅作为常量保留，避免过度设计）。

4. `_occupation_candidate_ok(text, captured)` 过滤：
   - 捕获词长度 <2 或为泛词（"上班"/"工作"/"干活"/"呗"/"嘛" 等）→ 拒
   - 句尾带 `?`/`？` → 拒（问句不算自述）
   - 整句无"我"且出现第三人称词（我爸/我妈/他/她/客户/老师/医生…）→ 拒（避免把别人的工作安到她头上）

5. `_extract_occupation_birthday` 流程：先跑原 `_OCCUPATION_PATTERNS`；全部 miss 后再按序跑 `_STUDENT_SELF_PATTERNS` → `_IMPLICIT_WORK_PATTERNS`；学生类命中归一成"学生（专升本在读）"/"学生（考研备考）"/"学生（考公考编）"/"学生"；birthday 逻辑完全不动。

## 重跑证据

脚本：`work_logs/_rerun_occupation_r1.py`（只读连接主库，输出诊断后再决定是否写回）。

### 各模式命中数（仅 received，4,190 条）

| 模式 | 命中数 | 示例 |
|---|---|---|
| 显式 `_OCCUPATION_PATTERNS` | 0 | （基线：全库无"我是做X的"式陈述） |
| 学生自述 `#0` `我在(上学\|上课\|…\|专升本\|专插本)` | 1 | "我在上课" |
| 学生自述 `#1` `我是(…)(学生\|大学生\|…)` | 0 | — |
| 学生自述 `#2` `我(的)?(专升本\|专插本\|考研)(是\|在\|要\|准备\|网)` | 1 | "我的专升本是网课" |
| 职场隐式 `_IMPLICIT_WORK_PATTERNS` | 0 | （"上班呗"/"要上班"/"上班要用" 均为无机构名碎片，被过滤） |

### 提取结果

```
occupation          = "学生（专升本在读）"
occupation_evidence = "我的专升本是网课"   (received, 蛋卷自述)
birthday            = "10月（具体日期未提及）"   (与改前一致，未动)
```

### 交叉证据（来自 sent 方向，人工核对，未参与自动提取）

- "你不是下个月才实习吗？"、"是还要去弄面试吗？"、"穿的漂漂亮亮的 面试肯定是穿的漂漂亮亮的"
- "你不是去的，铁路局那边吗"、"今年特别是铁路局的客运段 我帮你去看了一下"、"特别是还不要非本专业的"
- "那宣讲老师听说我们是跨专业都不太愿意让我进"（received）
- "我爸想的是让我专升本 上完本科他带我"（received）
- "不行就跟着我爸干"（received）—— 未来兜底计划，非正式职业

结论：她是专升本在读学生，正在准备铁路局客运段面试/实习。"学生（专升本在读）"与证据一致，非误报。

## persons 写回情况

| 项 | 值 |
|---|---|
| 写回前 persons.occupation | `NULL` |
| 写回后 persons.occupation | `"学生（专升本在读）"` |
| 写回后 persons.birthday | `"10月（具体日期未提及）"`（未动） |
| 写回 SQL | `UPDATE persons SET occupation=:occ, updated_at=datetime('now') WHERE id='0d3d74cd'` |

### 主库备份

| 项 | 值 |
|---|---|
| 备份路径 | `F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r1_occupation` |
| 备份前 src SHA256 | `9a4d0860fa2c3e10ddb9d65035dd6bb920f369c51067d14b136e05ad8c06cdf8` |
| 备份后 bak SHA256 | `9a4d0860fa2c3e10ddb9d65035dd6bb920f369c51067d14b136e05ad8c06cdf8`（一致） |

## 验证

- `python -m py_compile services/chat_importer.py` → OK
- 只读 SQL 复查：`SELECT occupation, birthday FROM persons WHERE id='0d3d74cd'` → occupation="学生（专升本在读）"，birthday="10月（具体日期未提及）"（与改前一致）
- 未跑 GUI、未跑全量 pytest、未碰冻结区。

## 边界与遗留

- `_WORK_SCENE_WORDS`（加班/开会/出差等）本轮仅定义常量，未实现"邻近增强置信"逻辑——按"不要过度设计"原则，等未来真出现"主模式 + 场景词同句"的样本时再启用。
- 职场隐式模式（`_IMPLICIT_WORK_PATTERNS`）本轮对蛋卷 0 命中，逻辑已就位，对后续其它人物（已就业者）生效。
- 提取器仍只看 received（蛋卷自述）；sent 方向的旁证（用户替她总结的话）未纳入自动提取，避免把用户的猜测当成她的自述。

# R4 只读勘察报告：二进制垃圾清理可行性 + workflow 脚本归位

- 勘察时间：2026-11-03（Asia/Shanghai）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- DB：`data\loveai.db`（`mode=ro` 只读连接，全程未写）
- 临时勘察脚本：`work_logs\_r4_survey_db.py`（输出 `_r4_survey_db_out.txt`）
- 约束遵守：未修改任何 DB 行、未修改任何冻结区文件；仅新增本报告与临时勘察脚本。

---

## 勘察项 1：二进制垃圾 1,755 条数据层清理可行性

### 1.1 精确识别

**命中模式**（SQLite LIKE，单引号字符串字面量）：

```sql
(content LIKE 'b''%' OR content LIKE 'b"%') AND content LIKE '%\x%'
```

| 子模式 | 行数 |
|---|---|
| `content LIKE "b'%"` 且含 `\x` | 1,632 |
| `content LIKE 'b"%"` 且含 `\x` | 123 |
| **并集（最终垃圾行）** | **1,755** |

与 R3 登记的 1,755 条完全吻合。

**按 person 分布**：

| person_id | 垃圾行数 | 说明 |
|---|---|---|
| `0d3d74cd`（蛋卷） | **1,755** | 全部垃圾行集中在蛋卷一人 |
| 其他所有 person | 0 | 无污染 |

**按 msg_type 分布**（全部为 protobuf 大整数类型，无 `text/voice/image` 等正常类型）：

| msg_type | 行数 |
|---|---|
| `47` | 606 |
| `3` | 475 |
| `244813135921` | 177 |
| `1` | 134 |
| `8589934592049` | 94 |
| `34` | 83 |
| `8594229559345` | 61 |
| `10000` | 52 |
| `219043332145` / `50` / `21474836529` / `43` / `25769803825` 等 | <20 each |

**按 direction**：sent 1,278 / received 477。

**日期范围**：
- 垃圾行：`2026-01-07 09:39:53` → `2026-10-13 15:29:54`
- 全表：`2021-11-29 17:26:09` → `2026-10-30 01:41:55`

**内容样例（抽 12 条）判断**：

所有 12 条均以 `b'(\xb5/\xfd...` 开头——这是 zlib/lz4 压缩的 protobuf 二进制 blob 被 Python `repr(bytes)` 转储后的形态。

- GLOB 测试 `>=4 个汉字字面量`：**0 条**。
- 即：**1,755 行中没有任何一行包含可直接提取的真实对话文本**。
- 唯一带部分明文的是 `id=20927`（msg_type=10000，received）：payload 内嵌 `<img src="SystemMessages_HongbaoIcon.png"/>` 与 UTF-8 字节转义 `\xe8\x9b\x8b...`（"蛋卷领取了你的…"红包系统消息），但仍是字节转义态，不是干净对话文本，需重新解压 protobuf 才能还原。
- 结论：删除这 1,755 行**不损失任何真实对话语料**。

### 1.2 影响评估

| 指标 | 当前 | 删除 1,755 后 | 差额 |
|---|---|---|---|
| 蛋卷 chat_messages（person_id=0d3d74cd） | **11,608** | **9,853** | −1,755 |
| chat_messages 全表 | 24,489 | 22,734 | −1,755 |

**对验收基线 / persona_extraction_full.json 的影响**：

- `data\persons\0d3d74cd\persona_extraction_full.json` 当前 `total_messages = 11608`（与验收红线一致）。
- 若执行 DELETE，该口径必须**重新生成**为 9,853（或重跑提取后实际值），验收文档需同步改口径。
- **验收红线 11,608 是明确数字**——删除会直接动红线，必须上级确认新口径后才能执行。

**对 occupation / birthday 提取结果的回顾**：

JSON 中关键字段：
- `occupation = "学生（专升本在读）"`，证据 `"我的专升本是网课"` —— **干净可读文本，非垃圾行产物**。
- `birthday = "10月（具体日期未提及）"`，证据 `"[2026-10-07 21:15:14] 蛋卷说: 我这个月生日"` —— **干净可读文本**。
- `user_birthday = "10月5号"`，证据 `"生日快乐"` —— 干净。

即：**occupation/birthday 的结论与证据字符串本身未被垃圾行污染**，删除垃圾行不会改变这两条提取结论。

**但发现一处预存污染**（与 R3 缓解声明相关）：
- `persona_extraction_full.json` layer-1 `notes` 字段当前值为：
  > `"你已添加了强制四爱过猛成零，以上是打招呼的消息。 大傻逼 b'(\xb5/\xfd\xed\x0e"`
- 即垃圾行文本**已经泄漏到 persona 提取产物的 notes 尾部**（R3 在提取侧的缓解未完全挡住）。这是**删除前就存在**的污染，不是删除造成的；但提示我们：即便不删 DB 行，也应重跑一次 persona 提取以清掉这个尾部。

### 1.3 建议

**决策依据**：
- 数据纯度角度：1,755 行是纯二进制 repr 垃圾，删除零语料损失，应删。
- 验收红线角度：11,608 是明确登记口径，删除会把它改成 9,853，**必须上级签字确认新口径**。
- 风险角度：DELETE 不可逆，建议先备份 + 走隔离表而非直接 DELETE。

**三档方案**：

| 方案 | 动作 | 适用 |
|---|---|---|
| A. 仅识别标记不动（推荐当前） | 不改 DB；在报告里登记 1,755 行 id 清单；下次 persona 重跑时过滤掉 `LIKE "b'%"` 行 | 验收红线未获上级批准变更前 |
| B. 隔离到归档表 | `CREATE TABLE chat_messages_garbage_r4 AS SELECT * FROM chat_messages WHERE <pattern>;` 然后 `DELETE FROM chat_messages WHERE <pattern>`；DB 内可逆 | 上级批准清理但想留后悔药 |
| C. 物理 DELETE + 备份 | 见下方步骤草案 | 上级确认 9,853 为新口径 |

**方案 C 执行步骤草案（仅作记录，本轮不执行）**：

1. 备份：`sqlite3 data/loveai.db ".backup backups/loveai_before_r4_garbage_20261103.db"`，并 `certutil -hashfile backups\loveai_before_r4_garbage_20261103.db SHA256`。
2. 记录删除前快照：`SELECT COUNT(*), SUM(LENGTH(content)) FROM chat_messages WHERE <pattern>`（应为 1,755 与对应字节数）。
3. 在事务内执行：
   ```sql
   BEGIN;
   CREATE TABLE chat_messages_garbage_r4_20261103 AS
     SELECT * FROM chat_messages WHERE <pattern> AND person_id='0d3d74cd';
   DELETE FROM chat_messages WHERE <pattern> AND person_id='0d3d74cd';
   -- 校验：SELECT COUNT(*) 应分别 = 1755（归档表）/ 9853（蛋卷）/ 22734（全表）
   COMMIT;  -- 校验通过后再 COMMIT
   ```
4. `VACUUM;` 收缩 DB 文件。
5. 重跑 persona 提取脚本，重新生成 `persona_extraction_full.json`（新 total_messages=9853）。
6. 更新验收文档红线数字；在 work_logs 留 SHA256 前后对比。

**方案 A 替代做法**：不动 DB，仅在 `persona_analyzer` 查询里追加 `AND content NOT LIKE 'b''%' AND content NOT LIKE 'b"%'` 过滤条件，让提取侧继续工作；1,755 行留在 DB 里不读。

---

## 勘察项 2：workflow JSON 脚本归位

### 2.1 引用清单（`services\loveai_gpt\pipelines\daily_retrain_workflow.json` 全文已读）

| 行号 | 节点 | command |
|---|---|---|
| :26 | step1_crawl | `python "F:\LoveAI_Portable\LoveAI-v2\python\crawl_love_content.py"` |
| :40 | step2_clean | `python "F:\LoveAI_Portable\LoveAI-v2\python\clean_and_append.py"` |
| :54 | step3_train | `"F:\LoveAI_Portable\LoveAI-v2\c\train.exe"` |
| :68 | step4_smoke_log | `Add-Content -Path 'F:\LoveAI_Portable\LoveAI-v2\logs\daily_retrain.log'` |

`active: false`（:127 确认）。R3 已把 `C:\Users\87433` 前缀改为 `F:\LoveAI_Portable\LoveAI-v2`（.bak 文件 `daily_retrain_workflow.json.bak_20261103_r3_paths` 即改前快照）。

### 2.2 实际位置勘察

| 路径 | Test-Path |
|---|---|
| 根级 `python\` 目录 | **不存在** |
| 根级 `c\` 目录 | **不存在** |
| `python\crawl_love_content.py` | ❌ |
| `python\clean_and_append.py` | ❌ |
| `c\train.exe` | ❌ |
| `services\loveai_gpt\python\crawl_love_content.py` | ❌ |
| `services\loveai_gpt\python\clean_and_append.py` | ❌ |
| `services\loveai_gpt\c\train.exe` | ❌ |
| `logs\daily_retrain.log` | ❌（从未生成，证明 workflow 从未跑过） |

**全仓近名搜索（排除 .venv/data/node_modules）** 仅命中：

| 文件 | 大小 | 时间 | 说明 |
|---|---|---|---|
| `services\loveai_gpt\c\train_test.exe` | 113,795 B | 2026-10-24 | 最接近 train.exe 的现存候选 |
| `backups\services_bak_20261028_晚场\loveai_gpt\c\train_test.exe` | 113,795 B | 2026-10-24 | 同上的备份副本 |
| `tools\guide-gen\auto_crawl_love.py` | 1,780 B | 2026-09-27 | 名字相近但用途不同（guide-gen 子模块） |

**可能的现代等价物（未做等价性确认，仅登记）**：
- `scripts\danjuan_incremental_import.py`（≈ crawl 角色）
- `scripts\clean_training_data.py`（≈ clean 角色）
- 根目录 `train_continue.py` / `train_d512_l8.py`（≈ train 角色）

### 2.3 判定

**归类：(b) 脚本不存在（已迁移 / 删除 / 从未落地）**。

证据：
1. `pipelines\README.md` 第 64 行原文：
   > "节点 2/3/4 指向的脚本/可执行文件由其他子代理负责落地，本工作流只把'调度 → 串起来'的骨架搭好。"
2. 即这是**骨架文件**，被引用脚本从未真正落地过；不是"路径引用错"，而是"被引用方根本不存在"。
3. Grep 全仓 `*.py` 搜 `daily_retrain_workflow`：**仅命中 `work_logs\_r3_verify_db.py` 与 `work_logs\_r3_verify_bak_diff.py`**（R3 自检脚本用于校验和），**没有任何生产 Python 代码读取该 JSON**。
4. 结论：该 JSON 是**纯 n8n 导出模板**，改路径对运行时零影响；只在未来某人把它导入 n8n 时才生效。

### 2.4 建议

- **本轮不动**。理由：
  - active=false；
  - 被引用脚本不存在，改路径也无意义（没有可指向的目标）；
  - 无运行时读者，改了也不影响任何现有功能；
  - 冻结区只读。
- 登记待办：等未来真正落地 crawl/clean/train 三个脚本时，再回头统一改 JSON 路径。
- 若届时要用 `services\loveai_gpt\c\train_test.exe` 充当 train 节点，最小 JSON 修改点 = **:54** 一行：
  ```
  "F:\\LoveAI_Portable\\LoveAI-v2\\services\\loveai_gpt\\c\\train_test.exe"
  ```
- step1/step2 的 `python\crawl_love_content.py`、`python\clean_and_append.py` 没有现存等价文件，需要新写或在落地后再登记路径。

---

## 交付要点速查

### 勘察项 1 数字
- 垃圾行 = **1,755**，**100% 集中在蛋卷（0d3d74cd）**。
- 蛋卷口径：**11,608 → 9,853**；全表：**24,489 → 22,734**。
- 0 行含可提取真实对话文本（GLOB 汉字测试）。
- occupation/birthday 提取结论未被污染，但 `persona_extraction_full.json` layer-1 notes 字段已被垃圾尾部污染（预存问题）。
- **删除需上级确认 9,853 新口径**；本轮不动 DB。

### 勘察项 2 路径
- 被引用三脚本（`python\crawl_love_content.py`、`python\clean_and_append.py`、`c\train.exe`）**全部不存在**，根级 `python\`、`c\` 目录也不存在。
- 现存最接近候选：`services\loveai_gpt\c\train_test.exe`（113 KB）。
- JSON `active: false`，无生产 Python 读取，仅 n8n 导出模板。
- 本轮**不改 JSON**，仅登记待办。

### 报告路径
`F:\LoveAI_Portable\LoveAI-v2\work_logs\survey_20261103_r4_garbage_workflow.md`

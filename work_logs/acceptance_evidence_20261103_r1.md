# LoveAI R1 修复验收证据（验证轮，只读）

- 验证时间：2026-11-03（Asia/Shanghai）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- venv Python：`F:\LoveAI_Portable\LoveAI-v2\.venv\Scripts\python.exe`
- 主库：`F:\LoveAI_Portable\LoveAI-v2\data\loveai.db`（全程只读 URI `mode=ro`，无 UPDATE/INSERT；未改任何工程代码；未跑 GUI）

---

## 1. pytest 子集

命令：
```
.venv\Scripts\python.exe -m pytest -k "memory or chat_assist or wechat or deception or compass or preference" -q
```
结果：**`243 passed, 2302 deselected, 5 warnings in 15.45s`** —— 0 failed。
与期望（243 passed / 0 failed）一致；本轮 wechat 窗口红测已转绿，无残留红测。

单独跑：
```
.venv\Scripts\python.exe -m pytest -k "test_weighted_decay_math" -q
```
结果：**`1 passed, 2544 deselected, 1 warning in 19.80s`** —— 绿。

---

## 2. DB 复核（只读 SQL）

### 2.1 chat_messages 总行数
```sql
SELECT COUNT(*) FROM chat_messages;
-- → 24497
```

### 2.2 蛋卷（persons.id='0d3d74cd'）关联消息数
```sql
SELECT direction, COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd' GROUP BY direction;
-- received 4190 / sent 7418  → 合计 11608
```

**基线 11,608 vs F3 报告 11,605 差异已查明**：差 3 条，全部是 content 为空串的行（都在 sent 方向）：
```sql
SELECT id, direction, msg_type, LENGTH(content), content
FROM chat_messages WHERE person_id='0d3d74cd' AND (content IS NULL OR TRIM(content)='');
-- (1078737, 'sent', '30064782072', 0, '')
-- (1078931, 'sent', '30064782072', 0, '')
-- (1078942, 'sent', '30064782072', 0, '')
```
排除空 content 后：
```sql
SELECT direction, COUNT(*) FROM chat_messages
WHERE person_id='0d3d74cd' AND content IS NOT NULL AND TRIM(content)<>'' GROUP BY direction;
-- received 4190 / sent 7415  → 合计 11605
```
结论：F3 的 11,605 = 基线 11,608 减去 3 条空 content 行（received 4,190 不变，sent 7,418→7,415）。两个数字都对，口径不同。

### 2.3 persons 表 occupation/birthday 非空的行
```sql
SELECT id, nickname, occupation, birthday FROM persons
WHERE (occupation IS NOT NULL AND TRIM(occupation)<>'')
   OR (birthday  IS NOT NULL AND TRIM(birthday )<>'');
```
结果（全库仅 2 行）：

| id | nickname | occupation | birthday |
|---|---|---|---|
| `0d3d74cd` | 蛋卷 | `学生（专升本在读）` | `10月（具体日期未提及）` |
| `demo_linwan_001` | 演示·林小晚 | `插画师` | `1999-06-18` |

确认：
- 蛋卷 occupation = **「学生（专升本在读）」** ✓
- 蛋卷 birthday = **「10月（具体日期未提及）」** ✓

### 2.4 「用户/自己/我」行中 birthday=10月5号 是否在库
```sql
SELECT id, nickname, occupation, birthday FROM persons
WHERE nickname LIKE '%用户%' OR nickname LIKE '%自己%' OR nickname LIKE '%我%' ...;
-- 命中的均为 wx_* 系统/联系人占位行，occupation/birthday 全为 NULL
SELECT id, nickname, birthday FROM persons
WHERE birthday LIKE '%10月5%' OR birthday LIKE '%10-5%' OR birthday LIKE '%10/5%' OR birthday LIKE '%10.5%';
-- → 0 行
```
结论：**真实库中没有任何 birthday=10月5号 的行。** 「10月5号」只出现在 `fix_20261103_r1_gui_import.md` 的导入测试样例（测试对象 `verify_r1_person`）里，该测试对象与副本 DB 已在当轮清理删除（主库 `verify_r1_person` 查询为 None）。0200 md 中提到的「用户 birthday: 10月5号」是聊天证据推断值，并未写回 persons 表（persons 表无独立「用户自己」档案行）。

---

## 3. 好感度桥接验证

脚本：`work_logs\_verify_affection_r1.py`（沿用 0125 桥接口径：active_person_id=蛋卷 → `get_game_system()` 单例自动 `load_from_db()`，先 `reset_game_system()` 强制重载）。

输出：
```
DB settings.active_person_id = 0d3d74cd
DB current_affection.total_score = 62.1
DB scores_json intimacy = 88.72  trust = 67.96

=== game_system 单例 load_from_db 后 ===
person_id : 0d3d74cd
affinity  : 62.1
intimacy  : 88.72
trust     : 67.96
stage     : close ( 亲密 )
dialogue_context:
当前关系阶段：亲密
好感度：62.1/100
亲密度：88.72/100

VERDICT: PASS
```
结论：非 stranger/0；**affinity=62.1（≈62.1）**；stage=close（亲密）。桥接有效，PASS。

---

## 4. SHA256 记录完整性

方法：`Get-FileHash -Algorithm SHA256` 对当前文件与各 `.bak` 实算，与 fix md 记录值逐项比对。

### 4.1 R1 四份 fix md 前后 SHA256 核对（全部一致 ✓）

| fix md | 文件 | 记录改后 / 实算当前 | 记录改前(.bak) / 实算.bak | 结果 |
|---|---|---|---|---|
| r1_startup_probe | `app\application.py` | `6CE22F7D…01F2DF2` / `6CE22F7D…01F2DF2` | `112B8A0F…6E4E09E` / `.bak_20261103_r1_probe`=`112B8A0F…6E4E09E` | ✓ 一致 |
| r1_gui_import | `app\widgets\settings_dialog.py` | `530F3D4C…50820A3` / `530F3D4C…50820A3` | `3799EE49…83217C78` / `.bak_20261103_r1_import`=`3799EE49…83217C78` | ✓ 一致 |
| r1_occupation_extract | `services\chat_importer.py` | `4ACE1B00…A0A606DA` / `4ACE1B00…A0A606DA` | `747C9A05…6136CCB0` / `.bak_20261103_r1_occupation`=`747C9A05…6136CCB0` | ✓ 一致 |
| r1_wechat_test | `tests\test_p0_wechat_window_check.py` | `E665320F…A7C316BCE` / `E665320F…A7C316BCE` | `8A0081AF…40F77101A` / `.bak_20261103_r1_wechat_test`=`8A0081AF…40F77101A` | ✓ 一致 |

四份 fix md 记录的「改后 = 当前实算」「改前 = .bak 实算」均完全吻合，无篡改、无漂移。

### 4.2 SHA256 补录（已追加进 `fix_20261103_0200_smart_birthday_extract.md` 末尾）

原记录只写备份名、缺 SHA256。实算补录：

| 文件路径 | SHA256 |
|---|---|
| `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_smart_extract` | `45CF8E11238E8EB554B8C77119C71B506F6835A8FA7BF61120A2A0D975880E8E` |
| `F:\LoveAI_Portable\LoveAI-v2\app\application.py.bak_20261103_retention_cfg` | `4E78757406DEC31F06C6E324BC013F9CA65E518D1BF338004FA568AFE93FA4F5` |

补录原因：原 fix 记录缺失这两个 .bak 的 SHA256，无法校验备份完整性。
文件名注记：任务/原记录写的是 `.bak_20261103_retention_default`，磁盘实存文件为 `.bak_20261103_retention_cfg`（按实存文件补算）。

---

## 5. 临时脚本清单（均在 work_logs\，可复跑）
- `_verify_db_r1.py` — chat_messages / 蛋卷计数 / 空 content 差异
- `_verify_persons_r1.py` — persons occupation/birthday 全量
- `_verify_affection_state.py` — settings.active_person_id / current_affection 快照
- `_verify_affection_r1.py` — game_system 单例 load_from_db 桥接验证

## 总结
- pytest：243 passed / 0 failed；weighted_decay 1 passed。
- DB：chat_messages 24,497；蛋卷 11,608（空 content 3 条 → 非空 11,605，与 F3 口径一致）；蛋卷 occupation/birthday 正确；库中无 birthday=10月5号 行。
- 好感度桥接：affinity=62.1 / intimacy=88.72 / trust=67.96 / stage=close(亲密)，PASS。
- SHA256：R1 四份 md 前后记录全部与实算一致；0200 两份 .bak 已补录并追加。

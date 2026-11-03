# R7 画像/导入域补全工作日志（2026-11-03）

工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv：`.venv\Scripts\python.exe`。
改动文件：`services/chat_importer.py`、`app/widgets/settings_dialog.py`（均 `.bak_20261103_r7_persona`）。
冻结区未碰；未跑全量 pytest；临时库干跑不碰真库。

---

## 1. 画像字段非空率普查（persons 全表 323 行）

| 字段 | 全表 323 | 有消息对象 85 | 说明 |
|---|---|---|---|
| gender | 4 (1.2%) | 1 (仅蛋卷=female) | |
| birthday | 2 (0.6%) | 1 (蛋卷) | |
| occupation | 2 (0.6%) | 1 (蛋卷) | |
| soul_path | 2 (0.6%) | 1 (蛋卷=persons\0d3d74cd\SOUL.md) | digital_twin 生成，独立流程 |
| portrait_path | 0 (0%) | 0 | portrait_service 手动设照片，非聊天提取 |
| user_perspective_gender | 0 (0%) | 0 | 从未写过（本次补） |
| personality_path | 1 (0.3%) | 1 (蛋卷) | digital_twin 生成 |
| user_birthday | 1 (0.3%) | 1 (蛋卷) | |

**真实对象 vs stub**：
- 有 chat_messages 的 85 个中，仅 **0d3d74cd（蛋卷，11608 条）** 是真实画像对象。
- 其余 84 个 `wx_wxid_*` / `wx_*` 是微信通讯录导入联系人（消息数 1~500，字段全空）；
  其中 `wx_notifymessage`、`wx_weixin`、`wx_mcdonalds888`、`wx_nimapi766492069`、
  `wx_qqwanggou001`、`wx_mmo9cq80...@weclaw` 为系统/机器人 stub，**登记说明不补**。
- stub 行不补写（无真实对话证据，硬提取会误报）。

---

## 2. 导入后自动画像链路端到端验证（未断，已补性别写回）

链路（已存在，本次验证打通）：
`settings_dialog._import_from_file` → `ChatImporter.import_file` →
`_run_post_import_persona` →
  ① `build_persona_6layer`（最新200条，R6 已修）
  ② `extract_family_context`
  ③ `_extract_occupation_birthday`（occupation/birthday/user_birthday）
  ④ **R7 新增** `_infer_gender`（gender / user_perspective_gender）
→ 写 `data/persons/<id>/persona_extraction.json` + `UPDATE persons`（仅空字段写，幂等）。

**E2E 干跑证据**（临时库，造合成对象：received=女性口吻，sent=男性口吻）：
```
gender_written = female
user_perspective_gender_written = male
DB row = {'gender':'female','user_perspective_gender':'male', occupation:None,...}
R7 E2E OK
二次跑 gender_written = None（幂等，不重复写）
```

---

## 3. EP3c：结果框补展示 user_birthday（+性别）

`settings_dialog._on_text_import_done` 原只展示 occupation/birthday；
补：`你的生日`（user_birthday）、`对方性别`、`你的性别`。

---

## 4. 需求 24.1.27 对象性别自动识别 → 写回

`chat_importer.py` 新增模块级 `_infer_gender(texts)`（保守：女性词/男性词各计，≥2 且压过对方才判定，否则 None 不写库）。
`_run_post_import_persona` 新增：
- 收集 `sent_texts`（用户本人发言）；
- `received_texts` → `persons.gender`（对方性别）；
- `sent_texts` → `persons.user_perspective_gender`（用户分析视角性别）；
- 均仅当原字段为空才 UPDATE。

**单元证据**：
```
female-heavy -> female ; male-heavy -> male ; neutral -> None
```

---

## 5. 需求 24.1.21 用户人设数字分身（"如果是我会怎么说"）

勘察结论：**已存在，无需补**。
- `services/persona_simulator.py:simulate_self`（line ~409）模拟"用户本人"说话；
- `services/batch7_group1.py:dual_twin_simulate` 返回 `{"user_ask": "如果是我会怎么说"}`；
- `digital_twin.py` 以 SOUL.md + personality.json 驱动对方思维模拟。
本次未改动（无断点）。

---

## 备份与 SHA256

| 文件 | 改前 | 改后 | 备份 |
|---|---|---|---|
| services\chat_importer.py | F8B017B7…1F6901 | 18FBBD1A…3744C | .bak_20261103_r7_persona |
| app\widgets\settings_dialog.py | B461EB4B…67781C | 9BD7AA06…59BBA | .bak_20261103_r7_persona |

- py_compile 两文件 exit=0。
- 蛋卷三字段复核：occupation=`学生（专升本在读）`、birthday=`10月（具体日期未提及）`、
  user_birthday=`10月5号`、gender=`female`（未被本次改动影响）。
- persona_extraction_full.json 未重跑（蛋卷字段已非空，幂等不重复写）。

## 约束遵守
- 只改 chat_importer.py + settings_dialog.py；聊天行不动；冻结区未碰。
- 性别写回仅空字段 UPDATE（幂等）；stub 行不补。
- 未跑全量 pytest；相关单测（_infer_gender、E2E 干跑）跑绿。

# R7 修复：nontext_annotations 孤儿（D-P1）+ affection_snapshots 键形状统一（D-P2）

- 日期：2026-11-03
- 范围：仅 `data/loveai.db` 的 `nontext_annotations`（DELETE 孤儿）与 `affection_snapshots.scores_json`（补 health 键）。聊天行/蛋卷红线零改动。

## 一、成因勘察

### D-P1 nontext_annotations 孤儿
- 表结构：`(id, chat_message_id, media_type, parse_status, label, text_content, category, emotion_hint, emotion_score, confidence, source, media_path, created_at)`，**无声明 FK**。
- 现状：总 1661 行，孤儿 1581 行（95%）。
- 关键证据：当前 `chat_messages.id` 范围 = **20905 ~ 1089422**；nontext_annotations.chat_message_id 范围 = 9799 ~ 21383。
  - 有效行（80 条）chat_message_id ≈ 20919+，落在新 chat_messages 内；
  - 孤儿（1581 条）chat_message_id 全在 **9799 ~ 20904**，指向旧 chat_messages（id<20905）——这些旧聊天行已在重导入/重建时被删除（chat_messages 现从 20905 起）。
  - 全部 created_at=2026-10-13（批量导入时间戳）。
- 结论：**重导入残留**（旧聊天 purge 后，annotations 悬空）。无映射表可把 9799 重指向 20919，无法修复引用 → 处置为 DELETE 孤儿。

### D-P2 affection_snapshots 键形状
- 表结构：`(id, person_id, date, scores_json, total_score, created_at)`，键形状存于 scores_json。
- 15 行：14 行（id=15~28，demo_linwan_001，2026-09-27~10-10）为 **18 键无 health**；1 行（id=29，person_id=0d3d74cd=蛋卷，2026-11-03，total=73.9）已为 **19 键，health=50.0**。
- 新形状 = 旧 18 键末尾追加 `health`。旧行无原始 health 依据值 → 按任务补中性 **50.0**（对齐 id=29）。不改 total_score；蛋卷行不碰。

## 二、备份与校验和

- 备份：`data/loveai.db.bak_20261103_r7_nontext`
- DB 改前 SHA256：`CA3BC3D7C3F8B161A95D32AFC1105FA28FC304DE3D97C606176C2B6D632B4917`（= R6 改后）
- 备份 SHA256：`CA3BC3D7C3F8B161A95D32AFC1105FA28FC304DE3D97C606176C2B6D632B4917`（与改前一致）

## 三、迁移（work_logs/_r7_migrate.py，BEGIN…COMMIT，异常 ROLLBACK）

```sql
-- D-P1：删孤儿
DELETE FROM nontext_annotations
WHERE chat_message_id NOT IN (SELECT id FROM chat_messages);

-- D-P2：14 个旧行 scores_json 追加 "health":50.0（python 解析后回写）
-- 仅处理 "health" not in keys 的行；id=29 已有 health，跳过
```

执行结果：
- D-P1：`before=1661 deleted=1581 after=80 remain_orphan=0`
- D-P2：补 health 到 id=[15..28]（n=14）

## 四、验证证据

```
D-P1 nontext_annotations: total=80, orphan=0, null_ref=0
D-P2 affection_snapshots: total rows=15, non-19key rows=[]
   蛋卷 id=29 pid=0d3d74cd total=73.9（不变） health=50.0 nkeys=19
chat_messages: 24489（红线未破）
PRAGMA integrity_check: ok
```

- DB 改后 SHA256：`44414FF5D17675A5A25BBEA0EEB444BE42D75C2D3DCC5F58D155E79D221D3038`

## 五、约束遵守

- 只动 nontext_annotations（删孤儿）与 affection_snapshots.scores_json（补 health）；chat_messages 24489 行前后一致，蛋卷 total=73.9 不变。
- 短事务 + busy_timeout=5000，异常即 ROLLBACK。

# R7-G7f-1：生产库好感度 recalc（蛋卷 67.8→67.9）执行记录

- 日期：2026-11-03
- 工程：`F:\LoveAI_Portable\LoveAI-v2`；生产库 `data\loveai.db`
- 背景：G7e 副本 recalc 蛋卷 67.9 vs 生产存储 67.8（+0.1，唯一来源=拍板①全留 nontext/文本分母去稀释）。用户授权统一生产口径，"不用拍板直接干"。
- 方法：复用 G7b 同款 `AffectionEngine.recalculate_from_history(pid)`，busy_timeout=5000 短事务。

---

## 1. 备份与 SHA256

| 项 | 值 |
|---|---|
| 改前快照文件 | `data\loveai.db.bak_20261103_g7f_recalc` |
| 改前 SHA256（=备份源） | `E88B52C74276E3F09146C2E6372501463DA4726FD4E235377B05C62AC1DBE23E` |
| 改后 SHA256 | `A7AD64B7138AE78C2BD9C531CCBB2856F7663F51432CE2B3691BD9DAACFBD03A` |
| DB size | 11,759,616 B（改前后一致） |

---

## 2. recalc 结果（蛋卷 + 全 28 person）

蛋卷 person_id=`0d3d74cd`：**67.8 → 67.9（stage 6）**。

全 28 person Δ 均在 ±0.6 内，无暴涨暴跌（节选）：
```
0d3d74cd(蛋卷)  67.8 -> 67.9  stage6
wx_wxid_3quve2xkw54u22 62.6 -> 63.2  stage6  (最大 +0.6)
wx_wxid_6bmv0d6wv4o721 62.0 -> 62.2  stage6
wx_wangtingting474921  56.6 -> 57.1  stage5
其余 23 person Δ <= 0.2（多为 0）
```

---

## 3. 只读验证证据（mode=ro / 执行后）

| 检查项 | 改前 | 改后 | 红线 |
|---|---|---|---|
| chat_messages 总数 | 24,489 | **24,489** | 不动 ✓ |
| 蛋卷 chat | 11,608 | **11,608** | 不动 ✓ |
| nontext_annotations | 139 | **139** | 不动 ✓ |
| current_affection 行数 | 28 | **28** | — |
| loyalty 行数 | 28 | **28** | 对齐 ✓ |
| integrity_check | ok | **ok** | ✓ |
| 蛋卷 total_score | 67.8 | **67.9** | 目标 ✓ |
| recalc 审计行（affection_events event_type='recalc'） | — | **57** | 追加 ✓ |

SQL 证据：
```sql
SELECT total_score FROM current_affection WHERE person_id='0d3d74cd';  -- 67.9
SELECT COUNT(*) FROM chat_messages;                                   -- 24489
SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd';        -- 11608
PRAGMA integrity_check;                                               -- ok
```

---

## 4. 可回滚确认

快照备份已存在：`data\loveai.db.bak_20261103_g7f_recalc`。
回滚命令（如需还原改前 67.8 状态）：
```powershell
Copy-Item F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_g7f_recalc `
          F:\LoveAI_Portable\LoveAI-v2\data\loveai.db -Force
```

---

## 5. 影响面

- 只写 current_affection（total_score/scores_json）+ affection_events recalc 审计行；chat_messages / nontext_annotations / loyalty 零改动。
- 已同步更新 `work_logs\survey_20261103_g7e_recalc_diff.md` 第 5 节"G7f-1 生产 recalc 已执行"。

**交付：生产库蛋卷锁定 67.9，红线零变动，备份可回滚。**

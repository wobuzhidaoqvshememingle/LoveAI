# P0-1: 恢复蛋卷全量聊天记录

**时间**: 2026-11-03 01:14
**优先级**: P0-1（数据层）
**状态**: ✅ 完成

## 问题
- retention 按 500 条/人 + 180 天真删了蛋卷的聊天记录
- 当前 DB 蛋卷只剩 500 条（id 范围 20905~21404，时间 2026-10-05~2026-10-13）
- 备份 `loveai.db.bak_20261102_before_groupchat_purge` 里蛋卷有 11,608 条（时间 2026-01-07~2026-10-13）

## 操作
1. **停 LoveAI GUI**（PID 23740、24676 = `python main.py`）释放 DB 锁
2. **备份当前 DB**：`loveai.db.bak_nightmaintain_20261103_011418`
   - SHA256: `E3C406B39F03A05F7BA6F4CEDF57BC9CA49BE58426A0DFFA5E91150E1DCF0E46`
   - 大小: 5,480,448 bytes
3. **WAL checkpoint**（把 WAL 合并到主 db）
4. **恢复脚本** `_nightmaintain_restore.py`：
   - 从备份查出蛋卷 11,608 条
   - 按 wechat_msg_id 去重，当前 DB 已有 500 条
   - 插入缺失的 11,108 条（id 让 SQLite 自增分配）
5. **验证**：
   - 恢复后蛋卷消息数: **11,608**（= 备份里的数量）
   - 时间范围: 2026-01-07 06:43:02 ~ 2026-10-13 15:34:43（全量）
   - chat_messages 总行数: 13,389 → 24,497
   - 恢复后 DB SHA256: `dd8f9ea1f3002378571de84871093046e319eddf5262c3a32518b52fdd821ea8`
   - 大小: 10,825,728 bytes

## 备份文件
- 恢复前: `data/loveai.db.bak_nightmaintain_20261103_011418` (5.4MB)
- 恢复源: `data/loveai.db.bak_20261102_before_groupchat_purge` (272MB)

## 未碰
- 其他 person 的消息（保留现状）
- persons 表 / current_affection 表（不动）
- 群聊消息（@chatroom，保留现状）

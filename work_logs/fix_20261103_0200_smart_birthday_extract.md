# Fix: 聪明版生日提取器 + retention 根因修复

**时间**: 2026-11-03 02:00
**问题**: 用户反馈"生日信息明明在聊天里，提取器却说没有"

## 改了什么

### 1. services/chat_importer.py — 聪明版生日提取器
- 备份: `.bak_20261103_smart_extract`
- 新增 `_extract_birthday_smart()` 函数：
  - 收集所有生日相关消息（生日快乐/生日礼物/这个月生日/X号过生日/明天我生日）
  - 区分说话人：received=蛋卷说的，sent=用户说的
  - 区分是谁的生日：说"我生日"=自己的生日，说"你生日"=对方的生日
  - 相对时间推断："我这个月生日" + 聊天日期 → 推断月份
  - 事件关联："生日快乐"独立短句 → 那天就是生日
  - 交叉验证：多条信号指向同一个日期 → 高置信度
- 旧 `_extract_occupation_birthday()` 加 `all_messages` 参数，兼容旧调用

### 2. app/application.py — retention 默认值修复（根因！）
- 备份: `.bak_20261103_retention_default`
- `chat_retention.enabled` 默认值从 `True` 改成 `False`
- `keep_per_person` 默认从 500 改成 0（不限制）
- `max_age_days` 默认从 180 改成 0（不限制）
- **根因**: 之前靠改 config 文件关 retention，但 GUI 退出时写回配置会覆盖手动修改，导致每次重启 retention 又开了。改成代码默认关闭，不靠配置文件。

## 提取结果（蛋卷 11,608 条消息）
- **蛋卷 birthday**: 10月（具体日期未提及）
  - 证据: [2026-10-07 21:15:14] 蛋卷说: "我这个月生日"
- **用户 birthday**: 10月5号
  - 证据: [2026-10-05 00:00:03] 蛋卷说: "生日快乐"
- **occupation**: None（4,190 条蛋卷原话里没有具体职业陈述）

## 验证
- DB 消息数: 11,608（retention 不会再删了）
- GUI 重启后日志: "[chat_retention] 已被 config 关闭"
- persons 表 birthday 字段: "10月（具体日期未提及）"

## SHA256 补录（2026-11-03 R1 验证轮）

原记录仅写了备份文件名，未附 SHA256。R1 验证轮用 `Get-FileHash -Algorithm SHA256` 实算补录如下：

| 文件路径 | SHA256（实算） |
|---|---|
| `F:\LoveAI_Portable\LoveAI-v2\services\chat_importer.py.bak_20261103_smart_extract` | `45CF8E11238E8EB554B8C77119C71B506F6835A8FA7BF61120A2A0D975880E8E` |
| `F:\LoveAI_Portable\LoveAI-v2\app\application.py.bak_20261103_retention_cfg` | `4E78757406DEC31F06C6E324BC013F9CA65E518D1BF338004FA568AFE93FA4F5` |

补录原因：原始 fix 记录缺失这两个 .bak 的 SHA256，无法校验备份完整性；R1 验证轮补算。

注：原记录写的备份名是 `.bak_20261103_retention_default`，磁盘上实际存在的文件是 `.bak_20261103_retention_cfg`（文件名差异，已按实存文件补算）。

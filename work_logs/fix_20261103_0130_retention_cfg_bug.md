# P0-1 补：retention config 读取 bug 修复

**时间**: 2026-11-03 01:30
**优先级**: P0（数据安全）
**状态**: ✅ 完成

## 问题
P0-1 恢复蛋卷聊天记录后，LoveAI main.py 自动启动（1:23:03），30 秒后 retention 跑了一次，把刚恢复的 11,608 条又删回 500 条。

根因：`app/application.py:222` 用 `cfg.get("chat_retention.enabled", True)` 读 config，但 config.json 是嵌套格式 `chat_retention: {enabled: false}`。普通 dict 的 `get("chat_retention.enabled")` 找不到这个点号 key，**fallback 到默认值 True**，retention 被启用。

## 修复
- 文件：`app/application.py`（L215-L235）
- 备份：`app/application.py.bak_20261103_retention_cfg`
- 改前 SHA256: `4E78757406DEC31F06C6E324BC013F9CA65E518D1BF338004FA568AFE93FA4F5`
- 改法：加 `_get_cfg()` 辅助函数，先试嵌套 dict 路径（`cfg["chat_retention"]["enabled"]`），再试扁平点号 key
- 验证：模拟读取，`enabled=False, keep_per_person=0, max_age_days=0` ✅

## 影响
- 以后 main.py 启动时，retention 会正确读到 `enabled=false`，不再自动删聊天记录
- 这是 P0-1 恢复数据被回滚的根因

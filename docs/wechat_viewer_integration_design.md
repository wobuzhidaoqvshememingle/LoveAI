# 微信解密数据库查看器整合方案（LoveAI · 通宵活12）

> 目标：把已解密的微信数据库做成 LoveAI 自用查看器——统一数据库（训练/推理/画像共用）、可视化浏览、可导出、不依赖微信原始格式。
> 现状基线：
> - 解密产物：`C:\Users\87433\Doubao\chats\2026-10-11\new-chat-2\_wx_decrypted\`（message_*.db 等，微信原始格式）
> - 规范化库：`_danjuan_chat.db`（danjuan_msgs 表：local_id/create_time/real_sender_id/source/local_type/content/db，10-13 提取）
> - 脚本资产：`_decrypt_all.py`/`_decrypt_key.py`/`_extract_danjuan2.py`（可复用）
> - 文档：`docs\微信密钥接入方法总表.md`、`微信密钥获取-DLL控制器法-移植说明书.md`、`微信版本适配与已知限制.md`

---

## 1. 总体架构

```
微信安装目录（加密 db）
   │  _decrypt_all.py（已有，复用）
   ▼
_wx_decrypted/（解密后原始库，微信格式）
   │  提取脚本（_extract_danjuan2.py 升级版）
   ▼
data/wechat/loveai_chat_viewer.db   ← 统一中间库（与微信格式解耦）
   │   ├─ contacts（联系人 wxid/备注/昵称）
   │   ├─ sessions（会话元信息）
   │   └─ messages（会话内消息，含 sender 归一）
   ▼
查看器（自用工具，两条路）
   ├─ V1 静态快照：gen_viewer.py → 单个离线 HTML（可搜索/按会话/导出）
   └─ V2 动态 Web：viewer_server.py（http.server + JSON API + 单页前端）
   ▼
LoveAI 集成
   ├─ 训练数据：export_train.py → JSONL（用户:…/蛋卷:…，对齐 all_training 格式）
   ├─ 推理上下文：export_context.py → 最近 N 条（供视觉采集/蛋卷回复使用）
   └─ 画像：export_profile.py → honcho on_event 原料（吵架/表白等事件识别）
```

## 2. 统一中间库设计（loveai_chat_viewer.db）

三张表，字段与微信原始格式完全解耦：

```sql
CREATE TABLE contacts (
    wxid TEXT PRIMARY KEY,        -- 原始 wxid
    remark TEXT,                  -- 备注名（优先展示）
    nickname TEXT,
    alias TEXT,
    updated_at INTEGER
);
CREATE TABLE sessions (
    session_id TEXT PRIMARY KEY,  -- 会话 id（对话对象 wxid 或群 id）
    display_name TEXT,
    msg_count INTEGER,
    first_ts INTEGER, last_ts INTEGER
);
CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,              -- 归属会话
    ts INTEGER,                   -- 秒或毫秒（统一转秒，负数=未知）
    direction TEXT,               -- 'in'|'out'（对"蛋卷"账号视角）
    sender TEXT,                  -- 发送方 wxid（蛋卷自己=本人）
    content TEXT,
    content_type TEXT,            -- text/image/voice/...（local_type 归一）
    src_db TEXT                   -- 来源库（溯源）
);
CREATE INDEX idx_msgs_session ON messages(session_id, ts);
```

**归一规则**（解决微信原始格式差异）：
- 时间单位：create_time > 1e11 视为毫秒 → 转秒；小值直接为秒。
- 发送方向：source 字段 0/1（或 real_sender_id vs 本人 wxid）→ in/out。
- 内容：message_content 为 blob 时按 text 解码（现有提取已验证），图片/语音存 `[图片]`/`[语音]` 占位 + 原始字段保留。
- 群消息：sender 为群内成员 wxid，session_id 为群 id（微信群里 real_sender 不同）。
- 去重：同一 (session_id, ts, direction, content) 视为重复行丢弃（防多库交叉重复）。

## 3. 查看器 V1：静态离线 HTML（gen_viewer.py）

- 输入：loveai_chat_viewer.db
- 输出：`data\wechat\viewer_snapshot_<日期>.html`（单个文件，可双击离线打开）
- 功能：
  - 左侧联系人/会话列表（按 last_ts 排序，含消息数）
  - 右侧聊天视图：气泡式，本人消息靠右，对方靠左，时间戳显示
  - 顶部搜索框：跨会话全文搜索（JS 端过滤，数据量 <10 万条时可行）
  - 导出按钮：当前会话导出 .md / 全量导出 .jsonl
- 实现：gen_viewer.py 读 db → 生成含内嵌数据的单页 HTML（纯 JS 渲染，无外部依赖）
- **适用场景**：日常翻看、给明早 AI 快速核对聊天内容

## 4. 查看器 V2：动态 Web（viewer_server.py）

- `python viewer_server.py --port 8901` → 浏览器打开 `http://127.0.0.1:8901`
- 后端：标准库 http.server + sqlite3（无第三方依赖）；JSON API：
  - `GET /api/sessions?q=关键词` → 会话列表（搜索）
  - `GET /api/messages?session=xx&offset=&limit=` → 分页消息
  - `GET /api/export?session=xx&format=md|jsonl` → 导出
  - `GET /api/stats` → 总量统计
- 前端：单页 HTML（搜索框 + 会话列 + 消息区 + 导出按钮）
- **适用场景**：大数据量、按需翻页、导出训练集

## 5. 导出通道（与 LoveAI 对齐）

| 导出 | 命令 | 格式 | 用途 |
|---|---|---|---|
| 训练集 | `export_train.py --min-len 20 --exclude 群名` | JSONL：`{"text":"用户: …\n蛋卷: …"}` | 喂 merge_dedup → all_training_cleaned.jsonl |
| 阅读快照 | V1 HTML / md | 人类可读 | 自用查看 |
| 上下文 | `export_context.py --session xx --n 30` | `用户: …\n蛋卷: …` | 推理/视觉采集 prompt |
| 画像事件 | `export_profile.py` | honcho on_event 调用序列 | 吵架/表白等 → landmines/mood |

## 6. 增量更新与密钥管理

- **密钥有效期**（见 `微信版本适配与已知限制.md`）：微信 4.0 密钥需在每次登录后重取；`_decrypt_key.py` 已能取 key。
- **增量流程**（每次登录后执行一次，建议做成 `update_wechat_data.bat`）：
  1. 取新密钥 → 解密增量 db（_decrypt_all.py）
  2. 提取 → upsert 进 loveai_chat_viewer.db（按 src_db+ts 去重，只插新增行）
  3. 重新生成 V1 快照（可选，量小时才全量）
- **失败兜底**：密钥取不到时不动旧库，写 `data\wechat\update_log.txt` 留痕；绝不删旧数据。

## 7. 风险与边界

| 风险 | 缓解 |
|---|---|
| 微信 db 格式随版本变化 | 提取层只依赖列名探测（现有脚本已用 PRAGMA 动态取列）+ 多库交叉验证 |
| 大库性能（message_2.db 195MB） | 中间库只提取文本类消息；全文搜索用 SQLite FTS5（可选）；V1 快照限制 10 万条/10MB |
| 密钥失效 | 增量更新前置密钥有效性检查；失败不覆盖旧库 |
| 隐私红线 | 本工具只读用户自己的微信数据、本地运行、不联网；导出仅供 LoveAI 本地训练/推理使用 |
| 与活6 视觉方案的关系 | 视觉方案只做"写"（回复发送）+ 实时"读"兜底；查看器/解密库做"读"主通道（存量+增量），两者互补不冲突 |

## 8. 落地顺序

1. `scripts/wechat/viewer_db_build.py`：把 `_danjuan_chat.db`（或重跑提取）归一进 loveai_chat_viewer.db（1 小时）
2. `scripts/wechat/gen_viewer.py`：V1 静态快照 HTML（0.5-1 小时）
3. `scripts/wechat/viewer_server.py`：V2 动态 Web（1 小时）
4. `scripts/wechat/export_train.py`：训练集导出 + merge_dedup 入清洗链（0.5 小时）
5. `update_wechat_data.bat`：增量更新一键（0.5 小时）

## 留痕
- 本活只出设计文档，未改代码
- 复用资产清单：_decrypt_all.py/_decrypt_key.py/_extract_danjuan2.py/_danjuan_chat.db/docs 微信密钥三文档
- 与训练链对齐：导出格式与 all_training_cleaned.jsonl 兼容（{"text": "用户:…\n蛋卷:…"}）

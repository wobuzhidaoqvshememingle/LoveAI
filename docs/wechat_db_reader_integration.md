# 微信解密数据库查看器整合方案（LoveAI · 通宵活12）

> 来源：成熟的微信聊天记录查看器（自动扫描密钥 → 解密本地数据库 → 直接读真实聊天文本）。
> 对 LoveAI 的价值：这是聊天采集的**主方案**——真实文本 vs 纯视觉 OCR（活6）准确得多，比远程桌面直接（不需要 RDP）。
> 本方案覆盖：密钥扫描 / 解密 / 消息解析三个环节的 LoveAI 落地 + 与活6 纯视觉方案的主备关系 + 读写分离（本工具只读，写走活6 消息投递）。

---

## 1. 三环节落地方案（验收核心）

### 1.1 密钥扫描（怎么复用）
- **已有资产**：`docs\微信密钥获取-DLL控制器法-移植说明书.md`（DLL 控制器法，10-18 已验证可移植）；`docs\微信密钥接入方法总表.md`（方法总表）；`_decrypt_key.py`（10-13 取 key 实测成功）。
- **LoveAI 落地**：
  1. 登录后触发密钥获取：微信 4.0 密钥随登录会话变化（见 `微信版本适配与已知限制.md`），**每次登录重新取**。
  2. 密钥存储：`data\wechat\wx_key.txt`（本地私有，权限仅当前用户）。
  3. 取不到密钥 → 写 `data\wechat\update_log.txt` 留痕，**不覆盖旧库**（增量更新红线）。
  4. 密钥校验：取到后先解一条消息验证文本可读，失败则判密钥无效重取。

### 1.2 解密数据库（怎么落）
- **已有资产**：`_decrypt_all.py` / `_decrypt_db.py`（10-13 全库解密成功，产物 `C:\Users\87433\Doubao\chats\2026-10-11\new-chat-2\_wx_decrypted\` 含 message/contact/session 等库）。
- **LoveAI 落地**：
  1. 解密产物规整到统一中间库 `data\wechat\loveai_chat_viewer.db`（contacts / sessions / messages 三表，与微信原始格式解耦——字段归一规则见 `docs\wechat_viewer_integration_design.md` §2）。
  2. 增量策略：只解密新增/变更的库（按文件时间戳），upsert 去重（src_db+ts+direction+content 四元组判重）。
  3. 大库性能：message_2.db 195MB → 中间库只保留文本类消息 + FTS5 全文索引（可选）。

### 1.3 消息解析（怎么送进模型）
- **已有资产**：`_extract_danjuan2.py`（10-13 已实现：跨库查 Name2Id、动态列探测、create_time 单位判断、local_type 归一），产物 `_danjuan_chat.db`（danjuan_msgs 表，11,608 条）。
- **LoveAI 落地**（按用途分三条通道）：
  1. **训练通道**：`export_train.py` → JSONL `{"text":"用户: …\n蛋卷: …"}`，对齐 `all_training_cleaned.jsonl` 格式，过 merge_dedup 进训练链。
  2. **推理通道**：`export_context.py --session xx --n 30` → `用户: …\n蛋卷: …` 上下文，供 LoveAI 恋爱专精模型回复用。
  3. **画像通道**：`export_profile.py` → 吵架/表白/已读不回等事件识别 → `honcho.on_event()` 更新画像/雷区。
- 群聊：session_id=群 id，sender=群成员 wxid（Name2Id 映射到备注名）；图片/语音存 `[图片]`/`[语音]` 占位。

## 2. 与活6（纯视觉方案）的关系：主备分工

| 维度 | 解密数据库（活12，主） | 纯视觉（活6，备） |
|---|---|---|
| 读消息 | ✅ 真实文本，毫秒级，全量历史 | ❌ OCR 0.8s/轮，仅当前屏幕，有误识别 |
| 实时性 | 依赖登录后增量解密（分钟级延迟） | 红点 2s 轮询（秒级） |
| 可靠性 | 密钥/版本变化时会失效 | 只要窗口在就能跑 |
| 职责 | **只读**（存量+增量历史） | **读兜底 + 写通道** |
| 关系 | 主方案 | 备用 + 承担"写" |

**分工结论**：
- 日常回复的上下文、训练数据、画像 → 解密库（真实文本）。
- 视觉方案只做两件事：①解密库暂时失效时的读兜底；②**回复发送**（WM_PASTE+Enter，活6 §2.6）。
- 即：**读主解、写走视觉**，两者互补，不冲突。

## 3. 读写分离与红线

- 本工具/解密链路**只读**微信 db，不写不 Hook 不注入（与 LoveAI「微信零触碰」红线一致）。
- "写"（自动回复）一律走活6 的 Windows 消息投递（WM_PASTE + Enter + OCR 回读校验），三态模式（monitor/shadow/live）由 config 控制。
- 数据仅本地使用（训练/推理/画像），不联网上传。

## 4. 落地顺序

1. `scripts\wechat\viewer_db_build.py`：解密产物 → loveai_chat_viewer.db（归一三表，1h）
2. `scripts\wechat\export_train.py`：训练集导出（对齐 all_training 格式，0.5h）
3. `scripts\wechat\viewer_server.py`：动态查看器（http.server + JSON API，1h）
4. `scripts\wechat\gen_viewer.py`：静态离线 HTML 快照（0.5h）
5. `update_wechat_data.bat`：密钥重取 → 增量解密 → upsert 一键（0.5h）
6. 画像通道 export_profile（0.5h）

## 5. 风险与边界

| 风险 | 缓解 |
|---|---|
| 微信 db 格式版本变化 | 动态列探测（已有）+ 多库交叉验证 + 失败留痕不覆盖 |
| 密钥时效 | 登录后重取 + 解密前校验 + 更新日志 |
| 与活6 职责混淆 | 本文 §2 分工表 + 事件总线解耦（读/写各自事件） |
| 隐私 | 本地私有、用户自己的数据、仅喂本地模型 |

## 留痕
- 复用资产：_decrypt_all.py / _decrypt_key.py / _extract_danjuan2.py / _danjuan_chat.db（11,608 条）/ docs 微信密钥三文档
- 中间库/查看器/导出通道的详细设计见 `docs\wechat_viewer_integration_design.md`（本文件是任务包指定名的整合版，两者内容互补）
- 本活只出设计文档，未改代码

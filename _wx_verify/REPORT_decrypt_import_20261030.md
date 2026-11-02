# 微信 4.x 消息库 SQLCipher 解密修复 + 入库 LoveAI 报告

日期：2026-10-30
账号：wxid_01ahr1ba97o722_90eb（微信 4.1.15.13）
执行：子代理（LoveAI 全链路修复）

---

## 一、根因结论（两个独立问题，都不是"密钥错"）

### 问题 A：content 列全是 `28 B5 2F FD` —— 不是第二层加密，是 WCDB 列级 zstd 压缩
- 缓存密钥（mask=0795...cc22）对消息库 **本来就是对的**。
- `28 B5 2F FD` 是 **zstd 帧魔数**，不是密文。微信 4.x 的消息分片表 `Msg_<md5>` 结构为：
  ```
  local_id, server_id, local_type, sort_seq, real_sender_id, create_time,
  ..., source TEXT, message_content TEXT, compress_content TEXT, packed_info_data BLOB,
  WCDB_CT_message_content INTEGER, WCDB_CT_source INTEGER
  ```
- 并行列 `WCDB_CT_message_content` 指示压缩类型：
  - `=0` → `message_content` 直接是明文 TEXT（文字消息，开箱即中文）；
  - `=4` → `message_content` 是 **zstd 压缩 BLOB**（图片/文件/链接/公众号卡片的 XML 也走这条）。
- 旧 reader 直接把 zstd 字节当文本返回，于是前 N 条都是 `28 b5 2f fd ...`。
- 解压即得中文 / XML（已实测：文字"老妈，你把要开发票的发过来"、文件"仕博开票与付款资料.pdf"、表情"🌕吃饱饱再睡哦~"）。

### 问题 B：6 个消息库"头部不自洽 page_count×page_size ≠ 文件大小"
- 旧明文库是 **纯 Python 逐页回退路径** 的产物：它把加密源文件的**每一页**（含尾部未被逻辑库引用的冗余页）原样写出，文件大小 = 加密源大小（ratio=1.0），但 SQLite 头里声明的逻辑页数更少 → `page_size × page_count ≠ filesize`。
- 例：旧 message_0.db = 73,400,320 B（17920 页），但头声明 16,427 页。
- **修复**：改用 sqlcipher3 绑定路径 `sqlcipher_export('plain')` 导出，产物只含逻辑页，严格自洽（message_0 → 66,129,920 B = 16,145×4096）。
- 注：解密器 `wechat_db_decryptor._decrypt_via_sqlcipher_binding` 本就是首选路径；旧文件是早期 sqlcipher3 未就绪时走回退留下的。sqlcipher3 现已可用，重解即自愈。

---

## 二、PRAGMA 最终参数（已验证可解出中文）

```sql
PRAGMA key = "x'<PBKDF2(passphrase, salt, 256000) 的 32 字节 enc_key hex>'";
PRAGMA cipher_compatibility = 4;
PRAGMA cipher_page_size = 4096;
PRAGMA kdf_iter = 256000;
PRAGMA cipher_hmac_algorithm = HMAC_SHA512;
PRAGMA cipher_kdf_algorithm = PBKDF2_HMAC_SHA512;
```
- 缓存的 64-hex 是 **passphrase**（32 字节口令）；`enc_key = PBKDF2-HMAC-SHA512(passphrase, 文件头16字节salt, 256000)`。
- 页面布局：page_size=4096，reserve=80（IV16 + HMAC-SHA512 64）。
- 实测此参数下 `SELECT count(*) FROM sqlite_master` 正常、schema 可读、1M 行时间戳/peer_id 合理。

---

## 三、改了哪些文件（均先备份）

| 文件 | 备份名 | 改动 |
|---|---|---|
| services/wechat_db_reader.py | wechat_db_reader.py.bak_20261030 | 新增模块级 `_ZSTD_DCTX` 懒加载 + `_decode_wcdb_content()`；`_normalize()` 中 content 改走该函数（bytes+zstd魔数→zstd解压→utf8；str原样；失败回退不丢消息） |
| .venv/pyvenv.cfg | .venv/pyvenv.cfg.bak_20261030 | venv 的 base python 已迁移（c98c5042→E盘同目录），重定向 home 以恢复 3.14.7 + sqlcipher3 |

- 未改 `wechat_db_decryptor.py` / `wechat_oneclick.py`：绑定导出路径本就正确，旧副本被 `_plaintext_copy_state` 判为不自洽后自动重解。
- 诊断/脚本均放在 `_wx_verify/`（不改 knowledge/、不写 C 盘、原库 E: 全程只读、密钥未打印未落盘）。

---

## 四、重解后 6 个原失败库头部自洽校验（全部通过）

| 库 | 重解后大小 | 页数 | selfconsistent | Msg_分片 |
|---|---|---|---|---|
| message_0.db | 66,129,920 | 16,145 | ✅ | 203 |
| message_1.db | 177,487,872 | 43,332 | ✅ | 280 |
| biz_message_0.db | 17,375,232 | 4,242 | ✅ | 210 |
| media_0.db | 234,897,408 | 57,348 | ✅ | 0（媒体库，本就无分片） |
| message_fts.db | 237,277,184 | 57,929 | ✅ | 0（FTS 索引库） |
| message_resource.db | 109,907,968 | 26,833 | ✅ | 0（资源库） |

（另 message_2/3/4/5、weclaw 也一并重解自洽。）产物均在 `data\wechat_decrypted\4.x\db_storage\message\`，可用标准 sqlite3 打开。

---

## 五、入库结果（data\loveai.db → chat_messages 表）

- 表名：`chat_messages`（person_id / direction / content / msg_type / wechat_msg_id / created_at / is_withdrawn）
- person_id 命名：`wx_<talker_id>`（每个联系人=一个 person）
- 去重逻辑：`wechat_msg_id`(=server_id) 唯一，`INSERT OR IGNORE`
- **导入 wx_ 行数：1,023,586**（chat_messages 总 1,035,194）
- 含中文行数：**640,234**
- 覆盖联系人（person）：**729** 个
- 备份：`data\loveai.db.bak_20261030`

### 计数交叉校验（修复不一致）
- reader 交出条数 = **1,020,682**
- 独立对解密副本全部 `Msg%` 表 `count(*)` = **1,020,682**
- **两者精确相等，交叉校验一致。**（此前 622345 vs 1019721 的差异源于旧逐页回退副本尾部冗余页 + reader 旧缺陷；本次绑定导出重解后两侧口径统一。）

### 3 条真实中文样本（已遮隐私）
```
[wx_349***room | received | 2025-07-05 20:04:16] 还挺多的
[wx_431***room | received | 2025-04-25 15:19:28] 有没有支持这个功能的软件
[wx_165***room | received | 2024-01-14 20:26:31] 93×1米三三，150个九块钱一个，货在坪地
```
另见：「老妈，你把要开发票的发过来」「明天上午帮你开」「所以你是属于哪一种模型？」等。

---

## 六、未解决项 / 已知限制
1. **direction 全部为 received**：4.x 分片表没有 `IsSender` 列，只有 `real_sender_id`（群聊内发送者引用）。reader 的 is_sender 映射默认 0，故暂无法区分"我发出/对方发"。下一步：用 `real_sender_id` 反查 Name2Id + 账号自身 wxid 来判定。
2. app/图片/文件消息（local_type=49/3/43…）解出的是 XML，已入库但未二次抽取标题/正文；文字消息（type=1）已是干净中文。
3. 未写入 vector_memory.db / chroma_db：本次按验收只证明落 loveai.db；向量索引接入为后续步骤。
4. 未做任何注入类动作（R3 遵守）；密钥全程内存、未打印、未明文落盘（R2）；E: 原库全程只读（R1）。

---

## 七、关键脚本（_wx_verify/）
- diag_msg_schema.py / diag_zstd.py：定位 zstd 根因
- redecrypt_all.py：绑定路径重解全部消息族库
- import_to_loveai.py：流式解压+入库
- truth_count.py / final_verify.py：对账与抽样

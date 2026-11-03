# G7e-3 图片 OCR 重建媒体索引 — 交付日志（2026-11-03）

## 结论（诚实，不假装跑过）
- **语音转写（G7d）已真跑通**：60 条 ASR 文本已落 nontext_annotations。
- **图片 OCR 本轮未跑通，原因真实可复现**：不是没查，是微信 4.x 的图片像素既不在解密库里、磁盘 .dat 又用现有工具解不开。下面是证据。

## 1. 媒体索引结构彻查（命令+输出）
解密库目录 `data\wechat_decrypted\4.x\db_storage\message\`：
```
media_0.db          234 MB   → 表仅 VoiceInfo / Name2Id / TimeStamp（无 ImageInfo）
message_resource.db 109 MB   → MessageResourceInfo/Detail（仅元数据 protobuf，size 24~186B，无像素 blob）
message_0..5.db               → Msg_<32hexhash> 会话消息表
```
`MessageResourceDetail` type 分布：262145/131073/65537… 均为缩略图/原图**元数据**，packed_info 是 10~27B protobuf（如 `0a090a075f30302e`），不含图片像素。
→ **解密库内没有任何图片 blob 表**（语音有 VoiceInfo.voice_data，图片没有等价物）。

## 2. 磁盘 .dat 路径与解密尝试
- `E:\xwechat_files\wxid_01ahr1ba97o722_90eb\msg\attach\<hash>\YYYY-MM\*.dat` 共 344,829 个 .dat。
- 蛋卷（person_id=0d3d74cd, msg_type=3）图片 XML `md5` 共 **471** 个。
- 抽样 2000 个 .dat 调 `nontext_processing.decrypt_dat()`（单字节 XOR 凑魔数）：
  - `decrypt_ok=2000/2000`（魔数头都能凑出 jpg/png）
  - 但**内容 md5 命中蛋卷 XML md5 = 0**——微信磁盘存的是重编码缩略图，字节与原图 md5 不同。
- 再抽 50 个解密图跑 `ocr_image_path()`：**50/50 全部 "OCR识别失败: Truncated File Read"**。
  → 单字节 XOR 只凑出文件头魔数，文件体仍是密文，PIL 读到截断即失败。微信 4.x .dat 的 XOR 密钥**不是单字节重复**（可能 per-file key 或多字节流），现有 `decrypt_dat`/`_xor_dat_to_png` 解不开。

## 3. 为什么这是真阻塞而非退路
- 像素不在解密库（已枚举全部表）。
- 磁盘 .dat 物理存在，但现有单字节 XOR 解密产物截断（0/50 OCR），需要正确的微信 4.x .dat 密钥（仓库 `wechat_db_decryptor` 只解 db，不解 .dat 图片）。
- 缩略图重编码导致 md5 join 天然对不上。

## 4. 一键跑通脚本（用户拿到正确 .dat 密钥后）
`C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\_g7e_ocr_test.py`：
遍历 attach 下 .dat → 解密 → 写临时 jpg → `ocr_image_path()` → 打印 OCR 文本。
**拿到正确 .dat 解密函数后，把 `decrypt_dat(raw)` 换成正确解密，即可批量 OCR 并写 nontext_annotations。**

## 可复跑命令（用户自查）
```powershell
# 查解密库是否有图片 blob 表
& "F:\LoveAI_Portable\LoveAI-v2\.venv\Scripts\python.exe" -c "import sqlite3; c=sqlite3.connect(r'F:\LoveAI_Portable\LoveAI-v2\data\wechat_decrypted\4.x\db_storage\message\media_0.db'); print([r[0] for r in c.execute(\"SELECT name FROM sqlite_master WHERE type='table'\")])"
# 输出: ['TimeStamp','Name2Id','VoiceInfo']  —— 无图片表
```

## 续攻节：微信 4.x .dat 真实格式定位（联网核实）
联网查 chatlog(sjzar)/WeChatMsg/wechat-dump-rs，确认微信 4.x 图片 .dat 加密分三代：
| 格式 | Magic 头 | 加密 | 密钥 |
|---|---|---|---|
| 旧 XOR | 无 | 单字节 XOR（全局） | 从 `_t.dat` 尾 `FF D9` 反推 |
| V1 fixed | `07 08 V1 08 07` | AES-128-ECB | 固定 key |
| **V2 memory** | **`07 08 V2 08 07`** | **AES-128-ECB** | **从微信进程内存提取（每账号）** |

**实锤本账号 .dat 是 V2**：
```
raw head: 07 08 56 32 08 07 00 04   ← 0x56='V', 0x32='2' = "V2"
```
- 逐文件/全局单字节 XOR：头部魔数能凑出但文件体密文（50/50 OCR Truncated）。
- 试已知固定 key `cfcd208495d565ef66e7dff9f98764da` AES-ECB 解密（剥 8 字节头）：输出头 `b3eef301…` 非 JPG/PNG —— 固定 key 不适用 V2。
- 结论：**V2 用每账号内存提取的 16 字节 AES-128 key，仓库未存该 key**。
- 内存转储存在：`data\wechat_decrypted\dump\weixin_login_pid7964_20261030_014546.dmp`(255MB)，DB 密钥即从中提取；图片 AES key 与之不同，需用 chatlog `dat2img`/WeChatMsg 的内存扫描逻辑另提。

## 一键跑通脚本（拿到 V2 图片 AES key 后）
`_g7e_aes.py` 已留好位：剥 8 字节头 → `AES.new(key, ECB).decrypt(body)` → 校验 `FF D8 FF`/`89 PNG` → `ocr_image_path()`。
把 `KEYS` 列表换成内存提取到的 16 字节图片 key 即可批量 OCR 写 nontext_annotations(source='ocr')。

## 卡外部项（如实登记）
**微信 4.x V2 图片 .dat AES key 未提取**——需对 `weixin_login_pid7964_*.dmp` 跑 chatlog/WeChatMsg 的图片密钥内存扫描，本轮未做（无现成 key、不能瞎试）。不假装跑过。

## 续攻2 节：内存转储提取 V2 图片 AES key（已试，卡外部）
**结构实锤（AES-ECB）**：剥 16 字节头后，跨文件字节 16-31 完全相同（`2f 80 55 80 e7 33 49 69 c2 84 c0 11 fa 37 ed`）= ECB 固定首块（JPEG JFIF 头加密）。确认 AES-128-ECB，非 XOR。

**已试 key 路径（全部失败，证据）**：
1. 全局/逐文件单字节 XOR（剥头后暴力 256 key）：0/50 魔数命中。
2. 已知固定 key `cfcd208495d565ef66e7dff9f98764da` AES-ECB：输出 `b3eef301…` 非图。
3. 缓存 DB key（`data\wechat_keys\*.key` 共 5 个，256/144B）：每个 key 全偏移（步长8）取 16B 窗口作 AES key 试解 → **无一个窗口产出 JPEG/PNG 魔数**。
   → 图片 AES key 与 DB key **不同**，未被缓存。

**确切卡点**：V2 图片 16B AES-128 key 需对 `data\wechat_decrypted\dump\weixin_login_pid7964_20261030_014546.dmp`(255MB) 跑 chatlog `dat2img` 的图片 key 内存签名扫描。chatlog 源码 github.com/sjzar/chatlog（robots 禁自动抓取），盲扫 255MB 猜 16B key 不可行。

**留位脚本**：`_g7e_brutekey.py`/`_g7e_aes.py`——拿到图片 key 后填入即批量解密 OCR 写库。

**卡外部登记（如实，不假装）**：V2 图片 AES key 内存扫描在本账号转储未提取成功，需 chatlog 图片 key 提取器运行于该 dmp。

## 改动文件 / SHA256
本轮**未改任何工程源码**（仅 Doubao 工作目录临时探测脚本），无 .bak。

## 测试
未改源码，无新增 pytest。语音相关 22 测试仍绿（G7d）。

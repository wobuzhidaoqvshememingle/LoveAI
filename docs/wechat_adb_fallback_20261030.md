# 微信聊天记录抓取：手机 ADB 退路 Runbook（2026-10-30）

> 适用场景：Windows 端微信 4.1.15.13（4.x）6 个消息库 SQLCipher 整库解密持续报
> "头部不自洽"，离线解密路线卡壳时，改走手机 ADB 路线把聊天记录捞回来。
>
> 本 runbook 只描述"手机端怎么取"，不重复 Windows 端解密细节（那是另一条线）。

---

## 0. 总览：四条路线按权限从低到高

| 档位 | 路线 | 需要 root？ | 能拿到纯文本聊天？ | 主要产出物 | 风险 |
|---|---|---|---|---|---|
| (a) | adb backup 整包备份 | 否 | 间接（.ab 需解包+再解密） | `wechat_backup_*.ab` | 微信 4.x 多 `allowBackup=false`，大概率空包 |
| (b) | adb root 后直接 pull 明文库 | **是** | **能（旧版明文）** | `EnMicroMsg.db` / `MSG0.db` 等 | userdebug 固件才行；量产机基本不行 |
| (c) | adb root pull 加密库 + 复用现有 SQLCipher 解密 | **是** | 能（解密后） | 加密 db 文件，交回 Windows 侧解密器 | 同 b，需要 root；解密仍依赖 key |
| (d) | 投屏 screencap + OCR / 通知栏 dumpsys | 否 | 仅可见/新消息 | 截图 png + 通知文本 | 覆盖不全，历史消息拿不到，OCR 有错字 |

**优先级建议**：先探测 (b)/(c) → 不通退 (a) → 再不行走 (d) 兜底。

---

## 1. 前置条件（三档都要满足）

1. **手机开启 USB 调试**
   - 设置 → 关于手机 → 连点"版本号"7 次，开启开发者选项。
   - 开发者选项 → 打开"USB 调试"。
   - USB 连接电脑后，USB 模式选 **文件传输 (MTP)**，不要选"仅充电"。
   - 手机弹窗"允许 USB 调试吗？"勾选"始终允许此计算机" → 确定。
2. **adb 能识别设备**
   - adb 位置（按优先级）：
     - PATH 里的 `adb`；
     - 随包自带：`F:\LoveAI_Portable\LoveAI-v2\tools\platform-tools\adb.exe`（已存在）；
     - 环境变量 `WECHAT_ADB_PATH` 指向任意 platform-tools 下的 adb.exe。
   - 验证：`adb devices -l` 应看到一行 `xxxxxx   device ...`，而不是 `unauthorized` / `offline` / 空。
3. **微信版本与安卓端数据库位置**
   - 微信包名固定 `com.tencent.mm`。
   - 安卓端私有目录：`/data/data/com.tencent.mm/`。
   - 旧版（微信 3.x）：`MicroMsg/EnMicroMsg.db` 单库。
   - 新版（微信 4.x）：`MicroMsg/db_storage/` 下按消息/联系人拆库（如 `message/MSG0.db`、`contact/contact.db`）。
   - 这些 db **都是 SQLCipher 加密的**，pull 回来仍要 key 才能解。

一键探测脚本：
```powershell
F:\LoveAI_Portable\LoveAI-v2\.venv\Scripts\python.exe `
    F:\LoveAI_Portable\LoveAI-v2\tools\wechat_adb_probe.py
```

---

## 2. 路线分档详解

### (a) 无 root：`adb backup` 备份微信数据

- **所需权限**：USB 调试 + 手机上手动点"备份我的数据"按钮。
- **命令骨架**：
  ```
  adb backup -f wechat.ab -noapk -noshared com.tencent.mm
  ```
  执行后手机屏幕会弹出"备份我的数据 / 取消"，**必须在手机上点一下**，电脑端命令才会结束。
- **产出物**：`wechat.ab`（一个 tar -like 的加密容器，**未必加密但**格式特殊）。
- **能否拿到纯文本**：不能直接拿。需要：
  1. 用 `abe.jar unpack wechat.ab wechat.tar` 解开；
  2. 从 tar 里找到 `apps/com.tencent.mm/` 下的 db；
  3. 这些 db 仍然是 SQLCipher 加密，还是要 key。
- **风险 / 现实**：
  - 微信 4.x 多数版本 `AndroidManifest.xml` 里 `allowBackup=false`，adb backup 会得到一个 **几百字节的空包**。本路线在 4.1.15.13 上先试一次，`.ab` 大小 < 1KB 即判定失败，立刻切下一档。
  - 不需要 root，不触发手机安全警告。
- **代码入口**：`WechatMobileReader.read_backup()`。

### (b) 已 root：`adb root` 后直接 pull 数据库

- **所需权限**：
  - 手机是 **userdebug / eng 固件**（量产 user 固件 `adb root` 会报 `adbd cannot run as root in production builds`）；
  - 或手机已通过 Magisk 等 root，shell 有 `su`。
- **操作**：
  ```
  adb root                       # 让 adbd 以 root 跑（仅 userdebug）
  adb shell id                   # 期望输出 uid=0(root)
  adb shell ls /data/data/com.tencent.mm/MicroMsg/
  adb pull /data/data/com.tencent.mm/MicroMsg/EnMicroMsg.db ./_wx_verify/
  # 4.x:
  adb pull /data/data/com.tencent.mm/MicroMsg/db_storage/ ./_wx_verify/wx_mobile_db/
  ```
- **产出物**：手机上的原始 db 文件，**和 Windows 端 E:\xwechat_files 下的 db 是同一格式**。
- **能否拿到纯文本**：
  - 旧版（未加密）：直接 sqlite3 打开即可。
  - 新版（4.x）：仍然 SQLCipher 加密，要 key。
- **风险**：
  - 量产机基本走不通这一档；
  - 误 pull 整个 MicroMsg 目录可能几百 MB，先 `ls` 看大小再决定。
- **代码入口**：`WechatMobileReader.read_root_db()`。

### (c) root + 已解出 key：pull 加密库 → 复用 Windows 端 SQLCipher 解密

- **所需权限**：同 (b)，外加"已经从别处拿到 key"（例如 Windows 端 wechat_key_extractor 已经把 key 捞出来了，只是 db 头对不上解不开）。
- **思路**：
  - Windows 端 6 个 db 报"头部不自洽"，可能是 Windows 端文件本身被锁/被微信改写/版本号错位。
  - 手机端 pull 下来的 db 是微信刚写完的"新鲜"文件，头部完整，**用同一个 key 离线解密成功率更高**。
- **操作**：
  1. 走 (b) 把手机 db pull 到 `_wx_verify/wx_mobile_db/`；
  2. 交给 Windows 侧 `services/wechat_db_decryptor.py` / `wechat_db_reader.py` 走同一份 key 解密（那条线由另一个代理维护）。
- **产出物**：解密后的明文库，喂给 `wechat_importer`。
- **风险**：同 (b)；key 必须和手机端微信账号匹配（同一账号 Windows/手机 key 不同，不要混用）。

### (d) 无 root 兜底：投屏 OCR / 通知同步

- **所需权限**：USB 调试即可。不需要 root。
- **两条子路线**：
  1. **screencap + OCR**：
     ```
     adb shell screencap -p /sdcard/shot.png
     adb pull /sdcard/shot.png ./_wx_verify/wx_screencap/
     ```
     把截图交给 `services/ocr_service.py` 识别文字。需要人在手机上手动翻聊天记录，脚本只负责连续截屏。
  2. **通知栏同步**：
     ```
     adb shell dumpsys notification --noredact | grep -A2 com.tencent.mm
     ```
     抓最近弹过的微信通知（发送人 + 预览文本）。只能拿"最近未读/刚弹过"的消息，历史消息拿不到。
- **能否拿到纯文本**：能，但覆盖**只有屏幕上看到的那部分 + 最近通知**，不是全量。
- **风险**：
  - OCR 错字率不低，群聊/表情包多的会话要人工校对；
  - 通知栏需要手机上没屏蔽微信通知；
  - 这是**最后兜底**，不是主路线。
- **代码入口**：`WechatMobileReader.read_screencast_ocr()` / `read_notification_sync()`。

---

## 3. 决策标准：Windows 路线何时判失败、切到哪一档

> Windows 路线 = 对 `E:\xwechat_files` 下 6 个 db 做 SQLCipher 整库解密。

### 3.1 Windows 路线判失败的硬指标（满足任一即切手机 ADB）

1. 6 个 db 全部报"SQLCipher 头部不自洽 / file is not a database"，连续换过 ≥2 组 key 候选仍失败；
2. 用 wechat_key_extractor 拿到的 key 在 db 上 `PRAGMA key` 后 `count(*)` 仍返回空或抛错；
3. 解密出的库 schema 对不上（`message` / `contact` 表不存在），说明解出来的是错文件或被微信 4.x 重写过；
4. 已经在 Windows 路线上花了 ≥ 4 小时仍无一条纯文本消息落地。

### 3.2 切换顺序（按当前机器实际情况）

1. **先跑探测**：`tools\wechat_adb_probe.py`，把输出存 `_wx_verify\adb_probe_out.txt`。
2. **看探测结果决定档位**：
   - `id` 输出 `uid=0` → 直接走 **(b)/(c)**（root pull）；
   - `id` 是普通 shell 但 `pm path com.tencent.mm` 有包 → 试 **(a) adb backup**，`.ab < 1KB` 立即弃用；
   - 都不通 → 走 **(d) screencap OCR + 通知同步** 先把最近对话捞起来顶上。
3. **手机没连 / adb 没装**：脚本会明确报"未检测到 adb 设备"，这时候不是手机路线能自动解决的，需要人手动插手机、开 USB 调试。

### 3.3 各档位"再判失败"的退出条件

| 档位 | 失败判定 | 下一步 |
|---|---|---|
| (a) backup | `.ab` 大小 < 1KB 或解包后 `apps/com.tencent.mm/` 下无 db | 切 (b)/(c) |
| (b) root pull | `adb root` 报 `cannot run as root in production builds` 或 `ls /data/data` Permission denied | 切 (d)，或先去 root 手机 |
| (c) pull 后解密 | 用 Windows 侧同一把 key 解手机 db 仍报头部不自洽 | key 本身有问题，回头换 key 提取法 |
| (d) OCR/通知 | 只能拿到最近几条，无历史 | 接受现状，作为兜底；历史记录等 Windows 路线恢复 |

---

## 4. 代码入口对照

| 本 runbook 档位 | 代码方法（services/wechat_mobile_reader.py） |
|---|---|
| 状态自检 | `WechatMobileReader().availability_check()` |
| (a) backup | `read_backup()` |
| (b)(c) root pull | `read_root_db()` |
| Xposed 跨进程 | `read_xposed()`（需要 LSPosed 模块，未接入时仅探测） |
| (d) 截屏 OCR | `read_screencast_ocr()` |
| (d) 通知栏 | `read_notification_sync()` |
| 聚合入口 | `import_chats()`（按权限从高到低自动降级） |

独立只读探测：`tools\wechat_adb_probe.py`（不 pull、不备份、不改手机）。

---

## 5. 已知限制 / 不承诺项

- 微信 4.x 安卓端 db 的确切路径需要在真机上 `ls` 确认；本 runbook 列的候选路径是社区通用路径，**不保证在 4.1.15.13 安卓版上完全一致**。
- `adb backup` 在 4.x 上大概率空包，不要在这一档耗太久。
- screencap OCR 只能拿到"屏幕可见内容"，不是全量历史。
- 本路线不解决"无手机、无 root、无 key"的极端情况——那种情况没有技术解，只能让用户在手机微信里手动导出聊天记录迁移。

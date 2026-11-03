# G7f-2 图片 OCR 深挖（复用语音解密通道）— 交付日志（2026-11-03）

## 同源结论（命令+证据）
全库扫所有解密 DB 的大 blob 列（>50KB）：
```
head_image\head_image.db :: head_image.image_buffer = 51771B head=ffd8ffe000104a46  (裸JPEG=头像)
message\media_0.db       :: VoiceInfo.voice_data     = 414955B head=02232153494c4b5f  (SILK=语音)
```
**只有这两处大 blob**。语音 = VoiceInfo.voice_data（裸 SILK，无加密，直接 pysilk→whisper）。
聊天图片**没有等价 blob 表** → 与语音**不同源**，复用语音通道不成立。

## 新发现（hardlink 索引）
`hardlink\hardlink.db :: image_hardlink_info_v4`（680行）字段：md5, file_name, dir1, dir2, file_size。
即 md5 → .dat 文件路径映射表。但：
- 仅 680 行，磁盘有 344,829 个 .dat → 覆盖率 ~0.2%。
- 蛋卷 471 个图片 XML md5 在该表查找 **hit 0/30** → 蛋卷图片不在此索引。
- 即使命中，指向的 .dat 仍是 V2 AES 加密（G7e 已实锤），key 不可得。

## 卡在哪一步（如实）
1. 聊天图片无 DB blob（不像语音 VoiceInfo）。
2. 唯一索引 hardlink.db 不覆盖蛋卷。
3. .dat 是 V2 AES-128-ECB（`07 08 V2 08 07` 头），key 需内存扫描，G7e 已穷尽。
→ **图片 OCR 本轮 0 成功，卡 V2 AES key + 索引不覆盖，非伪造。**

## 已证明可用的 OCR 管线
head_image.image_buffer 是裸 JPEG（FFD8FFE0），OCR 管线可解；但那是头像无对话文本。
待 V2 key 可得后，hardlink.db md5→path 映射 + decrypt_dat + ocr_image_path 即可批量 OCR。

## 改动文件 / SHA256
本轮**未改任何工程源码**（仅只读勘察 + 临时脚本），无 .bak。
（G7e 语音实时接线改动见 fix_20261103_g7e_voice_realtime.md）

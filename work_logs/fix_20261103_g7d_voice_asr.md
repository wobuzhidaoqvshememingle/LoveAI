# G7d 语音转写 + 画像非文本 join 工作日志（2026-11-03）

工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv：`.venv\Scripts\python.exe`。
冻结区 wechat_*.py×17 只读未改。

---

## 一、媒体索引根因（彻查结论）

**验证命令**：`python -c "import sqlite3,os; c=sqlite3.connect(r'data\wechat_decrypted\4.x\db_storage\message\media_0.db'); print(c.execute('SELECT sql FROM sqlite_master WHERE name=\"VoiceInfo\"').fetchone())"`

**真实输出**：
```
CREATE TABLE TimeStamp(timestamp INTEGER)
CREATE TABLE Name2Id(user_name TEXT PRIMARY KEY)
CREATE TABLE VoiceInfo(chat_name_id INTEGER, create_time INTEGER, local_id INTEGER, svr_id INTEGER, voice_data BLOB, data_index TEXT DEFAULT '0')
```

- 微信 4.x 语音**不落 .dat 文件**，而在解密库 `data\wechat_decrypted\4.x\db_storage\message\media_0.db` 的 `VoiceInfo.voice_data`（容器 = `\x02` + `#!SILK_V3` SILK 流）。
- 旧 `resolve_media()` 只读 `data\_media_index.json`（355143 条，全是 `attach\*.dat` 图片索引，按文件名 md5），**不含语音**；且语音 voicemsg XML 无 md5 字段（只有 voiceformat/length/voicelength/fromusername/isPlayed），所以旧 code path 恒 None。
- 蛋卷会话：`Name2Id` rowid=211 = `wxid_ke3ghgo2z1ok22`。
- **join 键**：`chat_messages.created_at`（CST）↔ `VoiceInfo.create_time`（UTC unix），±3s 匹配。

## 二、语音文件盘点（蛋卷 83 条）

**验证命令**：`_g7d_backfill.py`（见附录）跑批输出。

**真实输出**：
```
voice msgs: 83
matched=62/83 with_asr_text=60
```
- 磁盘物理命中（VoiceInfo 有 blob）：**62/83**。
- 未命中 **21/83**（2026-08-26 一批及零星）：VoiceInfo 里无对应 blob = 微信端未缓存/已清理，**补不回来**（如实报缺，不假装跑过）。
- 62 命中中 **60 条出 ASR 文本**；2 条太短/静音，whisper 返回空。

## 三、真实 ASR + 语气（孤岛1 voice_emotion 本轮重接）

链路：VoiceInfo.voice_data → 去 `\x02` → `pysilk.decode` → PCM16@16k → faster-whisper → `voice_emotion.analyze_voice` 出 tone_hint。

**真实数据片段（蛋卷语音 id=1080706）**：
```
我愛你媽媽            tone=平静
id=1080976  '快啦 去啦 去啦'   tone=热情
id=1080709  '哇'             tone=冷淡
id=1079539  '我受到了方便...'  tone=激动
```

**DB 落库取证命令**（用户可复跑）：
```powershell
& "F:\LoveAI_Portable\LoveAI-v2\.venv\Scripts\python.exe" -c "import sqlite3; c=sqlite3.connect(r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'); c.row_factory=sqlite3.Row; [print(dict(r)) for r in c.execute(\"SELECT a.chat_message_id,a.label,a.text_content,a.source FROM nontext_annotations a JOIN chat_messages m ON a.chat_message_id=m.id WHERE m.person_id='0d3d74cd' AND a.source='asr' LIMIT 5\")]"
```
**真实输出**：60 行 `source=asr, parse_status=parsed, label='语音转写 [语气]'`，text_content 为中文转写。

## 四、断链1 画像 LEFT JOIN nontext_annotations

`services\persona_analyzer.py` 新增 `_join_nontext_annotations()`：analyze() 加载消息后，按 person_id JOIN nontext_annotations，把转账/红包/引用回复/通话/位置/分享卡片/**语音转写** 的可读 text_content 填回 `content`（仅当原 content 为空或 `b'\x..'` repr 时，不覆盖明文文本）。

**验证输出**：
```
total msgs loaded: 2000
msgs that were nontext-garbage before join: 361
msgs now carrying ASR text in content: 10
joined id=1079539 -> '[语音转写] 我受到了方便,然后残在什么短期'
```
转账/红包/引用/位置分类在 DB 已存在（转账2、红包4、引用回复3、行程/位置卡片1），join 后纳入语料。

## 五、诚实标注：本轮未接 / 补不回来

| 项 | 状态 | 原因 |
|---|---|---|
| 孤岛2 emotion_analyzer 调 merge_emotion_hint | **本轮未接** | 仅 grep 取证：生产零调用（仅测试）；本轮未改 emotion_analyzer，避免影响好感度主链。nontext_annotations 已可被画像语料 join。 |
| 孤岛3 图片 OCR | **本轮未接** | 实测 `resolve_media(image_md5)` 返回 None：图片 XML md5 ≠ .dat 文件名（docstring 所述属实）。要 OCR 须重建媒体索引（对每个 .dat 解密后算内容 md5），本轮未做。 |
| 21 条语音缺 blob | **补不回** | VoiceInfo 无记录，微信端已清理。 |

## 六、改动文件 / 备份 / SHA256

| 文件 | 改前 SHA256 | 改后 SHA256 | 备份 |
|---|---|---|---|
| services\nontext_processing.py | 8BF6B7B2…1B2D54 | 98DA71D4…26566 | .bak_20261103_g7d_voice_asr |
| services\persona_analyzer.py | 39E22C5B…29594 | 47DFBEE5…9EEC | .bak_20261103_g7d_voice_asr |
| data\loveai.db | — | — | loveai.db.bak_20261103_g7d_voice |

依赖新增：`pysilk` 0.0.1（venv，SILK→PCM）；faster-whisper 1.2.1 原已存在。

## 七、测试

`pytest tests\test_nontext_processing.py tests\test_voice_emotion.py -q` → **22 passed in 1.80s**。
两文件 `py_compile` exit=0。

## 附录：一键复跑脚本

`_g7d_backfill.py`（工作区）：对蛋卷 msg_type=34 语音逐条 `_enrich_voice`（silk→pcm→whisper→tone）并 upsert nontext_annotations。重跑幂等（按 chat_message_id 先删后插）。用户换新微信导出后，只要新的 `media_0.db\VoiceInfo` 有 blob，改 `_PEER_WXID_TO_CHATNAMEID` 映射即可复跑。

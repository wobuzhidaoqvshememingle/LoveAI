# G7f-7-C nontext 死链 6 维度喂数 — 交付日志（2026-11-03）

## 已通维度（语音 ASR 喂数）
改动 `services/affection_engine.py` recalculate_from_history()：消息循环后新增 ASR 注解段——
查 nontext_annotations(source='asr') 的 text_content，当 received 消息跑同一套 `_KEYWORD_RULES`（想你/爱你/注意身体/记得吃饭…→intimacy/emotional_value/thoughtfulness）。

### 真实跑通证据（蛋卷 0d3d74cd）
```
asr_voice_count = 60   ← 60 条语音 ASR 全部喂入
  thoughtfulness   = 50.0    (ASR 文本无"注意身体/记得吃饭"类体贴词)
  emotional_value  = 89.75   ← 非50，含 ASR 情绪/亲密词信号
  intimacy         = 94.06   ← 非50，含 ASR 亲密词信号
  common_interest  = 50.0    (卡 OCR/红包)
  family           = 50.0    (卡 OCR/红包)
  spending         = 50.0    (卡 OCR/红包)
  lifestyle        = 50.0    (卡 OCR/红包)
  physical_attraction= 50.0  (卡 OCR)
total = 68.1
```

### 用户可复跑
```powershell
& "F:\LoveAI_Portable\LoveAI-v2\.venv\Scripts\python.exe" -c "import sqlite3; c=sqlite3.connect(r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'); print('ASR rows=', c.execute(\"SELECT COUNT(*) FROM nontext_annotations WHERE source='asr'\").fetchone()[0])"
```

## 卡外部维度清单（如实登记，不假装）
common_interest / family / spending / lifestyle / physical_attraction 5 维仍 50——
依赖图片 OCR（V2 AES key，G7f-2 已实锤无 DB blob、.dat AES-ECB key 不可得）与红包/转账卡片。
本轮无 OCR/红包数据，这 5 维保持占位，不假接。

## 备份 / SHA256
- affection_engine.py
  - 改前 `D53A3C990572DBA8F699F86F92C81451D9A4B475E640F6C1A421CA3FF41F7C7E`
  - 改后 `77DAF060AEEC7D928D8E81EF41FA5A8B6C42BC5427EE22D0BDCF7C1BEE342D94`
  - 备份 `services\affection_engine.py.bak_20261103_g7f_nontext`

## 测试
`pytest tests/test_affection_engine.py tests/test_nontext_processing.py` → **46 passed**。py_compile OK。

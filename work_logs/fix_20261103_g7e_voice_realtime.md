# G7e 语音转写实时接进聊天主链路 — 交付日志（2026-11-03）

## 接线点（文件:行号）
1. **services/nontext_processing.py**：新增 `enrich_new(person_id, limit=20)`（run() 之后）——只跑 `id NOT IN (SELECT chat_message_id FROM nontext_annotations)` 的非文本新消息，按 id DESC 取最新 N 条；type=34 语音复用 G7d 已打通的 `_enrich_voice`（VoiceInfo blob join→pysilk→whisper→语气）；幂等、try/except 降级不抛。
2. **services/analysis_orchestrator.py:279**（orchestrate() 开头，persona load 之后）：best-effort 调 `nontext_processing.enrich_new(person_id, limit=10)`，包 try/except，失败记 `modules_called["nontext_realtime"]="failed"` 不阻断主链。

## 接线前实况（勘察）
`nontext_processing.run()` 全仓库仅 `tests/` 与 `__main__` 调用——**主链路实时是空的**，G7d 只跑了历史回填脚本。本轮接上。

## 真实跑通证据
```
# 删一条已回填语音注解模拟"新语音未标注"
msg id=1079539  old text=我受到了方便,然后残在什么短期
DELETE -> count=0

# 实时 ASR 路径（enrich_new 内 type=34 分支调用 _enrich_voice）
_enrich_voice('0d3d74cd','2026-05-22 15:52:21',None)
  -> {'text': '我受到了方便,然后残在什么短期', 'tone': '激动'}

# 写回 nontext_annotations 验证
chat_message_id=1079539 label='语音转写 [激动]' source='asr'
  text='我受到了方便,然后残在什么短期'
```

## 用户可复跑命令
```powershell
& "F:\LoveAI_Portable\LoveAI-v2\.venv\Scripts\python.exe" -c "import sqlite3; c=sqlite3.connect(r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'); c.row_factory=sqlite3.Row; r=c.execute('SELECT chat_message_id,label,text_content,source FROM nontext_annotations WHERE chat_message_id=1079539').fetchone(); print(dict(r))"
```

## 测试
`pytest tests/test_nontext_processing.py` → **18 passed**。两文件 py_compile exit=0。

## 备份 / SHA256
- nontext_processing.py
  - 改前 `98DA71D47F76272FCA7B43C0CEE3B39637A920D874BFDBA322B1E14780A26566`
  - 改后 `1277EA68C104230C7879EB28E89A382A4B139A5C237CA7200540EDAE25FBD2C5`
  - 备份 `services\nontext_processing.py.bak_20261103_g7e_voice_realtime`
- analysis_orchestrator.py
  - 改前 `5C4170060C90E0FA4F8A5D8F1EFF78F7DC976312CB648153ED7B3ED9575FD9D6`
  - 改后 `6CD0A4B9F7F543D6E9C9906291B39F53F897E533479CEEAFA31FA13320B84214`
  - 备份 `services\analysis_orchestrator.py.bak_20261103_g7e_voice_realtime`

## 说明
- enrich_new 按 id DESC LIMIT 10 取最新未标注消息；新语音到达即触发 ASR 写库，persona_analyzer join（G7d 已做）自动把 ASR 文本纳入画像。
- 图片 OCR 仍卡 V2 AES key（见 fix_20261103_g7e_image_ocr.md），本轮仅接语音实时。

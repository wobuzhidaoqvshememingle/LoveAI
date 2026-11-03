# R6 画像层修复工作日志（2026-11-03）

工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv：`.venv\Scripts\python.exe`。
仅改 `services/persona_analyzer.py`（build_persona_6layer，:4621 附近）；聊天行未动；冻结区未碰。

## 改动摘要

### P2-2：画像窗口取最新 200 条（原取最早 200）
**勘察**：调用方均 `ORDER BY created_at`（升序=最早在前）传入 msgs：
- `services/chat_importer.py:715-718` `... ORDER BY created_at`
- `_rerun_persona_full.py:12` `ORDER BY created_at`
原代码 `msgs[:200]` 取前 200 = **最早** 200 条，不反映当前关系状态。

**最小修**（:4621 段）：
```python
# R6 P2-2：画像窗口取"最新"200 条（按 created_at 降序），而非最早 200；
# 调用方按 created_at 升序传入，无时间戳时按原顺序取末尾 200 兜底。
if any(m.get("created_at") for m in msgs):
    _window = sorted(msgs, key=lambda m: str(m.get("created_at") or ""), reverse=True)[:200]
else:
    _window = msgs[-200:]
_raw_texts = [str(m.get("text") or m.get("content", "")) for m in _window]
```
- 有 created_at：按其降序取最新 200（时间戳字符串字典序=时间序）。
- 无 created_at（如 `_rerun_persona_full.py:36` 构造的 dict）：取末尾 200 = 最新 200（调用方升序传入）。

**影响评估**：occupation/birthday/user_birthday 由 `chat_importer._extract_occupation_birthday`
基于 received_texts 全量提取后写 persons，**不经 build_persona_6layer 的 200 窗口**，故排序改动不影响三字段。

### P3-2：二进制 repr 过滤扩展到 b" 双引号形式
原 R3 正则 `^b'[^']*\\x` 只匹配单引号 `b'`；扩展为同时匹配 `b'` 与 `b"`：
```python
texts = " ".join(t for t in _raw_texts if not re.match(r'^b[\'"][^\'"]*\\x', t))
```
提取侧缓解，不删聊天行。

## TDD 复现 → 修复后证据

**修复前**（复现 bug）：
```
NOTES = 'OLDEST_MARKER mid1 mid2 mid3 ...'
contains NEWEST_MARKER? False   ← 最新被挤掉
contains OLDEST_MARKER? True    ← 最早反而入选
NOTES2 = '她今天生日想我了 b"\\xe7\\x94\\xb5..."'
b" garbage filtered? False     ← b" 形式漏网
```

**修复后**（250 条唯一时间戳消息）：
```
NOTES = 'NEWEST_MARKER mid248 mid247 mid246 ...'
contains NEWEST_MARKER? True
contains OLDEST_MARKER? False
NOTES2 = '她今天生日想我了'
b" garbage filtered? True
```

## 重跑 _rerun_persona_full.py（刷新 persona_extraction_full.json）
```
总消息: 11608
received: 4190 / sent: 7415
occupation    = 学生（专升本在读）
birthday      = 10月（具体日期未提及）
user_birthday = 10月5号
L1 notes = "辛苦宝贝了 宝贝真棒 下次要多吃点那个饭才能有力气去面试哦 嗯嗯 宝宝支付宝可以给我点钱吗..."
evidence_chars = 1797
```
- total = **11608** ✅
- 三字段均非空 ✅（persons 表现状已是非空，UPDATE 幂等未重复写）
- notes 无 `\x` 垃圾（notes_has_hex=False），内容为近期对话 ✅

## 备份与 SHA256
- 文件：`services\persona_analyzer.py`
- 备份：`services\persona_analyzer.py.bak_20261103_r6_persona`（改前 hash 一致）
- 改前 SHA256：`408F4DE0C62B15B373A2AB4FA56C78CDEF38DE9BF585077C88C2BE9764B2AB6B`
- 改后 SHA256：`39E22C5BCF875A9843867C2EA103A8D36A8F94459AC4F7AB74010BF571D29594`
- py_compile exit=0。

## 约束遵守
- 只改 persona_analyzer.py；聊天行不动；未跑 GUI/全量 pytest。
- 重跑脚本写 DB 为幂等（R2 已确认 persons 空才 UPDATE；本次三字段已非空，未触发 UPDATE）。
- 冻结区未碰。

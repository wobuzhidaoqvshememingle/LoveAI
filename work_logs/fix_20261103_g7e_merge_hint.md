# R7-G7e-2：merge_emotion_hint 孤岛接线（affection/emotion 域）落地记录

- 日期：2026-11-03
- 目标：nontext_annotations 注解（表情/OCR 图中文字/语音转写）不再是孤岛，并入情绪分析与 v4 LLM prompt。
- 约束遵守：改前备份+SHA256；冻结区不碰；生产库不动；测试全绿。

---

## 1. 改动文件与 SHA256

| 文件 | 改前 SHA256 | 改后 SHA256 | 备份 |
|---|---|---|---|
| `services/emotion_analyzer.py` | `86CC34BC59D966857D14FEBB7C9715A06AEFCF4C560D9F4AF78992532B6786B9` | `BE26E80CD051E47B6991B364B1B682A7632DA7D4B5D1348C1B765CB381103ADB` | `.bak_20261103_g7e` |
| `services/affection_engine_v4.py` | `51E81D7BA727007F0E4CB8A6563F8164A84700224548EBF26995E9F1A68F00A9` | `F3766D92195F4F8F1CDDF475DD3017300889855CD4590ADC3F9C4635FD61161A` | `.bak_20261103_g7e` |

---

## 2. 接线点

### 2.1 emotion_analyzer 并入提示
- `EmotionAnalyzer.__init__`：新增 `self.nontext=None`（懒加载 `get_nontext_analysis()`，fail-soft）。
- `analyze(text, use_llm=False, chat_message_id=None)`：
  - 新增可选参数 `chat_message_id`。
  - 预处理时调 `nontext.merge_emotion_hint(chat_message_id)`，若 `has_annotation=True`，把 `text_content`（引用正文/语音转写/OCR 图中文字）拼入待分析文本，使关键词命中非文本内容。
  - 结果 dict 新增 `nontext_hint` 字段（category/emotion_hint/emotion_score/confidence），供上层与 v4 观测。
  - 异常全捕获，降级为 `nontext_hint={}`，不抛栈。

### 2.2 v4 LLM prompt 带非文本信号
- `compute_hardcoded_metrics` 新增 `nontext_annotation_summary`（category 分布 + 内容样本前 8 条），随 baseline/recent metrics 进入 LLM prompt JSON（`{{HARDCODED_METRICS_JSON}}` payload）。
- 表情=情绪信号、OCR 图中文字=内容信号，不再是孤岛。

---

## 3. 真实消息验证（硬规矩，可复跑）

可复跑命令：
```
cd F:\LoveAI_Portable\LoveAI-v2
python C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\_r7g7e_verify.py
```

**真实消息 id = 21377**（蛋卷 person_id=0d3d74cd，红包）：
- `merge_emotion_hint(21377)` 返回：
```json
{
  "has_annotation": true, "category": "红包",
  "text_content": "我给你发了一个红包，赶紧去拆!",
  "emotion_hint": "偏正向", "emotion_score": 0.65, "confidence": 0.85, "source": "rule"
}
```
- `analyze(text, chat_message_id=21377)` 输出片段：
```
label: neutral  intensity: 1
nontext_hint.has_annotation: True  category: 红包  emotion_hint: 偏正向
```
- 对照 `analyze(text, chat_message_id=None)` → `nontext_hint: {}`（无泄漏）。

---

## 4. 测试

- affection/emotion 相关全套：**103 passed, 0 failed**（3.6s）。

---

## 5. 生产库

本轮未动生产库；下次情绪分析/v4 analyze 传入 chat_message_id 即自动并入提示。

**交付：接线点（emotion_analyzer.analyze + v4 prompt summary）+ 真实消息 id=21377 输出片段 + 单测 103 绿 + 备份/SHA256 齐备。**

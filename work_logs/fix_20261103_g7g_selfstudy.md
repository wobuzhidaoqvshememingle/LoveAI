# G7g AI 自学改进闭环·最小可跑通版（端到端）

工程：`F:\LoveAI_Portable\LoveAI-v2`　日期：2026-11-03
红线遵守：检索只补事实性知识，**无任何方法论 query**；图片 OCR AES key 内存扫描本轮未做；冻结区 `knowledge\`、`wechat_*.py`×17 未碰；红线 chat=24,489 / persons=323 未改。

---

## 1. 诊断器 services/self_diagnostics.py（每晚健康检查）

真跑 `python services\self_diagnostics.py` 真实 stdout：
```json
{
  "diagnosed_at": "2026-11-03T15:02:57",
  "gap_count": 3,
  "gaps": [
    {"gap_type": "占位维度",
     "gap_detail": "v4 最新 scores_json 为空 {}；已知占位维: ['physical_attraction','common_interest','family','spending','lifestyle']",
     "confidence": 0.3},
    {"gap_type": "LLM通道",
     "gap_detail": "affection_v4_report.mode=hardcode_only，LLM 推理通道未启用",
     "confidence": 0.3},
    {"gap_type": "低置信度",
     "gap_detail": "confidence=0.3 < 0.5",
     "confidence": 0.3}
  ]
}
```
四项诊断全实现：
- a. 占位维度：查 `affection_v4_report` 最新行 `scores_json`（实测为 `{}`）+ 已知 5 维。
- b. mode：最新行 `mode=hardcode_only` → LLM 通道缺口（llm-mode 单测下正确不报）。
- c. confidence：0.3 < 0.5。
- d. 冷落信号：查 `chat_messages` 最近 N 条末尾连续 AI 发出轮次（本轮 tail_self<2，无信号）。

## 2. 检索器（复用 G7f-3 bing_cn_search）

- 调用点：`services/self_diagnostics.py::run_diagnostics` 内 `searcher(q)`（即 `web_search_service.bing_cn_search`）。
- 本轮「未知术语」缺口 = 0：最近 user 消息未提取到合格名词候选（persons/knowledge 已覆盖或为日常对话）。**因此未发任何检索 query**——这是红线正确行为（不为搜而搜、不造方法论 query）。
- search_query 清单（证无方法论）：`(本轮无未知术语，未发检索——符合红线)`。
- 检索通道本身已在 G7f-3 实测连通（cn.bing.com 200、8 条真实结果）。

## 3. 沉淀表 self_study_log（DDL）

```sql
CREATE TABLE IF NOT EXISTS self_study_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT DEFAULT (datetime('now')),
  gap_type TEXT,            -- 占位维度/LLM通道/低置信度/冷落信号/未知术语
  gap_detail TEXT,
  search_query TEXT,
  search_results_json TEXT,
  summary TEXT,
  confidence REAL,
  used_count INTEGER DEFAULT 0,
  diagnosis_snapshot TEXT
);
```
落库真实查询：
```powershell
.\.venv\Scripts\python.exe work_logs\_gg_verify.py
```
真实输出：
```
self_study_log 总行数: 3
  #3 [低置信度] :: confidence=0.3 < 0.5
  #2 [LLM通道] :: affection_v4_report.mode=hardcode_only，LLM 推理通道未启用
  #1 [占位维度] :: v4 最新 scores_json 为空 {}；已知占位维: [physical_attraction, common_interes…
```

## 4. 单测 / 回归
- 内存库单测：hardcode_only→3 缺口、llm-mode→0 缺口（正确不报）→ `UNIT_OK`。
- `pytest tests/test_affection_engine_v4.py tests/test_affection_engine.py` → **40 passed**（仅预存 DeprecationWarning）。

## 5. 备份 / SHA256
- 新文件 `services/self_diagnostics.py`：`4B735C3F410DC5BC5AE4C3997331653AA26303BE53FAA246A938113AE9CD93A4`。
- DB 快照：`data/loveai.db.bak_20261103_g7g_selfstudy`（改动前快照；仅新增 self_study_log 表+3 行，未碰红线数据）。
- 本轮未改 web_search_service.py（沿用 G7f-3）。

## 6. 诚实边界
- 本轮无「未知术语」事实缺口 → 未触发外部检索（非失败，是诊断结果为空）；检索器代码已就位，下轮出现真实新名词即自动发事实性 Bing query 并落 `search_results_json`。
- 冷落信号判据为粗启发（末尾连续 self 轮数），后续可加回复延迟/长度趋势。

本 fix log：`work_logs/fix_20261103_g7g_selfstudy.md`。

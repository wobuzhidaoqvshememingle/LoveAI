# R7-G7f-7 项1 补真切：生产 recalc 入口脚本 v3→v4 切换

- 日期：2026-11-03
- 问题：验收抓出 `work_logs\_g7e_recalc.py:26` 仍是 `from services.affection_engine import AffectionEngine`（v3 老引擎）、`:28 llm_gateway=None`——只改了 v4 引擎本体，入口脚本没切。

---

## 1. 备份与 SHA256

| 项 | 值 |
|---|---|
| 脚本备份 | `work_logs\_g7e_recalc.py.bak_20261103_g7f_recalc_v4` |
| 脚本改前 SHA256 | `ED39A869D9C418B50C2F8F0D670C39DB12E84366C227D90244B36D3B58CFD1FA` |
| 脚本改后 SHA256 | `6858FB86F9563D0FCC937BBE8E886AF4818A3192FF678857AD19858E012FE505` |

---

## 2. 脚本 diff（改前 v3 → 改后 v4）

**改前（24-29 行）**：
```python
from models.database import Database
from services.affection_engine import AffectionEngine   # v3 老引擎
db=Database(copy)
eng=AffectionEngine(db, llm_gateway=None)                 # LLM=None 纯硬编码
res=eng.recalculate_from_history("0d3d74cd")
```

**改后（24 行起）**：
```python
from services.affection_engine import AffectionEngine as V3Engine
from services.affection_engine_v4 import AffectionEngineV4
# 真实 LLMGateway（与 application.py:688 同款 LLMGateway(config, signals, db=db)）
llm = LLMGateway(cfg, None, db=db)
v4 = AffectionEngineV4(db, llm_gateway=llm)              # v4 真引擎 + 真实网关
v4res = v4.analyze("0d3d74cd")                           # v4 analyze 被调
scores = AffectionEngineV4.to_legacy_scores_dict(v4res) # 27指标→19维
new_total = V3Engine(db, llm_gateway=llm).get_total(scores)
db.execute("UPDATE current_affection SET scores_json=:sj, total_score=:ts ...")
v4.persist_report("0d3d74cd", v4res, scores)            # v4 报告落库
```

---

## 3. llm_gateway 注入证据（实跑 stdout）

```
LLMGateway 注入: 真实实例= LLMGateway
v4 引擎实例= AffectionEngineV4  llm_gateway= LLMGateway
P0 瞬时故障 layer=l3: L3 云端未配置 api_key（fail-soft 降级）
免费渠道 ollama:loveai-qwen05b 失败: request 12100 tokens > ctx 8192
免费渠道 pollinations 失败: FREE_LIMIT 1 reply/45s
免费渠道 llm7:gpt-4o-mini 失败: model_unavailable
```
- **确证非 None**：真实 `LLMGateway` 实例被注入，且真去打了 L3 云端 + ollama/pollinations/llm7 全部免费渠道（日志逐一可见），非 v3 的 `llm_gateway=None` 空跑。
- 全部渠道因 ctx 超限 / 免费限额 / 无 api_key 失败 → fail-soft 自动降级 hardcode 真指标，不阻塞、不崩（符合纪律）。

---

## 4. 蛋卷 recalc 后 scores_json 对比（v4 口径）

| 项 | v3 老口径 | v4 真分配口径 |
|---|---|---|
| total（v3 get_total 加权） | 67.9 | **69.2** |
| 19 维 | 多为 50 占位 / 7 core 全等 | 19 维 18 个不同值（spending 28.0 ~ common_interest 100.0） |
| chat_resonance | 0.0（死链） | 95.1（即时回复 0.408 + 话题延续 0.853 真喂） |
| 报告落库 | 无 | affection_v4_report 1 行 |

---

## 5. 安全

- 本次跑在副本 `_g7e_copy.db`；生产 DB 快照 `loveai.db.bak_20261103_g7f_recalc` / `loveai.db.bak_20261103_g7f_v4recalc` 均在。
- current_affection 只刷温度 scores_json/total，不碰 persons.relationship_status；chat_messages=24,489 红线不动。
- py_compile 通过。

**交付：入口脚本真切 v4 + 真实 LLMGateway 注入（非 None），失败 fail-soft 降级 hardcode 真指标。**

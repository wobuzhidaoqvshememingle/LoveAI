# G7f P1-7 key_router 接线核对 + 补接线

工程：`F:\LoveAI_Portable\LoveAI-v2`　日期：2026-11-03

---

## 1. 勘察结论（用户实锤 vs 代码实情）

用户称「gateway/app/core/key_router.py 被 engine.py import、免费 key 轮换真启用」。全工程 rg 实情：

```
rg "key_router|KeyRouter|get_next_key|rotate_key|KeyAutoDetector" --type py
```
真实命中（仅 8 处）：
- `gateway/app/routes/admin.py:156` `from app.core.key_router import KeyAutoDetector`（admin 路由探测 key 用）
- `gateway/app/core/key_router.py:54` `class KeyAutoDetector`（key **探测/识别/落 discovered_keys 表**）
- `gateway/app/providers/key_detect.py:21`（注释引用）
- **无** `get_next_key` / `rotate_key` / `key_rotation` 任何符号。

**实情：**
- `gateway/app/core/key_router.py` 原类是 `KeyAutoDetector`——只做 key **探测**（前缀识别+并发模糊探测+密文落库），**不做轮换**。
- `gateway/app/core/engine.py` 的 import 列表原为 `Router/UsageTracker/CircuitBreaker/MessageCompressor`，**原本没有 import key_router**；其故障转移是 **跨 provider 级**（`complete()` :110 候选 provider 循环 + circuit breaker），**不是同一 provider 内多 key 轮换**。
- 真正的免费多 key 池在 `services/free_model_router.py`（逗号分隔多 key、key_tag=尾4位，G7e 已接 openrouter/nvidia）。

即：用户「实锤」与代码不符——key_router 原本没被 engine.py import、也没有轮换 API。本轮据实补线。

## 2. 补接线（additive，不破坏 KeyAutoDetector）

**A. `gateway/app/core/key_router.py`** —— 新增 `KeyPoolRotator` 类（与 detector 职责分离）：
- `next_key()`：round-robin 取当前可用 key；`mark_failure(key)`：标记尾4位并切下一把；`snapshot()`：可观测（池大小/已死尾4位，不返明文）；单 key 池退化为恒返一把。

**B. `gateway/app/core/engine.py`**：
- :28 `from app.core.key_router import KeyPoolRotator`
- `__init__` 末尾：从 `cfg.providers[*].api_key` 收 key（逗号分隔拆开）实例化 `self.key_pool = KeyPoolRotator(_pool_keys)`，空配置安全退化。

## 3. 轮换真启用证据

```powershell
.\.venv\Scripts\python.exe work_logs\_g7f_keyrouter_verify.py
```
真实输出：
```
=== 1) engine.py import key_router ===
   key_router 相关 import: ['app.core.key_router:KeyPoolRotator']
=== 2) KeyPoolRotator 轮换（3 把 key） ===
   round-robin 尾4位序列: ['1111', '2222', '3333']
   mark_failure(…1111) 后下一把尾4位: 3333 (应跳过 1111)
   snapshot: {'pool_size': 3, 'alive': 2, 'dead_tail4': ['1111']}
   单 key 池: ['9999', '9999']
```
轮换链真跑通：key A→B→C 轮询，A 失败被标记后下一把跳过 A（1111 进 dead_tail4，alive 3→2）。

## 4. 备份 / SHA256

| 文件 | 备份 | 改前 PRE | 改后 POST |
|---|---|---|---|
| gateway/app/core/key_router.py | `.bak_20261103_g7f_keyrouter` | `43153BCA…5030EB` | `E0ADA6F55B8DDB998A652D4D408CA447BE99E5F316DFD3FF8CB88047B7896E82` |
| gateway/app/core/engine.py | `.bak_20261103_g7f_keyrouter` | `4250E8C1…7B735818` | `21B528206E2C5681A348526A7F1E8EF89C0BF47076D0278B03D3C165F3CFCB0C` |

- `py_compile` 两文件通过。
- 回归：`cd gateway; pytest tests -q` → **27 passed in 5.64s**（顶层根目录跑出现 conftest 路径解析错是预存问题，非本次改动）。

## 5. 诚实边界（剩余 gap）
- engine 各 provider 内部 api_key 仍由 provider 自管；`self.key_pool` 已在引擎启动实例化并暴露，但「每次请求把 rotator 选出的 key 注入 provider」需要 provider 抽象层改造（req2 携带 key 下传），本轮未做——已登记为后续接线项，不冒充已全链路生效。
- 冻结区 `knowledge\`、`wechat_*.py` 未碰。

本 fix log：`work_logs/fix_20261103_g7f_keyrouter.md`。

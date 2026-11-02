# Fix 2026-11-03 R2: llm_gateway 测试回归 + ocr_auto_router 硬编码路径

执行时间：2026-11-03 (UTC+8)
工程根：F:\LoveAI_Portable\LoveAI-v2
venv：.venv\Scripts\python.exe

---

## A. llm_gateway 4 个测试回归（P2）

### 根因
2026-11-01 P0-2 将降级链从 `["l3","l2","l1"]` 改为 `["l3","free","l2","l1"]`
（l1 链为 `["l1","free","l2"]`），在 l3/l1 失败与 l2/l1 之间插入了 `free` 层。
4 个旧用例只 mock 了 l3/l2/l1，未 mock `_call_free`，导致 l3 抛错后真调
`_call_free` 拿到非空返回，`last_layer` 停在 `'free'` 而非预期的
`'stat'/'rules'/'l2'`，断言失败。

### 失败用例清单（复现证据）
修复前 `-k "llm"` 运行结果：3 failed + 同目录 test_model_gaps.py 1 failed = 4 failed。

| # | 用例 | 文件:行 | 断言失败原因 |
|---|------|---------|-------------|
| 1 | test_chat_all_fail_uses_stat_fallback | tests/test_llm_gateway_v2.py:102 | last_layer='free' != 'stat' |
| 2 | test_chat_all_fail_stat_empty_uses_rule | tests/test_llm_gateway_v2.py:115 | last_layer='free' != 'rules' |
| 3 | test_l1_missing_file_degrades_gracefully | tests/test_llm_gateway_v2.py:203 | last_layer='free' != 'stat' |
| 4 | test_l1_chain_includes_l2_for_chinese | tests/test_model_gaps.py:146 | out=free回复 != 'l2-fake-reply' |

用例 4 复现输出：
```
AssertionError: '好的，很高兴能帮助你。如果你有任何问题...' != 'l2-fake-reply'
```

### 修改摘要（最小改动，不改断言意图）

#### 文件 1：tests/test_llm_gateway_v2.py
- **备份**：`tests/test_llm_gateway_v2.py.bak_20261103_r2_llm_test`
- **原始 SHA256**：`486D5A70A81BF89F9EB7734596D55A643034D40D8676D7F43948C925C91344FA`
- **修改后 SHA256**：`327DB65BBCA7EE525928F5FC5763DA4C4E5805FE380DCD326AFE1FD4010B68AF`
- **改动**：
  - L108 附近 `test_chat_all_fail_uses_stat_fallback`：在 `_call_l1=_boom` 前补 `self.gw._call_free = _boom`
  - L121 附近 `test_chat_all_fail_stat_empty_uses_rule`：在 `_call_l1=_boom` 前补 `self.gw._call_free = _boom`
  - L211 附近 `test_l1_missing_file_degrades_gracefully`：在 `_call_l2=_boom` 后补 `self.gw._call_free = _boom`

#### 文件 2：tests/test_model_gaps.py
- **备份**：`tests/test_model_gaps.py.bak_20261103_r2_llm_test`
- **原始 SHA256**：`770AA99BE02B5796E9C4FB7C05B7ADD23EBA046DC176A313FFB0DA215D2F74EA`
- **修改后 SHA256**：`10F708FA85367E42E6679A171F1D330C4385609AC26B00D46DF2FB80CFEED111`
- **改动**：
  - `test_l1_chain_includes_l2_for_chinese`：新增 `fake_free`（raise RuntimeError("no free channel")），
    并在 `with mock.patch.object(...)` 链中加入 `mock.patch.object(self.gw, "_call_free", side_effect=fake_free)`；
    同步更新注释反映当前链 `["l1","free","l2"]`。

### 验证输出
修复后重跑两个测试文件：
```
........................                                                 [100%]
24 passed in 181.15s
```
修复后 `-k "llm"` 子集：
```
49 passed, 2496 deselected, 3 warnings in 16.10s
```
（0 failed，相邻无回归。llm_gateway.py 未修改，仅作只读参考。）

---

## B. ocr_auto_router.py:29 硬编码 F:\ 路径（P2）

### 根因
`services/ocr_auto_router.py:29` 硬编码 `_MODELS_DIR = r"F:\LoveAI_Portable\LoveAI-v2\models_local"`。
工程搬家或冻结态打包后该路径不存在，`_has_local_model()` 返回 False，
`detect_vlm_capability()` 静默降级到 `rule_based`，SR-SWA VLM 融合永不启用。

### 复现证据
```
# 修复前源码 L29
_MODELS_DIR = r"F:\LoveAI_Portable\LoveAI-v2\models_local"
```

### 修改摘要
#### 文件 3：services/ocr_auto_router.py
- **备份**：`services/ocr_auto_router.py.bak_20261103_r2_ocr_router`
- **原始 SHA256**：`53F6AC7F00A92578133E6021AD843ACDC3338ED9473492CFF62C0F20681098F1`
- **修改后 SHA256**：`669A2A5D7A16567B592117ED2BECD93FEE08C579B12B8E9DF562CA576B9B1C8D`
- **改动**（L16-L29 区域）：
  - 新增导入：`from services.runtime_paths import models_local_dir`
  - L29：`_MODELS_DIR = r"F:\LoveAI_Portable\LoveAI-v2\models_local"` → `_MODELS_DIR = models_local_dir()`
  - 注释从「模型本地根目录。」改为「模型本地根目录（随 runtime_paths 解析，冻结态/搬家后自适应）。」

### 验证输出
```
py_compile: OK
RESOLVED: F:\LoveAI_Portable\LoveAI-v2\models_local
=== Check no F:\ hardcode ===
(empty above = no hardcoded F:\ found)
```
开发态下 `models_local_dir()` 解析结果与原硬编码路径一致（`F:\LoveAI_Portable\LoveAI-v2\models_local`），
行为不变；冻结态/搬家后自动按 install_dir/app_root 解析，不再静默降级。

---

## 约束遵守
- 仅修改：tests/test_llm_gateway_v2.py、tests/test_model_gaps.py、services/ocr_auto_router.py
- llm_gateway.py 只读参考，未修改
- 未跑全量 pytest（R2 验证轮统一跑）
- 冻结区未碰

# R6 修复日志：registry.py 同类矛盾收口（free_llm_com / ovhcloud_anon / nvidia_build）

- 执行时间：2026-11-03（UTC+8）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- venv Python：`.venv\Scripts\python.exe`
- 承接：R5 已收口 huggingface_ssh（enabled_by_default=False、priority=80）；本批同口径收口另外三条 `verified_bad` 但仍默认启用的零配置条目。
- 约束遵守：未跑全量 pytest（仅 gateway 相关子集 27 项）；冻结区未碰。

## 勘察：三条的 verified 状态与可达性证据
证据来自 registry.py 内 `_PROBE_RESULTS`（2026-10-10 实测，模块内自带，非臆测）：

| 条目 | 位置 | 旧 enabled/priority | verified_status | 不可达证据 |
|---|---|---|---|---|
| free_llm_com | registry.py:158-170 | True / 2 | verified_bad | "实测 404/403, 端点可能已变更" |
| ovhcloud_anon | registry.py:172-184 | True / 3 | verified_bad | "实测 DNS 解析失败 (旧端点)；新端点 ovhcloud_kepler 实测 403 需鉴权" |
| nvidia_build | registry.py:328-340 | True / 13 | verified_bad | "实测 404, build.nvidia.com 需要 API Key" |

消费链路同 R5：`gateway/app/main.py:130-149` 启动自动注册只挑 `verified_status=="verified_ok"`，这三条本就不会被自动路由；但 `catalog_to_provider_config()` 会把 `enabled_by_default→enabled`、`priority→ProviderConfig.priority`，若被 Web UI/admin 实例化，`enabled=True` 会让不可达端点进路由表；且 free_llm_com/priority=2、ovhcloud_anon/priority=3 与可达的 llm7(2)/pollinations(3) 同档，存在抢占。

## 改动（同 R5 口径）
`gateway/app/providers/registry.py` 三条各改两键 + 补注释：

| 条目 | enabled_by_default | priority |
|---|---|---|
| free_llm_com | True → **False** | 2 → **81** |
| ovhcloud_anon | True → **False** | 3 → **82** |
| nvidia_build | True → **False** | 13 → **83** |

注释内写明实测不可达原因、沉底理由。可达的 verified_ok 条目（llm7/pollinations）保持 enabled_by_default=True 不动。

## 备份与 SHA256
- 文件：`gateway/app/providers/registry.py`
- 备份：`gateway/app/providers/registry.py.bak_20261103_r6_registry`
- 改前（=R5 改后基线）SHA256：`2D1EAED8567B39204C97572AFA6564C355E99CC6B4158666BAF56431FA0849C9`
- 改后 SHA256：`1223F25E087A3B1D5E99C57B2FB3A2D9AB9D3ABA4F9ACDDFED47F2FA9F328AB9`
- 备份文件 SHA256（与改前一致）：`2D1EAED8567B39204C97572AFA6564C355E99CC6B4158666BAF56431FA0849C9`

## 验证证据
1. `py_compile gateway/app/providers/registry.py`：OK。
2. 注册表断言（`work_logs/_r6_verify_registry.py`）输出：
   - `free_llm_com: enabled_by_default=False priority=81 verified=verified_bad -> ProviderConfig.enabled=False priority=81`
   - `ovhcloud_anon: enabled_by_default=False priority=82 verified=verified_bad -> ProviderConfig.enabled=False priority=82`
   - `nvidia_build: enabled_by_default=False priority=83 verified=verified_bad -> ProviderConfig.enabled=False priority=83`
   - `zero_config top6 = ['llm7','pollinations','ollama','lm_studio','huggingface_ssh','huggingchat']`
   - `reachable verified_ok (llm7/pollinations) still enabled=True`
   - 全部 assert 通过 → `R6 REGISTRY ASSERT OK`。
   - 关键：zero_config **top3 仍为 llm7/pollinations/ollama**，三条 verified_bad 未被挤进前列。
3. gateway 测试子集：`pytest tests/test_router.py tests/test_fallback.py tests/test_circuit_breaker.py tests/test_usage.py -q` → **27 passed**。

## 结论
三条 verified_bad 不可达端点同 R5 huggingface_ssh 口径收口：默认禁用 + priority 沉底，不再抢占可达端点；可达 verified_ok 条目不受影响。未改其它文件、未碰冻结区。

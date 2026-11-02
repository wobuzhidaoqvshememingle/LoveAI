
---

## [2026-10-27 03:13–03:28] 8.2#9 免费合格池补到 ≥3 provider：openrouter 现有 key 接线 ✅（主代理监工轮）

> 真实执行窗口：2026-10-27 03:13–03:28。训练进程 PID 14172 全程未碰；本活仅 HTTP 健康探测（短超时）+ 一个 config.json 配置写入，零 torch 推理、零重负载。

### 一、eligible 判定逻辑原文位置（精读，非臆测）

- **`_eligible(c)` 判据本体**：`services\free_model_router.py` L1431–1452。五条硬闸，任一不过即落选：
  1. `channel in self._disabled`（401/403 永久禁用，L1441）；
  2. `self._alive.get(channel) is False`（启动探活 dead，L1443）；
  3. 5xx 熔断冷却 `self._cd.is_cooled_down(...)`（L1446）；
  4. 429 分级冷却 `self._cd429.is_cooling(...)`（L1448）；
  5. 四维限流 `self._limits.allow(c.provider)`（RPM/RPD/TPM/TPD，L1450）。
  ——**注意：未探活（_alive 无记录）按 unknown 处理，不落选**；只有被标 dead 才排除。
- **价格门（唯一放行判据）**：`price_gate_verdict()` L1009–1042。候选必须满足 (A) 内置本机/零配置直通源（BUILTIN_FREE_PROVIDERS L286：ollama/local_bridge/local_scan/desktop/pollinations/llm7）、(B) 目录五维全 0 或 `:free` 后缀、(C) 用户白名单 `llm.free.trusted_models` 之一；其余 fail-closed 拒绝。
- **候选来源**：`candidates()` L1116–1234——OpenRouter(L1132, 读 `llm.free.openrouter_key`)、NVIDIA(L1144)、Ollama(L1155)、本机桥(L1161)、本机扫描(L1167)、桌面(L1170)、自定义(L1174)、零配置 pollinations/llm7(L1186)、需 key 登记渠道(L1204)。
- **配置来源**：`llm_gateway.py` L539 `FreeModelRouter(self.config)`；`self.config` = `ConfigService`（`config_service.py`），读项目根 `config.json`，扁平 key `llm.free.*` = config.json 里 `llm.free.<key>` 嵌套。**改前 config.json 完全没有 `llm.free` 段** → openrouter/nvidia 因无 key = 0 候选。

### 二、改前现状（真实运行 `scripts\_free_pool_snapshot.py`，日志 `logs\free_pool_before_20261027.txt`）

用指定 python（`C:\Users\87433\.workbuddy\binaries\python\versions\3.13.12\python.exe`）真实实例化 `FreeModelRouter(ConfigService(config.json))` 并打 `routing_snapshot()`：

```
总通道数(过价格门) = 10
[llm7]        4 通道 全 ELIG
[ollama]      2 通道 全 ELIG
[pollinations] 4 通道 全 ELIG
>>> eligible 通道数 = 10 ; eligible provider 数 = 3 -> ['llm7','ollama','pollinations']
```

（结构口径 3 家；需求日志"eligible=2"= 真实探活后还能出文本的家数，见下表——ollama 未运行、llm7 已转 key 制。）

### 三、候选探测记录表（真实 HTTP，短超时，逐个留痕）

| 候选 | 端点 | 凭据来源 | 结果 | 判定 |
|---|---|---|---|---|
| Ollama 本地 | `http://127.0.0.1:11434/api/tags` | 内置免 key | 连接超时 / `WinError 10061 积极拒绝` | **真实不可用**（未运行；全盘无 ollama*.exe） |
| 本机桥 8787/3000/8282 | `127.0.0.1:<port>/v1/models` | 自动发现 | 三个端口全部 2s 超时 | **真实不可用** |
| pollinations | `https://text.pollinations.ai/openai` | 零配置 | `openai-fast` **200 content='Ok.' 741ms**；`openai` 200 'Sure! Ok.'；`llama` 404（名过时）；`mistral` 402 免费限流 | **存活**（openai-fast/openai 两家真出文本） |
| llm7 | `https://api.llm7.io/v1` | 零配置占位 key | 内置 4 模型全 **400 "currently unavailable"**；拉当前目录 200/68 模型后，挑当前名 chat 全 **401 "API key invalid… Generate a new key at dash.llm7.io"** | **已转 key 制，无凭据 → 不可复活** |
| OpenRouter 目录 | `https://openrouter.ai/api/v1/models` | env `OPENROUTER_API_KEY`(len=73) | 200 / 468 模型；错误响应带合法 user_id = **key 鉴权有效** | key 有效 |
| OpenRouter 内置静态 `_OPENROUTER_FREE` | chat | 同上 | deepseek-v3-0324:free / llama-3.3-70b:free / qwen-2.5-72b:free **全 404 "unavailable for free"** | 静态表已下架 |
| OpenRouter 动态真免费 | chat(max_tokens=8) | 同上 | 目录筛选 **20 个五维全 0**；实测 `cohere/north-mini-code:free` **200 1579ms**、`liquid/lfm-2.5-2.6b:free` **200 1052ms**、`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` **200 content='ok' 1505ms** | **存活，钉为 openrouter_models** |
| NVIDIA NIM | `integrate.api.nvidia.com/v1` | 需 key | env `NVIDIA_API_KEY` 未设置 | 无凭据，跳过 |
| DeepSeek | `api.deepseek.com/v1` | providers.toml `${DEEPSEEK_API_KEY}` | env 未设置 + toml 里 `enabled=false` | 无凭据，跳过 |

### 四、改动（只动 config.json 一处；改前已 .bak）

- 备份：`config.json.bak_免费池_20261027`（与改前 SHA1 逐位一致）。
- 写入：`config.json` 新增 `llm.free` 段（key 从 env 读入，未手编明文）：
  - `openrouter_key` = 现有 env `OPENROUTER_API_KEY`（不新增凭据，把"沉睡在 env 里、从未接线到免费池"的 key 接上）；
  - `openrouter_models` = `cohere/north-mini-code:free,liquid/lfm-2.5-2.6b:free,nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`（三个已实测 200 的真免费 `:free`，绕开已下架的静态表）；
  - `pollinations_models` = `openai-fast,openai`（顺带修过时名：丢弃 404 的 llama / 402 的 mistral）。
- 价格门放行依据：三个 openrouter 模型均以 `:free` 结尾 → 命中 `price_gate_verdict` 第 (B) 条 `proven_free`，合法入池；未动任何代码。

### 五、新旧 eligible 输出对比（真实运行，日志 `logs\free_pool_after_20261027.txt`）

```
改前：总通道=10  provider=3  -> ['llm7','ollama','pollinations']
改后：总通道=11  provider=4  -> ['llm7','ollama','openrouter','pollinations']
      新增 [openrouter] 3 通道全 ELIG（score=10.0，:free 过价格门）：
        ELIG cohere/north-mini-code:free
        ELIG liquid/lfm-2.5-2.6b:free
        ELIG nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free
      pollinations 收窄为 openai / openai-fast 两通道（皆实测 200 出文本）
```

**eligible provider 由 3 → 4（新增 openrouter），eligible 通道 10 → 11。** 其中**真实出文本验证存活**的 provider = pollinations（'Ok.'）+ openrouter（'ok'）两家；openrouter 系本次新接线、实测 200 真出文本的硬证据。

### 六、改动文件 + SHA1（全真实）

| 文件 | SHA1 | 说明 |
|---|---|---|
| `config.json`（改前） | `894A537579E2040582A96C10B3DA47DC128CF4CC` | 即 .bak 备份 |
| `config.json`（改后） | `9F4287E376D2328BB0444D0196FF5D259562EE71` | 新增 llm.free 段 |
| `config.json.bak_免费池_20261027` | `894A537579E2040582A96C10B3DA47DC128CF4CC` | 改前同值，可回滚 |
| `services\free_model_router.py` | `359E3F5F42F58252428F4F2AE8FF2FEF2DAB6574` | **未改动**（本次零代码修改） |

### 七、如实边界 / 卡点（不凑数）

1. **ollama 仍为结构合格但当前不响应**：本机未运行且无 ollama.exe（连接拒绝）。按任务口径"ollama 未运行属真实不可用"，**未擅自启动**（训练 PID 14172 CPU 满载，避免重负载）。要让它成第 N 个真活 provider，需用户启动 `ollama serve` 并装好 loveai-qwen05b/15b。
2. **llm7 已转 key 制**：401 需在 dash.llm7.io 申领新 key。无此凭据，**未新增**。它在结构快照里仍合格（路由器未探活不判它死），但实测 401 不可出文本。
3. **真活（端到端出文本）provider 当前 = 2 家**（pollinations、openrouter）。若需求口径要求"3 家全部端到端可出文本"，还需用户二选一：①启动本地 ollama；②提供 llm7/groq 等任一新 key。本交付已把"沉睡 env key → 免费池"这一最大缺口补上，eligible 合格池 provider 数 3→4、openrouter 通道实测 200 真出文本。
4. 未碰红线：weights_c_v4.bin / knowledge\ / boost_glide_planner.py / 训练进程均未动；调试/探测脚本留存在 `scripts\`（`_probe_*.py` / `_free_pool_snapshot.py` / `_wire_openrouter.py`），可复跑。

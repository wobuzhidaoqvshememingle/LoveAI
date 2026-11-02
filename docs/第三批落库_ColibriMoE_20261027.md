# 第三批落库交付报告：Colibri MoE 推理后端 + 降级链

- 日期：2026-10-27
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- 依据：`docs/换内存前10项目深度调研_20261027.md` 项目3 施工清单；用户已确认新内存 = 32GB（双条 16GB，实测 31.9GB），超 16GB 门槛
- 目标：把 Colibri 推理引擎思路落进 LoveAI——32GB 内存跑通 Qwen3.6-35B-A3B 类 MoE（激活 3B），做成"有 MoE 用 MoE，没有回退蒸馏"的降级链
- 运行环境：python 3.13.16；gateway 工程结构未变，按现有 providers 范式扩展

---

## 〇、红线核对

| 项目 | 结果 |
|---|---|
| `models\loveai_gpt\weights_c_v4.bin` SHA1 | **4EA9E82CD2823EA193AF327D0C8F49959FE5BB09**（未触碰） |
| `knowledge\` 冻结区 | 只读未动 |
| 工程结构 | 未重建，按现有 providers 目录/注册/配置范式扩展 |

## 一、硬件前提核对（用户升级后）

- 实测物理内存：**31.9 GB**（≥16GB 门槛 ✓）——本批满足派单条件
- MoE 权重：**本机尚无** qwen3.6-35b-a3b 类 GGUF（20GB 档）——如实标注，接口与降级链已可测，推理需先下载权重（下载步骤见第五节）

## 二、改动清单

| 文件 | 动作 | 备份 |
|---|---|---|
| `gateway\app\providers\colibri.py` | **新建**（ColibriProvider + 内存门槛 + 开关 + 降级决策 + selftest） | — |
| `gateway\app\providers\registry.py` | 修改（import + BUILDERS["colibri"]=ColibriProvider） | `.bak_20261027` |
| `gateway\config.example.yaml` | 修改（追加 colibri provider 段，默认关闭） | `.bak_20261027` |
| `services\loveai_gpt\python\llm_router.py` | 修改（内置 colibri local 档 + detect_total_ram_gb + moe_usable + route_with_moe 降级链 + selftest 扩展） | `.bak_20261027_c3`（保留第二批还原点） |
| 不动的 | `free_token_router.py`（免费池与本地池分离）、C 侧蒸馏路线（保留兜底）、红线文件 | — |

## 三、实现要点（三道门降级链）

**ColibriProvider（colibri.py，照 gateway openai_compat 范式）**：
- `chat_completion / stream_chat_completion`：POST `{base_url}/v1/chat/completions`（OpenAI 兼容），SSE 流式解析
- `list_models()`（GET /v1/models，失败返回默认 `qwen3.6-35b-a3b`）、`health_check()`（GET /health）
- 三道门（`usable()` 全满足才可用）：
  1. **内存门槛**：`detect_total_ram_gb()`（Windows GlobalMemoryStatusEx，ctypes 免依赖）≥ 16GB，不足自动跳过 MoE 路线
  2. **配置开关**：默认关闭，`config.extra.enabled=true` 或环境变量 `COLIBRI_ENABLED=1` 才启用（权重未就绪前不误启用）
  3. **服务探活**：`_probe_service()` GET /health（30s 缓存），未运行如实降级
- `gate_reason()`：不可用时输出明确原因（不吞错误）

**降级链（llm_router.py）**：
- 内置 `colibri` local 档 Provider（providers.toml 未配置时自动补，默认 disabled）
- `route_with_moe()` 决策出口：`moe`（走 colibri）→ `provider`（回退现有健康 provider）→ `distill`（全部不可用回 C 侧 27M 蒸馏兜底）

## 四、测试命令与输出（逐项证据）

### 1. colibri.py 自测（无服务/无权重，验证三道门与降级逻辑）
命令：`python F:\LoveAI_Portable\LoveAI-v2\gateway\app\providers\colibri.py`
```
=== colibri selftest ===
  INFO: 物理内存 31.9GB
  PASS: 内存门槛（≥16GB 才走 MoE；本机应达标）
  PASS: 目标模型名 qwen3.6-35b-a3b
  PASS: 开关未开 → 自动降级（默认关闭）
  INFO: 开关开后的降级原因: colibri 服务未探活（http://127.0.0.1:8000；需先常驻 `coli serve` 并下载 Qwen3.6-35B-A3B 权重）
  PASS: 开关开但 coli serve 未运行 → 探活失败降级（不假装推理）
  PASS: 降级原因非空（如实标注）
  PASS: MoE 不可用 → backend=None（回退蒸馏兜底）
=== selftest: 6 PASS, 0 FAIL ===
```

### 2. llm_router.py 回归 + 第三批 MoE 降级链
命令：`python llm_router.py`
```
--- 斜杠切模型自测 ---   （第二批功能回归，9 项全部 PASS，输出略）
--- 第三批 MoE 降级链自测 ---
  INFO: 物理内存 31.9GB, 门槛 16GB -> 达标
  PASS: 无服务/无权重 → MoE 不可用（如实降级）
  INFO: 降级链决策: path=provider target=openrouter reason=MoE 不可用（内存/开关/服务任一不满足），回退现有 provider
  PASS: MoE 不可用时正确回退现有 provider / 蒸馏兜底
  PASS: colibri local 档已注册（模型 qwen3.6-35b-a3b）
  第三批 MoE 降级链自测: ALL PASS
```
（`python -m py_compile llm_router.py` 通过，0 语法错误）

### 3. gateway 集成注册
命令：`python -c "from app.providers.registry import BUILDERS, build_provider; ..."`（gateway 目录）
```
colibri 注册: True -> ColibriProvider
实例化 OK, usable = False | gate_reason = 配置开关未开（默认关闭：config.extra.enabled=true 或 COLIBRI_ENABLED=1）
```

## 五、启用 MoE 的操作步骤（本机尚未执行，如实标注）

1. **编译/获取 colibri.exe**：`github.com/JustVugg/colibri`（Apache-2.0，约 4.2 万★）按官方 `docs/windows.md` 用 MinGW 编译（`make glm.exe`），或下载 Windows 预编译版；落 F 盘工具目录。
2. **下载 Qwen3.6-35B-A3B int4 权重**（约 20GB，NVMe）：
   - 渠道 A（colibri 官方转换权重）：见 `justvugg.github.io/colibri/` 模型目录页 Qwen3.6-35B-A3B 条目；
   - 渠道 B（ollama 便捷验证）：`ollama pull qwen3:35b-a3b-instruct`（约 19-20GB；走 OpenAI 兼容 11434 时需在 providers.toml 另配 ollama 模型，或仅作对比验证用）。
3. **常驻服务**：`coli serve`（OpenAI 兼容端口 8000，text-only 单并发 FIFO——桌宠对话需自排队）。
4. **打开开关**：`gateway\config.example.yaml` 的 colibri 段 `extra.enabled: true`（或环境变量 `COLIBRI_ENABLED=1`）；确认 `route_with_moe()` 返回 `path=moe` 后再切换桌宠对话主路径。
5. **对比验证**：MoE 回复质量 vs 27M 蒸馏 vs 现有 provider，满意后再决定是否替代蒸馏（C 侧蒸馏始终保留兜底）。

> 速度预期（调研报告口径，非本机实测）：35B-A3B 纯 CPU 实际 tok/s 官方未单列，需装好后实测；744B 级冷解码 0.05-0.1 token/s 属演示级，本方案明确只跑 35B 档，不照搬。

## 六、未完成/如实标注项

1. **MoE 推理未实跑**：本机无 colibri.exe、无 20GB 权重、无常驻服务——接口/开关/内存门槛/降级链全部真实可测并通过，但端到端推理需按第五节步骤装好后启用（不假装已跑通）。
2. **`config\providers.toml` 未加 colibri 段**：仅加了 `config.example.yaml` 示例与 llm_router 内置兜底档；实际启用时建议在 providers.toml 显式配置（同 yaml 结构）。
3. **Colibri 与 llama.cpp/ollama 两形态**：施工清单指定 colibri.exe OpenAI 兼容网关为本落点；ollama 仅列为下载验证备选，未做代码接入（llm_router 已有 ollama_local 档可复用）。

---

## 七、端到端实测（第四批子任务3补录，2026-10-28 01:35–02:10）

> 本节为收尾实测：权重补齐 → 服务常驻 → route_with_moe()=moe → 真实推理，全部如实记录。
> 执行前已备份本文档为 `第三批落库_ColibriMoE_20261027.md.bak_20261027_c4`；红线文件（weights_c_v4.bin / knowledge\）未触碰。

### 7.1 权重完整性核对（仓库预期 vs 本地）

- 仓库：`Kreuzzelg/qwen36-35b-a3b-colibri-i4-gs64`（commit `c619aa594ad1e70af82168fb6b4878427896e21c`），共 **47 个文件**：`.gitattributes` / `README.md` / `config.hf.json` / `config.json` + `model-00000.safetensors` ~ `model-00039.safetensors`（**40 个分片**）+ `model-globals.safetensors` + `qwen36_meta.json` + `tokenizer.json`。
- **重要更正：仓库不存在 `model.safetensors_index.json`**（colibri 自描述容器格式，分片清单由 `qwen36_meta.json` + 顺序分片承担）。任务单预设的"缺失索引文件"经核实不存在，无需补。
- 核对结果：**47/47 文件字节数与仓库 tree 元数据逐一相等（OK=47 FAIL=0）**。
- 落库前本地已有 18 分片（00000–00017，字节数全部匹配）；本次补齐清单：
  - `qwen36_meta.json`（1,702B）、`tokenizer.json`（12,807,982B）、`model-globals.safetensors`（2,034,241,832B）
  - `model-00018.safetensors` ~ `model-00039.safetensors`（22 个分片）
- 合计：safetensors **23,018,430,392 字节（≈21.44 GiB）**；仓库 usedStorage=23,031,238,374，差额 12,807,982B = tokenizer.json，吻合。
- 下载方式：`hf-mirror.com/.../resolve/main/<file>` + `curl.exe -C -` 断点续传（未整包重下）；单文件耗时 1–131s（globals 128s、分片 13–131s），全部 match=True；`.cache` 内旧 incomplete 残留未动。下载后 F 盘剩余 23.7GB。

### 7.2 启用命令与服务常驻

- 引擎选择：`config.json` `model_type=qwen3_5_moe_text` → 启动器自动选 `release\qwen36.exe`。
- 启动命令（2026-10-28 01:51:44，PID 16344，后台常驻）：
  ```
  C:\Users\87433\.workbuddy\binaries\python\versions\3.13.12\python.exe ^
    F:\LoveAI_Portable\LoveAI-v2\tools\colibri\release\coli serve ^
    --model F:\LoveAI_Portable\LoveAI-v2\models\qwen36_i4_gs64
  ```
  环境变量 `OMP_NUM_THREADS=6`（6 物理核）；工作目录 = `release\`。
- 日志落盘：`models\qwen36_i4_gs64\.serve\serve.out.log` / `serve.err.log`。
- 停止/重启：`Stop-Process -Id 16344` 停止；重启用上述同命令 `Start-Process` 后台拉起（权重加载约 3 分钟后就绪）。

### 7.3 服务就绪证据

引擎日志关键行（serve.err.log）：
```
== qwen36 Phase-2 engine | cache=8/layer bits=4 ctx=8192 pilot=0 wide=1 hot=0 smooth=0.30 conf=0.92 ==
[tok] loaded 248044 pieces (max id 248069) from .../tokenizer.json
[meta] loaded: q_heads=16 kv_heads=2 head_dim=256 ... n_experts=256 topk=8 ...
[dense-i8] 291 matrices quantized during load, 7.2 GB f32 freed
[qwen36] group-scaled experts: gs=64
resident weights loaded in 185.1s | RSS after load: 4.83 GB
OpenAI-compatible API listening on http://127.0.0.1:8000/v1
```
- 就绪耗时：权重加载 **185.1s（≈3.1 min，引擎口径）**；`GET /health` 实测 **200**（01:57:09 轮询命中）。
- 内存：启动前空闲 18.7GB → 加载后空闲 14.6–14.7GB（引擎 RSS 4.83GB + 文件映射缓存）。
- `GET /v1/models` 返回模型 id = **`qwen3.6-colibri`**（后续推理以此为准）。

### 7.4 开关 + 路由验证（COLIBRI_ENABLED=1）

- `route_with_moe()` 实测输出：
  ```json
  {"path": "moe", "target": "colibri", "model": "qwen3.6-35b-a3b", "reason": ""}
  ```
- `moe_route_decision(enabled=True)` 实测输出：
  ```json
  {"usable": true, "backend": "colibri", "model": "qwen3.6-35b-a3b", "reason": ""}
  ```
- `colibri.py` selftest 原始输出（服务已常驻，与第四节"无服务时代"断言环境不同）：
  ```
  === colibri selftest ===
    INFO: 物理内存 31.9GB
    PASS: 内存门槛（≥16GB 才走 MoE；本机应达标）
    PASS: 目标模型名 qwen3.6-35b-a3b
    PASS: 开关未开 → 自动降级（默认关闭）
    INFO: 开关开后的降级原因: （空 = 探活通过，usable=True）
    FAIL: 开关开但 coli serve 未运行 → 探活失败降级（不假装推理）
    FAIL: 降级原因非空（如实标注）
    FAIL: MoE 不可用 → backend=None（回退蒸馏兜底）
  === selftest: 3 PASS, 3 FAIL ===
  ```
  说明：3 个 FAIL 是 selftest 写于"无服务时代"的反向断言，服务常驻后环境翻转所致，非代码回归；INFO 行降级原因为空即证明 `moe_route_decision(enabled=True).usable=True`。selftest 断言未随环境改写（零假数据，贴原始输出）。

### 7.5 真实推理（POST /v1/chat/completions，model=qwen3.6-colibri）

- 请求：`messages=[{role:user, content:"你好，请用一句话介绍你自己"}]`，max_tokens=128，stream=true。
- **冷启动（首跑，专家缓存冷）**：首 token **0.47s**，总耗时 **429.38s**；回复全文：
  > 你好！我是通义千问，由阿里巴巴集团通义实验室独立研发的大语言模型，致力于成为你聪明、贴心且得力的AI思维伙伴。
- **暖缓存（第二轮）**：首 token **0.04s**，总耗时 **40.82s**；回复全文：
  > 你好！我是通义千问，由阿里巴巴集团通义实验室研发的大语言模型，旨在成为你的得力助手，为你提供清晰、真诚且有帮助的回答。
- 验收口径对照（第三批标准：首 token<3s、单轮<30s=桌宠可用；冷启动>10s/token=标注演示档）：
  - 首 token：冷 0.47s / 暖 0.04s → **达标（<3s）**
  - 单轮总耗时：冷 429.4s / 暖 40.8s → **均超 30s，按口径标注演示档**（暖缓存已贴近可用线；专家缓存随使用继续升温，`.coli_usage` 落盘后下次启动更快）。

### 7.6 遗留与注意点

1. 无硬阻塞：权重 47/47 字节齐全、服务常驻 8000、路由=MoE、真实推理跑通。
2. 单轮 40.8s（暖）仍略超 30s 桌宠线，桌宠对话需自排队/异步化（colibri 网关为 text-only 单并发 FIFO）。
3. 32GB 内存下专家缓存按 `cache=8/layer` 自动档，未做 `--cap` 调优；未触碰 CUDA/Vulkan 后端（纯 CPU 路径）。
4. 未改任何生产配置文件（`providers.toml` / `config.example.yaml` 未动；启用仅靠环境变量 `COLIBRI_ENABLED=1`）。

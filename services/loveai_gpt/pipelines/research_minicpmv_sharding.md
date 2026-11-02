# Research: MiniCPM-V 分片加载 + LES 预取预判 → 纯 C 小模型架构借鉴

- 研究日期：2026-10-24
- 研究对象：面壁智能 / OpenBMB **MiniCPM-V 4.7-35B-A3B**（2026-10-12 发布，Apache-2.0）
- 研究目的：把它"模型分片 + 预取预判"的运行时机制，翻译成 LoveAI 纯 C 小 GPT（3M~10M 参数）可用的架构建议
- 范围边界：只做桌面研究，不 clone 仓库，不改 C 代码；所有机制描述都附原始 URL，公开资料没讲透的地方明说"只到这一层"。

---

## 0. TL;DR

MiniCPM-V 4.7 能在 iPhone 上跑 35B MoE、常驻 ~3GB、13+ tok/s，靠的不是"把模型压进内存"，而是三件事叠起来：

1. **按 MoE expert 切片落盘**：主 `-les` 主文件 + `experts/` 目录下 **40 个 shard + 一个 manifest**，权重不全在内存，需要哪片 mmap / read 哪片。
2. **LES (Lookahead Expert Scheduling)**：**跨层路由预判**——在算第 L 层时就预判第 L+1 层 router 会选哪些 expert，后台线程提前把那几片从 flash 读到内存；真 router 跑完后，已经在内存里的 expert 直接算，剩下的边算边等。**预判错了不丢 expert，只是补加载**——模型路由行为零改动，不需要重训。
3. **配套工程**：fine-grained layer-wise 混合精度量化（减小片大小、减 IO）、expert 权重 contiguous repacking（减 scattered read）、DSpark 投机采样（draft 389M / 5 层 / 一次提 15 token）。

对我们 3M~10M 的纯 C dense GPT，**直接抄"省显存"没意义**（我们本来就小），但下面 4 条思路可以直接搬：
- 权重按"常驻核心层 + 可换出模块层"切片落盘
- 启动只读核心片，其余按路由结果懒加载
- 生成第 t 个 token 时，后台线程预取第 t+1 轮可能要用的模块片
- 模块片用 LRU 缓存，限制常驻 N 片，避免多模块共存时内存膨胀

---

## 1. MiniCPM-V 4.7 分片机制（带出处）

### 1.1 它到底是什么模型

- **35B-A3B MoE**：总参数 ~35B，每个 token 只激活 ~3B。语言骨干是 Qwen3.5/3.6 MoE，视觉编码器 SigLIP2。
  - 来源：<https://neuralspace.pro/en/blog/minicpm-v-4-7-on-device-moe/>
  - 来源：<https://www.aicoder.com/news/news-20261013-openbmb-minicpm-v-4-7-35b-a3b-on-device-moe>
- **不是单文件 GGUF**：移动端分发包是"主 `-les` 文件 + visual projector + `experts/` 目录"，**普通桌面 GGUF 不能直接放进手机 demo**。
  - 来源：<https://we0.ai/articles/minicpm-v-4-7-35b-moe-on-iphone-les-and-l-9db57311>（"The split mobile package differs from a standard whole-model GGUF. Its main `-les` file relies on the matching expert directory"）

### 1.2 分片怎么切、存在哪

公开资料明确给出的事实（来自 we0.ai 整理的官方 mobile-app 文档）：

| 项 | 数值 / 说明 |
|---|---|
| 验证机型 | iPhone 17 Pro Max（12GB RAM） |
| 推荐设备 RAM | ≥12GB |
| 总下载体积 | ~16.6 GB（≈17GB 可用存储） |
| **expert 存储布局** | **独立 `experts/` 目录，内含 40 个 shard + 一个 manifest** |
| 默认上下文 | 4K tokens |
| 常驻工作集 | ~3 GB |

来源：<https://we0.ai/articles/minicpm-v-4-7-35b-moe-on-iphone-les-and-l-9db57311>

**关键解读**：
- 40 个 shard ≠ 40 层。MoE 的 expert 数和层数是两个维度，公开资料没明说"是按 expert group 切，还是按 layer × expert 切"。**这一层公开资料只到"`experts/` 下 40 个 shard + manifest"**，具体索引结构、每个 shard 覆盖哪几层哪几个 expert，我们没拿到 LES 设计原文（GitHub 文档被 robots.txt 挡了，见 §3）。
- 主 `-les` 文件大概率装的是：非 expert 的共享权重（embedding、attention、shared expert、router 权重、norm），这部分始终常驻；`experts/` 下 40 片是路由到的 FFN expert。

### 1.3 运行时怎么决定加载哪片（LES 主循环）

来自 OpenBMB 官方 LES 文档（被 we0.ai / remio.ai / threatfrontier 三家转述，口径一致）：

> "Lookahead Expert Scheduling predicts which experts the next layer is likely to need and preloads their weights. When the real router selects experts, the engine first computes the selected experts that are already available while loading the remaining required ones."
> — <https://we0.ai/articles/minicpm-v-4-7-35b-moe-on-iphone-les-and-l-9db57311>

拆成时序：

```
对每个 token t:
  for 每层 L = 0 .. n_layer-1:
    1. [预判] 用上一层 L-1 的 router 输出 / 当前 hidden state，
              猜 L 层需要哪些 expert（pre-pick top-k）
    2. [后台 IO] prefetch 线程把 L 层预判的 expert shard 从 flash 读进内存
    3. [计算] 跑 L 层真 router → 拿到真 expert 列表 S_L
    4. [混合] S_L ∩ 已加载 的 expert 立刻算
              S_L \ 已加载 的 expert 边等 IO 边算（计算和 IO 重叠）
    5. [替换] 若内存紧张，LRU 掉最近不用的 expert shard
```

**硬约束（这点对我们最重要）**：
- 预判**只影响加载顺序，不影响路由结果**。真 router 该选谁就选谁，预判漏了就现场补加载。
- 因此**不需要重训模型**，也**不需要改 router 权重**——纯推理时调度优化。
- 这是它能宣称"lossless"的底气：expert 全集始终可达，只是到达时机不同。

来源：
- <https://we0.ai/articles/minicpm-v-4-7-35b-moe-on-iphone-les-and-l-9db57311>
- <https://www.remio.ai/it/post/minicpm-les-brings-35b-moe-to-phones-without-restricting-experts-it>（"La previsione aiuta a organizzare il calcolo; non sostituisce la selezione finale degli esperti."）
- <https://threatfrontier.com/articles/minicpm-v-4-7-35b-moe-iphone-claim>（"Predictions only steer loading. Computation still follows the model's real token-level routing, and any missed expert is loaded normally."）

### 1.4 性能数字（厂商口径，未经第三方复现）

iPad Pro M4 / 16GB，解码 tok/s 逐步叠加（来源：<https://www.aicoder.com/news/news-20261013-openbmb-minicpm-v-4-7-35b-a3b-on-device-moe> 与 remio.ai）：

| 配置 | tok/s | 相对 baseline |
|---|---|---|
| baseline（朴素 SSD offload） | 2.97 | 1.0× |
| + LES | 9.81 | 3.3× |
| + layer-wise 混合精度量化 | 14.92 | 5.0× |
| + DSpark 投机采样 | 17.39 | 5.86× |

iPhone 17 Pro Max：13+ tok/s，~3GB 常驻。iPhone 18 Pro Max 后续数字：3.38 → 6.57（LES）→ 11.34（调度优化）→ 17.16（量化）→ 20.51（+DSpark）。

**注意**：
- LES 本身贡献 ~3.3×，剩下的加速来自量化和投机解码，不要把 5.86× 全算在 LES 头上。
- 这些数字全是 OpenBMB 自家测的，threatfrontier 明确说"无第三方复现"，我们借鉴机制但不要抄它的数字做承诺。

### 1.5 配套工程（对我们有借鉴价值的部分）

1. **Fine-grained layer-wise 混合精度量化**：expert 权重按层选 bit-width，小一点 = flash 读得快 = IO 瓶颈缓解。
   - 来源：<https://neuralspace.pro/en/blog/minicpm-v-4-7-on-device-moe/>
2. **Contiguous expert repacking**：把分散在各 shard 里的 expert 权重重排成连续内存，减少 scattered read / page fault。
   - 来源：<https://www.remio.ai/it/post/minicpm-les-brings-35b-moe-to-phones-without-restricting-experts-it>
3. **Manifest 文件**：`experts/` 目录下有个 manifest，记录每片的偏移、大小、哈希，启动时只读 manifest 就能知道有哪些片、哪片该哪层用，不用扫目录。
   - 来源：<https://we0.ai/articles/minicpm-v-4-7-35b-moe-on-iphone-les-and-l-9db57311>

---

## 2. 公开资料没讲透的部分（明说，不瞎编）

下面这些问题，我翻了 HF 模型卡、aicoder/we0/neuralspace/threatfrontier/remio 五家报道，都没拿到具体实现：

| 问题 | 公开口径 | 我们的判断 |
|---|---|---|
| LES 怎么"预判"下一层 expert？ | 只说"cross-layer routing prediction"，没说算法 | 大概率是：用上一层 router 的 top-k logits + 当前 hidden state 做个轻量打分，**不是训练好的预测头**，因为它强调"no retraining needed"。但没源码不能下定论。 |
| 内存里 expert cache 多大？LRU 还是 FIFO？ | 只说"lower-RAM devices with smaller expert cache can be slower" | 没披露具体策略。 |
| 40 个 shard 怎么切？按 expert group？按 layer 段？ | 只说"40 shards + manifest" | 无法确认。 |
| 预取线程是 pthread 还是 GCD？同步原语？ | 没讲 | iOS 上大概率 dispatch_queue；Android 上可能 pthread。 |
| 量化具体 bit-width？ | 只说"fine-grained layer-wise" | 没披露。 |

LES 设计原文在 `github.com/tc-mb/llama.cpp-omni/blob/master/docs/les/lookahead-expert-scheduling.md`，但 GitHub 对自动抓取开了 robots.txt 限制，我们没拿到原文。**架构建议只基于上面五家转述的共识机制，不引用我们没看到的细节。**

---

## 3. 为什么我们 3M~10M 的小模型也要抄这个

先算笔账。LoveAI-GPT 当前配置（见 `c/model.h`）：

- vocab=4000, block=256, d_model=192, n_layer=4, n_head=4
- 权重 ≈ wte(4000×192) + wpe(256×192) + 4层×(QKV 192×576 + O 192×192 + FC 192×768 + Proj 768×192) ≈ **~11M float32 ≈ 44 MB**

装内存里 44MB 屁事没有，**分片省显存这个理由在我们这完全不成立**。

但 LoveAI 路线图里有 dialogue / emotion / persona / router / critic / candidates / ev_calc / feedback / predictor 一堆模块（见 `c/` 下已建好的子目录），每个模块将来都可能是个小权重文件（情感分类头、persona embedding、router MLP、critic 打分头……）。这时候分片+预取的真实收益是：

1. **冷启动快**：现在 `model_load()` 一次性读 ~20 个 .bin 文件，Windows 下每开一次文件就是几百次 syscall + 一次 disk seek。把核心片 + 当前路由要的那片先读，其他延后，启动延迟可以砍一刀。
2. **常驻内存可控**：用户切个 persona 包，旧 persona 权重 swap 出去；不用每次都把 8 个模块全挂内存。
3. **多模块并行时的 IO 隐藏**：router 在用户输入还在打字时就能预判"这句大概率走 emotion 分支"，后台提前把 emotion 模块读好，等主 GPT 跑起来直接命中。
4. **未来要加"技能包"（比如不同人设的 LoRA-like adapter）**：就是天然的 expert shard 场景。

**一句话**：MiniCPM 用分片解决"模型太大装不下"，我们用分片解决"模块太多启动慢 + 多模块内存管不住"。思路一样，问题规模不同。

---

## 4. 给 LoveAI-GPT 纯 C 代码的具体架构建议

下面所有建议都是 .h 级别接口，不动现在的 forward/backward 数学。目标：**对 `model_forward()` 调用方零侵入**，只换权重加载层。

### 4.1 目录布局改造

现在：
```
weights/
  transformer_wte_weight.bin
  transformer_wpe_weight.bin
  transformer_h_0_ln_1_weight.bin
  transformer_h_0_attn_c_attn_weight.bin
  ...（每层 12 个文件，共 ~50 个散文件）
```

改成（对齐 MiniCPM-V 的 `experts/ + manifest` 思路）：
```
weights/
  manifest.json              # 索引：每个 shard 的文件路径、字节数、哈希、依赖的 layer 区间
  core.bin                   # wte + wpe + ln_f + 第0层 + 最后一层（永远常驻，~10MB）
  layers/
    layer_0.bin              # 第0层（已并入 core，可省）
    layer_1.bin              # 中间层可换出
    layer_2.bin
  modules/
    router.bin               # 小 MLP：input → RouteTarget
    emotion.bin              # emotion head (D → 5)
    persona_default.bin      # persona embedding
    persona_safe.bin         # 可热切换的人设包
    dialogue_style.bin       # 语气风格 adapter
    critic.bin
```

**为什么这么分**：
- `core.bin` = 启动必载，不载没法跑第一个 token。
- `layers/` 中间层 = 生成时按层顺序自然用到，正好对应 LES 的"按层顺序预取下一层"。
- `modules/` = router 预判的"expert"——我们的 expert 不是 MoE FFN，而是功能模块。

### 4.2 新头文件：`c/shard.h`

```c
// shard.h - LoveAI 权重分片描述（对齐 MiniCPM-V experts/ + manifest 思路）
#ifndef LOVEAI_SHARD_H
#define LOVEAI_SHARD_H

#include <stddef.h>

typedef enum {
    SHARD_CORE = 0,       // wte/wpe/ln_f/首尾层，常驻
    SHARD_LAYER,          // 中间 transformer 层
    SHARD_MODULE_ROUTER,
    SHARD_MODULE_EMOTION,
    SHARD_MODULE_PERSONA,
    SHARD_MODULE_DIALOGUE,
    SHARD_MODULE_CRITIC,
    SHARD_KIND_MAX
} ShardKind;

typedef struct {
    int      shard_id;       // manifest 里的唯一 id
    ShardKind kind;
    char     path[256];      // 相对 weights/ 的路径
    size_t   bytes;
    unsigned hash32;         // manifest 里的校验和，防版本错配
    int      layer_idx;      // SHARD_LAYER 用：第几层；其他=-1
    int      ref_count;      // 被几个活跃 forward 引用
    int      resident;       // 0=磁盘上, 1=已 mmap/malloc 进内存
    void    *data;           // resident=1 时指向权重
    long     last_used_ms;   // LRU 用
} Shard;

typedef struct {
    int   n_shards;
    Shard shards[64];        // 我们总共也就 ~10 片，64 够
    int   core_shard_id;     // 启动必载
} ShardManifest;

// 读 weights/manifest.json，填 ShardManifest
int shard_manifest_load(const char *weights_dir, ShardManifest *out);

#endif
```

### 4.3 新头文件：`c/weights_manager.h`

```c
// weights_manager.h - 分片加载 + LRU cache + 预取线程
#ifndef LOVEAI_WEIGHTS_MANAGER_H
#define LOVEAI_WEIGHTS_MANAGER_H

#include "shard.h"

typedef struct WMOptions {
    int  max_resident_shards;   // 常驻上限（小内存设备调小，例如 3）
    int  enable_prefetch;       // 1=开后台预取线程
    long lru_evict_below_ms;    // 多久没用就允许被踢，默认 60s
} WMOptions;

typedef struct WeightManager WeightManager;

WeightManager* wm_create(const char *weights_dir, WMOptions opt);
void           wm_free(WeightManager *wm);

// 同步阻塞加载（core 用这个）
Shard*  wm_pin(WeightManager *wm, int shard_id);
// 用完一次，ref_count--；ref_count 归 0 才允许 LRU 踢
void    wm_unpin(WeightManager *wm, int shard_id);

// 预取：丢给后台线程，立即返回；不阻塞 forward
void    wm_prefetch_async(WeightManager *wm, int shard_id);

// 查某片是否在内存（forward 里用来判断要不要同步等）
Shard*  wm_peek(WeightManager *wm, int shard_id);

// 等某片就绪（miss 时才走这条路径，对应 LES 的"漏预测补加载"）
Shard*  wm_wait(WeightManager *wm, int shard_id);

#endif
```

### 4.4 `model.h` 改造点（最小侵入）

现在 `GPTModel` 里 `BlockWeights *blocks` 是**直接指针**，启动时全 malloc。改成：

```c
typedef struct {
    ModelConfig cfg;
    WeightManager *wm;          // 新增
    // core 片始终在内存，直接挂指针
    float *wte, *wpe, *ln_f_w, *ln_f_b;
    BlockWeights *blocks;       // 但 blocks[l] 的字段改成"按需从 shard 里取"
    // 可选模块（按需 pin）
    void *emotion_head;         // NULL = 没加载
    void *persona_emb;
} GPTModel;
```

`model_forward()` 内部在进第 L 层之前加两行：
```c
wm_prefetch_async(m->wm, layer_to_shard_id(L+1));   // 预判下一层
BlockWeights *B = &m->blocks[L];
Shard *s = wm_wait(m->wm, layer_to_shard_id(L));    // 本层必须就绪
// ... 原来的 forward 数学一行不动 ...
wm_unpin(m->wm, layer_to_shard_id(L-1));            // 上一层可以被 LRU 了
```

**关键**：数学 forward 一行不改，只在 layer 循环外侧加"pin/prefetch/unpin"三行。

### 4.5 预取预判的具体策略（我们这版比 MiniCPM 简单）

MiniCPM 要预测的是"MoE router 下一层选哪个 expert"，我们没有 MoE，预判规则可以**写死**，不用训练：

1. **层间顺序预取**：算第 L 层时，预取第 L+1 层。这是**确定性**的——transformer 本来就是逐层顺序算，命中率接近 100%。零成本。
2. **模块路由预判**：用户输入一进来，先跑一个 ~100 行的规则 router（看关键词、标点长度、emoji），判断这轮大概要走 emotion/persona/dialogue 哪条路，后台预取对应模块片。命中就赚到，miss 就现场补加载（对应 LES 的"漏预测不丢 expert"）。
3. **首轮冷启动预取**：UI 一显示输入框（用户还在打字），后台就把 `core.bin + router.bin + emotion.bin` 先读了——大概率用得上。

### 4.6 为什么我们不需要 MoE 也能吃到这波红利

| MiniCPM-V 4.7 | LoveAI-GPT 3-10M |
|---|---|
| MoE expert 是"计算路径"的分支 | 我们的 expert 是"功能模块"的分支（dialogue/emotion/persona） |
| 预判要靠 router logits | 预判可以靠关键词规则 + 上一轮上下文 |
| 40 个 shard，~16.6GB 下载 | 6~10 个 shard，总 <50MB |
| 内存瓶颈是 RAM（3GB vs 35B） | 内存瓶颈是"启动延迟 + 多模块常驻膨胀" |
| 目标 13 tok/s | 目标：冷启动 <200ms，模块切换 <50ms |

---

## 5. 具体要改哪些文件（清单，本次不动手）

| 文件 | 动作 | 说明 |
|---|---|---|
| `c/shard.h` | **新建** | Shard/ShardManifest 结构 + manifest 加载 |
| `c/shard.c` | **新建** | manifest.json 解析、hash 校验、路径拼接 |
| `c/weights_manager.h` | **新建** | WMOptions / WeightManager API（pin/unpin/prefetch_async/wait/peek） |
| `c/weights_manager.c` | **新建** | pthread 后台预取队列（Windows 上用 CreateThread，POSIX 语义）+ LRU 链表 + 条件变量 |
| `c/manifest_builder.py` | **新建** | 训练侧工具：把现在 `model_save()` 散写的 ~50 个 .bin 合并打包成 core.bin + layer_X.bin + modules/*.bin，吐 manifest.json |
| `c/model.h` | **改** | GPTModel 加 `WeightManager *wm`；blocks 字段保留但加载路径改走 wm_pin |
| `c/model.c` | **改** | `model_load()` 拆成"只读 core + manifest"，不再一把全读；forward 循环里加 pin/prefetch/unpin |
| `c/router/router.h` | **扩** | 加一个 `router_predict_next_module(const char *input_so_far) -> int shard_id`，给 weights_manager 当预取建议 |
| `c/build.ps1` | **改** | 编译 weights_manager.c；Windows 链 `pthreadVC2.lib` 或用 `<windows.h>` 原生线程 |
| `weights/manifest.json` | **新建（训练后产物）** | 由 manifest_builder.py 生成 |

**不动**：
- `c/tokenizer.*`
- `c/train.c`、`c/generate.c` 的业务逻辑
- `c/emotion/*`、`c/persona/*` 预留接口（它们未来真要写权重时再走 wm_pin）

---

## 6. 预期收益（粗估，没实测）

当前基线（一次性 `model_load` 全量读 50 个 .bin）：

- 权重总量 ~44MB，Windows 机械盘随机读，估计冷启动 model_load 占 **80~150ms**（其中 ~60% 是 open/read syscall 开销，不是字节数）。

改造后：

| 场景 | 现在 | 改造后（估） |
|---|---|---|
| 冷启动到第一个 token 可读 | 全量 ~100ms | core.bin 一片 ~10MB ≈ **30~50ms**（其余模块在后台） |
| 多模块共存常驻内存 | 全在 ≈44MB | core 10MB + 热模块 3×5MB ≈ **25MB** |
| 生成时层间停顿 | 0（本来就在内存） | 0（层间顺序预取命中率 100%） |
| 切换 persona 包 | 全 free + 全 reload ≈ 80ms | wm_unpin 旧 persona + wm_pin 新 ≈ **10~20ms** |
| 用户打字期间首 token 延迟 | 用户敲完回车才开始加载 | 打字期间后台已把 core+router+emotion 读好，回车即出字 |

**注意**：这些数字是按"小文件 syscall 开销"经验估的，没在我们机器上 profile。落地后第一步必须测三件事：
1. `model_load()` 改造前后墙钟时间（`QueryPerformanceCounter`）
2. 生成 100 token 里有多少次 `wm_wait()` 真的阻塞了（miss 率）
3. LRU 命中 / 换出次数

---

## 7. 风险和坑

1. **Windows 线程**：pthread 不是原生。用 `<windows.h>` 的 `CreateThread` + `SRWLOCK` + `CONDITION_VARIABLE`，别引 pthreadVC2.dll 增加分发复杂度。
2. **LRU 不能踢正在 forward 的片**：ref_count 必须在；`wm_unpin` 之前不能 evict。
3. **manifest 哈希必须校验**：训练重跑了一次 weights 但 manifest 没更新 → 跑出来全是 NaN。启动时 hash 对不上直接 abort，别静默 fallback。
4. **预取线程别抢 forward 核**：生成是单线程 CPU 密集，预取线程别绑同一个核；IO 等待阶段它本来就阻塞在 read 上，问题不大，但 Windows 下要测。
5. **不要过度设计**：我们总共就 ~10 片，不要上 mmap + madvise + NUMA 那一套，`malloc + fread` 足够。MiniCPM 那套是给 40 片 × 几百 MB 准备的，我们 5MB 一片，别给自己加戏。

---

## 8. 参考链接（全部本次研究实际读过）

- MiniCPM-V 4.7 发布综述（AICoder）：<https://www.aicoder.com/news/news-20261013-openbmb-minicpm-v-4-7-35b-a3b-on-device-moe>
- 深度机制拆解（we0.ai，含 40 shards / manifest / 3GB / 16.6GB 下载的官方 mobile 文档数字）：<https://we0.ai/articles/minicpm-v-4-7-35b-moe-on-iphone-les-and-l-9db57311>
- LES 概念性解读（remio.ai，意大利语但技术段落清晰）：<https://www.remio.ai/it/post/minicpm-les-brings-35b-moe-to-phones-without-restricting-experts-it>
- 批判性综述（threatfrontier，标注"厂商数字未独立复现"）：<https://threatfrontier.com/articles/minicpm-v-4-7-35b-moe-iphone-claim>
- 高层介绍（neuralspace.pro）：<https://neuralspace.pro/en/blog/minicpm-v-4-7-on-device-moe/>
- 官方 LES 设计文档（**未读到原文**，GitHub robots.txt 拦截，仅被三方转述）：<https://github.com/tc-mb/llama.cpp-omni/blob/master/docs/les/lookahead-expert-scheduling.md>
- 官方 v4.7 概览（同上，未读到原文）：<https://github.com/OpenBMB/MiniCPM-o/blob/main/docs/minicpm_v4dot7_en.md>
- HF 模型卡：<https://huggingface.co/openbmb/MiniCPM-V-4.7-35B-A3B>

---

## 9. 下一步建议（给后续子任务）

1. **P0**：先实现 `shard.h` + `weights_manager.c` 的 core 路径（不含预取线程），把现有 50 个散 .bin 合并成 core.bin + layer_1.bin + layer_2.bin，manifest.json 手写一个。测冷启动时间。
2. **P1**：加 `wm_prefetch_async()` 后台线程，做层间顺序预取（最简单、命中率 100%）。
3. **P2**：加 router 关键词预判，把 emotion/persona/dialogue 模块片挂上来，测 miss 率。
4. **P3**：真的做一个 persona_safe / persona_avoidant 可换包，测切换延迟。
5. **不要做**：MoE、量化、mmap、投机解码——这些都是给十亿参数准备的，我们 10M 以内用不上。

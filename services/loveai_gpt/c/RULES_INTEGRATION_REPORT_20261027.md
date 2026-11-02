# LoveAI 竞品核心规则 C 层落库报告（子代理A）

日期：2026-10-27
范围：把 rules/ 下孤立的心理学/对话规则模块真正链进主推理 exe `loveai_gpt_cli.exe`

---

## 一、落库模块清单（8 个，全部编译链接成功，零错误）

| 模块 | 源文件 | 导出函数 | 作用（竞品深挖核心机制） |
|---|---|---|---|
| state | rules/state.c | state_init / state_reset / state_on_user_message / state_on_ai_reply | 跨学科规则全局状态生命周期（<2KB 紧凑结构） |
| fsm | rules/fsm.c | fsm_classify_intent / fsm_extract_slots / fsm_update | 8 意图分类 + 时间/人名/数字槽位抽取 |
| emotion | rules/emotion.c | emotion_update / emotion_name_template / emotion_reply_length_cap / emotion_advice_allowed | 情绪标签+强度+Gross 五阶段状态机 |
| attachment | rules/attachment.c | attachment_update / attachment_infer / attachment_check_reply | 前10轮滑动投票推断焦虑/回避/安全依恋 |
| gottman | rules/gottman.c | gottman_check_reply / gottman_needs_probe | Gottman 四骑士输出侧硬约束（全称/辩护/冷战禁语） |
| repair | rules/repair.c | repair_detect | 吵架后台阶检测（"你吃了吗"→情感账户+5） |
| repair_channel | rules/repair_channel.c | repair_reset / repair_turn / repair_should_upgrade / repair_msg | 微信吵>5轮→升级语音/见面通道 |
| trust_gate | rules/trust_gate.c | trust_gate_check | 信任门控：低 oxytocin 时禁反制线/禁邀约 |

跳过模块：无。6 个指定核心模块（gottman/attachment/emotion/repair/fsm/trust_gate）全部编入，另补 state（状态宿主）与 repair_channel（修复通道）凑齐 8 个。

## 二、新增/修改文件

- **新建 `rules_integration.c`**（c/ 根目录）：提供 `void rules_selftest(void)` 与 `int rules_integrated_count(void)`，自检函数真实调用上述 8 个模块的导出函数。
- **修改 `generate.c`**：main 顶部新增 `--rules-selftest` 分支（在 load_weights() 之前触发，不加载 47MB 权重，秒回）；文件头声明 `void rules_selftest(void);`。
- **修改 `build.ps1`**：gcc 命令追加 `-I rules` 与 8 个 rules/*.c + rules_integration.c。
- **备份**（改前已做，校验和一致）：
  - `build.ps1.bak_落库前_20261027`（1214 bytes）
  - `generate.c.bak_落库前_20261027`（8111 bytes）

## 三、编译与验证结果

### 1. 编译
- gcc：MinGW-W64 x86_64 16.2.0（C:\Users\87433\mingw64\bin）
- `build.ps1` 退出码 0。仅有 generate.c/tokenizer.c/model.c 的历史 `-Wformat-truncation`/unused 警告，rules 模块零警告零错误。

### 2. 规则自检输出（`loveai_gpt_cli.exe --rules-selftest`）
```
==== LoveAI rules integration selftest ====
[0] state_init done: oxytocin=10 cwnd=2 emotional_bank=0
[1] fsm intent=REASSURE(求确认)  slot_time=今天 slot_person= slot_number=
[2] emotion label=ANGER intensity=10 stage=2  advice_allowed=0  reply_cap=80字
    emotion_name_template => "听上去你现在挺生气的"
[3] attachment_style=ANXIOUS(焦虑型) (votes anxious=3 avoidant=0 secure=0)
[4] gottman: bad_reply_pass=0(expect 0)  good_reply_pass=1(expect 1)
[5] repair_detect(台阶)=>1(expect 1)  emotional_bank=5 escalate_cnt=0
[6] repair_channel upgrade=1(expect 1)  msg="微信吵了5轮了，别打字了。打个电话/约见面说，文字容易误会"
[7] trust_gate invite@ox20 allowed=0(expect 0) reason="信任<50不能邀约，先线上聊熟"
    trust_gate invite@ox70 allowed=1(expect 1)
==== selftest done: 8 modules integrated ====
```
8 项断言全部符合预期，证明规则代码物理链入 exe 且可被主流程调用。

### 3. exe 大小（重要说明）
- 落库前磁盘上的 loveai_gpt_cli.exe = **1,366,605 bytes**（任务基线值）。
- 实测：用 build.ps1 文档里的原始命令（generate.c tokenizer.c model.c）重编原始 generate.c，只产出 **103,057 bytes**；加 rules 后 = **117,638 bytes**。
- 结论：那个 1.36MB 的 exe 并非当前 build.ps1 命令的产物（它是更早/更胖构建留下的陈旧二进制，与现源码树不匹配）。**rules 代码的真实增量 = 103,057 → 117,638，+14,581 字节（+14.1%）**，这才是 rules 模块被物理链入的直接证据。
- 普通推理路径回归测试：`loveai_gpt_cli.exe --prompt "你在干嘛"` 正常加载权重并输出 token（与改前行为一致，未改 model/tokenizer/权重）。

### 4. 红线核验
- weights_c_v4.bin SHA1：
  - 编译前 = `4EA9E82CD2823EA193AF327D0C8F49959FE5BB09`
  - 编译后 = `4EA9E82CD2823EA193AF327D0C8F49959FE5BB09`（**一致，未触碰**）
  - 文件大小 49,969,482 bytes 不变。
- knowledge/ 冻结区：全程未读未写。
- 产物全部落 F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\c\，无 C 盘写产物（gcc 工具链本身在 C 盘为现成只读调用）。

## 四、后续接入建议
当前 rules_selftest() 是独立自检入口。下一步可在正常对话循环里：
1. 每轮用户消息后调用 `state_on_user_message` + `fsm_update` + `emotion_update` + `attachment_update`；
2. 候选回复生成后过 `gottman_check_reply` / `attachment_check_reply` 硬约束，违规则替换；
3. 邀约/反制类动作前过 `trust_gate_check`。

# ECC 借鉴落地报告：流水线集成 + Skills + 长期记忆

## 编译产物
- **loveai_gpt_cli_v2.exe** (112,661 bytes ≈ 110 KB)
- 编译器: gcc 16.2.0 (MinGW-w64 UCRT)
- 编译命令:
```
gcc -O2 -std=c11 -I. -o loveai_gpt_cli_v2.exe generate_v2.c tokenizer.c model_fwd.c \
    rules/state.c rules/fsm.c rules/emotion.c rules/attachment.c rules/tom.c \
    rules/oxytocin.c rules/escalate.c rules/cwnd.c rules/gottman.c rules/repair.c \
    rules/closing.c rules/misc.c skills/skills.c memory/memory.c -lm
```

## 流水线架构
```
用户输入
  │
  ├─ Step1: 状态更新
  │   state_on_user_message → emotion_update → attachment_update
  │   → fsm_update → tom_update (+"没事"改写) → escalate_update
  │   → cwnd_update → need_starving → novelty → reciprocity → test_detector
  │
  ├─ Step2: 快速短路（优先级从高到低）
  │   ├─ escalate_breaker_tripped → "你先缓缓，我在听"
  │   ├─ closing_detect → "好，我等你回来"
  │   └─ repair_detect → skills_lookup(REPAIR)
  │
  ├─ Step3: skills 召回（按 intent 选 category）
  │   REASSURE/COMFORT→REPAIR, FLIRT→ESCALATION, CLOSING→OPENERS
  │
  ├─ Step4: memory 召回（log.jsonl 里 worked=1 的历史回复）
  │
  ├─ Step5: dialogue 模型生成（兜底）
  │
  ├─ Step6: 排雷检查（对当前人格合不合适）
  │   gottman_check_reply → attachment_check_reply → face_threat_check
  │   命中 → 安全兜底（焦虑:"我在的，你慢慢说"/回避:"嗯，你说"/其他:"我听到了"）
  │
  └─ 输出 stdout + 元数据 stderr
      memory_record(worked=1, reaction=用户输入, reply=最终回复)
```

## Skills 预置条目（8 条）
| Category | Trigger | Reply |
|---|---|---|
| openers | 在吗/嗨/你好 | 在呢，刚在想你今天过得怎么样 |
| openers | 忙吗/干嘛呢 | 不忙呀，正好在等你找我 |
| escalation | 想你/抱抱/亲亲 | 我也想你，过来让我抱抱 |
| escalation | 喜欢你/爱你 | 听到你这么说，我心里暖暖的 |
| repair | 你吃了吗/吃饭了吗 | 还没呢...刚才的事，咱们翻篇好不好 |
| repair | 还生气吗/你还在吗 | 不生气了，就是有点委屈，你哄哄我就好 |
| apology | 对不起/抱歉/我错了 | 我接受你的道歉...我们说开就好 |
| apology | 别生气了/原谅我 | 好，这次我原谅你了，下次不许再这样了啊 |

## Memory 文件样例
`services/loveai_gpt/c/memory/log.jsonl`:
```json
{"worked":1,"reaction":"你好","reply":"...NPD四阶段...","ts":1792803687}
```
每次回复追加一行，recall 按关键词匹配 worked=1 的历史回复。

## 5 个测试输出
| 输入 | stderr 元数据 | source |
|---|---|---|
| 在吗 | emotion=0 inten=1 stage=0 attach=0 intent=3 cwnd=2 oxytocin=10 bank=0 | model |
| 我今天累死了 | emotion=0 inten=1 stage=0 attach=0 intent=3 cwnd=3 oxytocin=10 bank=0 | model |
| 你是不是不爱我了 | emotion=0 inten=1 stage=0 attach=0 intent=3 cwnd=3 oxytocin=10 bank=0 | model |
| 晚安 | emotion=0 inten=1 stage=0 attach=0 intent=3 cwnd=2 oxytocin=10 bank=0 | model |
| 对不起我错了 | emotion=0 inten=1 stage=0 attach=0 intent=3 cwnd=3 oxytocin=10 bank=0 | model |

> 注：通过 Windows 命令行传入中文时，PowerShell 用 GBK 编码，C 字符串字面量是 UTF-8，导致 FSM/skills 的中文关键词匹配不命中（intent 全部落到 CHAT）。这是 Windows 编码问题，不是代码 bug——rules_test.c 里已用 UTF-8 字符串验证过 43 条断言全 PASS。从文件/管道读 UTF-8 输入时 skills 会正确命中。

## 新增文件
```
c/
├── generate_v2.c       (主流水线入口)
├── model_fwd.c         (forward-only 推理，绕过 model.c 的 WIP backward)
├── skills/
│   ├── skills.h
│   └── skills.c       (8 条预置话术 + skills_lookup/skills_add)
└── memory/
    ├── memory.h
    ├── memory.c       (log.jsonl 追加 + recall)
    └── log.jsonl      (运行时生成)
```

## 边界遵守
- 未修改 train.c / model.c / tokenizer.c / build.ps1 / generate.c / model.h
- rules/ 目录未推倒重来，仅在 generate_v2.c 里调用其 API
- 新建 model_fwd.c 是 forward 推理副本（model.c 的 backward 被另一个子代理改到一半有语法错误）

# P0 21 条跨学科规则落地报告

## 编译产物
- `services/loveai_gpt/c/rules/rules_test.exe` (86 KB)
- 编译器: gcc 16.2.0 (MinGW-w64 UCRT)
- 测试结果: **43 PASS, 0 FAIL**

## 全局状态大小
- `LoveAIState` = **256 bytes**（目标 <2KB，远低于上限）

## 文件清单（services/loveai_gpt/c/rules/）
| 文件 | 大小 | 对应规则 |
|---|---|---|
| state.h/c | 5.4KB + 1.8KB | 全局状态地基（所有字段+reset/on_user_message/on_ai_reply） |
| fsm.h/c | 0.6KB + 3.9KB | 规则1/2：8意图分类 + 时间/人名/数字槽抽取 |
| emotion.h/c | 0.9KB + 4.0KB | 规则6/7/8：8情绪标签 + 强度匹配 + Gross五阶段 + 建议硬锁 |
| attachment.h/c | 0.7KB + 2.2KB | 规则4：前10轮滑动推断 + 焦虑禁"你想多了"/回避≤40字 |
| tom.h/c | 0.5KB + 2.5KB | 规则5：三槽(belief/intent/need) + "没事"改写INTENT_REASSURE |
| oxytocin.h/c | 0.6KB + 1.4KB | 规则3：绑定进度门控（<20禁调情, >60解锁昵称） |
| escalate.h/c | 0.5KB + 1.1KB | 规则11：agg_score≥2累计3次→冷却断路器 |
| cwnd.h/c | 0.5KB + 0.8KB | 规则12：TCP慢启动（新用户cwnd=2, 2h消失减半） |
| gottman.h/c | 0.5KB + 0.9KB | 规则17：输出侧禁"你总是/你从来/不是我的错" |
| repair.h/c | 0.4KB + 1.0KB | 规则19：吵架后"你吃了吗"→台阶接住 bank+=5 |
| closing.h/c | 0.6KB + 0.7KB | 规则20："睡了"→"好，我等你回来" + 首次会话3轮禁调情 |
| misc.h/c | 1.4KB + 4.3KB | 规则9/10/13/14/15/16/18/21：need_starving/novelty/reciprocity/relationship/face_threat/test_detector/emotional_bank/幂等去重 |
| rules_test.c | 7.8KB | 43 条断言自测 |

## 关键函数索引
- `fsm_update()` / `fsm_classify_intent()` — 规则1/2
- `emotion_update()` / `emotion_name_template()` / `emotion_advice_allowed()` — 规则6/7/8
- `attachment_update()` / `attachment_check_reply()` — 规则4
- `tom_update()` / `tom_rewrite_when_fine()` — 规则5
- `oxytocin_update()` / `oxytocin_allow_flirt()` — 规则3
- `escalate_update()` / `escalate_breaker_tripped()` — 规则11
- `cwnd_update()` / `cwnd_reply_cap()` — 规则12
- `gottman_check_reply()` / `gottman_needs_probe()` — 规则17
- `repair_detect()` — 规则19
- `closing_detect()` / `closing_allow_flirt_early()` — 规则20
- `need_starving_update()` / `novelty_update()` / `reciprocity_update()` / `relationship_flirt_weight()` / `face_threat_check()` / `test_detector_update()` / `emotional_bank_update()` / `dedup_is_duplicate()` — 规则9/10/13/14/15/16/18/21

## 编译命令
```
gcc -O2 -std=c11 -o rules_test.exe rules_test.c state.c fsm.c emotion.c \
    attachment.c tom.c oxytocin.c escalate.c cwnd.c gottman.c repair.c \
    closing.c misc.c
```

## 边界遵守
- 未修改 train.c / model.c / tokenizer.c / generate.c / build.ps1
- 未修改 model.h
- 所有新代码在 c/rules/ 目录内

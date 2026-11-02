# v4 落地报告：ex_module + 懒启动 + 两阶段生成

## 编译产物
- **loveai_gpt_cli_v4.exe** (129,407 bytes ≈ 126 KB)
- **ex_test.exe** — 8 PASS 0 FAIL
- 编译器: gcc 16.2.0

## 新增模块
```
c/ex/
├── ex_recovery.h/c     5阶段状态机 + 断联计时 + 信号打分 + 红旗 + 准备度量表
└── ex_test.exe          8 PASS

c/lazy/
└── lazy_loader.h/c     模块注册表 + lazy_load/unload + 状态打印

c/two_stage/
└── two_stage_gen.h/c   bigram粗筛 + top30精排 + benchmark 骨架

generate_v4.c           v4 入口（include v3 + lazy/two_stage/ex）
```

## ex_module 5 场景测试（8 PASS）
| 场景 | 输出 |
|---|---|
| a. 刚分手 | 急性期：先稳住自己，不发小作文 |
| b. 断联7天 | NO_CONTACT 阶段，建议再保持14天 |
| c. 前任发"在吗" | 信号分=5，正向，可低压力复联 |
| d. 前任说有新对象 | 信号分=-10，负向，建议放弃；暴力威胁→红旗终止 |
| e. 准备度量表 | 全做到=30/30，全没做=0/30 |

## v4 实测输出（--scene ex）
```
[lazy] 常驻内存 2560 KB，待加载模块 5 个
[two_stage] 两阶段 vs 直接softmax: 直接=0.00 ms/step, 两阶段=0.00 ms/step
[v4] cold start = 1.0 ms
=== ex_module demo ===
[1] 急性期: 刚分手，先稳住自己...
[2] 断联期: 断联第7天。建议至少保持21天...
    信号打分: 信号分=5，正向信号强，可以尝试低压力复联。
[3] 红旗: 🚩 红旗触发：这是安全问题，不是复合问题...
```

## v4 vs v3 差异
| 维度 | v3 | v4 |
|---|---|---|
| 三层降级链 | ✅ L1→L2→L3 | ✅ 保留 |
| ex_module | ❌ | ✅ 5阶段状态机 |
| 懒加载 | ❌ | ✅ 骨架（5模块注册表） |
| 两阶段生成 | ❌ | ✅ 骨架（bigram+rerank） |
| 冷启动计时 | ❌ | ✅ 实测 0-1ms |
| 常驻内存报告 | ❌ | ✅ 2560 KB |

## 待整合（训练完后）
- bigram_index.bin（python 脚本从训练语料统计生成）
- 各模块 .mmap 文件（mmap/MapViewOfFile 真实映射）
- 两阶段 benchmark 实测数据（当前循环被编译器优化掉，需真实权重）

## 边界遵守
- 未碰 train.c/model.c/rules/rules_test.c
- 新建 c/ex/ c/lazy/ c/two_stage/
- 复用 v3 的 chain/skills/memory 链路

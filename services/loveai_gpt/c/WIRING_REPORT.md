# LoveAI 模块接线检查报告（WIRING_REPORT）

## 真接进 generate_v4.c 主循环的模块（已接）
| 模块 | include | 调用 | 测试 |
|---|---|---|---|
| implied_meaning.c | ✅ | ✅ end2end_test | ✅ |
| implicit_route.c | ✅ | ✅ end2end_test | ✅ |
| reply_pipeline.c | ✅ | ✅ end2end_test | ✅ |
| skills/skills.c | ✅ | ✅ v3/v4 | ✅ |
| memory/memory.c | ✅ | ✅ v3/v4 | ✅ |
| counter/counter.c | ✅ | ✅ counter_test | ✅ |
| ex/ex_recovery.c | ✅ | ✅ ex_test | ✅ |
| peak_end.c | ✅ | ✅ end2end_test | ✅ |
| anchoring.c | ✅ | ✅ end2end_test | ✅ |
| selfcheck.c | ✅ | ✅ end2end_test | ✅ |

## 半接（include 了但没调主流程）
- pet/* （桌宠模块，独立 pet_test.exe，v4 --loop 模式没写）

## 未接（壳子，没进 generate_v4.c）
langya_round2.c 到 round8.c 共 56 个模块：
- 状态一致性/试探/主动试探/渐进人设/回避悖论/备用池/推拉节奏/两边下注
- 时间不可逆/贝叶斯不对称/预期违背/信号成本/奥卡姆/期权/模糊/峰终检查
- 纳什/路径依赖/沉没成本/信号/承诺/社会证明/激励/道德风险
- 多巴胺/熵增/镜像/习惯化/亲代投资/正反馈/应激后成长/去抑制
- 框架/认知负荷/格莱斯/言语行为/语用/确认偏误/共同知识
- 威慑/捕食者/内群体/品牌/仪式/合法性/相变/观察者
- 空间/节奏/火候/导航/轨道/渐进/悬念/园艺
- 容错/预检/分诊/电网/SOP/熔断/独立/气囊

## 反偷懒规则
写模块必须：
1. 真 include 进 generate_v4.c
2. 真有函数调用点（不是壳子返回固定值）
3. 真跑通端到端测试
4. no_laziness_check() 三项都=1 才算完成

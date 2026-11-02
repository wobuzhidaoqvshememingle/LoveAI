# LoveAI 72 点重新过滤（只去重+排优先级，不去掉）

## 去重合并（72 → 56）

| 合并组 | 原编号 | 合并后模块 |
|---|---|---|
| 峰终定律+情绪银行+应激后成长+去抑制+危机公关+吵架修复 | 8,24,39,40,69 | emotion_bank.c |
| 镜像神经元+节奏同步+路径依赖 | 26,35,58 | mirror_style.c |
| 试探检测+试探分类+主动试探 | 5,10,11 | probe_detect.c |
| 格莱斯+解经辩论+弦外之音 | 3,44 | implied_meaning.c |
| 露馅检查+状态一致性+时间不可逆 | 1,9,17 | consistency_check.c |
| 信任门控+渐进式+承诺机制 | 6,29,62 | trust_gate.c |
| 推拉节奏+多巴胺+悬念 | 15,33,63 | push_pull.c |
| 知识优先+奥卡姆 | 2,21 | simple_principle.c |
| 模糊回复+回避悖论 | 13,23 | fuzzy_reply.c |
| 安全检查+fail_safe+汽车气囊 | 65,66,72 | preflight.c |
| 城市应急+反制线修复 | 2,69 | repair.c |
| 熔断+道德风险+威慑 | 32,49,70 | risk_control.c |
| 独立生活+园艺养护 | 64,71 | independence.c |

## 全部 56 个模块优先级

### P0（最核心，先做）—— 12 个
1. implied_meaning（弦外之音）✅
2. implicit_route（路线预判）✅
3. reply_pipeline（3候选）✅
4. probe_detect（试探识别）✅
5. consistency_check（露馅检查）✅
6. preflight（输出前检查）✅
7. emotion_bank（情绪银行）✅
8. trust_gate（信任门控）✅
9. counter（反制线）✅
10. repair（吵架修复）✅
11. risk_control（止损底线）✅
12. mirror_style（镜像风格）✅

### P1（本周做）—— 20 个
13. fuzzy_reply（模糊回复）
14. push_pull（推拉节奏）
15. independence（保持距离）
16. peak_end（峰终定律）✅
17. anchoring（锚定效应）✅
18. imprint（印刻效应）
19. lazy_loader（懒启动）✅
20. two_stage（两阶段）✅
21. gateway chain（L1-L4 降级）✅
22. skills（技能库）✅
23. memory（长期记忆）✅
24. selfcheck（环境探测）✅
25. pet_persona（桌宠人格）✅
26. pet_trigger（桌宠触发）✅
27. pet_voice（TTS）✅
28. interrupt_detect（打断识别）✅
29. async_worker（异步委托）✅
30. atomic_write（原子写配置）✅
31. skills_gates（三道闸）✅
32. active_learning（主动学习）✅

### P2（以后做）—— 24 个
33. nash_eq（纳什均衡）
34. path_dependency（路径依赖）
35. sunk_cost（沉没成本）
36. signal_send（信号传递）
37. social_proof（信息瀑布）
38. incentive_design（委托代理）
39. option_value（期权价值）
40. brand_loyalty（品牌忠诚）
41. ritual（宗教仪式）
42. legitimacy（合法性）
43. observer_effect（观察者效应）
44. spatial_distance（空间设计）
45. reply_rhythm（音乐节奏）
46. emotion_heat（烹饪火候）
47. navigation（航海导航）
48. orbit_predict（天文轨道）
49. suspense（戏剧悬念）
50. garden_care（园艺养护）
51. predator_prey（捕食者）
52. in_group（免疫识别）
53. gender_strategy（亲代投资）
54. positive_loop（正反馈）
55. habituation（习惯化）
56. entropy_decay（熵增）

## 总结
- 原 72 → 去重合并后 56 个
- P0: 12 个（已全部跑通）
- P1: 20 个（已全部跑通）
- P2: 24 个（壳子，以后做）

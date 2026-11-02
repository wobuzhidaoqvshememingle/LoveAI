# LoveAI 工具调用目录（AI系统提示词用）

> 给AI看的：当用户问什么问题时，该调用哪个模块。

## 核心原则
- 用户问问题 → 判断该用哪个模块 → 调用模块 → 返回结果
- 不要瞎猜模块接口名，用 get_module("模块名") 先拿到模块
- 每个模块调用失败不阻塞主流程，静默降级

---

## 一、情绪分析类

| 用户问题特征 | 调用模块 | 调用方法 | 返回什么 |
|---|---|---|---|
| 她是不是生气了/情绪怎么样 | emotion_analyzer | analyze(chat_text) | 情绪标签+Gottman比例 |
| 她这句话什么意思/言外之意 | llm_structured.situation | - | 关系温度/权力动态 |
| 她是不是在骗我/可疑 | deception_detector | analyze(chat_text) | 欺骗评分(0-5) |
| 我们上次吵架是因为什么 | fight_record_service | list_fights(person_id) | 吵架历史列表 |
| 她对我什么感觉/好感度多少 | game_system | affinity / intimacy | 好感度/亲密度数值 |
| 我们现在关系到哪一步了 | game_system | get_stage() | 关系阶段（陌生人/朋友/亲密...） |

## 二、回复建议类

| 用户问题特征 | 调用模块 | 调用方法 | 返回什么 |
|---|---|---|---|
| 我该怎么回复她 | chat_assist | generate_replies(user_message) | 3条风格回复（温柔/幽默/直球） |
| 发这条消息成功率多少 | next_step_predictor | predict(chat_text) | 成功率+建议 |
| 这条消息合不合适/有没有风险 | codex_adaptation | review_message(text) | 风险审查结果 |
| 现在该主动找她吗 | proactive_outreach | get_suggestion(person_id) | 主动/被动建议 |

## 三、人物画像类

| 用户问题特征 | 调用模块 | 调用方法 | 返回什么 |
|---|---|---|---|
| 她是个什么样的人 | persona_analyzer | get_profile(person_id) | 人格标签+依恋类型 |
| 她会怎么想/怎么反应 | digital_twin | predict_reaction(action) | 对方模拟反应 |
| 我们这段关系有没有未来 | direction_compass | analyze(person_id) | 方向评分+建议 |
| 她说话风格是什么样的 | style_learner | get_style() | 说话风格标签 |

## 四、游戏系统类

| 用户问题特征 | 调用模块 | 调用方法 | 返回什么 |
|---|---|---|---|
| 今天有什么特殊事件吗 | game_system | get_current_event() | 当前事件（纪念日/想你了/心情不好...） |
| 有什么任务/勋章可以拿 | medal_service | list_medals() | 勋章列表 |
| 好感度怎么提升 | game_system | add_affinity(delta, reason) | 更新后的好感度 |

## 五、微信采集类

| 用户问题特征 | 调用模块 | 调用方法 | 返回什么 |
|---|---|---|---|
| 导入微信聊天记录 | wechat_importer | import_chat() | 导入结果 |
| 提取微信密钥 | wechat_key_extractor | extract_key() | 密钥 |
| 解密微信数据库 | wechat_db_decryptor | decrypt(db_path, key) | 解密后的DB |
| 实时监控微信消息 | wechat_realtime_monitor | start_listener() | 监听状态 |

## 六、安全过滤类

| 用户问题特征 | 调用模块 | 调用方法 | 返回什么 |
|---|---|---|---|
| 发消息会不会被平台拦截 | safety_filter | encode(text) | 安全版本 |
| 对方是不是在套路我/操纵我 | scam_patterns | detect(chat_text) | 杀猪盘模式识别 |
| 迷信/玄学怎么应对 | superstition_playalong | handle(chat_text) | 顺势引导话术 |

## 七、LLM路由类

| 用户问题特征 | 调用模块 | 调用方法 | 返回什么 |
|---|---|---|---|
| 复杂问题需要大模型 | llm_gateway | chat(prompt) | 大模型回答 |
| 用免费模型省钱 | free_router_kernel | route(prompt) | 免费模型路由 |
| 需要联网搜索 | web_search_service | search(query) | 搜索结果 |

---

## 八、调用示例

```python
# 示例1：用户问"她是不是生气了？"
from app.service_facade import ServiceFacade
facade = ServiceFacade(...)

# 第一步：判断该用哪个模块（情绪分析）
emotion = facade.get_module("emotion_analyzer")
result = emotion.analyze(chat_text)

# 第二步：组装回答
answer = f"她现在情绪是{result['label']}，Gottman比例{result['ratio']}"

# 示例2：用户问"我该怎么回复？"
reply_data = facade.generate_reply_candidates(chat_text, person_id)
# reply_data['data']['replies'] = 3条回复
```

---

## 九、AI决策树

```
用户问题
├── 问情绪/状态 → emotion_analyzer + game_system
├── 问回复建议 → chat_assist + next_step_predictor
├── 问人物画像 → persona_analyzer + digital_twin
├── 问关系方向 → direction_compass + review_loop
├── 问微信相关 → wechat_* 系列
├── 问安全/风控 → safety_filter + scam_patterns
└── 其他 → llm_gateway 兜底
```

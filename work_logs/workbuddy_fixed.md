# LoveAI v2 夜间维护 — 已修 Bug 清单

> WorkBuddy 发现的 bug 修完后追加在这里。

## 本轮（2026-11-03 凌晨）已修

| # | Bug | 优先级 | 状态 | 修复时间 |
|---|-----|--------|------|----------|
| P0-1 | 被 retention 删除的蛋卷聊天记录恢复（500→11,608 条） | P0 | ✅ 已修 | 2026-11-03 01:14 |
| P0-1b | retention config 读取 bug（嵌套 dict 读不到 enabled=false，导致恢复后又被删） | P0 | ✅ 已修 | 2026-11-03 01:30 |
| P0-2/3 | build_persona_6layer 接线到导入流程 + occupation/birthday 提取器 | P0 | ✅ 已修 | 2026-11-03 01:25 |
| P1-4 | 好感度按 person_id 桥接（单例加载真实分数 + record_interaction 接生产路径） | P1 | ✅ 已修 | 2026-11-03 01:25 |

## 说明
- occupation/birthday 仍为 NULL：4,190 条蛋卷原话里没有"我是做XX的""我X月X号生日"这种明确陈述，不是 bug，是数据里真没有
- extract_family_context 不区分说话人（"我妈/我爸"可能命中用户自己的消息），是既有局限，relationship_graph.py 也在用
- llm_gateway.py 未改：读代码确认注入逻辑已存在，根因在 game_system 单例初始化

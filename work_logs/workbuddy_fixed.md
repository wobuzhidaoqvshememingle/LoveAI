# LoveAI v2 夜间维护 — 已修 Bug 清单

> WorkBuddy 发现的 bug 修完后追加在这里。

## 本轮（2026-11-03 凌晨）已修

| # | Bug | 优先级 | 状态 | 修复时间 |
|---|-----|--------|------|----------|
| P0-1 | 被 retention 删除的蛋卷聊天记录恢复（500→11,608 条） | P0 | ✅ 已修 | 2026-11-03 01:14 |
| P0-1b | retention config 读取 bug（嵌套 dict 读不到 enabled=false，导致恢复后又被删） | P0 | ✅ 已修 | 2026-11-03 01:30 |
| P0-2/3 | build_persona_6layer 接线到导入流程 + occupation/birthday 提取器 | P0 | ✅ 已修 | 2026-11-03 01:25 |
| P1-4 | 好感度按 person_id 桥接（单例加载真实分数 + record_interaction 接生产路径） | P1 | ✅ 已修 | 2026-11-03 01:25 |

## R1 轮（2026-11-03）已修

| # | Bug | 优先级 | 状态 | 修复时间 |
|---|-----|--------|------|----------|
| P1-5 | _run_startup_probe list/dict 误用（对 list 调 .items() 抛 AttributeError 被吞，状态栏列不出具体降级服务） | P1 | ✅ 已修 | 2026-11-03 R1 |
| P1-6 | retention 边角兜底（cfg 服务缺失时局部默认 True/500/180）对齐主路径为 False/0/0 | P1 | ✅ 已修 | 2026-11-03 R1 |
| P1-7 | GUI「从文本文件导入」是数行弹框桩不真正入库 → 接通 ChatImporter 真实导入 + 自动画像写回 persons | P1 | ✅ 已修 | 2026-11-03 R1 |
| P2-8 | occupation 提取召回不足 → 增加学生/职场隐式规则并全量重跑，蛋卷写回「学生（专升本在读）」（证据句："我的专升本是网课"） | P2 | ✅ 已修 | 2026-11-03 R1 |
| P2-9 | wechat 窗口单测红（IsHungAppWindow 新保护未打桩）→ 测试补桩，pytest 子集 243 passed/0 failed | P2 | ✅ 已修 | 2026-11-03 R1 |

## 说明
- birthday 已写回 persons（蛋卷=10月，具体日期聊天未提及）；occupation 已增强提取写回「学生（专升本在读）」（蛋卷自述证据："我的专升本是网课""我在上课"）——字段非空达标
- "用户生日 10月5号"是聊天证据推断值；persons 无用户本人档案行、未写库；GUI 导入样例验证（已清理）证明提取器可正确提取"10月5号"
- extract_family_context 不区分说话人（"我妈/我爸"可能命中用户自己的消息），是既有局限，relationship_graph.py 也在用
- llm_gateway.py 未改：读代码确认注入逻辑已存在，根因在 game_system 单例初始化（已按 person_id 桥接修复）

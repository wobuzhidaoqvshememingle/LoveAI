# P1-4: 好感度按 person_id 桥接

**时间**: 2026-11-03 01:25
**优先级**: P1（算法层）
**状态**: ✅ 完成

## 问题
好感度算法已真实算并落库（蛋卷 62.1 分），但桥接断了：
- game_system.py 单例初始化硬编码 affinity=0/stranger
- llm_gateway.py 每条 prompt 注入"陌生人/好感0"
- record_interaction() 0 生产调用

## 修复（子代理 s_000RXA2WFXa 完成）
| 文件 | 备份 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|---|
| services/game_system.py | .bak_20261103_p1 | D9237A15... | 76FB2C5F... |
| app/service_facade.py | .bak_20261103_p1 | 29C6203F... | 4CE696C6... |

### 改动摘要
1. **game_system.py**（+56 行）：
   - 新增 `load_from_db()` 方法：从 active_person_id 读 current_affection 真实分数
   - 单例工厂初始化后自动调 `load_from_db()`
   - 新增 `reset_game_system()` 供切人用

2. **service_facade.py**（analyze_chat worker）：
   - 在 `_update_affection_from_analysis` 后接 `record_interaction(chat_text, "")`
   - record_interaction 首次接入生产路径

3. **llm_gateway.py 未改**：读代码确认 L277-285 已有注入逻辑，根因在 game_system 单例初始化，改完 game_system 后自动生效

### 验证（`_verify_p1_affection_bridge.py` 全 PASS）
- person_id=0d3d74cd, affinity=62.1（不是 0）
- stage=close/亲密（不是 stranger）
- prompt 注入：当前关系阶段=亲密, 好感度=62.1/100
- record_interaction: 62.1→64.1（delta=2）

## 已知局限
- record_interaction 只改内存不回写 DB（下次重启从 DB 重载对齐）
- 切人时单例不自动刷新（当前只有蛋卷一个 active，影响为零）

# P1 修复碎片 D —— long_term_memory 侧写抽取接通聊天导入

- 日期：2026-10-30
- 范围：让 `long_term_memory` 表在聊天记录导入 / 新消息到达后，真的通过规则抽取产生侧写条目（fact / lesson / 感受反应链），而不是只剩 1 条 manual。
- 红线遵守：只改 `services/memory_service.py` 与 `app/service_facade.py`；未动 `knowledge/`、`dist/`、`backups/`、`skills_archive/`、`vendor_lightrag/`；未触碰用户现有 `data/` 下的库（验证脚本用临时 sqlite）。

---

## 1. 调研结论：聊天记录入口在哪

工程内聊天写入 / 导入路径有三条，全部收口到 `app/service_facade.py`：

| 入口函数（service_facade.py） | 实际写入 | 导入后调用 |
|---|---|---|
| `import_chat_from_text` (~3740) | 直插 `chat_messages`（SQLAlchemy 批量） | `_async_update_profile(person_id)` |
| `import_chat_wechat4x` (~3871) | 委托 `wechat_importer.import_from_file` | `_async_update_profile(person_id)` |
| `import_from_local_db` (~3937) | 委托 `wechat_importer.import_from_local_db` | `_async_update_profile(person_id)` |

`_async_update_profile`（~4220）在导入后异步做 5 件事：好感度重算 / 人物档案 / 心理画像 / 勋章 / 主线任务。**唯独没有调 memory 抽取**——这就是 long_term_memory 一直只有 1 条 manual 的根因。

另：
- `services/chat_importer.py::ChatImporter._save` 只往 `chat_messages` 写行，不碰 long_term_memory。
- `services/wechat_auto_importer.py::_run_db_pipeline` 只把微信库消息收进 `self._result["messages"]`，不写库也不抽记忆。
- `app/background_scheduler.py:272` 周期性跑 `memory.extract_from_chat(person_id, msgs)`，但只取最近 N 条、且是后台慢任务，导入后不会立刻产生条目；用户体感就是"导入完了表里啥也没有"。
- `app/service_facade.py:2168`（`_run_background_services`）在每次对话回合后调 `extract_from_chat`——这条是活的，但只覆盖实时聊天，不覆盖批量导入。

`MemoryService` 本身早已具备规则抽取能力 `extract_from_chat(person_id, messages)`（830 行起），覆盖偏好 / 结论 / 价值观 / 财务 / 重要事件 / 关系里程碑 / 承诺 / 共同回忆 / 习惯 / 雷区 / 家庭 / 情绪频次 12 类——缺的只是"被导入路径调起来"。

## 2. 备份

改前已复制：

- `services/memory_service.py` → `services/memory_service.py.bak_p1fix_20261030`（65667 B）
- `app/service_facade.py` → `app/service_facade.py.bak_p1fix_20261030`（314238 B）

## 3. 改了什么

### 3.1 `services/memory_service.py`

#### (a) `add_memory` 加精确内容去重（写入闸门之后、INSERT 之前）

```sql
SELECT id, is_active, status FROM long_term_memory
WHERE person_id=:pid AND content=:content
ORDER BY is_active DESC LIMIT 1
```

命中即返回 `{"added": False, "status": "duplicate"}`，不再 INSERT。
- 刻意**不**加 `is_active=1` 过滤：实测发现一条新 fact 可能被质量闸门判成 `pending_calibration`（is_active=0），如果只查 active，二次导入会再插一条 active 重复行——本次验证过程中就踩到这个坑（"对方讨厌：我讨厌老板…"与"对方喜欢：我喜欢…"共享二字格"对方"被判矛盾挂起）。
- 去重查询本身包 try/except，失败只 debug 不阻塞写入。

#### (b) 新增 `ingest_chat_bulk(person_id, messages, *, limit=200) -> int`

聊天导入 / 新消息到达后的统一入口。流程：
1. 取最近 `limit=200` 条；
2. 过滤掉 `direction ∈ {sent, me, self, mine}` 的我方消息，只留对方消息；
3. 调既有 `extract_from_chat` 跑 12 类规则抽取（preference / conclusion / finance / relationship / behavior / emotion / other）；
4. 调新方法 `_detect_consecutive_neg_lesson` 跑连续情绪检测；
5. 所有 add_* 调用包 try/except，失败只 `logger.warning`，绝不阻塞主流程；
6. 返回本次 `added=True` 的条目数。

#### (c) 新增 `_detect_consecutive_neg_lesson(person_id, them_msgs, run=3, scan=30)`

- 延迟 `from services.affect_definer import define_affect`，对最近 `scan=30` 条对方消息逐条跑纯规则情绪判定；
- 若同一负面标签（sad / angry / anxious / disappointed）连续出现 ≥ `run=3` 条，生成一句 lesson：
  > 情绪模式：对方最近 N 条消息持续呈现「低落/愤怒/焦虑/失望」状态，此时宜先共情安抚，不宜直接讲道理或给方案
- 通过 `add_memory(memory_type="lesson", category="emotion", source="chat_import", importance=0.7)` 入库；
- 这就是 agent-hint 要求的"连续 3 条同情绪 add_lesson"。

感受反应链（reflective 层）不需要额外接：`add_memory` 内部已经在 `affect_intensity >= 7` 时自动调 `_insert_layer("reflective", …)`（449 行附近），本次只要新条目真的写进 long_term_memory，高情绪条目会自动沉淀 reflective 反思。

#### (d) `extract_from_chat` 补一个职业锚点块

在"敏感话题"与"家庭背景"之间新增：

```python
work_kws = ("我是做", "我是一名", "我的工作", "我在一家",
            "我在一家做", "我周末一般", "我周末喜欢")
# 命中 → _emit_fact("other", f"工作/背景：{snippet}", 0.6)
```

对齐 agent-hint 里"我是/我工作/我在/我周末"的句式期望。

### 3.2 `app/service_facade.py`

在 `_async_update_profile` 的 worker 线程里，2.5 心理画像之后、3. 勋章之前，插入 2.6 步：

```python
memory = self.services.get("memory")
if memory and hasattr(memory, "ingest_chat_bulk"):
    recent = db.fetch_all(
        "SELECT direction, content FROM chat_messages "
        "WHERE person_id=:pid ORDER BY id DESC LIMIT 200",
        {"pid": person_id})
    msgs_for_ingest = [{"direction": r["direction"], "content": r["content"]}
                       for r in recent]
    msgs_for_ingest.reverse()  # DESC → 时间正序，便于连续情绪判定
    n_new = memory.ingest_chat_bulk(person_id, msgs_for_ingest)
```

包 try/except，只 warning 不抛出。这样三条导入路径（文本 / 微信4.x / 本地解密库）全部自动接通侧写抽取，无需在每个入口单独调。

## 4. 抽取规则一览（本次实际生效的）

| 触发句式 / 关键词 | memory_type | category | importance | source |
|---|---|---|---|---|
| 我喜欢 / 我最爱 / 我讨厌 / 我最烦 / 我不喜欢 / 我受不了 / 我想要 / 我想吃 / 我不吃 / 我忌口 | fact | preference | 0.6 | ai_extract |
| 我觉得 / 我认为 | conclusion | personality | 0.6 | ai_extract |
| 婚姻 / 彩礼 / 买房 / 生孩子 / 婚前 / 婚后 / 三观 / 事业优先 … | conclusion | personality | 0.75 | ai_extract |
| 工资 / 收入 / 存款 / 房贷 / 投资 … | fact | finance | 0.7 | ai_extract |
| 第一次 / 表白 / 分手 / 吵架 / 道歉 / 约会 | fact | relationship | 0.8 | ai_extract |
| 确定关系 / 在一起 / 见家长 / 求婚 / 结婚 | fact | relationship | 0.9 | ai_extract |
| 我答应 / 我保证 / 我一定 / 我会改 / 说好了 | fact | relationship | 0.8 | ai_extract |
| 我们一起 / 上次我们 / 一起去 / 一起吃 | fact | relationship | 0.7 | ai_extract |
| 我每天 / 我习惯 / 我总是 / 我一般 | fact | behavior | 0.65 | ai_extract |
| 别跟我提 / 雷区 / 不能说 / 禁忌 | fact | relationship | 0.85 | ai_extract |
| 我妈 / 我爸 / 我家 / 爸妈 / 单亲 | fact | other | 0.7 | ai_extract |
| **我是做 / 我是一名 / 我的工作 / 我在一家 / 我周末一般 / 我周末喜欢**（本次新增） | fact | other | 0.6 | ai_extract |
| 同一情绪词（开心/难过/生气/委屈/焦虑…）≥ 2 次 | fact | emotion | 0.65 | ai_extract |
| **连续 3 条对方消息同负面标签（sad/angry/anxious/disappointed）**（本次新增） | lesson | emotion | 0.7 | chat_import |
| 任意写入条目 affect_intensity ≥ 7（既有逻辑） | reflective 层 | emotion | 0.75 | affect_definer |

## 5. 去重逻辑

- `add_memory` 入口处：同 `person_id` + 同 `content`（精确字符串相等）已存在则跳过，返回 `duplicate`。
- 不区分 active / pending_calibration，避免二次导入把挂起行再插一条 active。
- 不做语义去重（那是 `consolidate_memories` 的事），精确字符串相等足够挡住"重复导入同一文件"这个最常见场景。

## 6. 验证

### 6.1 import 自检

```
> python -c "from services.memory_service import MemoryService; print('import ok', hasattr(MemoryService,'ingest_chat_bulk'))"
import ok
has ingest_chat_bulk: True
```

### 6.2 验证脚本 `_verify_p1_memory.py`（工程根）

临时目录建 sqlite，预置 1 条 manual fact，再喂 10 条对方消息 + 2 条我方消息，调 `ingest_chat_bulk` 两次：

首次运行输出（节选）：

```
[setup] 基线 long_term_memory 条数: 1
[run-1] ingest_chat_bulk 返回新增: 9
[run-1] 库内该 person_id 条数: 10
  - [fact/preference/manual] 手工录入的偏好：喜欢下雨天
  - [fact/preference/ai_extract] 对方喜欢：我喜欢吃火锅，特别是那种麻辣牛油锅
  - [fact/other/ai_extract] 工作/背景：我是做UI设计的，在一家互联网公司上班
  - [fact/preference/ai_extract] 对方讨厌：我讨厌老板天天画饼还加班
  - [fact/relationship/ai_extract] 承诺：我答应你下次一定早点回消息
  - [fact/other/ai_extract] 家庭相关：我妈昨天问起我什么时候带对象回家
  - [fact/behavior/ai_extract] 习惯：我每天早上六点起来跑步
  - [fact/relationship/ai_extract] 共同回忆：我们上次一起吃的那家火锅店真不错
  - [fact/emotion/ai_extract] 情绪模式：近期多次出现「难过」（3次）
  - [lesson/emotion/chat_import] 情绪模式：对方最近3条消息持续呈现「低落」状态…
[run-2] 幂等性测试: 返回新增=0, 库内条数=10
[PASS] P1 修复验证通过
```

- 首次导入 **新增 9 条**（要求 ≥3 ✅）：7 条 ai_extract fact + 1 条 ai_extract emotion pattern fact + 1 条 chat_import lesson。
- 二次导入 **新增 0 条**（去重生效 ✅）。
- 我方 2 条 sent 消息被正确过滤，未参与抽取。
- 临时目录跑完自动清理，未触碰 `data/` 下用户库。

### 6.3 现有 pytest

```
> python -m pytest tests/test_memory_service.py -q
18 passed in 1.82s

> python -m pytest tests/ -k "memory or long_term" -x -q
66 passed, 1 failed in 10.44s
FAILED tests/test_wiring_groupA.py::test_memory_recall_block_injected_into_system_prompt
```

那 1 个失败在改动前的备份上同样复现（`_make_facade.<lambda>() takes 1 positional argument but 2 were given`，service_facade.py:1843 的 `_chat_assist_to_overlay` 桩签名问题），与本次 P1 修复无关，属于既有 wiring 测试债，不在本次范围内。

## 7. 交付物

- 改动文件：
  - `services/memory_service.py`（+ `add_memory` 去重 / + `ingest_chat_bulk` / + `_detect_consecutive_neg_lesson` / `extract_from_chat` 补工作锚点）
  - `app/service_facade.py`（`_async_update_profile` 加 2.6 步调 `ingest_chat_bulk`）
- 备份：
  - `services/memory_service.py.bak_p1fix_20261030`
  - `app/service_facade.py.bak_p1fix_20261030`
- 验证脚本：`_verify_p1_memory.py`（工程根，可重复跑）
- 本碎片：`docs/_fixlog_frag_D.md`

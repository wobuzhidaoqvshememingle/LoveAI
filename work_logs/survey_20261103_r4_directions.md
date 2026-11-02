# WorkBuddy 第 4 轮方向勘察报告（只读）

> 勘察时间：2026-11-03
> 约束：全程只读，未修改任何代码/DB；冻结区 wechat_*.py 仅读
> 工程根：F:\LoveAI_Portable\LoveAI-v2

---

## 1. _FAMILY_SUBJECT_WORDS 过度过滤（P1）

### 证据

**文件**：`services/chat_importer.py`

**过滤词定义**（:95-98）：
```python
_FAMILY_SUBJECT_WORDS = (
    "我爸", "我妈", "我老公", "我老婆", "我对象", "我哥", "我姐",
    "我弟", "我妹", "我儿子", "我女儿", "我爷爷", "我奶奶", "我家人",
)
```

**过滤函数** `_occupation_candidate_ok`（:107-132）：
```python
# :123-125  ← 问题根源
for w in _FAMILY_SUBJECT_WORDS:
    if w in text:
        return False
```

**调用点**：:375、:392（学生模式 + 职场隐式模式）

### 根因分析

**这是句子级过滤，不是词级。** 只要整句 text 里出现任意一个亲属主体词，整个候选就被 return False 丢弃，不管同一句里有没有"我是学生"这类真实自述。

例：`"我爸是医生，我是学生"`
- 命中 `_FAMILY_SUBJECT_WORDS` 里的 `"我爸"` → :125 return False
- 即使 `_STUDENT_SELF_PATTERNS` 已匹配到"我是学生"，也被整句否决
- 结果：学生身份丢失

### 最小修复建议

**方案 A（推荐）：词级判断——只排除与亲属主体绑定的候选**
- 位置：:123-125
- 改法：不再整句判死，而是检查 `captured` 职业词是否紧邻亲属主体。如果 captured 本身是"我是学生"这类第一人称自述，即使句子里同时提到"我爸"，也应保留。
- 伪代码：
  ```python
  # 旧：整句判死
  # for w in _FAMILY_SUBJECT_WORDS:
  #     if w in text: return False
  
  # 新：仅当候选词紧跟亲属主体时才排除
  for w in _FAMILY_SUBJECT_WORDS:
      if w in text and captured in text:
          # 检查是否 "我爸...医生" 这种绑定关系，而非 "我爸...我是学生"
          # 简化：如果 captured 以"我是/我在/我做"开头，说明是第一人称自述，保留
          if not captured.startswith(("我是", "我在", "我做", "我干")):
              return False
  ```

**方案 B：分句判断**
- 按逗号/句号切分句子，逐句判断是否含亲属主体。如果某分句含"我是学生"且不含亲属主体，则该分句有效。

### 风险
- 低。当前过滤偏保守（宁可错杀不可漏放），修复后会多提取一些职业信号，需要关注是否引入误报。
- 建议先在测试语料上跑 diff，对比修复前后 occupation 提取结果。

---

## 2. models/database.py 无 busy_timeout PRAGMA（P1/P2）

### 证据

**文件**：`models/database.py`

**引擎创建**（:355）：
```python
self.engine = create_engine(f"sqlite:///{db_path}", echo=False)
```
- 未传 `connect_args={"timeout": ...}` 参数

**PRAGMA 设置**（:360-376）：
```python
@event.listens_for(self.engine, "connect")
def _set_pragmas(dbapi_conn, _connection_record):
    try:
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")       # :372
        cur.execute("PRAGMA synchronous=NORMAL")      # :373
        cur.close()
    except Exception as e:
        logger.warning("设置 SQLite PRAGMA 失败: %s", e)
```

**确认：没有 `PRAGMA busy_timeout`。** 也没有 SQLAlchemy 层的 `timeout` 参数。

### 风险评估

WAL 模式下：
- 读写不互斥（读不阻塞写，写不阻塞读）
- 但**写写互斥**：同一时刻只能有一个写事务
- 没有 busy_timeout 时，第二个写请求会**立即抛 SQLITE_BUSY**，而不是等待重试

当前场景：
- chat_importer 批量导入（写）
- 服务运行中 UI 查询（读，不影响）
- 如果导入线程和其他写线程（如 affection_events 写入）并发，有概率撞 SQLITE_BUSY

### 最小修复建议

**位置**：`models/database.py:372-373` 之后加一行

```python
cur.execute("PRAGMA journal_mode=WAL")
cur.execute("PRAGMA synchronous=NORMAL")
cur.execute("PRAGMA busy_timeout=5000")   # ← 新增：5 秒写锁等待
```

**备选**：在 `create_engine` 时加 connect_args（:355）：
```python
self.engine = create_engine(
    f"sqlite:///{db_path}",
    echo=False,
    connect_args={"timeout": 5.0},   # SQLAlchemy/SQLite 驱动层超时
)
```

两者效果等价（都会设置底层 busy_timeout），推荐 PRAGMA 方式（和现有风格一致）。

### 风险
- 极低。busy_timeout=5000 只是让写锁竞争时等 5 秒而不是立即失败，不会改变事务语义。

---

## 3. wx_brandprivatemsg@hardcode 僵尸账号（P2）

### 证据

**persons 表行**：
| 字段 | 值 |
|---|---|
| id | wx_brandprivatemsg@hardcode |
| nickname | wx_brandprivatemsg@hardcode |
| wechat_nickname | （空） |
| wxid | wx_brandprivatemsg@hardcode |
| is_active | **0（已去激活）** |
| created_at | 2026-11-02 07:36:36 |
| occupation | NULL |

**chat_messages 分布**：
- 总计 8 条，全部 direction=received
- 内容均为公众号资源推送 spam（"感谢您的关注...vlink.cc/..."、迅雷网盘链接等）
- 时间：2026-07-20（历史微信导入时写入）

**蛋卷基线确认**：
- person id = `0d3d74cd`，昵称"蛋卷"，is_active=1
- 消息数 = **11,608 条** ✅（与任务描述的基线一致）
- 不受僵尸账号清理影响

**全库概况**：
- 总 persons = 324
- 活跃 persons = 仅 1（蛋卷）
- 其余 323 个全部 is_active=0，其中多个 wx_wxid_* 账号各 500 条消息

### 注册来源追踪

**入库逻辑**：`services/collectors/store.py:55-59`
```python
def ensure_person(self, person_id: str, nickname: Optional[str] = None, ...):
    self.db.execute(
        "INSERT OR IGNORE INTO persons (id, nickname) VALUES (:id, :nickname)",
        {"id": person_id, "nickname": nickname or person_id})
```

person_id 来自 `msg.person_id` 或 `msg.peer_id`（:92-95）。

**"wx_brandprivatemsg@hardcode" 这个 ID 的含义**：
- `wx_` 前缀：微信导入来源
- `brandprivatemsg`：品牌/公众号私聊消息
- `@hardcode`：**手动硬编码的测试 ID**，说明是某次调试时人为写入的，不是正常导入流程产出

**冻结区检查**：
- 已搜 wechat_*.py 全部 17 个文件，无 "brandprivate" / "@hardcode" 匹配
- 说明注册逻辑不在冻结区，是一次性调试脚本写入的残留

### 清理建议

**结论：可以安全清理，且不影响 11,608 蛋卷基线。**

**方案 1（推荐）：保留行，仅确认 is_active=0**
- 当前已经 is_active=0，不会出现在 UI 人物列表
- 8 条 spam 消息不占多少空间，留着也无害
- 适合"最小改动"原则

**方案 2：彻底删除（数据层）**
```sql
DELETE FROM chat_messages WHERE person_id = 'wx_brandprivatemsg@hardcode';
DELETE FROM persons WHERE id = 'wx_brandprivatemsg@hardcode';
```
- 影响：减少 8 条消息，不影响蛋卷 11,608 基线
- 风险：低。但如果其他表有外键关联（affection_snapshots 等），需要级联检查

**方案 3：批量清理所有僵尸账号**
- 324 个 persons 里只有 1 个活跃，其余 323 个都是历史导入残留
- 可以写个脚本：`DELETE FROM persons WHERE is_active=0 AND id != '0d3d74cd'`
- 但这超出本次勘察范围，建议作为后续 P2 任务单独评估

### 风险
- 清理该账号：极低
- 批量清理所有僵尸：中等（需确认没有其他模块依赖这些历史 person_id）

---

## 4. loveai_gpt 子模块硬编码 F:\ 路径（P3 技术债）

### 证据

**文件 1**：`services/loveai_gpt/c/auto_compare.py`

| 行号 | 硬编码路径 |
|---|---|
| :25 | `C_DIR = Path(r"F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\c")` |
| :26 | `DATA_DIR = Path(r"F:\LoveAI_Portable\LoveAI-v2\data")` |
| :28 | `DEFAULT_WEIGHTS = [r"F:\LoveAI_Portable\LoveAI-v2\models\loveai_gpt\weights_c_v4.bin"]` |

**文件 2**：`services/loveai_gpt/python/analyze_corpus.py`

| 行号 | 硬编码路径 |
|---|---|
| :10 | `DATA = r"F:\LoveAI_Portable\LoveAI-v2\data\training\all_training.jsonl"` |
| :11 | `OUT_LABELS = r"F:\LoveAI_Portable\LoveAI-v2\data\emotion_labels_20261026.json"` |
| :12 | `OUT_PHRASES = r"F:\LoveAI_Portable\LoveAI-v2\data\phrase_bank_candidates_20261026.jsonl"` |

**文件 3**：`services/loveai_gpt/pipelines/daily_retrain_workflow.json`
- 无 F:\ 硬编码，但用了 `C:\Users\87433\Doubao\chats\...` 路径（:26、:40）
- 这是 n8n 工作流定义文件，不是 Python 运行时代码

### 运行时 vs 离线脚本判断

- **auto_compare.py**：C 侧多权重对比脚本，通宵离线运行，**不是运行时代码**
  - 已搜全 services/ 目录，无其他文件 import 或调用 auto_compare
- **analyze_corpus.py**：语料统计脚本，一次性离线分析用，**不是运行时代码**
  - 无运行时调用方

### 修复建议

**优先级：P3（技术债，不影响运行）**

**auto_compare.py**（:25-28）：
```python
# 旧：硬编码绝对路径
# C_DIR = Path(r"F:\LoveAI_Portable\LoveAI-v2\services\loveai_gpt\c")
# DATA_DIR = Path(r"F:\LoveAI_Portable\LoveAI-v2\data")

# 新：相对脚本位置推导
import sys
SCRIPT_DIR = Path(__file__).resolve().parent          # .../services/loveai_gpt/c
PROJECT_ROOT = SCRIPT_DIR.parent.parent.parent.parent  # LoveAI-v2/
C_DIR = SCRIPT_DIR
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_WEIGHTS = [str(PROJECT_ROOT / "models" / "loveai_gpt" / "weights_c_v4.bin")]
```

**analyze_corpus.py**（:10-12）：
```python
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent.parent  # LoveAI-v2/
DATA = str(PROJECT_ROOT / "data" / "training" / "all_training.jsonl")
OUT_LABELS = str(PROJECT_ROOT / "data" / "emotion_labels_20261026.json")
OUT_PHRASES = str(PROJECT_ROOT / "data" / "phrase_bank_candidates_20261026.jsonl")
```

### 风险
- 极低。都是离线脚本，改路径推导逻辑不影响运行时。
- 唯一注意：迁移到其他机器时需要验证相对路径层级是否正确。

---

## 5. build_persona_6layer text/content key 问题（P3）

### 证据

**函数定义**：`services/persona_analyzer.py:4616-4663`

**关键行**（:4621）：
```python
texts = " ".join(str(m.get("text", "")) for m in msgs[:200])
```
- 只读 `m["text"]` key，不读 `m["content"]`

**生产调用链**：`services/chat_importer.py:715`
```python
msgs_norm.append({"text": content, "content": content,
                  "direction": r.get("direction", ""),
                  "created_at": r.get("created_at", "")})
```
- ✅ 生产调用已归一化，同时塞了 "text" 和 "content" 两个 key
- 调用点：:726 `build_persona_6layer(person_id, msgs_norm)`

**脚本调用方检查**：

| 脚本 | 行号 | 是否已归一化 |
|---|---|---|
| `_verify_and_rerun.py` | :68 | ✅ `{"direction": ..., "content": ..., "text": r["content"]}` |
| `_rerun_persona_full.py` | :36 | ✅ `{"text": r["content"], "content": r["content"], ...}` |

**结论：所有现有调用方都已自行处理 text key 归一化。**

### 隐患分析

风险仅存在于：**未来有人直接从 DB 拉行（只有 content key）传给 build_persona_6layer，而没加 text key**。

此时 `m.get("text", "")` 会静默返回空字符串，导致：
- L0-L5 全部层都基于空文本计算
- 所有关键词命中都 miss
- 不报错，不抛异常，只是结果全部变成 "(待观察)" / "(样本不足)"
- 属于"静默失败"型隐患

### 最小修复建议

**位置**：`services/persona_analyzer.py:4621`

```python
# 旧
texts = " ".join(str(m.get("text", "")) for m in msgs[:200])

# 新：兼容 text / content 两种 key
texts = " ".join(str(m.get("text") or m.get("content", "")) for m in msgs[:200])
```

**效果**：
- 已有 text key 的调用方不受影响（优先读 text）
- 只传 content key 的调用方也能正常工作
- 改动一行，向后完全兼容

### 风险
- 极低。只是增加 key 兼容，不改变现有行为。
- 建议同步检查 `extract_family_context` 是否有类似 key 不一致问题（生产调用链里它读 content key，目前也已归一化）。

---

## 汇总表

| # | 方向 | 优先级 | 文件 | 行号 | 修复量 | 风险 |
|---|---|---|---|---|---|---|
| 1 | _FAMILY_SUBJECT_WORDS 过度过滤 | P1 | services/chat_importer.py | 123-125 | ~10行 | 低（需回归验证） |
| 2 | 无 busy_timeout PRAGMA | P1/P2 | models/database.py | 372-373 后 | 1行 | 极低 |
| 3 | wx_brandprivatemsg 僵尸账号 | P2 | data/loveai.db (persons表) | - | SQL DELETE 或无需动 | 极低 |
| 4 | loveai_gpt 硬编码 F:\ 路径 | P3 | auto_compare.py / analyze_corpus.py | 25-28 / 10-12 | ~8行 | 极低（离线脚本） |
| 5 | build_persona_6layer key 兼容 | P3 | services/persona_analyzer.py | 4621 | 1行 | 极低 |

## 本轮未执行事项

- 所有修复建议仅勘察报告，未改任何代码/DB
- 冻结区 wechat_*.py 仅读取，未修改
- 微信开关状态未触碰（保持 monitor_enabled=false）
- 11,608 蛋卷基线已确认不受上述任何修复影响

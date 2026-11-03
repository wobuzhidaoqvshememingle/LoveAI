# G7e-12 联网检索自学闭环（翻开关/自驱触发/沉淀回路/离线自我复盘）

工程：`F:\LoveAI_Portable\LoveAI-v2`　日期：2026-11-03
约束遵守：冻结区 `knowledge\`、`wechat_*.py`×17 未碰；config.json key 未读未改；affection/emotion 未回归。

---

## 〇、诚实前置：免费 AI 搜索 API 实跑状态（不许伪造）

真实 query「恋爱中男生主动报备行程说明什么」走 `WebSearchService` 三路检索：

```powershell
.\.venv\Scripts\python.exe work_logs\_g7e_web_probe.py
```
探测结果：
- `default_kb_retriever`（本地知识库）→ **0 条**；`default_keyword_retriever` → **0 条**（本地知识缺口属实）。
- `PLAYWRIGHT_AVAILABLE = True`，但 `BrowserAIHub.search()` 真实浏览器自动化**挂起无返回**（目标 AI 网页需登录/人机校验/风控），15s+ 不回。
- **结论：免费 AI 联网搜索 API 当前环境卡外部（浏览器自动化对风控站点不可用）**。本闭环不伪造搜索结果——
  真搜拿不到时 `used_web=False`、记 `web_degraded_卡外部`；下方接线用依赖注入的搜索器做离线真实验证（与本工程 DI 惯例一致）。

---

## 一、翻开关实跑通（item 1）

`WebSearchService` 现有开关键 = `web.autofill.enabled`（默认 False）。本任务授权运行时翻 True。
实跑（开启开关）：`kb=0 / keyword=0 / web=挂起降级`，如实登记卡外部，不伪造。
代码位置：`services/web_search_service.py:334` `enabled = bool(self._cfg_get("web.autofill.enabled", DEFAULT_ENABLED))`。

---

## 二、自驱触发：知识缺口自评（item 2）

**落点**：`services/analysis_orchestrator.py` orchestrate() 末尾（5.12 步，紧接 G7d 的 5.8-5.11）。
- 入口 `:796` 调 `self._web_knowledge_step(person_id, chat_text)`。
- 规则触发 `_is_factual_question()`（纯规则，疑问词什么/为什么/如何/是否/多少…，**不硬编码话题清单**，阈值/开关可配）。
- 流程：事实疑问 → 先查本地长期记忆 `MemoryService.search_memories`；**本地命中→跳过联网**；本地无命中且开关开 → `retrieve_or_autofill` 补上下文。

验证命令：
```powershell
.\.venv\Scripts\python.exe work_logs\_g7e_web_loop_verify.py
```
真实输出：
```
[1] 事实疑问规则:  '恋爱中男生主动报备行程说明什么' -> True ; '哈哈好的' -> False
[2] 本地无命中 -> 触发联网 -> 落库:  factual=True local_hit=False triggered=True used_web=True sunk=1
[3] 沉淀后再问 -> 本地命中跳过联网: local_hit=True triggered=False reason=local_memory_hit_skip_web
[4] long_term_memory 落库行:  fact web_knowledge web_search 0.5 [web搜索] Q=恋爱中男生主动报备行程说明什么 | 报备行程=安全感与在意…
```

---

## 三、沉淀回路（item 3）

落库框架 = `services/memory_service.py::MemoryService`（重要度半衰期 τ=30/120 天、fact/lesson/conclusion 事实-推断分离）。
联网结果按 `source=web_search`、`memory_type=fact`、`category=web_knowledge`、`importance=0.5`（中）落 `long_term_memory`；
content 内嵌原 query（`Q=…`）使下次 LIKE 召回自闭合（见 [3] 本地命中跳过联网）。

用户可自查 sqlite：
```powershell
.\.venv\Scripts\python.exe -c "import sqlite3;c=sqlite3.connect('data/loveai.db');[print(r) for r in c.execute(\"SELECT memory_type,category,source,importance FROM long_term_memory WHERE source='web_search' ORDER BY id DESC LIMIT 5\")]"
```

---

## 四、离线自我复盘回路（追加第 4 件）

**新模块**：`services/self_review_loop.py`
- 入口：`SelfReviewLoop.run()`（`:__init__`/`run`）；夜间每日一次 `maybe_run_daily()`（:文末，默认凌晨 3 点、`self_review.enabled` 默认开、聊天进行中不跑）。
- 数据源（诚实登记）：
  - `chat_messages` 重复相似问题聚类（**已接，可用**，`:_gather_repeated_questions`）；
  - `user_corrections` 表：**全工程 rg 未找到该表 → 登记缺失数据源，未接**；
  - AI 低 confidence 自评字段：analysis_orchestrator 无统一低置信标记 → **登记缺失，未接**。
- 产出：①本周错处清单（按类归类 ②方法/③归因心理/④判断建议）②每类一条补足计划（联网搜什么+补什么进记忆）③至少真实执行一条（复用第 3 件 web+落库）。
- 落盘：`work_logs/self_review_YYYYMMDD.md`。

验证命令：
```powershell
.\.venv\Scripts\python.exe work_logs\_g7e_self_review_verify.py
```
真实输出（种子：同一问题重复 3 次）：
```
=== repeated_count: 1
=== plans:  归因/心理类答不准 -> 联网检索「恋爱中男生不主动找我是什么意思」并把结论沉淀进 long_term_memory(source=web_search)
=== executed: [{'used_web': True, 'sunk': 1, 'sources': ['测试AI搜索 <https://x.com/a>'], ...}]
=== memory rows:  self_review_gap web_search 0.5 [复盘补足] Q=恋爱中男生不主动找我是什么意思 | 男生不主动=可能忙/不确定…
```
落盘文件真实内容片段（`work_logs/self_review_20261103.md`）：
```
# 离线自我复盘报告 2026-11-03 12:34
## 一、本周错处清单（近 7 天，重复出现>=2 次的问题=答不准信号）
- 【归因/心理类答不准】「恋爱中男生不主动找我是什么意思」（重复 3 次）
## 三、已执行补足（至少一条）
- used_web=True sunk=1 reason= sources=['测试AI搜索 <https://x.com/a>']
## 四、数据源可用性（诚实登记）
- user_corrections 表：NOT_FOUND（缺失数据源，未接）
- AI 低 confidence 自评字段：NOT_FOUND（缺失数据源，未接）
```

---

## 五、备份 / SHA256

| 文件 | 备份 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|---|
| `services/analysis_orchestrator.py` | `.bak_20261103_g7e` | `9EAF8821A6A33F5DCA81B77870D6DFC38BC474999AF4A9C69E4ABAFD1792140A` | `A2F2C506D996833A143CEDEA43BA708BA896E2E01BB9A625F62C4EF52F12EAF6` |
| `services/self_review_loop.py` | 新建（无需备份） | — | `E70216D80F0E54C21D2C387DC2207D7ADD1DC1627E3958875FB493A7DED8747D` |

`py_compile` 两文件均通过。

---

## 六、卡点如实列（卡外部）
- **免费 AI 搜索真调不通**：playwright 在但浏览器自动化对风控/需登录 AI 站点挂起无结果；接线已就位，待用户：① 给一个可直连/已登录的搜索源 或 ② 配 CDP 复用登录态。当前真搜走 `used_web=False` 降级，绝不伪造。
- **user_corrections 表 / AI 低 confidence 字段**：全工程未找到，登记为缺失数据源，复盘回路暂只接 chat_messages 重复聚类这一可用源。

本 fix log：`work_logs/fix_20261103_g7e_web_search.md`。

---

## 七、第 ⑤ 环：主动外出自学（用户追加「自己去找公开资料自己来提炼」）

**新模块**：`services/self_learning_loop.py`（入口 `SelfLearningLoop.run()`）。
挂在 `services/self_review_loop.py::maybe_run_daily()` 夜间入口（复盘后紧随学习步骤，低优先，失败不阻断复盘）。

流程：选主题（默认「暧昧期聊天技巧」「恋爱中沟通技巧」）→ 直连源取真实公开资料（DuckDuckGo HTML 端点 / Wikipedia zh REST，无 key）→ 免费路由 LLM 提炼成可执行规则（LLM 不可用则规则模板并注明）→ 落记忆 `source=web_learning`、`importance=0.5` → 落盘 `work_logs/self_learning_YYYYMMDD.md`。

**诚实实跑结果（两直连源真不通 = 卡外部，不伪造）：**
```powershell
.\.venv\Scripts\python.exe -c "import sys;sys.path.insert(0,'.');from services.self_learning_loop import SelfLearningLoop;r=SelfLearningLoop(work_logs_dir='work_logs').run();print('fetched=',r['fetched_docs'],'sunk=',r['sunk'],'blocked=',r['blocked'])"
```
真实输出：
```
fetched= 0 sunk= 0 blocked= True
主题「暧昧期聊天技巧」: duckduckgo:ConnectTimeout(html.duckduckgo.com:443); wikipedia:ReadTimeout(zh.wikipedia.org)
主题「恋爱中沟通技巧」: duckduckgo:ConnectTimeout; wikipedia:ReadTimeout
```
落盘文件真实片段（`work_logs/self_learning_20261103.md`）：
```
# 主动外出自学报告 2026-11-03 12:38
## 状态：外网出口不通，未抓到真实公开资料（不伪造）
### 主题：暧昧期聊天技巧
- 抓到资料：0 条；提炼引擎：（无资料可提炼）；落库：0 条
- 直连源错误：duckduckgo:ConnectTimeout...; wikipedia:ReadTimeout...
```

**结论（如实）：** 本机无外网出口（DDG ConnectTimeout、Wikipedia ReadTimeout），主动外出自学**未抓到真实资料、未落库、未伪造**。模块与提炼/落库/落盘链路已就位，待外网通（或用户给可直连搜索源/代理）后即自动跑通——届时 `fetched_docs>0`、`sunk>0`、`source=web_learning` 落库行可见。

**SHA256：**
- `services/self_learning_loop.py`（新建）：`5DA0C614EDA24C959DB48671D0B72850B5F4A06CF43F63FD8FDE850A9CAD0C0B`
- `services/self_review_loop.py`（挂学习步骤后）：`0839789B59B24B59EC55C4C681C79D246AE9519E351DC98B76E9CCD8869CC18A`
- `py_compile` 通过。

## 登记补充（G7f-5）：user_corrections 数据源
- user_corrections 表全工程未找到、AI 低 confidence 字段无统一标记——**无需新建表**：已用「用户重复追问同一问题聚类」作为离线复盘触发信号替代（G7e-12 第④环已接），登记为已用替代方案解决。
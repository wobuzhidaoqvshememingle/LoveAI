# P1 修复碎片 C：代聊回复真实上下文接入 + complexity 动态选档

- 日期：2026-10-30
- 范围：仅改 `app/service_facade.py` 与 `services/chat_assist.py` 两个文件；读取 `services/memory_recall.py` / `services/style_learner.py` / `data/persons/<pid>/persona_profile.json` 仅作为调用方，未改它们；`knowledge/` 只读；未动 `dist/`、`backups/`、`skills_archive/`、`vendor_lightrag/`。

## 备份（改前）

| 原文件 | 备份名 |
|---|---|
| `app/service_facade.py` | `app/service_facade.py.bak_p1fix_20261030`（314,238 B） |
| `services/chat_assist.py` | `services/chat_assist.py.bak_p1fix_20261030`（47,133 B） |

## 改动明细

### 1. `services/chat_assist.py` — P1-6：complexity 不再硬编码 l3

**新增私有方法 `ChatAssistService._pick_complexity(self) -> str`**（紧接 `__init__` 之后）：
返回 `"l1"` / `"l2"` / `"l3"` 之一，选择优先级：

1. **显式配置强制档位**：读 `llm.routing.mode`（兼容旧 key `llm.complexity` / `llm.device_tier`），值为 `l1/l2/l3` 直接返回。
2. **有云端 key 或免费 key → l3**：探测 `llm.cloud.api_key` / `llm.api_key` / `llm.free.openrouter_key` 任一非空，且 `gw.l3_available` 不为 False，选 `l3`。
3. **l2 可用 → l2**：`gw.l2_available` 为真时选 `l2`。
4. **兜底 l1**。

每步失败都 `logger.debug` 跳过，不抛异常；无 `llm_gateway`（单测/mock）直接返回 `l1`。

**第 ~705 行（原 643 行）生成调用**：
- 改前：`complexity="l3",  # P0-7: 硬编码l2改为l3，优先云端→免费→本地逐级降级`
- 改后：`complexity=self._pick_complexity(),  # P1-6: 不再硬编码 l3——按配置/网关实际能力动态选 l3→l2→l1`

> 注：未改 `llm_gateway.py` 内部降级链（l3付费云端 → free免费 → l2本地Qwen → l1本地SmolLM → 规则兜底），这里只决定「从哪档起步」。

### 2. `app/service_facade.py` — P1-5：context / contact_profile 真接

**顶部 import 补全**（原本缺 `os`/`sys`/`Optional`，新增 helper 用到）：
- 改前：`from typing import Any, Dict, List`（无 os/sys）
- 改后：顶部加 `import os`、`import sys`，typing 加 `Optional`。

**新增私有方法 `_load_contact_profile(self, person_id) -> Optional[dict]`**：
- 路径：`<root>/data/persons/<pid>/persona_profile.json`；不存在则兜底找 `personality.json`；都不存在返回 None。
- JSON 解析失败/非 dict 返回 None；任何异常 `logger.warning` 返回 None，不抛。

**新增私有方法 `_build_chat_assist_context(self, person_id, chat_text) -> str`**：
按顺序拼接四段，任何一段失败只 `logger.warning` 跳过：
1. **最近聊天记录**：复用现成 `self._get_recent_context(pid, limit=10)`（已含最近 7 天情绪趋势摘要）。
2. **用户本人说话风格**：`self._style_learner.build_style_context()`（StyleLearner 学习结果，含平均句长/语气词/口头禅/常用表情）。
3. **长期记忆召回（MemoryRecaller）**：从 `self._memory.get_memories(pid, active_only=True)` 取条目，按 `category` 映射到五类桶（preference/personality→user_profile，relationship→episodic，behavior→procedural，其余→semantic），用 `MemoryRecaller().recall(chat_text, {"entries": entries}, k=3)` 召回，`render_prompt_block()` 渲染成 prompt 块拼进去。接线模式与 `_run_analysis` 主链路 line 1536-1566 完全一致。

**改写 `_chat_assist_to_overlay` 内的 generate_replies 调用**（原 line 3450-3451）：
- 改前：
  ```python
  replies_data = svc.generate_replies(
      user_message=chat_text or "", context="", contact_profile=None)
  ```
- 改后：
  ```python
  pid = person_id or self._get_active_person_id() or ""
  ctx_str = self._build_chat_assist_context(pid, chat_text or "")  # try/except 包好
  contact = self._load_contact_profile(pid)                       # try/except 包好
  replies_data = svc.generate_replies(
      user_message=chat_text or "",
      context=ctx_str or "",
      contact_profile=contact,
  )
  ```
- `person_id` 不再是摆设：空时从 settings 表 `active_person_id` 兜底读，透传到最近聊天、persona_profile、MemoryRecaller 三路。

## 接入的模块清单（context / contact_profile 实际接了谁）

| 数据 | 来源 | 调用方式 |
|---|---|---|
| 最近 N 条聊天 + 7 天情绪趋势 | `ServiceFacade._get_recent_context(pid, limit=10)`（本类已有） | 直接调用 |
| 联系人画像 | `data/persons/<pid>/persona_profile.json`（兜底 `personality.json`） | `_load_contact_profile` 新加 |
| 用户本人说话风格 | `services/style_learner.py StyleLearner.build_style_context()`（经 `self._style_learner` 注入） | 直接调用 |
| 长期记忆召回 | `services/memory_recall.py MemoryRecaller.recall/render_prompt_block` + `self._memory.get_memories(pid)` | 复用主链路接线模式 |

## 验证结果

### 1) Import 冒烟
```
$ .\.venv\Scripts\python.exe -c "from app.service_facade import *; from services.chat_assist import ChatAssistService; print('import ok')"
import ok
```

### 2) 独立验证脚本 `_verify_p1_generate.py`（工程根新增）
```
[A] 无网关         -> l1
[B] 空配置+l2可用 -> l2
[C] 有云端 key    -> l3
[D] 配置强制 l1   -> l1
[E] l3 不可用     -> l2
[F] _load_contact_profile(不存在 pid) -> None
[G] _build_chat_assist_context(不存在 pid) -> str, len=0
[H] 空 pid 安全 -> ctx len=0, profile=None
[OK] 全部断言通过
```

### 3) pytest 目标用例
```
$ python -m pytest tests/ -k "chat_assist or service_facade" -q
5 passed, 2289 deselected in 7.10s
```

### 4) 既有失败（与本次改动无关，HEAD 上同样挂）
- `tests/test_cooldown_table.py::TestRouterCooldownWiring::*`：FreeModelRouter 429 退避/冷却表逻辑，未触碰 `gateway/`。
- `tests/test_wiring_groupA.py` 部分用例：`_make_facade` line 68 把 `_chat_assist_to_overlay` mock 成 `lambda text: []`（1 参），但生产 `_run_analysis` 调 `self._chat_assist_to_overlay(chat_text, person_id)` 传 2 参——HEAD stash 验证过该套件基线即 7 failed / 2 passed，本次改动后随更多用例被收集，passed 从 2 升到 29，未新增与 P1 相关的回归。按红线未改测试文件。

## 交付物
- 改动文件：`app/service_facade.py`、`services/chat_assist.py`
- 备份：`app/service_facade.py.bak_p1fix_20261030`、`services/chat_assist.py.bak_p1fix_20261030`
- 独立验证：`_verify_p1_generate.py`（工程根）
- 本碎片：`docs/_fixlog_frag_C.md`

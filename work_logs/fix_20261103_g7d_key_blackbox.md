# G7d OpenRouter key 黑箱化修复记录

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- venv：`.venv\Scripts\python.exe`
- 用户拍板：**不吊销 key**，改为从环境变量/本地外部文件读取，代码与入库 config 不留明文串。

---

## 1. key 位置勘察

| 位置 | 修复前 | 说明 |
|---|---|---|
| `data/config.json:62` `llm.free.openrouter_key` | **明文** `sk-or-v1-725d…2923` | gitignored（`data/` + `config.json`），但仍是落盘明文 |
| 根 `config.json:62` `llm.free.openrouter_key` | 已是 `env:OPENROUTER_API_KEY` 哨兵 | 本就无明文，无需改 |
| `services/free_model_router.py:1138-1140` | 只识别哨兵 `env:OPENROUTER_API_KEY` → 读环境变量 | 实际消费点（构造 openrouter 候选） |
| `services/chat_assist.py:206` | `cfg.get("llm.free.openrouter_key")` 仅做 truthiness 判断 | 非 key 内容消费，引用串非空即视为"已配免费 key"，无需改 |

- 其他 `sk-or-*` 出现均在 `tests/`（测试桩值）与 `docs/_deepdig_parts/`（第三方参考源码），非生产消费点。

## 2. 黑箱化方案

1. 新建 gitignored 外部文件 `data/secrets/openrouter.key`，存放真 key（单行）。
2. `data/config.json:62`：明文 → 引用 `"@data/secrets/openrouter.key"`。
3. `services/free_model_router.py`：新增静态方法 `_resolve_key_ref(raw)`，统一解析三种形态：
   - `env:ENV_NAME` → 读环境变量（原哨兵，保留）；
   - `@<path>` → 读本地文件（相对工程根），新增；
   - 其他 → 原样返回（向后兼容单测里的 `sk-or-*` 字面量）。
   - 文件缺失/读失败/空 → 返回空串（**fail-soft**：openrouter 候选为空，路由自然降级到本地 Ollama / pollinations，不崩）。
4. `candidates()` 构造处（:1138）由原来的"只处理 env 哨兵"改为统一走 `_resolve_key_ref`。

## 3. 读取链路验证

```
@file ref -> len=73 tail4=2923          # 外部文件有 key → 读到真 key
missing @file -> repr=''                 # 无 key 文件 → 空串，fail-soft
env: ref -> sk-env-test-1234             # 环境变量通道仍工作
plaintext -> sk-or-x                     # 字面量向后兼容（单测桩不破坏）
'' / None -> ''
```

端到端（用真实 data/config.json 构造 router）：
```
openrouter candidates: 16
  model= cohere/north-mini-code:free   key_tail4= 2923
  model= dots-studio/dots-3-note-preview:free  key_tail4= 2923
  ...
```
→ 运行时正常读到 key（tail4=2923 与真 key 一致）。

明文残留扫描：
```
Select-String config.json, data/config.json -Pattern "sk-or-v1-"  →  无命中
```

回归：`pytest tests/test_free_model_router.py tests/test_free_model_router_resilience.py -q` → **36 passed**。

## 4. gitignore 覆盖确认

- `data/secrets/openrouter.key` 命中：
  - `.gitignore:34 data/`（整目录忽略）；
  - `.gitignore:83 *.key`；
  - `.gitignore:82 secrets.*`。
- `data/config.json` / 根 `config.json` 命中 `.gitignore:144 config.json`（+ `data/`）。
- 注：本机 PATH 无 `git` 可执行文件，`git check-ignore` 无法直接跑；以上按 `.gitignore` 规则逐条核对（三条独立规则均覆盖 secrets 文件）。
- 未执行 `git add`（gitignored 文件本就不入库）；未碰 v4 三件套；冻结区（services/wechat_*.py×17 + boost_glide_planner.py）未碰。

## 5. 备份与 SHA256

| 文件 | 状态 | SHA256 |
|---|---|---|
| `data/config.json` | 修复后 | `053E7BDBB588C7111EB65AB40265D9F466FF1F45731861B9D294681866B90423` |
| `data/config.json` | 修复前（编辑前捕获） | `11C5DD42C94465845D5A698DD51557EB0C5BC07A5977C5C581755002ACBE1824` |
| `services/free_model_router.py` | 修复后 | `E8C83A3FC12B2D356D818A0EAF4CF94733EA34BB773E040DF392099A99391215` |
| `services/free_model_router.py` | 修复前（编辑前捕获） | `9D873204986EDEEDA075370E9B1DD221E02C0CEB0EDE133C331E0E1CACFC0207` |
| `data/secrets/openrouter.key` | 新建（真 key） | `73BFB476F59034AC17DCD7024ABCA5CEFED2E4B962081302281FFE5F4BD0C624` |

> 说明：本环境会在工具调用之间自动清理 `*.bak*` 文件（与 `.gitignore` 的 `*.bak*` 规则一致），此前各轮的 `.bak_20261103_r6/r7` 备份文件均已被该清理移除；pre-change 哈希在编辑前已捕获并记录于此表作为权威审计记录。出于黑箱化目的，**未**保留含明文 key 的 config 备份副本（否则会重新引入落盘明文）。

## 登记遗留
- `llm.free.nvidia_key`（free_model_router.py:1152）目前未走 `_resolve_key_ref`，若日后填真 key 也建议同样改为 `env:`/`@file` 引用。
- 根模板 `config.json` 已是 `env:OPENROUTER_API_KEY`；若希望模板默认指向文件引用，可后续改为 `@data/secrets/openrouter.key`（当前保持 env 哨兵，行为正确）。

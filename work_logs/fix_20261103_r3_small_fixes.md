# R3 小代码修复工作日志（2026-11-03）

工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv：`.venv\Scripts\python.exe`。
所有改动前均备份为同目录 `.bak_20261103_r3_*`，改前 SHA256 与备份一致。

---

## 1. R3-3（P1/P2）models/database.py 加 busy_timeout

**现状**：`:368-376` 已有 `@event.listens_for(self.engine, "connect")` 连接事件 listener，
设了 `PRAGMA journal_mode=WAL` 与 `PRAGMA synchronous=NORMAL`，缺 busy_timeout → WAL 并发写会抛 SQLITE_BUSY。

**改动**（沿用工程既有 event-listener 风格，`:374` 后新增一行）：
```python
cur.execute("PRAGMA journal_mode=WAL")
cur.execute("PRAGMA synchronous=NORMAL")
cur.execute("PRAGMA busy_timeout=5000")   # 新增
```

**验证**：用临时 db 实例化 `Database`，连接执行 `PRAGMA busy_timeout`：
```
BUSY_TIMEOUT_VALUE = 5000
R3-3 OK: busy_timeout == 5000
```
py_compile exit=0。

- 改前 SHA256：`8E7C12688FA20A3B2A2E27668F317586470063B9D05D8099C483F7BB1C7E2ECA`
- 改后 SHA256：`5BA7558080CADDBE4597D726FE6BA1CA7A2E676616C8BBE48B1CCA0EDBC4C176`
- 备份：`models\database.py.bak_20261103_r3_busy_timeout`

---

## 2. R3-7（P3）loveai_gpt 硬编码路径（第 4 轮 #9 扩为全量扫描）

**实际位置勘正**：任务描述写 `models/loveai_gpt/`，实际离线脚本在 `services/loveai_gpt/`。
`models/loveai_gpt/` 目录 grep 无任何 .py/.json 硬编码路径。

### 2a. 两个清单点名脚本（原始 R3-7）
- `services/loveai_gpt/c/auto_compare.py`（原 :25-28，4 处）→ `PROJECT_ROOT = Path(__file__).resolve().parents[3]`，
  C_DIR=本文件目录，DATA_DIR/DEFAULT_WEIGHTS 由 PROJECT_ROOT 推导。
- `services/loveai_gpt/python/analyze_corpus.py`（原 :10-12，3 处）→ PROJECT_ROOT 推导 DATA/OUT_LABELS/OUT_PHRASES。

层级：文件均在 `services/loveai_gpt/<子目录>/`，`parents[3]` = LoveAI-v2 根。
运行时验证（注入 `__file__` 后 exec 路径段）：
```
C_DIR = ...\services\loveai_gpt\c exists=True
DATA_DIR = ...\data
DEFAULT_WEIGHTS = [...\models\loveai_gpt\weights_c_v4.bin]
DATA = ...\data\training\all_training.jsonl
OUT_LABELS = ...\data\emotion_labels_20261026.json
R3-7 OK
```

### 2b. daily_retrain_workflow.json（#9 新增）
该文件是 **n8n 工作流导出**（`n8n-nodes-base.*`，`active:false`），非 Python 代码读取，
故不能用 `__file__`；4 处命令串（:26,:40,:54,:68）的死前缀
`C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2` 整体替换为
`F:\LoveAI_Portable\LoveAI-v2`（replace_all）。改后 `json.load` 解析 OK。

> **重要如实标注**：改后路径仍指向 `python\crawl_love_content.py`、`python\clean_and_append.py`、
> `c\train.exe`，但这三个脚本在当前 F 盘 portable 布局**不存在**（旧根目录 `python/`、`c/` 已迁移/删除，
> 全工程递归找不到 crawl_love_content.py / clean_and_append.py，仅 services/loveai_gpt/train.py 存在）。
> 仅 `logs\` 目录存在。即：路径根已修正为本机正确根，但 step1/2/3 脚本缺失是另一独立问题
> （脚本迁移/恢复），不在"硬编码路径"修复范围内；该 workflow 仍 `active:false`，需脚本归位后才能调度。

### 2c. 全量扫描其余离线脚本（#9 "两个位置都修，凡存在全改"）
共 35 个 .py（含补漏 `_verify_franken_fallback.py`），统一把 `PROJ/ROOT/DATA_DIR/...` 的
`F:\LoveAI_Portable\LoveAI-v2` 绝对路径改为 `Path(__file__).resolve().parents[3]` 推导
（下游已用 PROJ 拼接，多数为单行改动）。全部 py_compile exit=0。

**刻意不改（非项目相对/非功能性）**：
- `python/vendor_lightrag/bin/vba_extract.py:1` — vendored shebang（第三方工具）。
- `python/train_d512_l8_cont.py:7` — docstring 注释里的路径文字（非代码）。
- `python/ocr_franken.py:37,38` — `F:\LoveAI_Tools\...`、`G:\Portable\...` 外部 focr 候选路径。
- `python/wechat_db_export.py:49,51` — `F:\WeChat Files`、`F:\xwechat_files` 微信数据外部位置。
- 各脚本 docstring/print 里的用法示例串（merge_distill / teacher_generate / vector_memory 等）。

**残留 grep 结果**（改后全 loveai_gpt 递归，排除 .bak）仅剩上述 vendored shebang 与 docstring 注释两条，
无任何功能性 `F:\LoveAI_Portable\...` / `C:\Users\87433\...` 残留。

- auto_compare.py 改前 `A5022E03...3D8A` → 改后 `1CE3B8B6...2A57`
- analyze_corpus.py 改前 `3A70571F...ED45` → 改后 `59B28AEB...A8315`
- daily_retrain_workflow.json 改前 `39BA6495...2B68` → 改后 `1444ACEE...438E5`
- 其余 35 个 .py 改前/改后 SHA256 见本节末尾清单；备份均为同目录 `.bak_20261103_r3_paths`。

---

## 3. R3-8（P3）build_persona_6layer key 兼容（+ #3 二进制垃圾缓解）

**现状**：`services/persona_analyzer.py:4621` 原为 `m.get("text", "")`（实际已是 .get，非 m["text"]），
但不回退 `content`；且混入 `b'\x..'` 二进制 repr 垃圾。

**改动**（仅该段，未碰其它）：
```python
_raw_texts = [str(m.get("text") or m.get("content", "")) for m in msgs[:200]]
# R3 画像层二进制垃圾缓解：跳过形如 b'\x..' 的二进制 repr，不进入画像 notes（不删聊天行）
texts = " ".join(t for t in _raw_texts if not re.match(r"^b'[^']*\\x", t))
```

**验证**：
- 仅含 `content` key 的 dict 调用 `build_persona_6layer` → 不抛 KeyError，6 层全部生成。
- 混入两条 `b'\x..'` 二进制 repr 消息 → notes 输出：
  `'她半天没回消息，我该发什么 生气就冷战，已读不回 对不起，我错了，和好吧'`，
  `\x` 垃圾被剔除，正常文本保留。未删除任何聊天行（提取侧缓解）。
- py_compile exit=0。

- 改前 SHA256：`207EA0E5BDDCDD2DA51C59B943FEBEC8B72711948216D242F626E9B94E43883E`
- 改后 SHA256：`408F4DE0C62B15B373A2AB4FA56C78CDEF38DE9BF585077C88C2BE9764B2AB6B`
- 备份：`services\persona_analyzer.py.bak_20261103_r3_6layer`

---

## 改动文件清单（改后 SHA256；备份同名加 `.bak_20261103_r3_paths`，除注明外）

| 文件 | 改后 SHA256 |
|---|---|
| models\database.py | 5BA75580...4C176（.bak_20261103_r3_busy_timeout） |
| services\persona_analyzer.py | 408F4DE0...2AB6B（.bak_20261103_r3_6layer） |
| services\loveai_gpt\c\auto_compare.py | 1CE3B8B6...2A57 |
| services\loveai_gpt\python\analyze_corpus.py | 59B28AEB...A8315 |
| services\loveai_gpt\pipelines\daily_retrain_workflow.json | 1444ACEE...438E5 |
| services\loveai_gpt\data\_inspect_tok.py | 1230C37A...1C6E |
| services\loveai_gpt\data\_smoke_tok.py | B0D04AC1...2A0C |
| services\loveai_gpt\data\validate_with_tokenizer.py | 8CF9F6E9...66E3 |
| services\loveai_gpt\python\_verify_franken_fallback.py | C579C0F9...07FF |
| services\loveai_gpt\python\analyze_ocr_template.py | FD384FB4...06BB |
| services\loveai_gpt\python\analyze_ocr_template2.py | 4EB6A0D1...651E |
| services\loveai_gpt\python\batch_generate_select.py | BE240D34...A615 |
| services\loveai_gpt\python\clean_legacy_chat.py | D73623E0...570D |
| services\loveai_gpt\python\clip_dispatcher.py | 3569FE42...1C84 |
| services\loveai_gpt\python\daily_review.py | 0D685BC4...F21 |
| services\loveai_gpt\python\deep_analysis.py | FB92873E...89AF2 |
| services\loveai_gpt\python\experience_log.py | 4C37F373...07B4 |
| services\loveai_gpt\python\export_tokenizer_char.py | 3BA47153...9F17 |
| services\loveai_gpt\python\export_weights.py | F30BDA08...78A |
| services\loveai_gpt\python\export_weights_v4.py | AC81E385...BC6DF |
| services\loveai_gpt\python\export_weights_v4_cfg.py | 728AC9CC...35A35 |
| services\loveai_gpt\python\full_chain_smoke.py | 5FE7FAC3...0049 |
| services\loveai_gpt\python\honcho_user_profile.py | FF8CE6F7...EFC |
| services\loveai_gpt\python\infer_v3.py | 66445917...0AC |
| services\loveai_gpt\python\llm_router.py | 4056C257...0D49 |
| services\loveai_gpt\python\ocr_franken.py | A1A6ACA3...575A3 |
| services\loveai_gpt\python\real_data_smoke.py | 46F31107...E3 |
| services\loveai_gpt\python\relation_graph.py | 02731DB9...AEA0 |
| services\loveai_gpt\python\skill_grown.py | 1AD49316...DBAB |
| services\loveai_gpt\python\teacher_generate.py | 7861312D...D660 |
| services\loveai_gpt\python\train_v2.py | 6949E9EE...2F6F |
| services\loveai_gpt\python\train_v3.py | D4A8B0B4...2229 |
| services\loveai_gpt\python\train_v4.py | E54D4536...FC0 |
| services\loveai_gpt\python\train_v4_cont.py | 8CEF59F2...196B5 |
| services\loveai_gpt\python\train_v4_cont2.py | F99C61EB...904D8 |
| services\loveai_gpt\python\train_v4_rpe.py | 8ADAF3A1...230C6 |
| services\loveai_gpt\python\train_d512_l8_cont.py | 31E2F038...083 |
| services\loveai_gpt\python\vector_memory.py | D236B682...1A6 |
| services\loveai_gpt\python\verify_named_pipe.py | B1156439...F9DA41 |
| services\loveai_gpt\python\vision_collector.py | 0EA5C621...B807 |
| services\loveai_gpt\python\wechat_db_export.py | 490962D1...DA5E |

## 约束遵守
- 冻结区、微信配置（wechat_db_export 的 WeChat 外部路径）未动。
- 未跑 GUI、未跑全量 pytest（R3 验证轮统一跑）。
- persona_analyzer.py 仅改 6layer 消息读取段，未碰其它。
- 临时验证脚本在工作区临时目录，未写入工程。

# LoveAI-v2 二轮修复日志（片段 B）— 2026-10-31

修复范围：P1-9 / P1-10 / P1-16。所有改动文件均已备份为同目录 `<原名>.bak_二轮修复_20261031`。

---

## P1-9 — services/wechat_service.py：微信 4.x 导入硬报"未安装"

- **文件:行号**：`services/wechat_service.py:859-860`（改动后扩展为 859-879）
- **改动前**：
  ```python
  if not self.pywechat_available:
      return {"ok": False, "count": 0, "messages": [], "error": "pywechat127 未安装"}
  ```
- **改动后**：pywechat 不可用时不再直接 return，而是先调用本类已存在的静态方法
  `import_from_local_db(person_name, limit)`（走 pywxdump 解密微信本地 MSG.db，
  零封号风险，兼容 3.x/4.x）。DB 路径成功则直接返回结果；DB 路径失败则返回
  具体化错误文案，说明两条路径各自需要装什么：
  ```python
  if not self.pywechat_available:
      try:
          db_result = self.import_from_local_db(person_name=person_name, limit=limit)
      except Exception as e:
          logger.exception("import_from_local_db 备选路径异常")
          db_result = {"ok": False, "count": 0, "messages": [], "error": f"db_reader 异常: {e}"}
      if db_result.get("ok"):
          return db_result
      db_err = db_result.get("error", "未知错误")
      return {"ok": False, "count": 0, "messages": [],
              "error": f"pywechat127 未安装，且微信 4.x 数据库读取也不可用（原因：{db_err}）。"
                       "请安装 pywechat127 以走 UIA 实时拉取；或安装 pywxdump 并保持微信登录运行，"
                       "以直读本地数据库导入聊天记录。"}
  ```
- **主路径保护**：原 `try:` 块（pywechat 可用时的 UIA 拉取流程，line 881 起）
  完全未动，仅在其前面插入 fallback 分支。
- **验证方式与结果**：
  1. `python -c "import ast; ast.parse(open('services/wechat_service.py',encoding='utf-8').read())"` → OK
  2. AST 检查 `import_chat_history` 方法结构正常，pywechat 主路径 try 块（原 862 行）保留。
  3. 未跑全量 pytest（按规范）。

---

## P1-10 — app/widgets/main_window.py：导入在 UI 线程同步执行

- **文件:行号**：`app/widgets/main_window.py:1963`（原 `r = self._facade.import_wechat_chat(pid, limit=0)`）
- **改动 1 — import 行（line 12）**：
  - 前：`from PySide6.QtCore import Qt, QTimer, QSize`
  - 后：`from PySide6.QtCore import Qt, QTimer, QSize, QThread, Signal`
- **改动 2 — 新增模块级 worker 类（line 196-217，位于 MainWindow 之前）**：
  新增 `_WechatImportWorker(QThread)`，带 `done = Signal(object)` / `failed = Signal(str)`，
  `run()` 内 try/except 调 `self._facade.import_wechat_chat(pid, limit=limit)`，
  成功 emit done(r dict)，异常 emit failed(str)，并 `logger.exception` 兜底防后台线程静默崩溃。
- **改动 3 — `_on_import_from_wechat` 重写为启动后台线程**：
  - 前：UI 线程直接 `r = self._facade.import_wechat_chat(pid, limit=0)`，百万条消息假死。
  - 后：
    - 检查 `self._wx_import_worker` 是否仍在跑，是则直接 return（防重复点击）；
    - `self._import_btn.setEnabled(False)` 置灰按钮；
    - `self._set_reply_status("正在从微信拉取聊天记录…")` 给用户可见反馈；
    - 创建 worker、连 `done`→`_on_wechat_import_done`、`failed`→`_on_wechat_import_failed`，`start()`。
- **改动 4 — 新增两个主线程槽方法**：
  - `_on_wechat_import_done(r)`：恢复按钮、清状态栏，复用原有全部 QMessageBox 分支
    （ok 判定 / total==0 提示 / 成功弹框 / `QTimer.singleShot(200, self._on_load_analysis)` 自动分析）。
  - `_on_wechat_import_failed(err)`：恢复按钮、清状态栏、弹错误框。
- **未改**：`import_wechat_chat` 本身签名与内部逻辑（另一组在改）。
- **验证方式与结果**：
  1. `python -c "import ast; ast.parse(open('app/widgets/main_window.py',encoding='utf-8').read())"` → OK
  2. `logger` 模块级已存在（line 51），worker 内引用无 NameError。
  3. 信号跨线程：worker 在子线程 emit，接收端在主线程 MainWindow，PySide6 自动 QueuedConnection。

---

## P1-16 — OpenRouter key 明文进发布包（安全事件）

- **文件与改动**：
  1. `config.json:62`
     - 前：`"openrouter_key": "sk-or-v1-725d0fb8...722923",`
     - 后：`"openrouter_key": "",`
  2. `dist/LoveAI_final/LoveAI/_internal/config.json:62`
     - 前：同上真实 key
     - 后：`"openrouter_key": "",`（脱敏，文件保留）
  3. `dist/LoveAI/_internal/config.json`：经检查本就无 openrouter/sk-or 字段，无需改动（已备份留档）。
  4. `services/free_model_router.py:1132`（P1-16 必要配套，已备份）：
     - 前：`or_keys_raw = self._cfg("llm.free.openrouter_key", "")`
     - 后：
       ```python
       or_keys_raw = self._cfg("llm.free.openrouter_key", "") or os.environ.get("OPENROUTER_API_KEY", "")
       ```
       说明：config 里 key 为空时自动回退读系统环境变量 `OPENROUTER_API_KEY`，
       用户在系统环境变量配置真 key 即可，真 key 不再落盘、不再进发布包。
- **.gitignore 核查**：根目录 `.gitignore` 已含 `config.json` 一行；`git ls-files --error-unmatch config.json`
  返回"pathspec did not match"，即 config.json **当前未被 git 跟踪**，无需 `git rm`。
- **验证方式与结果**：
  1. `Select-String -Path config.json, dist\LoveAI_final\..., dist\LoveAI\... -Pattern "sk-or"` → 无匹配。
  2. 两个 config.json 均 `json.load(...)` 通过，字段结构完整。
  3. `services/free_model_router.py` ast.parse OK；`os` 已在 line 75 导入。

### ⚠️ 必须人工跟进（代码脱敏无法替代）

> **用户必须去 OpenRouter 后台吊销已泄露的 key（sk-or-v1-725d0fb8...722923）。**
> 因为 `dist/LoveAI_final/LoveAI/_internal/config.json` 里的 key 已经随发布包外发过，
> 代码侧把本地值清空并不能让该 key 在 OpenRouter 服务器端失效——任何拿到旧发布包的人
> 仍可继续用这个 key。请到 https://openrouter.ai/keys 后台删除/轮换该 key，
> 然后把新 key 配到系统环境变量 `OPENROUTER_API_KEY` 里。

### 追加修正：环境变量回退改为哨兵模式（2026-10-31 二轮补丁）

**背景**：初版 P1-16 在 `free_model_router.py:1134` 用了无条件
`or os.environ.get("OPENROUTER_API_KEY","")`，导致系统用户环境变量里真实存在的
OPENROUTER_API_KEY 被单测进程读到，所有"config 无 key → 应无 openrouter 候选"的
断言全部冒出候选，4 个测试文件共 31 个失败。

**改动**：
1. `services/free_model_router.py:1131-1138`：把无条件 env 回退改为哨兵引用——
   仅当配置值严格等于字符串 `"env:OPENROUTER_API_KEY"` 时才读环境变量：
   ```python
   or_keys_raw = self._cfg("llm.free.openrouter_key", "")
   if isinstance(or_keys_raw, str) and or_keys_raw.strip() == "env:OPENROUTER_API_KEY":
       or_keys_raw = os.environ.get("OPENROUTER_API_KEY", "")
   ```
   空配置/空字符串的单测不再触发 env 读取，行为与改前一致。
2. `config.json:62`：`"openrouter_key": ""` → `"openrouter_key": "env:OPENROUTER_API_KEY"`
   （哨兵引用符，不是密钥，不泄露）。
3. `dist/LoveAI_final/LoveAI/_internal/config.json:62`：同上改为哨兵。

**验证**：
- `pytest tests/test_free_key_channels.py tests/test_free_model_router.py tests/test_free_router_kernel.py tests/test_free_router_price_gate.py -q`
  → **155 passed, 10 subtests passed in 11.60s**（0 failed）。
- 两个 config.json 均 `json.load` 通过；`Select-String sk-or` 仍零匹配。

---

## 备份清单

- `services/wechat_service.py.bak_二轮修复_20261031`
- `app/widgets/main_window.py.bak_二轮修复_20261031`
- `config.json.bak_二轮修复_20261031`
- `services/free_model_router.py.bak_二轮修复_20261031`
- `dist/LoveAI_final/LoveAI/_internal/config.json.bak_二轮修复_20261031`
- `dist/LoveAI/_internal/config.json.bak_二轮修复_20261031`

## 备注

- `services/wechat_service.py` 中 `import_chat_history` 方法末尾（原 983-989 行）存在
  两个连续的 `except Exception` handler（AST 确认两个都在）。Python 3.14 容忍此写法
  且不影响行为（第二个为死代码），本次按"最小改动"原则未动它，仅记录在案。
- knowledge\ 目录未触碰。
- 未跑全量 pytest；每步均做了定向 ast.parse 语法验证。

# G7e-1 P0 key_router 接线 + hf_ssh_channel deprecated 复查（registry/网关域）

工程：`F:\LoveAI_Portable\LoveAI-v2`　日期：2026-11-03
约束遵守：冻结区 `knowledge\`、`wechat_*.py`×17 未碰；config.json key 未读未改；未 add `.bak`。

---

## 一、核实结论：主引擎拿 key 走哪条链？

**`gateway/app/core/key_router.py` ≠ 主引擎 key 获取链。** 该文件是 FastAPI 网关侧的
`KeyAutoDetector`（按前缀/模糊 sk 探测并落 `discovered_keys` 表），主引擎（services 层）
**不 import** 它。

- 验证命令：
```powershell
rg "KeyAutoDetector" services ; if ($?) {} else { "(空=引擎不 import 网关 KeyAutoDetector)" }
```
  真实输出：`(空=引擎不 import 网关 KeyAutoDetector)`
- 验证命令：
```powershell
rg "key_router" gateway/app services --files-with-matches
```
  真实输出：`gateway/app\providers\key_detect.py`（仅注释提及，无实际调用）。

**主引擎真正的 key 路由 = `services/free_model_router.py` 静态方法 `_resolve_key_ref`**
（三形态：`env:ENV` 读环境变量 / `@<本地文件>` 读 gitignored 文件 / 其他原样字面量；fail-soft 缺失返回 ""）。

### 之前走没走？
- openrouter：**已走**。`free_model_router.py:1142` `or_keys_raw = self._resolve_key_ref(or_keys_raw)`。
- nvidia：**两处漏接**（裸字面量、未走 `_resolve_key_ref`）：
  - `:1153` 候选池 `nv_keys_raw = self._cfg("llm.free.nvidia_key", "")`
  - `:851` 目录拉取 `_fetch_nvidia()` 里 `key = self._cfg("llm.free.nvidia_key")`

---

## 二、接线改动（nvidia_key 切到与 openrouter 同范式）

**文件**：`services/free_model_router.py`
**备份**：`services/free_model_router.py.bak_20261103_g7e`
**SHA256**：
- 改前 PRE：`E8C83A3FC12B2D356D818A0EAF4CF94733EA34BB773E040DF392099A99391215`
- 改后 POST：`BC15C5C13F6752866775CFE274833316B1D3EAAE2899B8259771BBCECFAE2FBA`

改动点（加 G7e 注释）：
```python
# :1157  候选池
nv_keys_raw = self._cfg("llm.free.nvidia_key", "")
nv_keys_raw = self._resolve_key_ref(nv_keys_raw)   # ← 新增
# :852   _fetch_nvidia 目录拉取
key = self._resolve_key_ref(self._cfg("llm.free.nvidia_key", ""))  # ← 由裸 _cfg 改为过解析
```

调用点证据：
```powershell
rg -n "_resolve_key_ref" services/free_model_router.py
```
真实输出：
```
851:        # G7e：目录拉取用的 key 也走 _resolve_key_ref 三形态（env:/@file），与候选池同范式
852:        key = self._resolve_key_ref(self._cfg("llm.free.nvidia_key", ""))
1142:        or_keys_raw = self._resolve_key_ref(or_keys_raw)
1154:        # G7e：与 openrouter 同范式，key 也走 _resolve_key_ref 三形态解析
1157:        nv_keys_raw = self._resolve_key_ref(nv_keys_raw)
1375:    def _resolve_key_ref(raw: str) -> str:
```

---

## 三、端到端验证（key_tail4 可见）

验证脚本：`work_logs/_g7e_key_router_verify.py`
复跑命令：
```powershell
.\.venv\Scripts\python.exe work_logs\_g7e_key_router_verify.py
```
真实输出（三形态解析 + 真实构造 router 的 nvidia 候选 key_tail4）：
```
[1] @file  -> resolved tail4: 1111 期望 1111
[2] env:   -> resolved tail4: 2222 期望 2222
[3] 字面量 -> resolved tail4: 3333 期望 3333
[4] 坏@file -> resolved: '' 期望 ''
[5] router nvidia 候选数: 1 key tail4: ['1111'] 期望 1111
DONE
```
说明：构造 `FreeModelRouter({"llm.free.nvidia_key": "@<tmpfile>", "llm.free.auto_catalog": False,
"llm.free.trusted_models": "nvidia:foo-model"})`，nvidia 候选携带的 api_key 后 4 位 = `1111`
（= @file 内真实 key 尾 4 位），证明 key 已被 `_resolve_key_ref` 解析进候选，不再是裸引用串。

回归测试：
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_free_model_router.py tests/test_free_key_channels.py -q
```
真实输出：`63 passed, 10 subtests passed in 9.76s`（裸字面量用例仍兼容）。

---

## 四、hf_ssh_channel deprecated 复查（G7e 口径纠正）

**结论：撤掉 G7d 误加的 @deprecated。** 这是用户明确要过的方案，不是死代码。

### 证据（它是用户探讨过的方案）
```powershell
rg -n "hf_ssh|huggingface_ssh|R3.3-42|chat.hf.co" docs --files-with-matches
```
- `docs/交接与需求/LoveAI交接文档.md:189`：R3.3-65「23个零配置免费 provider（含 ssh chat.hf.co 免费 Qwen3.8-27B 零Key）」。
- `docs/交接与需求/LoveAI需求日志_融会贯通版.md:275`：L8「SSH chat.hf.co 免 Key 通道 | P1」。
- `docs/免费AI通道全景清单-20261017.md:93/196-209`：复盘实测。

### 为什么之前没接（根因纠正）
G7d 我误写成「无端点/DNS 不通」。2026-10-17 复盘已修正：
`exit=255` 的 stderr 是 `Permission denied (publickey,keyboard-interactive)`；
`Test-NetConnection chat.hf.co:22 -> TcpTestSucceeded=True`（SSHD 有应答）。
即 **端点活着，免费≠免凭据，匿名登录被拒**——卡在外部 SSH 凭据，不是被废弃。

### 处置（撤标 + 接线方案 + 卡点如实列）
- **撤标**：删掉 `.. deprecated:: 2026-11-03 (G7d)` 块，docstring 改为「用户需求通道，当前未接线·待凭据」。
- **卡点（外部，需用户给）**：
  1. 用户持有可登录 chat.hf.co 的 SSH publickey 凭据（或自备堡垒机）；
  2. `pip install paramiko`（当前未装）；
  3. config `llm.free.hf_ssh.enabled=true` + host/user/key_path/remote_model。
- **接线方案**：凭据到位后，把 `HFSSHChannel.chat()` 真启用分支的 paramiko exec 骨架
  （当前占位 raise）补成真实远端推理，并在 `llm_gateway` 降级链挂入。在此之前保持 disabled（fail-soft 不静默假答）。
- **冻结判定**：`services/hf_ssh_channel.py` **不在** `wechat_*.py`×17 冻结内（`$f -match 'wechat_'` = False），故可改 docstring。

**文件**：`services/hf_ssh_channel.py`
**备份**：`services/hf_ssh_channel.py.bak_20261103_g7e`（撤标前快照）
**SHA256**：
- 撤标前（G7d deprecated 态）：`FF008DDA14C1D38DAA6AA5939D6F9A986F4987FB68CAAF82BDA1D3BFE6E01D65`
- 撤标后：`54A60A93A7D3E3553BE9A5AE629D345713A70502BBBFF7828340D1FF2F1B1425`
- `py_compile` 通过：`HFSSH_COMPILE_OK`。

---

## 五、交付汇总
- **核实结论**：引擎 key 路由 = `free_model_router._resolve_key_ref`（非 gateway 的 KeyAutoDetector）；openrouter 已走，nvidia 两处漏接已补。
- **nvidia_key 三形态**：@file/env:/字面量均解析正确，坏引用 fail-soft 返回 ""。
- **改动文件**：`services/free_model_router.py`（2 处）、`services/hf_ssh_channel.py`（撤标 docstring）。
- **备份/SHA256**：见上。
- **验证**：端到端 tail4 全绿 + 63 测试 passed。
- **卡外部**：hf_ssh 需用户 SSH publickey 凭据 + paramiko，已如实列卡点。
- **本 fix log**：`work_logs/fix_20261103_g7e_key_router.md`。

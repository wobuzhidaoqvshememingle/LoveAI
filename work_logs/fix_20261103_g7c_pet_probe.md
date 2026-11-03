# G7c 桌宠三项直修报告（2026-11-03）

> 工程：`F:\LoveAI_Portable\LoveAI-v2`
> 铁律遵守：改文件先 `.bak_20261103_g7c_*` 备份 + 改前 SHA256；未碰冻结区（`knowledge/`、`services/wechat_*.py`、`services/boost_glide_planner.py`）；未碰 v4 三件套（`affection_engine_v4.py`、`services/prompts/`、`tests/test_affection_engine_v4.py`）；未动 `.venv`，只跑桌面宠项目自带 node/npm。

---

## a. 桌宠 launch_failed（拉起后 2 秒误判退出）

**根因（实测捕获）**
- 手动 `npm start` 实测：electron **正常拉起并稳定存活**（4 个 electron.exe，stdout 无报错）。说明依赖/入口都没问题。
- 真因在存活探测 `app/pet_launcher.py`：
  1. dev/npm 模式下桌宠进程名是 **`electron.exe`**，而 `_list_pet_pids()` 只扫 `LoveAIPet.exe`（打包模式才叫这名）→ dev 模式永远扫不到 → 误判 `launch_failed`。
  2. 补的 dev 探测 `_list_dev_electron_pids()` 最初用裸 `"powershell"`，而 venv 子进程 PATH 不含 `System32\WindowsPowerShell\v1.0` → `FileNotFoundError` 被吞 → 返回空列表，依旧误判。

**改动**（`app/pet_launcher.py`）
- 新增 `_list_dev_electron_pids()`：用 **绝对路径** `%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe` 跑 CIM 查询，筛 `electron.exe` 且命令行命中 `loveai-desktop-pet` / `electron/main.js`（不误认别的 Electron 应用）。
- npm 存活判定：先扫 `LoveAIPet.exe`，扫不到再回退 dev `electron.exe`；都没有才 `_mark_launch_dead()`（**降级链保持不破**：真死仍报 `launch_failed` + 提示"其余功能正常"）。

**验证证据（实测拉启一次）**
```
preexisting LoveAIPet pids: []
[  3.0s] launch_pet() -> ok  detail=None
[  4.8s] alive=True  dev_electron=[22324, 34848, 66544, 71960]
[  9.5s] alive=True  dev_electron=[22324, 34848, 66544, 71960]
[ 13.0s] alive=True  dev_electron=[22324, 34848, 66544, 71960]   # 存活 >10s
final get_status(): ok
after stop, dev_electron pids: []   # stop_launched_pet() 已关闭整树
```
- 备份：`app/pet_launcher.py.bak_20261103_g7c_devpetalive`
- 改前 SHA256：`654043A1D22FF2D067E48FC86C1683D75B779D35F894FA6A6FA5F7DD058790F9`
- 改后 SHA256：`C2ACA366D79B656A68348B1BB1F9740E5BD30A68BEF3C08227A31125ABC47837`

---

## b. 桌宠版本 30.5.1 vs 主程序 3.1.0

**根因定位**
- 两处版本来源：
  - 桌宠：`desktop-pet-electron/package.json` `version`（= Electron `app.getVersion()`，WS `sendHello` 上报）。
  - 主程序：`app/pet_config.py::app_version()` ← 主 `config.json` `app.version`。
- 实测：桌宠 `package.json` `version` **已是 `3.1.0`**；主程序 `pet_config.app_version()` **实测 = `3.1.0`**（config.json app.version=3.1.0）。**WS 握手两端都报 3.1.0，已一致。**
- 所谓 "30.5.1" 实为 devDependency **`electron: ^30.5.1`**（Electron 引擎版本），并非桌宠 app 版本；源码内无任何 "30.5.1" app 版本引用。
- electron-builder `build` 配置未另写 version，自动继承 `package.json` = 3.1.0。

**改动**：`package.json` **无需改动**（已 3.1.0），未修改其内容（SHA256 改前后一致 = `CF61FB92…`）。
**如实登记**：无打包产物（`dist/win-unpacked/LoveAIPet.exe` 不存在），桌宠走 dev/npm 模式，握手版本 3.1.0 = 主程序 3.1.0，无差异。
- 备份：`desktop-pet-electron/package.json.bak_20261103_g7c_version310`（仅备份，内容未动）
- 改前/改后 SHA256：`CF61FB922F5EE5F9D79D6F8EA78A333EC4C8FE58A8F413B144F96ACFE6AF3C25`

---

## c. 启动探活 overall=fail → 诚实反映真实可用性

**根因（`services/startup_probe.py`）**
- `l3_api_key` 被列入 `_CORE_ITEMS`，未配 key 直接判 **FAIL**——但 R7 已挂 `free_model_router` 免费路由兜底，不应算主链路断。
- 旧 overall 规则：任何非核心项 degraded（如缺 pyaudio）都把整体拖成 `degraded`，导致 `overall=fail/degraded`。

**改动**（`services/startup_probe.py`）
- `_CORE_ITEMS`：`{ollama, sqlite_db}`（**移除 l3_api_key**）——核心主链路 = 本机 Ollama + SQLite DB。
- `_check_l3_key`：未配 L3 key 但 `llm.free.enabled`（默认开）→ 判 **degraded**（免费路由兜底），不再 FAIL；免费路由也关着才 FAIL。
- overall 规则：**核心项有 fail → fail；否则 → ok(PASS)**。可选能力 degraded（语音 pyaudio / L3 有兜底 / L1 onnx / playwright / 免费目录）如实计数进 `optional_degraded_items` 并写日志，但不再拖垮整体。
- 依据：这些可选项均有兜底、不阻断核心可用；核心可用即应 PASS。

**验证证据（重跑探活，留痕 `work_logs/_g7c_probe_run.txt`）**
```
[OK      ] ollama                 http://127.0.0.1:11434 在线，2 个模型
[DEGRADED] l3_api_key            未配置 L3 云端 key，但免费路由(free_model_router)兜底已启用
[OK      ] free_router_sources    OpenRouter 公开目录可达
[OK      ] sqlite_db             data/loveai.db 可读写
[OK      ] l1_onnx_model         models_local/smollm2-135m/model_q4.onnx
[DEGRADED] voice_deps            缺失: pyaudio
[OK      ] playwright             playwright 可导入，浏览器目录=bundled

summary: overall_status=ok, ok=5, degraded=2, fail=0,
         core_fail_items=[], optional_degraded_items=[l3_api_key, voice_deps]
OVERALL = ok
```
- 既有单测同步到新口径：`tests/test_startup_probe.py`（3 个旧契约用例更新 + 1 个新增），**13 passed**。
- 备份：`services/startup_probe.py.bak_20261103_g7c_l3freefallback`、`tests/test_startup_probe.py.bak_20261103_g7c_probecontract`
- 改前 SHA256：`8E8391769B44F6884EBA9DD3FDB8813CF787EF030715435989015BA28423E7E5`
- 改后 SHA256：`51109870EEB32AA052FC3338C1FAA736B8E9539B7FBAA234393C72039FFF67E2`

---

## 附：改动文件与 SHA256 汇总
| 文件 | 改后 SHA256 | 说明 |
|---|---|---|
| app/pet_launcher.py | C2ACA366D79B656A68348B1BB1F9740E5BD30A68BEF3C08227A31125ABC47837 | a：dev electron 存活探测 |
| services/startup_probe.py | 51109870EEB32AA052FC3338C1FAA736B8E9539B7FBAA234393C72039FFF67E2 | c：l3 兜底+overall 规则 |
| tests/test_startup_probe.py | 2E940C6656FD0A2E30E262BD70D395C3B5940C38A0B63BA126496184CF01EF3D | c：测试同步新口径 |
| desktop-pet-electron/package.json | CF61FB922F5EE5F9D79D6F8EA78A333EC4C8FE58A8F413B144F96ACFE6AF3C25 | b：未改（已 3.1.0） |

## 附：备份清单（`.bak_20261103_g7c_*`）
- app/pet_launcher.py.bak_20261103_g7c_devpetalive
- services/startup_probe.py.bak_20261103_g7c_l3freefallback
- tests/test_startup_probe.py.bak_20261103_g7c_probecontract
- desktop-pet-electron/package.json.bak_20261103_g7c_version310

## 边界
- 未启动主程序 GUI；探活只读（仅在 SQLite 建/删探针临时表行），未写业务 DB。
- 实测拉起的 electron 桌宠进程已 `stop_launched_pet()` 整树关闭，无残留（实测 electron 计数=0）。

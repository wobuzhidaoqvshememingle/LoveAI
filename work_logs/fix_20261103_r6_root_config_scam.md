# R6 追加修复记录（第7轮 #3 / #6 / #8）

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- venv：`.venv\Scripts\python.exe`
- 约束遵守：data/config.json 只读未改；微信两开关最终态 false/false 已核实；冻结区（services/wechat_*.py×17 + boost_glide_planner.py）未碰；未跑全量 pytest。

---

## #3（P2）双 config.json 矛盾：根模板 first_run=true / 无 onboarding_done

### 勘察结论
- 根 `config.json`（= `runtime_paths.bundled_default_config_path()` 指向的包内模板，开发态即仓库根 config.json）：
  - `app.first_run = true`（:5）；**无顶层 `onboarding_done`**；
  - `wechat.monitor_enabled = true`（:68）；无 `wechat.vision_monitor_enabled`。
- `data/config.json`（= 开发态 `runtime_paths.config_path()` 实际加载的运行期配置）：
  - `app.first_run = false`（:5）；顶层 `onboarding_done = true`（:147）；
  - `wechat.monitor_enabled = false`、`wechat.vision_monitor_enabled = false`。
- 加载链：
  - `main.py:74` → `runtime_paths.ensure_default_config()` → 开发态返回 `<仓库根>/data/config.json`；
  - `app/application.py:47` 同样走 `_rp.config_path()`；
  - 首启若 data/config.json 不存在，`ensure_default_config()`（runtime_paths.py:372-391）从包内模板（根 config.json）`shutil.copy2` 复制到 data/config.json。
- `is_first_run()`（app/widgets/onboarding.py:62-97）读侧：**只读顶层 `onboarding_done`**（:87 `not bool(data.get("onboarding_done", False))`），不读 `app.first_run`。
  - 根模板无 `onboarding_done` → 缺省 False → `is_first_run()=True` → 已完引导用户再次 onboarding。
- git 属性：`.gitignore:144` 有 `config.json`（无前置斜杠，匹配任意层级），git 不可用（PATH 无 git），但 .gitignore 已表明根 config.json 为本地运行/模板文件、**非 git 跟踪**。按任务约定「模板且 gitignored → 只改文件 + 记录」。

### 修复（最小修，对齐 data 侧最终态 false/false）
根 `config.json` 四处改动：
1. `app.first_run`: `true` → `false`
2. 顶层新增 `"onboarding_done": true`
3. `wechat.monitor_enabled`: `true` → `false`（见 #6）
4. `wechat` 段新增 `"vision_monitor_enabled": false`

未动其他运行期差异（monitor_interval_ms 1500 vs 5000、window pos、local_model_path、openrouter_key 等）——非本 bug 范畴。

### 验证
```
ROOT  app.first_run= False
ROOT  onboarding_done= True
ROOT  wechat.monitor_enabled= False
ROOT  wechat.vision_monitor_enabled= False
DATA  app.first_run= False
DATA  onboarding_done= True
DATA  wechat.monitor_enabled= False
DATA  wechat.vision_monitor_enabled= False
is_first_run(ROOT)= False
is_first_run(DATA)= False
```
- 两侧关键键一致；`is_first_run()` 读侧对两侧均返回 False（不再重复 onboarding）。
- `pytest tests/test_onboarding.py -q` → **12 passed**。

---

## #6（P2）根 config.json wechat.monitor_enabled 仍 true

- 随 #3 一并同步：根 `wechat.monitor_enabled` `true`→`false`，并补 `wechat.vision_monitor_enabled=false`。
- 最终态核实（见上验证输出）：根侧与 data 侧两开关均 **false/false**。
- R3.3-70 决策口径满足；未改 data/config.json（本就 false/false）。

---

## #8（P3）scam_patterns.py total_hits 实为加权和却按「信号数」措辞

### 勘察结论
- `services/scam_patterns.py` 打分（:313-323）：`score = Σ (hit_count_i * weight_i)`，即 **加权和**（后期阶段权重更高）。
- `:339 top_raw = pattern_scores[top_pattern]`；`:353 total_hits = int(round(top_raw))` —— 变量名虽叫 hits，实为加权和。
- 阈值 `:354 if total_hits < MIN_SIGNALS_FOR_CONFIDENT`、confidence `:357/:375` 均基于该加权和。
- advice 文案却按「信号数」措辞：
  - `:360` `f"仅检测到 {total_hits} 个弱信号（阈值 ...）"`
  - `:385` `f"对话中聚集了 {total_hits} 个疑似「...」信号，"`

### 修复（最小文案修正，不改阈值/confidence 逻辑）
- `:360` → `f"加权信号强度仅为 {total_hits}（阈值 {MIN_SIGNALS_FOR_CONFIDENT}），"`
- `:385` → `f"对话中「{top_pattern.value}」加权信号强度达 {total_hits}，"`
- 未改 `:354` 阈值比较、`:357/:375` confidence 公式、变量名 `total_hits`。

### 验证
- 冒烟（数据不足路径）：
  ```
  insufficient advice: 加权信号强度仅为 0（阈值 3），数据不足，暂无法判定为 romance_scam，建议继续观察。
  has 加权信号强度: True
  no 个弱信号: True
  ```
- `pytest tests/test_scam_patterns.py -q` → **12 passed**。

---

## 备份与 SHA256

| 文件 | 状态 | SHA256 |
|---|---|---|
| `config.json`（根模板） | 修复后 | `5CF854F19EE111F65BF1BFE391B25FFBE39F53D3FD8872BCAF276DF81C36DD29` |
| `config.json.bak_20261103_r6_root` | 修复前备份 | `6E1454AE2CA3398A1C7164C15B48CF1FF695045FC1F8BB6D7995C30E0F976341` |
| `services/scam_patterns.py` | 修复后 | `6E35D5680E343B021EC06300A58B74DAA643514792CFCF7D826B5E61EDE1ADEE` |
| `services/scam_patterns.py.bak_20261103_r6_scam` | 修复前备份 | `E6A740C63C6E0C1A43D943E0EECBBD6B5BC89EEC53A3553AF15BB516D31518FC` |

（data/config.json 未改，无备份。）

## 验证汇总
- `pytest tests/test_onboarding.py tests/test_scam_patterns.py -q` → **24 passed**（12+12，未跑全量）。
- 根/ data 两侧 `app.first_run / onboarding_done / wechat.monitor_enabled / wechat.vision_monitor_enabled` 四键一致；`is_first_run()` 两侧均 False。
- 微信两开关最终态 false/false（根 + data 均核实）。
- scam advice 文案已改为「加权信号强度」，阈值/confidence 逻辑未动。

## 登记遗留（后续建议，本轮不改）
1. **config_service 默认路径统一建议**：`services/config_service.py:16` 默认 `config_path="config.json"`（相对 CWD），而生产走 `runtime_paths.config_path()`（= data/config.json）。`test_chat_assist_real.py:9`、`test_real_api_call.py:12`、`test_chat_assist_game_safety_real.py:30`、`scripts/capture_screenshots.py:43` 仍以裸 `ConfigService()` 从仓库根加载根 config.json。建议后续把默认路径改为 `runtime_paths.config_path()` 或在这些入口显式传 data/config.json，避免测试/脚本误读根模板。本轮按任务只改文件 + 登记。
2. 根模板与 data 侧仍有运行期差异（monitor_interval_ms、window pos、model path、openrouter_key），属用户运行态，不属本 bug。

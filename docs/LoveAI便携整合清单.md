# LoveAI 便携整合清单（U 盘）

> 生成时间：2026-10-18
> 脚本：`LoveAI-v2\_copy_to_usb.ps1`（本文件同级，UTF-8 with BOM）
> 目标：把工程与全部备份/归档/发行包/运行数据整合进 U 盘，使工程后续可直接在 U 盘或任意机器（含网吧机）读取使用。

---

## 一、目标结构

```
<U盘>:\LoveAI\
├── LoveAI-v2\        工程本体（含全部 .bak 备份、历史归档、_inventory）
├── release\          发行安装包（r3386 / r3387 / r3388 三个版本）
├── backups\          数据库备份（VACUUM 前后两份 .db）
├── data\             运行数据目录（原始）
├── legacy\           历史版本 LoveAI-v2.0 最终版
├── extras\           桌宠回滚源与技能临时产物
├── docs\             已改好路径的交接/需求文档 + 本脚本副本
├── redundant\        （仅 -Full 时）验收树 / 构建目录 / 重复安装包
├── MANIFEST.txt      拷贝清单与对账结果
└── _copy_loveai_*.log  robocopy 全量日志
```

---

## 二、核心包清单（实测数字，robocopy 口径，含长路径）

| # | 内容 | 源路径 | 文件数 | 体积 |
|---|---|---|---|---|
| 1 | 工程本体（含全部备份/归档） | `<工程根>` | 58,364 | 37.15 GB |
| 2 | 发行安装包（三版本） | `<F盘>\LoveAI_release` | 4 | 12.61 GB |
| 3 | 数据库备份（两份） | `<F盘>\LoveAI_backups` | 2 | 1.28 GB |
| 4 | 运行数据目录 | `<D盘>\亲密关系智能体` | 3,128 | 9.74 GB |
| 5 | 历史版本 v2.0 最终版 | `<F盘>\LoveAI-v2.0-最终版` | 1,044 | 1.74 GB |
| 6 | 桌宠回滚源与技能临时产物 | `<E盘>\Temp\skill_runs` | 87 | 0.74 GB |
| | **合计** | | **62,629** | **63.26 GB** |

> 口径说明：文件数与体积均取自 `robocopy /L` 汇总行（不受 Windows 260 字符路径限制）。
> 工程本体已扣除 `.venv`、`.venv-liveportrait`、`.pytest_cache` 三项（约 6.34 GB，见第五节）。

---

## 三、冗余包清单（默认不带，加 `-Full` 才带）

| 内容 | 源路径 | 体积 | 性质 |
|---|---|---|---|
| gate4 运行树 | `<C盘>\LoveAI_gate4` | 6.46 GB | 已安装运行副本 |
| gate4 运行树 | `<E盘>\LoveAI_gate4` | 4.92 GB | 已安装运行副本 |
| 验收安装树 verify31 | `<D盘>\LoveAI_verify31` | 5.64 GB | 一次性验收产物 |
| 验收安装树 verify32 | `<D盘>\LoveAI_verify32` | 6.46 GB | 一次性验收产物 |
| 验收安装树 verify33 | `<D盘>\LoveAI_verify33` | 6.43 GB | 一次性验收产物 |
| 验收安装树 verify34 | `<D盘>\LoveAI_verify34` | 6.41 GB | 一次性验收产物 |
| 构建工作目录 | `<E盘>\LoveAI_build` | 28.87 GB | 构建中间产物 |
| 历史归档 | `<E盘>\LoveAI_archive_20261009` | 3.88 GB | 2026-10-09 归档 |
| v3.1.0 分卷包副本 | `<E盘>\LoveAI_release_v31` | 3.21 GB | 与 release 重复 |
| v3.1.0 exe 副本 | `<D盘>\LoveAI_pack31` | 3.21 GB | 与 release 重复 |
| v3.1.0 残卷 | `<E盘>\LoveAI_verify` | 1.53 GB | 分卷不完整 |

> 判定依据：`verify31~34` 为同一安装包的四次验收展开；`gate4` 为已安装副本；`LoveAI_build` 为构建目录；
> 三处 v3.1.0 安装包与 `<F盘>\LoveAI_release` 内容重复。合计约 77 GB。

---

## 四、怎么跑

```powershell
# 1) 只看清单，不拷贝（不必插 U 盘）
powershell -NoProfile -ExecutionPolicy Bypass -File .\_copy_to_usb.ps1 -DryRun

# 2) 正式拷贝（核心包 63.26 GB）
powershell -NoProfile -ExecutionPolicy Bypass -File .\_copy_to_usb.ps1

# 3) 连冗余一起带（约 140 GB）
powershell -NoProfile -ExecutionPolicy Bypass -File .\_copy_to_usb.ps1 -Full

# 4) 盘符不是 G 时
powershell -NoProfile -ExecutionPolicy Bypass -File .\_copy_to_usb.ps1 -Drive H
```

脚本行为：
- 正式拷贝前硬检查 U 盘就绪（`No Media` / 0 字节 / 介质未加载）→ **直接退出，绝不产生半成品**
- 建立目录结构 → 逐项 robocopy → 每项拷完自动对账（源 vs 目标 文件数 + 字节数）
- 写出 `MANIFEST.txt` 与 `_copy_loveai_<时间戳>.log`
- **只新增，不删除任何文件**

---

## 五、换机使用须知（重要）

1. **免安装打包版可直接跑**
   `<U盘>:\LoveAI\LoveAI-v2\dist\LoveAI\LoveAI.exe` 自带运行时，拷到任意 Windows 机器双击即可。

2. **源码版需要重建 Python 环境**
   工程内两个虚拟环境**未随盘**（已排除），因为它们写死了本机运行时路径：
   - `.venv\pyvenv.cfg` → `home = <用户目录>\AppData\Local\Doubao\User Data\sandbox_runtime\bases\c98c5042338ed152c6f10ecd8591889f\python`（Python 3.14.7）
   - `.venv-liveportrait\pyvenv.cfg` → `home = ...\bases\d0ace100fdff5b2d247847aca1e3d83b\python`（Python 3.13.13）
   换机后需用目标机 Python 重建环境并重装依赖。

3. **数字人（LivePortrait）有硬件门槛**
   需 CUDA，且可用显存 ≥ 3.2 GB（本机 GTX 1050 4 GB 成功那次 torch 峰值 3041 MB）；
   系统可用内存门槛 2500 MB。**普通网吧机通常跑不动**，2D 桌宠不受影响。

4. **文档路径已改写为可移植形式**
   工程内 `.md` / `.txt` 文档里的本机绝对路径已批量替换为占位符：
   `<工程根>`、`<D盘>`、`<E盘>`、`<F盘>`、`<G盘>`、`<桌面>`、`%USERPROFILE%`、`%ProgramFiles%`、`%SystemRoot%` 等。
   换机阅读时不再指向本机路径。每份被改文件旁都有 `.bak_pathfix2_*` 原始备份。

5. **微信相关路径按用户要求原样保留**
   `<E盘>\xwechat_files\*`、`<F盘>\Weixin\*`、`D:\weflow_src_QUARANTINED_do_not_run`、`F:\AppData_relocated\Roaming_Tencent`
   等路径**未做任何改动**，相关文件也未删除。

6. **源码内仍有硬编码盘符路径（未改）**
   工程内约 495 个 `.py` 含盘符路径（其中 `backups` 170、`tools` 166 为历史归档与工具脚本；
   `services` 10、`gateway` 3 等为核心代码）。**这些未改动**——盲目把代码里的路径换成占位符会直接让程序找不到文件。
   若要让源码版在别的机器跑通，需逐文件改为运行时解析（如 `Path(__file__).parent`），属独立改造任务。

---

## 六、本次文档路径改写记录

| 轮次 | 动作 | 文件数 | 处数 | 备份后缀 |
|---|---|---|---|---|
| 1 | 活跃文档试点 | 3 | — | `.bak_pathfix_20261018_115945` |
| 2 | 全量替换 | 376 | 47,871 | `.bak_pathfix2_20261018_121017` |
| 3 | 占位符统一为中文 | 290 | 46,446 | （沿用第 2 轮备份） |
| 4 | JSON 转义形式补充 | 40 | 275 | （沿用第 2 轮备份） |

- 覆盖范围：工程根下全部 `.md` / `.txt`
- 排除：`.venv`、`.venv-liveportrait`、`.pytest_cache`、`node_modules`、`cherry-studio-src`、`dist`、`dist_bundle`、`installer_output`、`build`、`knowledge`、`__pycache__`、`.git`、`chat_exports`、`__MACOSX`
- 另排除功能性文件：`requirements*`、`*config.json*`、`SHA256SUMS*`、`.env*`（改了会破坏运行）
- 手段：Python **字节级** `bytes.replace`（保持原编码与行尾，不做文本模式重写）
- 备份：**376 份** `.bak_pathfix2_20261018_121017`（第 2 轮之前即原始态，可完整还原）+ 3 份第 1 轮备份
- 校验：逐个比对抗改文件与备份的对应关系 → **376/376 零缺失**

**残留（有意保留）**：微信路径、`C:\Users\%USERNAME%` 类变量形式、probe/日志里的样例路径（`C:\path\to`、`C:\nonexistent*.mp4` 等）。

---

## 七、第二批落库·测试可执行文件登记（2026-10-27）

> 第一批零硬件落库（四层记忆/好感度六段/pet睡眠/正面强化引擎）的 4 个测试 exe，
> 与本批新增的 C CLI/挂接测试 exe，登记如下（便携包打包时按此清单包含）。

| # | 测试可执行文件 | 路径（工程内相对） | 用途 | 验收 |
|---|---|---|---|---|
| 1 | four_layer_test.exe | `services\loveai_gpt\c\memory\` | 四层记忆+神经元衰减回归 | 27 PASS |
| 2 | attachment_affection_test.exe | `services\loveai_gpt\c\rules\` | 好感度 0-1000 六段刻度 | 34 PASS |
| 3 | pet_sleep_test.exe | `services\loveai_gpt\c\pet\` | pet 睡眠状态机 | 24 PASS |
| 4 | rosenthal_test.exe | `services\loveai_gpt\c\rules\` | 正面强化引擎 6 规则 | 25 PASS |
| 5 | four_layer_cli.exe | `services\loveai_gpt\c\memory\` | python↔C 四层记忆 CLI（六命令） | selftest 6 PASS |
| 6 | pet_launcher_sleep_test.exe | `services\loveai_gpt\c\pet\` | 睡眠状态机周期入口挂接 | 12 PASS |

> 编译范式：`gcc -O2 -std=gnu11 -Wall`；测试范式：CHECK 宏 PASS/FAIL 计数，exit 0=全过。
> 详情见 `docs\第一批落库_四层记忆好感度正面强化_20261027.md` 与 `docs\第二批落库_*.md`。

---

## 八、第四批落库·新增模块与工具登记（2026-10-27）

### 8.1 新增/回归测试 exe（备份 `.bak_20261027` 后追加；回归见深化C：合计 171 PASS）

| # | 可执行文件 | 路径（工程内相对） | 用途 | 验收 |
|---|---|---|---|---|
| 7 | rules_test.exe | `services\loveai_gpt\c\rules\` | 规则层全量回归（补充登记） | 43 PASS |
| 8 | rosenthal_cli.exe | `services\loveai_gpt\c\rules\` | 正面强化 CLI（@文件 UTF-8 协议，联测调用点） | 冒烟 PASS |
| 9 | attachment_cli.exe | `services\loveai_gpt\c\rules\` | 好感度六段 CLI（联测调用点） | 冒烟 PASS |
| 10 | pet_sleep_cli.exe | `services\loveai_gpt\c\pet\` | 睡眠状态机 CLI（联测调用点） | 冒烟 PASS |

### 8.2 第四批新增 python 模块（备份 `.bak_20261027` 后追加）

| # | 模块 | 路径 | 用途 | 验收 |
|---|---|---|---|---|
| 1 | vector_memory.py | `services\loveai_gpt\python\` | bge-small-zh 向量召回二期（sqlite-vec） | selftest 5 PASS |
| 2 | relation_graph.py | `services\loveai_gpt\python\` | 人际关系网图（本地规则版+LightRAG 骨架） | selftest 8 PASS |
| 3 | self_improve.py | `services\loveai_gpt\python\` | Harness² 外围自我改进骨架 | selftest 13 PASS |
| 4 | full_chain_smoke.py | `services\loveai_gpt\python\` | 深化A 全链路联测脚本 | 输出落盘 |
| 5 | four_layer_bridge.py（改） | `services\loveai_gpt\python\` | 追加向量增强段（recall_prompt） | 回归 6 PASS |
| 6 | ocr_franken.py（改） | `services\loveai_gpt\python\` | franken_ocr 真实 OCR 已启用（--model <focrq>） | selftest 4 PASS；备份 .bak_20261027 |

### 8.3 第四批下载资产（便携打包按需包含；URL/哈希见第四批总交付报告）

| # | 资产 | 路径 | 大小 | 说明 |
|---|---|---|---|---|
| 1 | focr.exe | `tools\franken_ocr\` | 27.2 MB | franken_ocr v0.9.1 CPU OCR（SHA256 PASS） |
| 2 | focr 权重 | `tools\franken_ocr\models\` | 4.16 GB | 已重组 4,157,448,783B，SHA256 5733407…（含 tokenizer.json 9,979,544B） |
| 3 | bge-small-zh | `services\loveai_gpt\python\models\bge-small-zh\` | 22.9 MB | onnx 量化 embedding（哈希已记录） |
| 4 | colibri v2.0.0 | `tools\colibri\release\` | 10.5 MB | 预编译引擎包（colibri.exe/qwen36.exe 等，SHA256 PASS） |
| 5 | colibri 源码 | `tools\colibri\colibri-main\` | 10.9 MB | 源码包（codeload main，1191 文件） |
| 6 | qwen36 int4 权重 | `models\qwen36_i4_gs64\` | 20 GB | 47/47 齐全（40分片+globals+meta+tokenizer），≈21.44GiB，coli serve 8000 已启用 |
| 7 | lightrag-hku | `services\loveai_gpt\python\vendor_lightrag\` | ~200 MB | 1.5.7 全依赖（F 盘，不污染系统） |
| 8 | python vendor | `services\loveai_gpt\python\vendor\` | — | onnxruntime/sqlite-vec/tokenizers/pillow 等 |

> 备份：本清单已备份 `LoveAI便携整合清单.md.bak_20261027`（SHA1 一致）后追加本节。


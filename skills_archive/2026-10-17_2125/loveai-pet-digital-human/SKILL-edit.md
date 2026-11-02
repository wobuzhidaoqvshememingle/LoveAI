---
name: loveai-pet-digital-human
description: "当要把「用户自己那张形象图」在 LoveAI 桌宠里做成真会动的数字人（参数/骨骼驱动，不是整图换贴）、要给桌宠重打 app.asar（必须同时重放「缺陷 B」等长原位补丁并做条目级校验）、或要给「会动」出机械证据（间隔 1.5s 抓 ≥3 帧、像素差>0）时使用。触发词：桌宠会动、数字人、骨骼驱动、立绘驱动、参数驱动、LivePortrait、重打 asar、app.asar 重打包、缺陷B 补丁、抓帧证据、LoveAI 桌宠。"
---

# loveai-pet-digital-human

桌宠数字人三件套：**把用户那张图变成会动的数字人（能力①）**、**重打 asar 时不许丢掉缺陷 B 补丁（能力②）**、**给"会动"出可核的机械证据（能力③）**。

① 与 ② 为什么绑死：①的代码修复在源树里，要进发行包就必须重打 `app.asar`；而重打会冲掉已打在包上的「缺陷 B」等长原位补丁——**只重打不补丁，包一出来就是坏的**。

## 权威路径（本机实测；路径改写前先核，别凭记忆）

| 角色 | 绝对路径 |
|---|---|
| 工程根（唯一权威） | `<工程根>` |
| 桌宠目录 | `…\LoveAI-v2\desktop-pet-electron` |
| 桌宠生产包 | `…\desktop-pet-electron\dist\win-unpacked\resources\app.asar` |
| LivePortrait venv python | `…\LoveAI-v2\.venv-liveportrait\Scripts\python.exe` |
| 本地驱动 | `…\desktop-pet-electron\digital-human\local\driver.py` |
| 驱动源图（用户的形象图） | `…\desktop-pet-electron\digital-human\local\assets\master.png` |
| 用户可写数字人配置 | `%APPDATA%\loveai-desktop-pet\digital-human\config.json` |
| 包内默认配置 | `…\desktop-pet-electron\config.json` |
| 本技能临时工作区（只写副本） | `<E盘>\Temp\skill_runs\` |

三份形象母版**只读禁改**（要改只能新增派生文件，见「换/加别的形象图」）：
- `…\LoveAI-v2\assets\pet_portrait\master_keyed.png` — 6,668,547 B / sha256 `556d72a7fc4abcd6e731cea9c651f2a1fa6b73ae4f1e57bc8d13e795363c03bb`
- `…\desktop-pet-electron\digital-human\local\assets\master.png` — 529,872 B / sha256 `2d8431cd537445df8badd6c429e112c0f044abafad5abc5488e6233983f410ae`
- `…\desktop-pet-electron\assets\models\cybergf\character.png` — 6,474,230 B

## 铁律（违反任一条即不合格）

1. **改任何文件前先备份，并校验备份与原文件逐位一致**；交付给改前/改后的大小 + SHA256。
2. **重打 asar 必须同时重放缺陷 B 补丁**，并给条目级 `diff=0` 与启动实测证据。
3. **不碰用户母版图**（上面三份只读）。
4. **只写副本**：所有 asar 试验写 `<E盘>\Temp\skill_runs\*.asar`，**绝不直接写** `dist\win-unpacked\resources\app.asar`。
5. **不假做**：没跑就说没跑；不许拿方案/骨架/占位冒充成品；不许写"全部通过"。
6. **不擅自添加伦理/价值判断/额外限制条件**。
7. **冻结区只读**：`…\LoveAI-v2\knowledge\`（语料）、微信相关五份 `.py`、`services\boost_glide_planner.py`。
8. **启动类操作前台直调**（本机对后台/脱离式启动的进程有写入拦截）；PowerShell 前台命令 >15 s 会被转后台任务，需取回输出。
9. **素材优先**：不指望从零画；优先用本机已有的权重/素材/现成模型，第三方资产要标来源与许可。

---

## 能力①：把用户那张图变成会动的数字人（参数/骨骼驱动）

**原理**：LivePortrait 本地驱动 `driver.py` 用**用户的形象图**做源（`load_image_rgb` → 裁脸 → 提关键点 / 3D 特征 → 每帧只对关键点做**眼/唇/位移**重定向再解码回写），所以是参数驱动变形，不是整图换贴。

**前置体检（先跑这个，别硬上）**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "<技能目录>\scripts\dh_preflight.ps1"
```

**自检（用用户那张图渲染 75 帧，产出 demo.mp4 + preview.jpg 三联 + selftest.json）**

```powershell
$vp = '<工程根>\.venv-liveportrait\Scripts\python.exe'
$dh = '<工程根>\desktop-pet-electron\digital-human\local\driver.py'
& $vp $dh --photo '<工程根>\desktop-pet-electron\digital-human\local\assets\master.png' --selftest --log '<E盘>\Temp\skill_runs\driver_selftest.log'
```

**常驻（桌宠 `mode=local` 时连的就是它）**

```powershell
& $vp $dh --photo '<形象图绝对路径>' --port 9230 [--chroma] [--fps-max N]
```

协议（与 Electron 侧冻结，改前必须两边同改）：WS `ws://127.0.0.1:9230`（被占则 9231..9239 退避）；入站 `{"type":"amplitude","value":0..1}` / `{"type":"hi"}` / `{"type":"quit"}`；出站 `{"type":"hello"|"status"|"frame", …}`，帧为 base64（`--chroma` 时 png+透明，否则 jpeg）。启动会打印 `WS_PORT=<实际端口>`。

**门槛与实测（决定能不能跑，不是建议）**

| 项 | 实测 | 结论 |
|---|---|---|
| 系统可用内存 | 门槛 2500 MB；实测 1058 / 1075 MB | **不够就会 init 阶段 CUDA OOM**（2026-10-17 两次，含 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` 重试） |
| 显存 | GTX 1050 共 4096 MiB；成功那次 torch 峰值 **3041 MB** | 可用 ≥3.2 GB 才稳；2 GB 卡不够 |
| torch | 已是 `2.6.0+cu124`、`cuda_available=True` | **不需要再装 CUDA 版** |
| 渲染速度 | 827 ms/帧 → fps_mean 1.21（p50 1.19 / p95 1.28） | 低帧率是这台机的真实上限，不是参数没调好 |
| 源图 | `…\digital-human\local\assets\master.png`（H2410×W1740 竖构图） | 用的是用户本人形象图 |

**已验到哪一级**：驱动侧「用用户那张图 → 参数驱动变形 → 出帧成片」在本机真实跑通过（证据见 `evidence\capability1\`，2026-10-11 两次运行）。桌宠侧「窗口里出现会动的数字人」**未端到端验证**——见「未做到项」。

---

## 能力②：重打 asar 必须重放缺陷 B + 条目级校验

### 包的真实结构（实测，别猜）

- 头是 Chromium Pickle：`[0:4]=4`、`[4:8]=header_json_len`、`[8:12]=payload_size`、`[12:16]=str_len`、随后是 JSON；**数据区 base = 8 + jlen**（现包 930528）。
- 条目 JSON 字段顺序是 `size` → `integrity{algorithm,hash,blockSize,blocks}` → `offset`，**`offset` 是字符串且排在最后**，例如：

```json
"app.js":{"size":30099,"integrity":{"algorithm":"SHA256","hash":"b293dae0…","blockSize":4194304,"blocks":["b293dae0…"]},"offset":"786930"}
```

- **坑（已踩）**：`offset` 在 `integrity` **之后**，所以"从 offset 往后找 hash"会命中**下一条目**。工具已改成 **size+hash 组合锚点**定位，并保留"值不匹配即硬错 exit 3"的守卫——守卫救过一次，没有误改。
- 单区文件 `integrity.blocks[0]` 与 `integrity.hash` 同值；改 payload 后**两处都要等长刷新**。

### SOP

```powershell
$py = '<工程根>\.venv-liveportrait\Scripts\python.exe'
$SK = '<技能目录>\scripts'

# 1) 体检现包：条目数 / integrity 是否自洽 / 缺陷B 填充段在哪
& python "$SK\asar_audit.py" --asar '<app.asar>' --snapshot '<E盘>\Temp\skill_runs\snap.json' --defectb

# 2) 打印目标条目在 header 里的原始 JSON 文本（锚定靠它，不靠猜）
& python "$SK\equal_length_replace.py" --in '<app.asar>' --probe 'renderer/js/app.js'

# 3) 等长原位替换（在副本上做；--reuse-from 取新版本 payload，长度必须与旧值等长）
& python "$SK\equal_length_replace.py" --in '<备份.asar>' --out '<E盘>\Temp\skill_runs\new.asar' --entry 'renderer/js/app.js' --reuse-from '<E盘>\Temp\skill_runs\new_app.asar'

# 4) 条目级 diff（期望 only_in_A=0 only_in_B=0 entry_diff=0）
& python "$SK\equal_length_replace.py" --compare '<E盘>\Temp\skill_runs\new.asar' '<app.asar>'
```

**判据（全部要达到）**：`payload_sha_match=True`、`integrity_hash_match=True`、`integrity_block_match=True`、`other_entries_changed=0`、`entry_diff=0`、包体积不变、缺陷 B 的 `#` 等长填充段仍在。

**本机已验到的最强形式**：从 pre-fix 备份出发、只做等长替换 + integrity 刷新，**复现出的包与现包字节级 SHA256 完全相同**（`a5ac365207b0137c36719867005984ad75587c6f85dde7a842a7be5357487810`，263,117,156 B）。

**重打上游的已知雷**：本机此前 7 次重打全部死在 `d3dcompiler_47.dll`（默认方式与指定 electronDist 都死，性质像文件占用/旧 dist 残留）——要重打发行包，先把这条成因解决，**不要原样撞第 8 次**。

---

## 能力③：给"会动"出机械证据

```powershell
$py = '<上面的 venv python>'   # 抓帧必须用它：系统 python 没有 PIL（实测 ModuleNotFoundError）
& $py "<技能目录>\scripts\dh_window_capture.py" --frames 4 --interval 1.5
```

**判据**：间隔 1.5 s 抓 **≥3 帧**、帧间像素差 **>0**；姿态级变化一般 **>3%**。输出 `evidence\capability3\frame_*.png` + `capability3_report.txt`（含 pid / hwnd / 窗口矩形 / 逐对差值）。

**本机实测**：`pid=55800 hwnd=3604552 title="LoveAI 桌宠" 502×753 @(1386,235)`；4 帧 / 1.5 s → **13.797% / 20.665% / 21.18%**（另一次采样 25.55% / 19.50% / 14.21%）。画面里变化的是人物**头部朝向、手臂位置、身体重心**与通知卡片动效。**注**：这是桌宠窗口的动，不是 LivePortrait 数字人的动——两者要分开表述。

---

## 脚本清单（`<技能目录>\scripts\`）

| 脚本 | 作用 | 关键参数 | 退出码 | 本机跑过 |
|---|---|---|---|---|
| `asar_audit.py` | 只读体检 asar：解析 header、枚举条目、校验 integrity、找缺陷B 填充段 | `--asar`（必填）`--snapshot` `--extract ENTRY OUT` `--defectb` `--json` | 0 正常 / 2 参数或文件问题 / 3 解析失败 / 4 integrity 不自洽 | ✅（现包 integrity_bad=0） |
| `equal_length_replace.py` | 等长原位替换 + integrity 双处刷新 + 条目级 diff | `--in` `--out` `--entry` `--reuse-from`（已验证）/ `--payload`（本轮未复跑）`--compare A B` `--probe` `--dry-run`（本轮未复跑） | 0 成功 / 2 参数 / 3 锚定或值不匹配（拒绝执行）/ 4 写后校验失败 / 5 其它 | ✅（复现包与现包字节相同） |
| `dh_preflight.ps1` | 能力①前置体检：内存门槛、venv/driver/LivePortrait 存在性、权重统计、驱动源图 | `-NeedMB`（默认 2500） | 0 可跑 / 2 内存不足 / 3 链路文件缺失 | ✅（内存 1058 MB → exit 2） |
| `dh_window_capture.py` | 能力③：枚举窗口 → 抓帧 → 逐对像素差 → 落报告 | `--outdir` `--frames` `--interval` `--title` | 0 拿到证据 / 1 画面静止 / 2 无可见窗口 / 4 截图失败 | ✅（13.8/20.7/21.2%） |

失败一律显式报错 + 非 0 退出，不静默吞。

---

## 换/加别的形象图（复用说明）

1. **输入放哪**：把新形象图放进 `…\desktop-pet-electron\digital-human\local\assets\`，**新建派生文件**（如 `master_v2.png`），不要覆盖 `master.png`。
2. **改哪个键**：`%APPDATA%\loveai-desktop-pet\digital-human\config.json`（用户可写副本；`electron\dh-manager.js` 明确"写用户可写副本，不写包内"）里的 `photo` 指向新图 —— `photo` 在包内 `desktop-pet-electron\config.json` 的 `local` 段里（当前值 `desktop-pet-electron/digital-human/local/assets/master.png`），同段还有 `python` / `driver` / `port`(9230) / `chroma`。
3. **启用/切模式**：`mode` 的合法取值是 **`off` | `local` | `cloud`**（源码注释与 `dh-view.js` / `dh-manager.js` 一致）；`local`＝spawn 本地驱动并连 WS，`cloud`＝校验云端产物、fail 时 fail-closed 回落 2D。当前两份配置都是 `"mode":"off"`。
4. **怎么回滚**：改前备份该 json（逐位校验）→ 出问题把备份拷回；或把 `mode` 改回 `"off"` 后重启桌宠。asar 侧回滚＝把 `…\LoveAI-v2\backups\app.asar.*.bak` 拷回，再核对 SHA256。
5. **注意两份 settings 互不相通**：dev 态 `%APPDATA%\Electron\settings.json`，打包态 `%APPDATA%\loveai-desktop-pet\settings.json`——开发态改的，打包版看不见。

---

## 未做到项（如实列，不含糊）

1. **能力①"今天重跑"没过**：2026-10-17 两次 `--selftest` 都 exit 3（CUDA OOM，tried to allocate 54.00 MiB），当时系统可用内存 1058/1075 MB。`expandable_segments:True` 重试同样失败。**不是脚本问题，是宿主内存不够**——`dh_preflight.ps1` 事前就判了 exit 2，事后被真实 OOM 验证。出路：把可用内存抬到 ≥2.5 GB（关掉占内存的应用）后重跑上面那条 `--selftest` 命令，再跑常驻命令。
2. **桌宠里"显示"这一步未验证**：`mode` 两份都仍是 `off`；本轮没有改 `mode`、没有以 WS 模式起驱动、没有重启桌宠。所以"桌宠里出现会动的数字人"**没有端到端证据**——已验到的是上面两级（驱动侧出帧 / 桌宠窗口在动）。
3. **缺陷 B 工具链的原始归属未核清**：引用材料里提到的 `asar_defectB\patch_de…` 全盘搜不到（`asar_repack_patch.py` / `defectb_map_from_diff.py` / `defectb_spans.json` 命中 0 处）。本技能自带的是自研等长替换 + integrity 刷新，其正确性用"从 pre-fix 备份复现出与现包字节相同的包"来证明。
4. **`.user_skills` 中文名镜像 / 三文件（主·修·根存）副本未建**：本技能落在官方技能根 `.skills\`（规格首选）。要不要按你的技能库惯例再镜像一份，等你定。
5. **asar 重打上游未修**：`d3dcompiler_47.dll` 那个成因本轮没动（属"重打发行包"任务，不在本次交付范围）。

---

## 证据

全部实证在 `<技能目录>\evidence\`，索引与哈希见 `evidence\INDEX.md`。三个能力的看板：

- 能力②：`asar_audit_live.log`、`asar_probe_appjs.log`、`asar_entry_compare_pre_vs_live.log`、`equal_length_repro.log`、`equal_length_repro_vs_live.log`
- 能力①：`capability1_preflight.log`、`capability1\`（selftest.json / preview.jpg / demo.mp4 / selftest_run.log —— **2026-10-11 的历史产物，非本次生成**）
- 能力③：`capability3_capture.log`、`capability3\`（frame_1..4.png + capability3_report.txt）

> 反向引用（联动）：桌宠"会动"的数字人／重打桌宠 asar（必须重放"缺陷B"等长补丁）／"会动"判据 → 技能 loveai-pet-digital-human（.user_skills\loveai-pet-digital-human\SKILL.md）；路由判定权威＝全能助手 references/shared/router-table.md

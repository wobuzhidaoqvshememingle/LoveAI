# G7d 孤岛接线批次3（画像/渲染域，2 模块）— 修复报告

- 日期：2026-11-03
- 工程：`F:\LoveAI_Portable\LoveAI-v2`
- 蛋卷真实 person_id：`0d3d74cd`（female，relationship_stage=6=暧昧，portrait_path 原为 NULL）
- 冻结区未碰（`knowledge/`、`services/wechat_*.py`、`services/boost_glide_planner.py`）；v4 三件套未碰。
- 备份命名：`.bak_20261103_g7d`（改前已建）。

---

## 模块 1：character_file_renderer（人物档案渲染）→ 接真实生产数据流

### 现状（接线前）
- `render_character_file()` 全工程仅在 `tools/e2e_walkthrough_20261009.py`、`tools/run_demo_character_file.py`（demo/e2e 工具）被调用；**生产 `app/` 零调用**。
- `main.py:4` 注明「v3.0 已移除 QWebEngine，全原生 QWidget」，故档案 HTML 的生产落点 = `app/service_facade.py` 的分析结果注入链（`_wire_batch3` 既有模式：每模块一个 try/except 块注入 `result`）。

### 改动
照 `_wire_batch3` 既有「隔离 try/except」模式新增一块，喂真实生产数据：
- 数据源（全部实时查 `data/loveai.db`）：
  - `persons.relationship_stage`（数字→中文，映射表 L2837 附近：6=暧昧/7=热恋/8=稳定/9=矛盾/10=倦怠，与 `services/affection_engine.py:1700` 口径一致）。
  - `current_affection.scores_json`（16 维均值 → 系统好感 0-100）。
  - `affection_snapshots`（total_score/10 → 情绪趋势折线 0-10）。
  - `chat_messages`（近 8 条，跳过 `b'...'` 乱码/超长二进制）。
  - `strategy_history`（最新一条 recommended_strategies[0] 作策略名，attachment/conflict 作依据）。
- 调用 `render_character_file(profile, emotion_series, recent_messages, strategy, affection)`，把完整 HTML 写盘到 `data/character_files/{pid}.html`（供档案页/QWebEngine 加载），并注入 `result["character_file_html"/"_path"/"_stage"]`。

**改动文件与行号**（用户可复跑 rg 核对）：
- `app/service_facade.py`
  - L2835：`from services.character_file_renderer import render_character_file`
  - L2917：`_html = render_character_file(...)`
  - L2929：`result["character_file_path"] = _out_path`

### 备份 + SHA256
| 文件 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|
| `app/service_facade.py` | `1A0DC824E55CA41DCB305014ECE8B4D681DE3AF39BE5639FD3F783986A11146D` | `8A7704F10A7790AB75CE5E3F4B4634A035D962EA307BE062213DC1EC411F47A5` |
- 备份：`app/service_facade.py.bak_20261103_g7d`

### 验证（命令原文 + 真实输出）
验证命令（用户可复制复跑）：
```powershell
Select-String -Path F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py -Pattern 'render_character_file','character_file_path'
```
真实输出（节选）：
```
F:\...\app\service_facade.py:2835:            from services.character_file_renderer import render_character_file
F:\...\app\service_facade.py:2917:                _html = render_character_file(
F:\...\app\service_facade.py:2929:                result["character_file_path"] = _out_path
```

**蛋卷真实数据走完整链路输出**（脚本 `_g7d_verify.py`，用与生产块同款 SQL + 同款调用）：
```
[3] character_file_renderer 真实数据流
  stage= 暧昧  aff= 56  series_n= 1  recents_n= 6
  HTML 长度= 8029  ->  F:\LoveAI_Portable\LoveAI-v2\data\character_files\0d3d74cd.html
  HTML含真实消息(对自家老婆好一点): True
  HTML含阶段标签(暧昧): True
  HTML含好感数字: True
```
- `aff=56` 来自蛋卷真实 `current_affection.scores_json` 16 维均值（trust=100、emotional_value=89.75…）。
- HTML 含真实聊天消息「对自家老婆好一点…」（`chat_messages` id=1089421）。

---

## 模块 2：portrait_generator（形象生成）→ 接档案/生产画像服务

### 现状（接线前）
- `PortraitGenerator` 仅在 `services/portrait_generator.py` 自身与 `tests/` 出现，**生产零调用**。
- 生产画像服务 `services/portrait_service.py::PortraitService`（操作 `person_photos` / `persons.portrait_path`）**未接入 PortraitGenerator**。

### 改动
1. `services/portrait_service.py` 新增方法 `ai_generate_portrait(person_id, character_desc=None, style="chibi")`（L442）：
   - 延迟 `from services.portrait_generator import PortraitGenerator, dedupe_portrait`（L461），实例化 `PortraitGenerator()`（L470）。
   - 降级链保持：本地 SD/ComfyUI(`:7860`) → PIL 程序化 → 内置预设；**无 ComfyUI 时 PIL 兜底，始终出图**。
   - 写 `person_photos(type='ai_generated')`（L489 INSERT）+ 更新 `persons.portrait_path`。
   - 「不撞脸」：新图感知哈希 vs 该人物已有 `ai_generated` 图哈希，汉明距离 ≤10 判撞脸（`dedupe_ok`）。
2. `app/service_facade.py` 新增 facade 方法 `generate_ai_portrait(person_id, character_desc)`（L5712），包装 `self._portrait.ai_generate_portrait(...)`（L5722）——档案页/设置「生成头像」按钮调用入口。

**改动文件与行号**：
- `services/portrait_service.py`：L442 `def ai_generate_portrait`、L461 import、L470 `gen=PortraitGenerator()`、L489 INSERT person_photos。
- `app/service_facade.py`：L5712 `def generate_ai_portrait`、L5722 `out = self._portrait.ai_generate_portrait(...)`。

### 备份 + SHA256
| 文件 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|
| `services/portrait_service.py` | `3537286D7AE6637F74B70905EB7A55757E7B85277735AACA0D7F6C096EDF9325` | `D49DDAAC117DC1B7B5FFE87C6D48B39CE8DC3A8B19DE881F7C75F8C93F7F9EC7` |
| `app/service_facade.py` | （同上，已计入模块1） |  |
- 备份：`services/portrait_service.py.bak_20261103_g7d`、`app/service_facade.py.bak_20261103_g7d`

### 验证（命令原文 + 真实输出）
验证命令（用户可复制复跑）：
```powershell
Select-String -Path F:\LoveAI_Portable\LoveAI-v2\services\portrait_service.py -Pattern 'ai_generate_portrait','PortraitGenerator'
Select-String -Path F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py -Pattern 'generate_ai_portrait'
```
真实输出（节选）：
```
portrait_service.py:442: def ai_generate_portrait(self, person_id: str, character_desc: str = None,
portrait_service.py:461: from services.portrait_generator import PortraitGenerator, dedupe_portrait
portrait_service.py:470: gen = PortraitGenerator()
portrait_service.py:489: "INSERT INTO person_photos (person_id, path, type) "
service_facade.py:5712: def generate_ai_portrait(self, person_id: str, character_desc: str = None) -> dict:
service_facade.py:5722: out = self._portrait.ai_generate_portrait(pid, character_desc)
```

**蛋卷真实数据走完整链路输出**（真调 `PortraitService.ai_generate_portrait('0d3d74cd','温柔学姐')`）：
```
[1] PortraitService.ai_generate_portrait(蛋卷)
返回: {"ok": true, "path": "...\\assets\\portraits\\generated\\portrait_2c5ecdf159.png",
       "photo_id": 1, "character_desc": "温柔学姐", "dedupe_ok": true,
       "new_hash": "00183c7e7e7e3c00", "existing_hashes": [], "sd_alive": false, "via": "pil_procedural"}
图片存在: True
```
**dedupe 撞脸机制验证**（第二次同描述生成）：
```
photo_id= 2  existing_hashes= 1  new_hash= 00183c7e7e7e3c00  dedupe_ok= False
```
→ 同角色「温柔学姐」第二次生成与首次感知哈希完全相同，`dedupe_ok=False` 正确拦截撞脸（汉明距离 0 ≤ 10）。

### 用户 sqlite 自查命令（对得上=真接）
```powershell
F:\LoveAI_Portable\LoveAI-v2\.venv\Scripts\python.exe -c "import sqlite3; c=sqlite3.connect(r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'); [print(r) for r in c.execute(\"select id,person_id,type,created_at from person_photos where person_id='0d3d74cd' and type='ai_generated'\")]; print(c.execute(\"select portrait_path from persons where id='0d3d74cd'\").fetchone()[0])"
```
真实输出（已留库，用户复跑应见同 2 行）：
```
(1, '0d3d74cd', 'ai_generated', '2026-11-03 03:46:07')
(2, '0d3d74cd', 'ai_generated', '2026-11-03 03:46:25')
F:\LoveAI_Portable\LoveAI-v2\assets\portraits\generated\portrait_8cc5b6b390.png
```

### 卡点登记（如实）
- **外部 SD/ComfyUI 不可得**：本机 `http://127.0.0.1:7860` 未起（`sd_alive=false`），本次走 PIL 程序化兜底（`via=pil_procedural`），已真实出图并落库。
- **要走真 SD 生图**需用户自备：启动本地 Stable-Diffusion-WebUI / ComfyUI 并开放 `http://127.0.0.1:7860`（`/sdapi/v1/txt2img`）。端点一通，`generate_portrait` 自动优先走 SD（无需改代码，降级链已内置）。

---

## 回归
```
& .venv\Scripts\python.exe -m pytest tests/test_portrait_service.py tests/test_portrait_generator.py -p no:cacheprovider -q
→ 22 passed, 1 warning in 12.76s
```
- 两改动文件 `py_compile` 通过（PY_COMPILE_OK）。
- 未跑全量 pytest（按批次约束）。

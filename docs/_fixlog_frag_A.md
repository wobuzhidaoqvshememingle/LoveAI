# P0 修复片段日志 A（2026-10-30）

## 修复 1：services/ocr_service.py — OCR score float 归一化加固

- **文件**：`services/ocr_service.py`
- **行号**：302（原）→ 现 302-309
- **改前**：
  ```python
  score = item[2] if len(item) > 2 else 0.0
  lines.append({"text": text, "score": score, "box": box})
  ```
  RapidOCR 返回的 `item[2]` 是 `numpy.float32`，直接塞进 dict；下游任何 `sum(l["score"])` 不二次 `float()` 就 TypeError。
- **改后**：
  ```python
  # P0-加固：RapidOCR 返回的 score 可能是 numpy.float32，
  # 下游任何 sum(l["score"]) 不转 float 会 TypeError。
  # 在构造 lines 时就归一化成 Python float，异常兜底 0.0。
  try:
      score = float(item[2]) if len(item) > 2 else 0.0
  except (TypeError, ValueError):
      score = 0.0
  lines.append({"text": text, "score": score, "box": box})
  ```
- **备份**：`services/ocr_service.py.bak_p0fix_20261030`
- **下游审计**：grep `["score"]` / `.get("score")` / `avg_conf` / `sum(.*score` 在 `services/` 与 `app/`（排除 `.venv/skills_archive/vendor_lightrag/dist/backups`）。OCR `recognize_image` 的下游消费点（`app/service_facade.py:5081/5094/5104/6121`、`services/wechat_vision_monitor.py:119`、`services/nontext_processing.py:152`、`services/auth_helper.py:387`、`app/widgets/main_window.py:2112`）全部只读 `result["text"]`，没有再消费 `lines["score"]`；本文件 309 行 `sum(float(l["score"]) ...)` 本身已带 float()。因此除本处外无需连带修改其他文件。

## 修复 2：app/pet_launcher.py — 桌宠进程拉起后 2 秒存活探测

- **文件**：`app/pet_launcher.py`
- **改动点**：
  1. 第 31 行：新增 `import time`（原 imports：json/logging/os/subprocess/sys）。
  2. 第 49-50 行：`_state` 新增字段 `"last_detail": None`。
  3. 新增 `_mark_launch_dead()`（约 208-213 行）：写 `last_status=ST_LAUNCH_FAILED`、`last_detail="桌宠未安装"`，logger.warning 明确写"桌宠进程拉起后2秒内退出，可能未正确安装（桌宠未安装）"。
  4. 新增 `_check_launch_alive(expect_proc_handle: bool)`（约 216-257 行）：
     - 统一 `time.sleep(2)`；
     - `expect_proc_handle=True`（exe 路径）：先 `proc.poll()`，`None` 视为存活；非 `None` 再 `_list_pet_pids()` 双重确认 LoveAIPet.exe 真的不在，才判死；
     - `expect_proc_handle=False`（npm 路径）：npm.cmd 壳子会立刻退出，不能靠 `proc.poll()`，直接 `_list_pet_pids()`，空则判死。
  5. exe 路径（约 304-307 行）：Popen 后插入 `dead = _check_launch_alive(expect_proc_handle=True); if dead is not None: return dead`。
  6. npm start 路径（约 325-328 行）：插入 `dead = _check_launch_alive(expect_proc_handle=False); if dead is not None: return dead`。
  7. 新增 `get_last_detail()` 访问器，供上层读"桌宠未安装"提示。
- **未动**：`ST_OK / ST_ALREADY_RUNNING / ST_NO_RESOURCES / ST_LAUNCH_FAILED` 语义；`stop_launched_pet` / `_kill_pid_tree` / `_load_lifecycle_tied`。
- **备份**：`app/pet_launcher.py.bak_p0fix_20261030`

## 测试命令与结果

### 1. pytest 筛选
命令：
```
.venv\Scripts\python.exe -m pytest tests/ -k "ocr or pet_launcher or pet" -x -q
```
结果：**50 passed, 2244 deselected, 2 warnings in 7.43s**（0 失败；warnings 为 `datetime.utcnow()` DeprecationWarning，与本修复无关）。

### 2. import 烟测
命令：
```
.venv\Scripts\python.exe -c "from services.ocr_service import *; from app.pet_launcher import launch_pet, get_status; print('import ok')"
```
结果：`import ok`（已并入 `_verify_p0_ocr_pet.py` 首步）。

### 3. 自写验证脚本 `_verify_p0_ocr_pet.py`（工程根）
命令：
```
.venv\Scripts\python.exe _verify_p0_ocr_pet.py
```
结果：
```
== P0 修复验证开始 ==
[OK] import ok
[OK] OCR score float 归一化: lines=2 avg_conf=0.9350 type=float
[OK] 空资源目录 launch_pet -> no_resources（非 ok）
[OK] 秒退 exe -> launch_failed, last_detail='桌宠未安装'
== P0 修复验证全部通过 ==
```
- mock RapidOCR 返回 `numpy.float32` 风格 score，`lines[i]["score"]` 类型为纯 `float`，`sum(l["score"])` 不炸；
- `LOVEAI_PET_DIR_OVERRIDE` 指向空目录时 `launch_pet()` 返回 `no_resources`，不是 `ok`；
- mock 一个拉起后 `poll()=1` 且 tasklist 扫不到的 exe，`launch_pet()` 返回 `launch_failed`，`get_last_detail()=="桌宠未安装"`。

# Fix 2026-11-03 R1 — startup_probe list/dict 误用 + retention 边角兜底对齐

## 目标文件
- `F:\LoveAI_Portable\LoveAI-v2\app\application.py`

## 改前 / 改后 SHA256
- 改前：`112B8A0F8815708285CF4D4D6099966641269ECF1C5712CEFDDBBE5226E4E09E`
- 改后：`6CE22F7DB9B6E9833CD09EC9C5304DD689FABB6DCA5637E4694270F0401F2DF2`

## 备份
- 路径：`F:\LoveAI_Portable\LoveAI-v2\app\application.py.bak_20261103_r1_probe`
- 备份 SHA256：`112B8A0F8815708285CF4D4D6099966641269ECF1C5712CEFDDBBE5226E4E09E`（与改前一致）

## 改动 diff 摘要

### F1a — `_run_startup_probe` list/dict 误用（原 :1259-1262 → 现 :1258-1268）
startup_probe.py:234/262 中 `report["items"]` 是 `list[dict]`（每项含 `name`/`status`），
旧代码按 dict 调 `.items()` 抛 `AttributeError`，被 :1263 外层 `except Exception` 吞掉，
导致 `_startup_probe_bad` 恒为 `[]`，状态栏只显示笼统「部分服务」。

改前：
```python
items = report.get("items") or report.get("services") or {}
bad = [k for k, v in items.items()
       if isinstance(v, dict) and v.get("status") in ("degraded", "fail")]
self._startup_probe_bad = bad
```
改后：
```python
items = report.get("items") or report.get("services") or []
bad = []
for it in items:
    if isinstance(it, dict) and it.get("status") in ("degraded", "fail"):
        nm = it.get("name")
        if nm:
            bad.append(nm)
self._startup_probe_bad = bad
```
语义保持：把降级/失败服务名收进 `_startup_probe_bad`，供状态栏 `、`.join(bad[:5]) 展示。

### F1b — retention 边角兜底对齐（:216-218）
`_init_chat_retention_timer` 中 `cfg = self.services.get("config")` 为 None（cfg 服务缺失）时
的局部兜底仍为 `True/500/180`，与主路径（:243-245 默认 `False/0/0`）不一致，极端情况下
会让 retention 重新开启删数据。

改前：
```python
enabled = True
keep_per_person = 500
max_age_days = 180
```
改后：
```python
enabled = False
keep_per_person = 0
max_age_days = 0
```
`interval_hours = 6` 不变（主路径默认也是 6）。

## 复现证据
复现脚本：`F:\LoveAI_Portable\LoveAI-v2\work_logs\_repro_r1_probe.py`

### 改前输出（脚本 BEFORE 段，忠实复刻原 application.py 逻辑）
```
overall = degraded

=== BEFORE (buggy logic from application.py:1259-1261) ===
!! Exception swallowed by outer try/except in _run_startup_probe:
Traceback (most recent call last):
  File "..._repro_r1_probe.py", line 39, in <module>
    bad = [k for k, v in items.items()
                         ^^^^^^^^^^^
AttributeError: 'list' object has no attribute 'items'
>> Result: _startup_probe_bad stays [] (status bar only shows '部分服务')
```

### 改后输出（脚本 AFTER 段，即修复后的 list 迭代逻辑）
```
=== AFTER (corrected list iteration) ===
bad = ['l1_onnx_model', 'playwright']
[OK] degraded/fail names collected correctly: l1_onnx_model、playwright
```

### 语法验证
`& .venv\Scripts\python.exe -m py_compile app\application.py` → `py_compile OK`。
未做导入测试（application.py 导入会触发 PySide6/GUI 启动，按约束跳过）。

## 约束遵守
- 只改 application.py 两处；未碰 startup_probe.py（只读参考）、knowledge\、wechat_*.py、services\boost_glide_planner.py。
- 未跑 GUI、未跑全量 pytest。
- retention 仅改 cfg=None 时的局部默认值，主路径逻辑（:222-246 _get_cfg）未动。

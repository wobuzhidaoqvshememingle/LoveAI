# Fix 2026-11-03 R6：ocr_franken DEFAULT_FOCR_MODEL_DIR 口径统一

所有权：仅 `services/loveai_gpt/python/ocr_franken.py` 一行。冻结区未碰。

## 问题
`ocr_franken.py:72` `DEFAULT_FOCR_MODEL_DIR` 用 `Path(__file__).resolve().parents[3]`，
而 focr.exe 候选（R5）走 `_resolve_app_root()`（冻结感知 runtime_paths）。
PyInstaller 冻结态二者根目录可能不同，权重查找与 focr 查找口径不统一
（权重本不打包，降级 NOT_READY 不崩，但口径应收口）。

## 修复（ocr_franken.py:71-73，一行）
```python
DEFAULT_FOCR_MODEL_DIR = _resolve_app_root() / "tools" / "franken_ocr" / "models"
```
与 focr 候选同走 `_resolve_app_root()`。

## 验证（work_logs/_verify_focr_modeldir.py）
```
开发态:
  _resolve_app_root()   = F:\LoveAI_Portable\LoveAI-v2
  DEFAULT_FOCR_MODEL_DIR = ...\tools\franken_ocr\models
  focr tools 候选        = ...\tools\franken_ocr\focr.exe
  model == root/tools/franken_ocr/models ? True
模拟冻结态 app_root=C:\FROZEN\_internal:
  model dir = C:\FROZEN\_internal\tools\franken_ocr\models
  focr path = C:\FROZEN\_internal\tools\franken_ocr\focr.exe
  OK: 二者同根（冻结态口径统一）
```
`py_compile` ocr_franken.py 通过。

## SHA256 / 备份
- 改前（=R5 后）：`1E74CD672E5B23A5F229D66D3E993F361106D4B45DDBB3DE11FC0D5550C2B5D7`
- 改后（当前）：`8C972CE472AB6BB7DA491FA0BF823176DF7F3475718669FB6E45310D02108FC5`
- 备份：`services/loveai_gpt/python/ocr_franken.py.bak_20261103_r6_focr`（SHA=改前值）

## 产物
- `work_logs/_verify_focr_modeldir.py`
- 本记录：`work_logs/fix_20261103_r6_focr_modeldir.md`

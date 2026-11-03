# Fix 2026-11-03 R6-env：ocr_franken _find_focr env 优先级收口

所有权：仅 `services/loveai_gpt/python/ocr_franken.py`。冻结区未碰。

## 问题
`_find_focr()` 先 `shutil.which("focr")` 命中即 return，早于候选表循环
（env `OCR_FOCR_EXE` 在 `DEFAULT_FOCR_CANDIDATES` 首位）——PATH 上一旦有 focr，
env 就被抢占，与 docstring「env 最高优先」承诺矛盾。

## 修复（ocr_franken.py `_find_focr`）
顺序改为：① env `OCR_FOCR_EXE`（存在即返回）→ ② `which("focr")` → ③ 候选表循环。
```python
env = os.environ.get("OCR_FOCR_EXE")
if env and Path(env).exists():
    return env
found = shutil.which("focr") or shutil.which("focr.exe")
if found:
    return found
for cand in DEFAULT_FOCR_CANDIDATES:
    if Path(cand).exists():
        return cand
return None
```

## 验证（work_logs/_verify_focr_env.py，monkeypatch which + tmp 假 exe）
```
case1 env=tmp假exe + PATH有focr -> 返回 env(tmp)        ✅ env 最高优先
case2 不设 env + PATH有focr     -> 返回 which 值          ✅ 回退 PATH
case3 两者皆无                 -> 返回 tools 候选 focr.exe ✅ 回退候选表（exists=True）
ALL_OK
```
`py_compile` ocr_franken.py 通过。

## SHA256 / 备份
- 改前（=R6 后）：`8C972CE472AB6BB7DA491FA0BF823176DF7F3475718669FB6E45310D02108FC5`
- 改后（当前）：`F62E2B2F2A488A4C08A8944540980F001C75BF011E941E45D8A0DAF1B82104AA`
- 备份：`services/loveai_gpt/python/ocr_franken.py.bak_20261103_r6_focr_env`（SHA=改前值）

## 产物
- `work_logs/_verify_focr_env.py`
- 本记录：`work_logs/fix_20261103_r6_focr_env.md`

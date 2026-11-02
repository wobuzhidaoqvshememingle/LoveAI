# Fix 2026-11-03 R5：occupation 连坐测试补齐 + ocr_franken focr 路径收口

所有权：仅 `tests/test_chat_importer_occupation.py`（新建）+ `services/loveai_gpt/python/ocr_franken.py`。冻结区未碰，未跑全量 pytest。

## 一、W6-2b（P2）occupation 连坐修复测试

### 新增文件
`tests/test_chat_importer_occupation.py`，5 个用例，全绿：
```
tests/test_chat_importer_occupation.py::test_a_self_student_not_killed_by_family PASSED
tests/test_chat_importer_occupation.py::test_b_family_occupation_rejected PASSED
tests/test_chat_importer_occupation.py::test_c_self_occupation_no_chain_kill PASSED
tests/test_chat_importer_occupation.py::test_d_zhuanshengbei_real_signal PASSED
tests/test_chat_importer_occupation.py::test_e_scenario_not_student_identity PASSED
============================== 5 passed in 0.59s ==============================
```
覆盖：a)「我爸是医生，我是学生」→学生；b)「我爸职业是医生」→None；
c)「我爸职业是老师，我职业也是老师」→老师；d)「我的专升本是网课」→学生（专升本在读）；
e)「我在上课的时候不能玩手机」→None。

## 二、W6-7（P3）ocr_franken focr.exe 硬编码路径收口

### 问题
`ocr_franken.py:37-38` 把 `F:\LoveAI_Tools\franken_ocr\focr.exe` 与 `G:\Portable\…`
硬编码进候选表，且 `Path(__file__).parents[3]` 仅开发态有效、冻结态失效。

### 修复（ocr_franken.py:27-64）
- 加 `import os`；新增 `_resolve_app_root()`（优先 `services.runtime_paths.app_root()`，
  失败回退 `__file__.parents[3]`，与 `services/ocr_auto_router.py:21` 同款做法）。
- 新增 `_default_focr_candidates()` 解析顺序：
  1) 环境变量 `OCR_FOCR_EXE`（最高优先，可配置）；
  2) PATH 内 `focr`；
  3) 随包/仓库 `tools\franken_ocr\focr.exe`（冻结感知 runtime_paths）；
  4) 旧绝对路径 `F:\LoveAI_Tools\…` / `G:\Portable\…`（**保留为可配置回退**）。

### 验证（work_logs/_verify_focr_path.py）
```
DEFAULT_FOCR_CANDIDATES:
  focr (PATH)
  F:\LoveAI_Portable\LoveAI-v2\tools\franken_ocr\focr.exe   exists=True
  F:\LoveAI_Tools\franken_ocr\focr.exe   exists=False
  G:\Portable\franken_ocr\focr.exe      exists=False
OCR_FOCR_EXE 设为 X:\custom\focr.exe → 候选首位正确（env 优先）
旧 F:/G:/ 路径仍在回退表
FrankenOCR() → focr=tools\...\focr.exe, available=True（构造不崩）
```
`py_compile` ocr_franken.py 通过。

## 三、SHA256 / 备份

| 文件 | 改前 SHA256 | 改后 SHA256 | 备份 |
|---|---|---|---|
| ocr_franken.py | `A1A6ACA3CCA0875CB61536F2AEB0E39C0823BC3F4EE97A98A20A8E241F7575A3` | `1E74CD672E5B23A5F229D66D3E993F361106D4B45DDBB3DE11FC0D5550C2B5D7` | `ocr_franken.py.bak_20261103_r5_focr` |
| test_chat_importer_occupation.py | （新建，无备份） | — | — |

## 产物
- `tests/test_chat_importer_occupation.py`（5 用例全绿）
- `work_logs/_verify_focr_path.py`（路径解析模拟）
- 本记录：`work_logs/fix_20261103_r5_importer_tests_focr.md`

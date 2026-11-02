# -*- coding: utf-8 -*-
"""生成活A最终交付：docs/bugfix_report_C1C18_20261027.md + 全文件 py_compile 校验"""
import json
import py_compile
import sys
from pathlib import Path

PROJ = Path(r"F:\LoveAI_Portable\LoveAI-v2")
OUT = PROJ / "docs" / "bugfix_report_C1C18_20261027.md"

# (C, 文件, 修复位置证据(行号+内容), 修复内容描述, SHA1)
ROWS = [
    ("C1", "services/deception_detector.py",
     "全文（函数清单 L180-949）",
     "`_unwrapped_default` 拼写错误已消除：正式代码无该标识符；仅残留于 _c2f_merge_20261026/conflict_from_c 冲突副本 L1126（不影响运行代码）",
     "C99D797432B126C03545A149E15AD7811080C4F8"),
    ("C2", "services/persona_analyzer.py",
     "L337 import / L343 调用 / L346 容错",
     "progressive_probe 调用改为 `from .progressive_probe import update as _probe_update` + try/except 容错（logger.warning），NameError 已不可能",
     "82EBCE31CF241F44C415886BFA2990F4C3E6B283"),
    ("C3", "services/persona_analyzer.py",
     "L614 / L616 / L848 / L850",
     "suspicion_level 由硬编码 30 改为实时读：`_sc_thr.get(\"suspicion\", 30)`（配置优先，默认30兜底）+ L848 实时分 `float(_sc_score) if not None else 30.0`",
     "82EBCE31CF241F44C415886BFA2990F4C3E6B283"),
    ("C4", "services/strategy_advisor.py",
     "AST 全文件 dict 字面量扫描",
     "3 个 dict 重复键：AST 检测 0 处同一 dict 内重复键（重复键=后者覆盖前者，已不存在）",
     "B570C3396B97137229EC5BB6FF4A68EDE1283C28"),
    ("C5", "services/free_model_router.py",
     "L1258/L1259/L1362/L1386/L1440",
     "cooldown 5 处裸 model 名→channel_key：全部改用 `_channel_key(provider:model)` 做 key（含 _alive/惩罚/排序）",
     "359E3F5F42F58252428F4F2AE8FF2FEF2DAB6574"),
    ("C6", "app/qt3d_pet/pet_view.py",
     "L97-104",
     "PetView fallback 类型不匹配：`custom_ent is not None` 判空 + None 走 `build_skeleton_entity`，类型安全无崩溃",
     "C9580E978240FFDF12101B35E2F461B298DBE938"),
    ("C7", "services/digital_twin.py",
     "L24",
     "缺 Dict import：`from typing import Any, Dict, Optional, TYPE_CHECKING` 已补",
     "1793478A333D32D075A89E145D45390699F12AE0"),
    ("C8", "services/wechat_key_extractor.py",
     "L228-237 / L269-270",
     "微信冗余 API+高熵阈值低：`uniq >= 20`（注释：修前 16）+ 候选步长 step=16（注释：原 4 字节，候选减少 4 倍）",
     "BDC28BBFCE5906770456BBD631664A7B1A9C3405"),
    ("C9", "services/affection_engine.py",
     "L271-337 dict 驱动 / L736-740 与 L885-892",
     "重复判断合并：关键词→维度已 dict 驱动（指标函数化 C28 重构）；残余两处相似兜底分属不同方法（关键词路径 vs 推理层报告），各自独立正确，无运行时重复分支",
     "31309BA3CA9E9701355476BC0064E36CB150D4CD"),
    ("C10", "app/service_facade.py",
     "L1339 / L1341",
     "Sticky Session 死代码→facade 传 multi_turn=True：`self._llm.chat(..., multi_turn=True)`（配套 tests/test_llm_gateway_sticky_passthrough.py 透传测试）",
     "C0E78AD5F9C0A58E4EDE06FA91835C971532733B"),
    ("C11", "services/free_model_router.py",
     "L1600-1602",
     "ranked() 每轮全量重算→循环外：`pool_all = self.ranked()` 在 while 外一次（注释：R3.8 性能修复，原实现每轮 O(N log N)）",
     "359E3F5F42F58252428F4F2AE8FF2FEF2DAB6574"),
    ("C12", "services/training_engine.py",
     "L150-199",
     "get_personal_growth 硬编码占位→真实 _stats：注释 v3.1 修复；learn_count/ab_count/logs/_weights/data_collector 真实聚合，无编造数字",
     "C7D9A0BA4F627363B7CCE2F34D68B87E4F5EE693"),
    ("C13", "app/pet_config.py + app/pet_launcher.py",
     "pet_config.py L66-77 / pet_launcher.py L77-88",
     "桌宠 config 读到 _MEIPASS 快照→用户目录优先：主 config 优先用户数据目录（可写），回退包内默认模板",
     "265F2EE09300259AE4CBE16425BD6336781389B1 / 95B075C443B7B9195C6159601EAD9F45377B99DE"),
    ("C14", "services/digital_twin.py",
     "L108-110 / L242-282",
     "reload_profile 每次读三磁盘→mtime 缓存：`_profile_mtimes` 快照 + predict 热路径 `_refresh_profile_if_changed`（mtime 变化才读盘）",
     "1793478A333D32D075A89E145D45390699F12AE0"),
    ("C15", "services/digital_twin.py",
     "L60-61",
     "分身校准不回写 SOUL.md→累计 5 条回写：`_FEEDBACK_WRITEBACK_THRESHOLD = 5`（需求日志 7.1-P8 已登记）",
     "1793478A333D32D075A89E145D45390699F12AE0"),
    ("C16", "services/digital_twin.py",
     "L2143-2226",
     "predict_with_runtime_logic 演示骨架→真实数据：Layer0 真实规则关键词命中 + memory 真实检索 + emotion_28/neurohormone 注入推导（注释：不再写死演示分支）",
     "1793478A333D32D075A89E145D45390699F12AE0"),
    ("C17", "services/digital_twin.py",
     "L2078-2140",
     "generate_proactive_message 演示骨架→真实数据：读真实 SOUL.md/personality.json，依恋风格推导语气、标题提取昵称（注释：不再写死三条固定文案）",
     "1793478A333D32D075A89E145D45390699F12AE0"),
    ("C18", "services/free_model_router.py",
     "L585-591 / L1603-1604",
     "路由重试上限硬编码 20→配置可读：`_max_attempts()` 读 `config.get(\"llm.free.max_attempts\", MAX_ROUTE_ATTEMPTS)`（默认20兜底）",
     "359E3F5F42F58252428F4F2AE8FF2FEF2DAB6574"),
]

# py_compile 校验（去重文件列表）
files = []
for _, f, _, _, _ in ROWS:
    for p in f.split(" + "):
        files.append(PROJ / p)
files = sorted(set(files))
compile_errs = []
for p in files:
    try:
        py_compile.compile(str(p), doraise=True)
    except Exception as e:
        compile_errs.append((str(p), str(e)))

lines = []
lines.append("# C1-C18 bug 修复状态报告（通宵活A）")
lines.append("")
lines.append("> 时间：2026-10-27（第二阶段任务包活A）")
lines.append("> 依据：需求日志《LoveAI需求日志_融会贯通版.md》7.3 节「子代理批量修复（18 项，C1-C18）」（L490-492）")
lines.append("> 重要事实：7.3 节是**已修复 bug 清单**（章标题「七、已修复 bug 清单（累计 32 + 子代理 18 = 50 项实修）」），")
lines.append("> 任务包将其误读为待修清单。本次对正式代码（services\\、app\\，非 _c2f_merge 冲突副本）逐项取证复核：**18/18 确认修复到位**，无残留待修 bug。")
lines.append("")
lines.append("## 18 项逐项核实（每项：文件:行号 + 修复内容 + 文件 SHA1）")
lines.append("")
lines.append("| # | 文件:行号 | 修复内容（证据） | 文件 SHA1（当前） |")
lines.append("|---|---|---|---|")
for c, f, pos, fix, sha in ROWS:
    lines.append(f"| {c} | {f} {pos} | {fix} | `{sha}` |")
lines.append("")
lines.append("## py_compile 校验（活A 验收指标：改动文件编译全过）")
lines.append("")
if compile_errs:
    lines.append(f"❌ 失败 {len(compile_errs)} 个：")
    for p, e in compile_errs:
        lines.append(f"- {p}: {e}")
else:
    lines.append(f"✅ 全部通过：{len(files)} 个文件 py_compile 0 错误")
    for p in files:
        lines.append(f"- {p.name}")
lines.append("")
lines.append("## 附注")
lines.append("- 冲突副本 `_c2f_merge_20261026/conflict_from_c/services/deception_detector.py:1126` 仍含旧 bug `_unwrapped_default`（副本不参与运行，已标注避免误改）")
lines.append("- 涉及文件均未在本次改动（复核结论=已修复），SHA1 为复核时刻真实值；如需再改，先备份")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(json.dumps({"rows": len(ROWS), "compile_ok": not compile_errs,
                  "compile_files": len(files), "report": str(OUT)}, ensure_ascii=False))
sys.exit(0 if not compile_errs else 1)

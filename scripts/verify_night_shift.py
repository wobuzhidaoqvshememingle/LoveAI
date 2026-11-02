# -*- coding: utf-8 -*-
"""
verify_night_shift.py — 通宵活10：验收脚本（通宵产出全量核验）
验收对象：通宵任务包_20261027 的活1-12 产物 + 关键数据 + 权重完整性
用法：python scripts/verify_night_shift.py
输出：docs\验收报告_通宵_20261027.md
"""
import json
import hashlib
from pathlib import Path

PROJ = Path(r"F:\LoveAI_Portable\LoveAI-v2")
REPORT = PROJ / "docs" / "验收报告_通宵_20261027.md"

EXPECT_CLEANED_LINES = 38104
EXPECT_W_BIN = "4EA9E82CD2823EA193AF327D0C8F49959FE5BB09"  # weights_c_v4.bin SHA1（10-26 22:18 终裁）

items = []  # (name, ok, detail)


def check(name, ok, detail=""):
    items.append((name, bool(ok), detail))


def sha1(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    # 活1：C 侧对比
    f1 = PROJ / "data" / "c_side_compare_通宵_20261027.md"
    check("活1 C侧对比报告存在", f1.exists())
    if f1.exists():
        t = f1.read_text(encoding="utf-8")
        check("活1 含5条输入", t.count("### 输入") >= 5, f"count={t.count('### 输入')}")
        check("活1 含问题分析", "问题分析" in t)

    # 活2：代码审查
    f2 = PROJ / "docs" / "code_review_通宵_20261027.md"
    check("活2 审查报告存在", f2.exists())
    if f2.exists():
        t2 = f2.read_text(encoding="utf-8")
        check("活2 覆盖五模块", all(k in t2 for k in ("llm_router", "batch_generate_select", "clip_dispatcher", "honcho_user_profile", "skill_grown")))

    # 活3：数据清洗
    f3 = PROJ / "data" / "training" / "all_training_cleaned.jsonl"
    check("活3 cleaned数据存在", f3.exists())
    if f3.exists():
        n = sum(1 for _ in open(f3, encoding="utf-8"))
        check("活3 行数=38104", n == EXPECT_CLEANED_LINES, f"实际={n}")
    f3r = PROJ / "data" / "data_clean_report_20261027.md"
    check("活3 清洗报告存在", f3r.exists())

    # 活4：五模块 smoke
    f4 = PROJ / "scripts" / "smoke_five_modules.py"
    check("活4 smoke脚本存在", f4.exists())
    f4log = PROJ / "logs" / "smoke_five_modules_out.txt"
    check("活4 smoke日志存在", f4log.exists())
    if f4log.exists():
        t4 = f4log.read_text(encoding="utf-8")
        check("活4 smoke 5/5 PASS", "ALL PASS" in t4 and "FAIL" not in t4.split("SUMMARY")[-1], "")
    bak = list((PROJ / "services" / "loveai_gpt" / "python").glob("*.bak_通宵_*"))
    check("活4 修复前备份存在(≥5)", len(bak) >= 5, f"备份数={len(bak)}")

    # 活5：auto_compare
    f5 = PROJ / "services" / "loveai_gpt" / "c" / "auto_compare.py"
    check("活5 auto_compare.py 存在", f5.exists())
    f5exe = PROJ / "services" / "loveai_gpt" / "c" / "test_gpt_c_arg.exe"
    check("活5 arg版exe存在", f5exe.exists())
    reports = list((PROJ / "data").glob("auto_compare_result_*.md"))
    check("活5 对比报告存在", len(reports) >= 1, f"数量={len(reports)}")
    if reports:
        newest = max(reports, key=lambda p: p.stat().st_mtime)
        tr = newest.read_text(encoding="utf-8")
        check("活5 最新报告有输出", "（无输出）" not in tr, newest.name)

    # 活6/7/8/12：设计文档（任务包指定文件名 + 扩展版）
    for name, fn in [
        ("活6 视觉采集设计", "wechat_vision_collect_design.md"),
        ("活7 无忧面板借鉴", "wuyou_panel_reference.md"),
        ("活8 架构文档(指定名)", "architecture_current.md"),
        ("活8 架构文档(常驻版)", "loveai_architecture.md"),
        ("活12 解密查看器(指定名)", "wechat_db_reader_integration.md"),
        ("活12 解密查看器(详细设计)", "wechat_viewer_integration_design.md"),
    ]:
        check(f"{name}存在", (PROJ / "docs" / fn).exists())

    # 活10：明早验收脚本（任务包指定 morning_verify.ps1）
    f10 = PROJ / "scripts" / "morning_verify.ps1"
    check("活10 morning_verify.ps1 存在", f10.exists())

    # 活9：需求日志合并（任务包指定标题"2026-10-27 通宵工作摘要"）
    f9 = PROJ / "docs" / "交接与需求" / "LoveAI需求日志_融会贯通版.md"
    check("活9 需求日志含通宵工作摘要", f9.exists() and "2026-10-27 通宵工作摘要" in f9.read_text(encoding="utf-8"))

    # 权重完整性（红线：fallback 未改）
    w = PROJ / "models" / "loveai_gpt" / "weights_c_v4.bin"
    if w.exists():
        s = sha1(w)
        check("fallback weights SHA1 未变", s == EXPECT_W_BIN, s[:16])
    else:
        check("fallback weights 存在", False)

    # 训练/蒸馏进程状态（记录，不算失败）
    f_ck = PROJ / "docs" / "交接与需求" / "通宵工作记录_20261027.md"
    check("工作记录存在", f_ck.exists())
    if f_ck.exists():
        t = f_ck.read_text(encoding="utf-8")
        check("工作记录含监工告警", "监工告警" in t)

    # 汇总
    ok_n = sum(1 for _, ok, _ in items if ok)
    lines = ["# 通宵验收报告（2026-10-27）", ""]
    lines.append(f"> 时间：2026-10-27，脚本 `scripts/verify_night_shift.py`")
    lines.append(f"> 结论：{ok_n}/{len(items)} 项通过\n")
    lines.append("| # | 检查项 | 结果 | 说明 |")
    lines.append("|---|---|---|---|")
    for name, ok, detail in items:
        lines.append(f"| {'✅' if ok else '❌'} | {name} | {'PASS' if ok else 'FAIL'} | {detail} |")
    lines.append("")
    lines.append("> 注：训练(PID19812)/蒸馏(PID1900)进程死为监工异常（活11），非验收失败项，见工作记录监工告警。")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[verify] {ok_n}/{len(items)} 项通过")
    print(f"[verify] 报告：{REPORT}")
    return 0 if ok_n == len(items) else 1


if __name__ == "__main__":
    raise SystemExit(main())

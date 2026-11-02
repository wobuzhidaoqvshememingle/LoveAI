"""analyze_ocr_template2.py - 统计 OCR 模板条目数（ch_code 结构）"""
import re
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
p = str(_PROJECT_ROOT / "services" / "loveai_gpt" / "c" / "pet" / "ocr_templates_generated.h")
s = open(p, encoding="utf-8", errors="ignore").read()

# 数 OcrTpl 条目：{ ch_code, { 模式
entries = re.findall(r"\{\s*(\d+)\s*,\s*\{", s)
print("OcrTpl 条目数:", len(entries))

# ch_code 的范围与重复检查
codes = [int(x) for x in entries]
print("ch_code 最小值:", min(codes) if codes else None)
print("ch_code 最大值:", max(codes) if codes else None)
print("重复 ch_code 数:", len(codes) - len(set(codes)))

# 哪些字符被覆盖（可打印ASCII vs 中文）
ascii_cnt = sum(1 for c in codes if c < 128)
cjk_cnt = sum(1 for c in codes if 0x4E00 <= c <= 0x9FFF)
print("ASCII字符:", ascii_cnt, "| 中文字符:", cjk_cnt)

# 文件头注释
head = s[:200]
m = re.search(r"共 (\d+) 个字符", head)
print("文件头声明字符数:", m.group(1) if m else "未找到")

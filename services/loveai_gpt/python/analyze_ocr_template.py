"""analyze_ocr_template.py - 分析 OCR 模板文件结构（监工验证用）"""
import re
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
p = str(_PROJECT_ROOT / "services" / "loveai_gpt" / "c" / "pet" / "ocr_templates_generated.h")
s = open(p, encoding="utf-8", errors="ignore").read()
print("总行数:", s.count("\n"))
print("总大小:", len(s.encode("utf-8")), "bytes")
print("--- 文件头 500 字符 ---")
print(repr(s[:500]))
print("--- 中文字符统计 ---")
chars = re.findall(r"[\u4e00-\u9fff]", s)
print("中文字符总数:", len(chars))
uniq = set(chars)
print("去重后:", len(uniq))
esc = re.findall(r"\\u[0-9a-fA-F]{4}", s)
print("\\uXXXX转义形式数量:", len(esc))
entries = re.findall(r"\"([^\"]*)\"", s)
print("双引号字符串数量:", len(entries))
if entries:
    print("前5个字符串:", entries[:5])
    lens = [len(e) for e in entries]
    print("字符串长度范围:", min(lens), "-", max(lens))

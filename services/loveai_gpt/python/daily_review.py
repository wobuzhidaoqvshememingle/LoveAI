"""daily_review.py - 每天自动复盘"""
import os, json
from datetime import datetime
from pathlib import Path

PROJ = str(Path(__file__).resolve().parents[3])
MEMORY_DIR = os.path.join(PROJ, "memory")

def review_today():
    today = datetime.now().strftime("%Y%m%d")
    out = os.path.join(MEMORY_DIR, f"daily_review_{today}.md")

    lines = [
        f"# 每日复盘 {today}",
        "",
        "## 策略效果",
        "- (待填充)",
        "",
        "## 无效策略",
        "- (待填充)",
        "",
        "## 明天改进",
        "- (待填充)",
    ]

    os.makedirs(MEMORY_DIR, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"[daily_review] wrote {out}")

if __name__ == "__main__":
    review_today()

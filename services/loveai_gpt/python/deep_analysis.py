# -*- coding: utf-8 -*-
"""
deep_analysis.py — 波3 #65-72 / #80-90 分析深化框架

输入：data/distill_20261026.jsonl（B1 蒸馏产物，502 条已就绪）
输出：data/deep_analysis_report_20261026.json

机制映射（学科事实→LoveAI 分析维度）：
- #65 测试效应：回复是否引导用户主动回忆/表达
- #66 费曼技巧：回复是否用简单话讲清
- #67 习得性无助：回复是否避免"你不行"话术
- #68 成长型思维：回复是否鼓励尝试
- #69 自我决定论：回复是否支持自主感
- #70 晕轮效应：首条回复质量影响整体
- #71 防御机制：识别用户防御信号
- #72 可得性启发：用具体例子代替抽象
- #80 情绪 ABC：事件-信念-情绪三要素
- #81 杏仁核劫持：情绪峰值检测
- #82 接触安慰：温暖度优先
- #83 非语言同步：回复节奏对齐
- #84 社会时钟：语境压力
- #85 情绪劳动：真实感时刻
- #86 补偿机制：过度行为解读
- #87 皮格马利翁：期待效应
- #88 心理免疫系统：自愈能力
- #89 正反馈滚雪球：鼓励积累
- #90 突触稳态：节奏平衡
"""
import json
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA = str(_PROJECT_ROOT / "data" / "distill_20261026.jsonl")
OUT = str(_PROJECT_ROOT / "data" / "deep_analysis_report_20261026.json")

# 各机制的检测关键词
CHECKS = {
    "#65_测试效应": ["你还记得", "上次", "回忆", "你觉得呢"],
    "#66_费曼": ["简单说", "意思是", "说白了", "就是"],
    "#67_无助": ["你不行", "不可能", "做不到", "别想了"],
    "#68_成长": ["试试", "可以的", "慢慢来", "会好的"],
    "#69_自主": ["你想", "你决定", "随便你"],
    "#70_晕轮首条": [],  # 统计首条回复长度
    "#71_防御": ["我不是", "没有", "别误会"],
    "#72_可得性": ["比如", "例子", "上次"],
    "#80_ABC": [],  # 事件-信念-情绪三要素，需 NLP 暂不做
    "#81_峰值": ["救命", "崩溃", "气死", "哭了"],
    "#82_温暖": ["抱抱", "心疼", "辛苦", "陪你"],
    "#83_节奏对齐": [],  # 需对比用户/回复长度
    "#84_社会时钟": ["结婚", "年龄", "催", "该"],
    "#85_真实感": ["我不知道", "可能吧", "难说"],
    "#86_补偿": ["炫", "晒", "假装"],
    "#87_皮格马利翁": ["我相信你", "你可以"],
    "#88_自愈": ["会过去的", "时间", "慢慢来"],
    "#89_正反馈": ["越来越好", "越来越", "进步"],
    "#90_稳态": [],  # 节奏平衡，需时序分析
}


def analyze():
    recs = []
    with open(DATA, "r", encoding="utf-8") as f:
        for line in f:
            try:
                recs.append(json.loads(line))
            except Exception:
                pass

    stats = {k: 0 for k in CHECKS}
    for r in recs:
        # 兼容两种格式：{"text": "用户: X\n蛋卷: Y"} 或 {"user":..., "assistant":...}
        if "text" in r:
            text = r["text"]
            u = text.split("蛋卷:")[0].replace("用户:", "").strip() if "用户:" in text else ""
            a = text.split("蛋卷:")[-1].strip() if "蛋卷:" in text else ""
        else:
            u = r.get("user", "")
            a = r.get("assistant", "")
        for k, words in CHECKS.items():
            if not words:
                continue
            if any(w in a for w in words):
                stats[k] += 1

    report = {
        "total_records": len(recs),
        "stats": stats,
        "note": "#70/#80/#83/#90 需 NLP/时序分析，本次只做关键词统计",
    }
    Path(OUT).parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"[完成] {len(recs)} 条 → {OUT}")


if __name__ == "__main__":
    analyze()

import sqlite3, json

con = sqlite3.connect(r'file:F:\LoveAI_Portable\LoveAI-v2\data\loveai.db?mode=ro', uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

row = cur.execute("""
    SELECT person_id, total_score, scores_json, updated_at
    FROM current_affection WHERE person_id='0d3d74cd'
""").fetchone()

print(f"total_score = {row['total_score']}  updated_at = {row['updated_at']}")
print()

scores = json.loads(row['scores_json'])
print(f"共 {len(scores)} 个维度：")
print(f"{'维度':<28} {'分数':>8}  判定")
print("-" * 60)
for k, v in sorted(scores.items(), key=lambda x: -x[1] if isinstance(x[1], (int, float)) else 0):
    if v == 50.0:
        tag = "⚠️ 50 占位（无数据，中性默认）"
    elif v == 0.0:
        tag = "🔴 0 异常（提取器没喂）"
    else:
        tag = "✅ 有真实信号"
    print(f"{k:<28} {v:>8.2f}  {tag}")

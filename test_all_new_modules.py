import sys
sys.path.insert(0, '.')

from services.strategy_recommender import get_strategy_recommender
from services.strategy_history import get_strategy_history
from services.chat_summarizer import get_chat_summarizer
from services.chat_assist import ChatAssistService

print('=== 1. 测试策略推荐器 ===')
rec = get_strategy_recommender()
result = rec.recommend('今天好累啊', {
    'relation_stage': 'friend',
    'affinity': 50,
    'direction_prob': {'P后撤有效': 0.4, 'P维稳': 0.3, 'P升温': 0.3},
    'personality_type': 'secure',
    'north_star': 0.5,
})
print(f'推荐{len(result)}条，第1条={result[0]["strategy_name"]}（score={result[0]["score"]}）')
print(f'第2条={result[1]["strategy_name"]}（score={result[1]["score"]}）')
print(f'第3条={result[2]["strategy_name"]}（score={result[2]["score"]}）')

print()
print('=== 2. 测试历史记录 ===')
hist = get_strategy_history()
hist.record_choice('push', '在干嘛', '想你了', 'good')
hist.record_choice('safe', '哦', '嗯嗯', 'bad')
recent = hist.get_recent_choices()
print(f'记录了{len(recent)}条历史')
stats = hist.get_strategy_stats()
print(f'统计：push用了{stats.get("push", {}).get("total", 0)}次，good={stats.get("push", {}).get("good", 0)}次')

print()
print('=== 3. 测试聊天整理器 ===')
summ = get_chat_summarizer()
result = summ.summarize_conversation([
    {'role': 'opponent', 'content': '今天好累啊'},
    {'role': 'user', 'content': '怎么了？跟我说说'},
    {'role': 'opponent', 'content': '工作太多了，烦死了'},
])
print(f'摘要：{result["summary"]}')
print(f'检测到{len(result["key_events"])}个关键事件：')
for e in result['key_events']:
    print(f'  - {e["description"]}（{e["impact"]}）')
print(f'状态变化：{result["state_changes"]}')
print(f'北极星：{result["north_star_before"]} → {result["north_star_after"]}（Δ={result["north_star_delta"]}）')

print()
print('=== 4. 测试chat_assist导入 ===')
svc = ChatAssistService()
print(f'ChatAssistService 创建成功，战术库有{len(svc.STRATEGY_LIBRARY)}条')

print()
print('全部模块测试通过 ✅')

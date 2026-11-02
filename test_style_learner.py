import sys
sys.path.insert(0, '.')
from app.service_facade import ServiceFacade

sf = ServiceFacade()

# 模拟一条用户消息
result = sf.analyze_chat(
    chat_text='他又忘了纪念日，我真的气死了！',
    person_id='test_user_001',
)

print('=== 分析结果 ===')
print(result.get('reply_suggestions', '无回复'))
print()

print('=== 用户风格学习状态 ===')
if sf._style_learner:
    profile = sf._style_learner.get_profile()
    print('学习样本数:', profile.get('sample_count', 0))
    print('风格标签:', profile.get('style_tags', []))
else:
    print('StyleLearner未初始化')

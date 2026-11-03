# R7 只读：双侧 config 四键比对
import json
root = json.load(open('config.json', encoding='utf-8'))
data = json.load(open('data/config.json', encoding='utf-8'))

def get4(c):
    return {
        'app.first_run': c.get('app', {}).get('first_run'),
        'onboarding_done': c.get('onboarding_done'),
        'wechat.monitor_enabled': c.get('wechat', {}).get('monitor_enabled'),
        'wechat.vision_monitor_enabled': c.get('wechat', {}).get('vision_monitor_enabled'),
    }

print('ROOT:', get4(root))
print('DATA:', get4(data))
r, d = get4(root), get4(data)
print('four_keys_equal =', r == d)
# 检查是否还有顶层 vision_monitor_enabled（旧路径残留）
print('ROOT top-level vision_monitor_enabled present =', 'vision_monitor_enabled' in root)
print('DATA top-level vision_monitor_enabled present =', 'vision_monitor_enabled' in data)
print('CONFIG_DONE')

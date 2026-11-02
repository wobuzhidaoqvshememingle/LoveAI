import sys, time
sys.path.insert(0, r'F:\LoveAI_Portable\LoveAI-v2\services')
import training_engine
from datetime import datetime

# 1. 调度实测：当前小时即触发（now.hour >= hour 立即触发）
te = training_engine.TrainingEngine()
now = datetime.now()
print('now:', now.strftime('%H:%M:%S'))
r = te.start_daily_scheduler(trigger_hour=now.hour)  # 当前小时立即触发
print('sched started:', r)

# 等训练完成
for i in range(30):
    time.sleep(5)
    s = te.get_training_status()
    print('[%ds] state=%s loss=%s' % (i*5, s['state'], s['current_loss']))
    if s['state'] in ('completed', 'failed'):
        break

# 2. 检查日志
import os
log_path = r'F:\LoveAI_Portable\LoveAI-v2\_train_daily.log'
if os.path.exists(log_path):
    print('--- _train_daily.log ---')
    print(open(log_path, encoding='utf-8').read())

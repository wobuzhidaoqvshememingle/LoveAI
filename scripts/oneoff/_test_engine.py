import sys, time
sys.path.insert(0, r'F:\LoveAI_Portable\LoveAI-v2\services')
import training_engine

te = training_engine.TrainingEngine()
r = te.start_training({'mini_gpt': True, 'num_epochs': 2, 'steps_per_epoch': 20})
print('started:', r)
for i in range(60):
    time.sleep(5)
    s = te.get_training_status()
    print('[%ds] state=%s pct=%d loss=%s' % (i*5, s['state'], s['progress'], s['current_loss']))
    if s['state'] != 'running':
        break
print('final:', s['state'])
print('loss_history len:', len(s['loss_history']))
if s['loss_history']:
    print('first:', s['loss_history'][0], 'last:', s['loss_history'][-1])

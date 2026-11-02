# -*- coding: utf-8 -*-
"""167812 任务A 验证：真实纯函数输出 + 副本库端到端 + offscreen 渲染截图"""
import os, sys, shutil, sqlite3
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
sys.path.insert(0, r'F:\LoveAI_Portable\LoveAI-v2')

OUT = os.path.dirname(os.path.abspath(__file__))

print('=== 1. crisis_alert 真实输出（services/batch6_tasks.py:49）===')
from services.batch6_tasks import crisis_alert
for sig in [{}, {'trust_drop_days': 3, 'freq_drop_pct': 60},
            {'neg_emotion_pct': 65, 'reply_slow': True},
            {'neg_emotion_pct': 70, 'trust_drop_days': 4, 'freq_drop_pct': 60, 'no_reply_days': 3}]:
    print(' ', sig, '->', crisis_alert(sig))

print('=== 2. detect_gender 真实输出（services/batch7_group3.py:14）===')
from services.batch7_group3 import detect_gender
print('  女向文本 ->', detect_gender('她的口红和新包包真好看'))
print('  男向文本 ->', detect_gender('周末开车去打球，兄弟们约好'))

print('=== 3. ServiceFacade.auto_detect_gender 端到端（loveai.db 临时副本，不碰正式库）===')
from app.service_facade import ServiceFacade
src = r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db'
tmpdb = os.path.join(OUT, 'loveai_copy.db')
shutil.copy(src, tmpdb)

class FakeDB:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
    def fetch_one(self, sql, params=None):
        r = self.conn.execute(sql, params or {}).fetchone()
        return dict(r) if r else None
    def fetch_all(self, sql, params=None):
        rows = self.conn.execute(sql, params or {}).fetchall()
        return [dict(r) for r in rows]
    def execute(self, sql, params=None):
        self.conn.execute(sql, params or {}); self.conn.commit()

db = FakeDB(tmpdb)
import types
fs = types.SimpleNamespace(_db=db, _emotion=None)
fs._get_active_person_id = lambda: '0d3d74cd'
res = ServiceFacade.auto_detect_gender(fs, '0d3d74cd')
print('  auto_detect_gender ->', res)
row = db.fetch_one('SELECT gender FROM persons WHERE id=:pid', {'pid': '0d3d74cd'})
print('  副本库 persons.gender 写回后 =', row['gender'])
res2 = ServiceFacade.get_crisis_alert(fs, '0d3d74cd')
print('  get_crisis_alert    ->', res2)

print('=== 4. offscreen 渲染 CrisisGenderPanel（shim facade 内部调真实纯函数）===')
from PySide6.QtWidgets import QApplication
from app.widgets.common.crisis_gender_panel import CrisisGenderPanel
qapp = QApplication([])
panel = CrisisGenderPanel()
class ShimFacade:
    def get_crisis_alert(self, pid):
        return {'ok': True, 'data': crisis_alert(
            {'neg_emotion_pct': 65, 'trust_drop_days': 3, 'no_reply_days': 3})}
    def auto_detect_gender(self, pid):
        return {'ok': True, 'data': {'detected': '女', 'prev': 'male', 'to': 'female', 'switched': True}}
panel.set_person(ShimFacade(), '0d3d74cd')
panel.set_current_gender_text('female')
panel.resize(380, 250)
panel.grab().save(os.path.join(OUT, 'crisis_gender_panel_offscreen.png'))
print('  level_label =', panel._level_label.text(), '| score =', panel._score_label.text())
print('PNG saved:', os.path.exists(os.path.join(OUT, 'crisis_gender_panel_offscreen.png')))

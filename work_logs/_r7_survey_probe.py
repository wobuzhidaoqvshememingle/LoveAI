# R7 只读勘察探针：仅 mode=ro 打开 data/loveai.db，不写任何东西
import sqlite3, json, sys

c = sqlite3.connect('file:data/loveai.db?mode=ro', uri=True)
c.row_factory = sqlite3.Row

print('integrity:', c.execute('PRAGMA integrity_check').fetchone()[0])
print('table_count:', c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0])

print('--- affection_events event_type 分布 ---')
for r in c.execute('SELECT event_type, COUNT(*) n FROM affection_events GROUP BY event_type ORDER BY n DESC'):
    print(' ', dict(r))

print('interaction_writeback rows =',
      c.execute("SELECT COUNT(*) FROM affection_events WHERE event_type='interaction_writeback'").fetchone()[0])

print('--- 红线 ---')
print('chat_messages total =', c.execute('SELECT COUNT(*) FROM chat_messages').fetchone()[0])
print('蛋卷 0d3d74cd msgs =',
      c.execute("SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd'").fetchone()[0])
row = c.execute("SELECT total_score FROM current_affection WHERE person_id='0d3d74cd'").fetchone()
print('蛋卷 current_affection.total_score =', row[0] if row else None)

print('--- financial_reports 残留 ---')
print('fr suggested_amount_limit<=0 =',
      c.execute('SELECT COUNT(*) FROM financial_reports WHERE suggested_amount_limit<=0').fetchone()[0])
for fid in (63, 65):
    r = c.execute('SELECT id, stress_index, report_json FROM financial_reports WHERE id=?', (fid,)).fetchone()
    if r:
        try:
            j = json.loads(r['report_json'])
            sj = j.get('stress_index')
        except Exception as e:
            sj = 'JSON_ERR:%s' % e
        print(' fr id=%d col.stress_index=%s  json.stress_index=%s  match=%s'
              % (r['id'], r['stress_index'], sj, str(r['stress_index']) == str(sj)))
for fid in (6, 61):
    r = c.execute('SELECT id, report_json FROM financial_reports WHERE id=?', (fid,)).fetchone()
    if r:
        try:
            j = json.loads(r['report_json'])
            s = j.get('summary')
            print(' fr id=%d summary=%r type=%s' % (r['id'], s, type(s).__name__))
        except Exception as e:
            print(' fr id=%d JSON_ERR %s' % (fid, e))
print('fr summary 非字符串行 =',
      c.execute("SELECT COUNT(*) FROM financial_reports WHERE json_extract(report_json,'$.summary') NOT LIKE '%' AND json_extract(report_json,'$.summary') NOT NULL").fetchone()[0])

print('--- affection_snapshots 蛋卷形状 ---')
rows = c.execute("SELECT date, total_score, scores_json FROM affection_snapshots WHERE person_id='0d3d74cd' ORDER BY date DESC LIMIT 3").fetchall()
for r in rows:
    j = json.loads(r['scores_json'])
    keys = sorted(j.keys())
    print(' snap date=%s total=%s nkeys=%d has_loyalty=%s has_health=%s'
          % (r['date'], r['total_score'], len(keys), 'loyalty' in j, 'health' in j))

print('--- affection_stage_log ---')
for r in c.execute('SELECT * FROM affection_stage_log ORDER BY id'):
    print(' ', dict(r))

c.close()
print('PROBE_DONE')

# fix_20261103_g7d_orphans_batch2 — 孤岛接线批次2（level_clearing / baseline_surprise / proactive_outreach）

日期：2026-11-03（G7d 孤岛接线批次2）
工程：F:\LoveAI_Portable\LoveAI-v2
改动文件：services/game_system.py、app/background_scheduler.py
铁律遵守：冻结区（knowledge\wechat_*.py×17）未碰；boost_glide_planner 未碰；v4 三件套未碰；蛋卷 11608 聊天行未动。

---

## 1. level_clearing → game_system（关卡接真实好感数据流）
**接线点**：services/game_system.py 新增 `get_level_status()`，读 `self.affinity`（= load_from_db 对齐后的 current_affection.total_score）→ `level_clearing.level_clear_status()`；并挂进 `get_status_summary()["level_clearing"]`。

### 用户可复跑命令
```powershell
cd F:\LoveAI_Portable\LoveAI-v2
.\.venv\Scripts\python.exe -c "from services.game_system import get_game_system; gs=get_game_system(); gs.load_from_db(); import json; print(json.dumps({'affinity':gs.affinity, **gs.get_level_status()}, ensure_ascii=False))"
```
### 我实跑输出（蛋卷 person_id=0d3d74cd）
```
{"affinity": 67.8, "level_name": "未婚夫妻", "level_idx": 7, "next_name": "夫妻",
 "progress": 0.78, "cleared_levels": [], "current_milestone": "共同规划一件未来小事",
 "current_reward": "解锁：承诺追踪器", "current_milestone_done": false,
 "can_advance": false, "next_unlock": {"level": 8, "milestone": "度过一次小摩擦并修复", "reward": "解锁：危机预警面板"}}
```
### 用户自查 sqlite
```powershell
.\.venv\Scripts\python.exe -c "import sqlite3;c=sqlite3.connect(r'data/loveai.db');print(c.execute(\"SELECT person_id,total_score FROM current_affection WHERE person_id='0d3d74cd'\").fetchall());c.close()"
# → [('0d3d74cd', 67.8)]  （affinity 即此 total_score，//10=6 → stage_to_11 level_idx=7=未婚夫妻）
```

---

## 2. baseline_surprise → background_scheduler（真 chat_messages 喂基线）
**接线点**：app/background_scheduler.py `_run_one_person()` 新增第9步：`extract_reply_lags(真 chat_messages)` → `evaluate_reply_surprise(真实等待分钟, lags)`，结果写入 `out["baseline_surprise"]`。

### 用户可复跑命令
```powershell
cd F:\LoveAI_Portable\LoveAI-v2
.\.venv\Scripts\python.exe -c "import sqlite3;from services.baseline_surprise import extract_reply_lags,evaluate_reply_surprise;c=sqlite3.connect(r'data/loveai.db');c.row_factory=sqlite3.Row;rs=c.execute(\"SELECT direction,created_at FROM chat_messages WHERE person_id='0d3d74cd' ORDER BY created_at DESC LIMIT 300\").fetchall();ms=[{'direction':r['direction'],'created_at':r['created_at']} for r in rs];lags=extract_reply_lags(ms);print('n_lags=',len(lags));print(evaluate_reply_surprise(30007,lags));c.close()"
```
### 我实跑输出
```
n_lags= 75
{'available': True, 'baseline_type': '正常型', 'mean_min': 18.78, 'std_min': 56.37,
 'waiting_min': 30007, 'surprise_z': 538.17, 'is_high_surprise': True,
 'information_value': 'high', 'note': '基线=正常型(均值19分钟/σ56)，当前等待30007分钟，意外度z=538.2，信息量=high'}
```
### 用户自查 sqlite（真消息数 = 11608 红线未动）
```powershell
.\.venv\Scripts\python.exe -c "import sqlite3;c=sqlite3.connect(r'data/loveai.db');print(c.execute(\"SELECT direction,COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd' GROUP BY direction\").fetchall());c.close()"
# → [('received', 4190), ('sent', 7418)]  合计 11608，未变
```

---

## 3. proactive_outreach → background_scheduler（门控命中落 task_engine）
**接线点**：同第9步，`should_recommend_outreach(now_hour, hours_since_last_outreach, surprise,...)` G1~G5 门控；fire=True 则 `task_engine.add_custom_task(source="proactive_outreach")`。生产 rng=0.9 保守（G5 概率门，非固定频率，命中触发仍可能被概率门拦）；验证用 rng=0.1 证明全链路可落库。

### 用户可复跑命令
```powershell
cd F:\LoveAI_Portable\LoveAI-v2
.\.venv\Scripts\python.exe -c "import sqlite3;from datetime import datetime;from services.baseline_surprise import extract_reply_lags,evaluate_reply_surprise;from services.proactive_outreach import should_recommend_outreach;c=sqlite3.connect(r'data/loveai.db');c.row_factory=sqlite3.Row;rs=c.execute(\"SELECT direction,created_at FROM chat_messages WHERE person_id='0d3d74cd' ORDER BY created_at DESC LIMIT 300\").fetchall();ms=[{'direction':r['direction'],'created_at':r['created_at']} for r in rs];lags=extract_reply_lags(ms);ls=[m['created_at'] for m in ms if m['direction']=='sent'][0];w=(datetime.now()-datetime.strptime(ls[:16],'%Y-%m-%d %H:%M')).total_seconds()/60;s=evaluate_reply_surprise(w,lags);print(should_recommend_outreach(now_hour=12,hours_since_last_outreach=w/60,surprise=s,rng=0.1));c.close()"
```
### 我实跑输出
```
{'fire': True, 'reason': '触发(基线偏移=True,节点=False)', 'suggested_type': 'topic',
 'title': '开个轻松新话题（不聊关系、不查岗）', 'do_not_push': False, 'task_source': 'proactive_outreach'}
```
### 落库证据（真 tasks 表一行，task_type=custom:proactive_outreach）
```
{'person_id': '0d3d74cd', 'title': '开个轻松新话题（不聊关系、不查岗）',
 'task_type': 'custom:proactive_outreach', 'status': 'pending', 'created_at': '2026-11-03 11:41:20'}
```
### 用户自查 sqlite
```powershell
.\.venv\Scripts\python.exe -c "import sqlite3;c=sqlite3.connect(r'data/loveai.db');c.row_factory=sqlite3.Row;[print(dict(r)) for r in c.execute(\"SELECT person_id,title,task_type,status,created_at FROM tasks WHERE person_id='0d3d74cd' AND task_type='custom:proactive_outreach' ORDER BY created_at DESC LIMIT 3\")];c.close()"
```

---

## 备份与 SHA256
- services/game_system.py.bak_20261103_g7d_orphan
  - 前 `841C8836E578BF2E3FD9994EF2EE224BE302010DFA224EE59A822E308848625A`
  - 后 `C27A88842251BA474ED9E472752E6585B3F3A87130209EBD945DDD829A237895`
- app/background_scheduler.py.bak_20261103_g7d_orphan
  - 前 `A731C57D8D668058A429ADDA0DE255F8D7719EBC2655DE2F5DCD141124D99E0B`
  - 后 `E6A7C16DC4AB6462EB568B98907E7DBE6849049629634262C56D008304781FC0`
- py_compile 两文件均 OK。

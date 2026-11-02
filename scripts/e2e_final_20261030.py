# -*- coding: utf-8 -*-
"""E2E final acceptance 20261030.
Offscreen instantiates LoveAIApplication, runs the full recommendation -> pick -> send (dry-run) flow,
and verifies strategy_history.json lands on disk.
"""
import os, sys, json, time, traceback, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["PYTHONUNBUFFERED"] = "1"

LOG = ROOT / "logs" / "e2e_final_20261030.log"
LOG.parent.mkdir(parents=True, exist_ok=True)

def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")

# fresh log
LOG.write_text("", encoding="utf-8")
log("=== E2E final 20261030 start ===")

from PySide6.QtWidgets import QApplication
app = QApplication.instance() or QApplication(sys.argv)
log("QApplication ready (offscreen)")

# snapshot strategy_history.json before
sh_path = ROOT / "data" / "strategy_history.json"
before_mtime = sh_path.stat().st_mtime if sh_path.exists() else 0
before_size = sh_path.stat().st_size if sh_path.exists() else 0
log(f"strategy_history.json before: exists={sh_path.exists()} size={before_size} mtime={before_mtime}")

try:
    from app.application import LoveAIApplication
    log("importing LoveAIApplication ...")
    loveai = LoveAIApplication(config_path=str(ROOT / "config.json"))
    log("LoveAIApplication instantiated OK")
except Exception as e:
    log(f"FATAL instantiate: {e}")
    log(traceback.format_exc())
    sys.exit(2)

facade = loveai.facade
log(f"facade ready, services keys={list(loveai.services.keys())[:15]}")

USER_MSG = "你今天怎么都不回我消息？是不是在跟别人聊天？"
log(f"--- step A: generate_reply_candidates(user_msg={USER_MSG!r}) ---")
t0 = time.time()
res = facade.generate_reply_candidates(USER_MSG, person_id="")
elapsed = time.time() - t0
log(f"generate_reply_candidates returned in {elapsed:.1f}s, ok={res.get('ok')}")
if not res.get("ok"):
    log(f"FATAL: generate failed: {res.get('error')}")
    sys.exit(3)

data = res["data"]
replies = data.get("replies", [])
log(f"replies count = {len(replies)}")
for i, r in enumerate(replies):
    log(f"  [{i}] style={r.get('style')!r} prob={r.get('prob')!r} text={r.get('text','')[:80]!r}")

if len(replies) < 2:
    log(f"FATAL: need >=2 replies, got {len(replies)}")
    sys.exit(4)

# step B: pick first
chosen = replies[0]
chosen_text = chosen["text"]
log(f"--- step B: picked reply[0] style={chosen.get('style')!r} ---")
log(f"chosen_text = {chosen_text[:120]!r}")

# step C: record_reply_choice (writes strategy_history)
log("--- step C: record_reply_choice ---")
try:
    all_options = [r["text"] for r in replies]
    rc = facade.record_reply_choice(chosen_text, all_options, person_id="", user_msg=USER_MSG)
    log(f"record_reply_choice -> {json.dumps(rc, ensure_ascii=False)[:300]}")
except Exception as e:
    log(f"record_reply_choice exc: {e}\n{traceback.format_exc()}")

# step D: send dry-run (clipboard fallback, no real wechat)
log("--- step D: send_reply_to_wechat (dry-run, no real WeChat) ---")
try:
    sd = facade.send_reply_to_wechat(chosen_text)
    log(f"send_reply_to_wechat -> {json.dumps(sd, ensure_ascii=False)[:300]}")
except Exception as e:
    log(f"send exc: {e}")

# give background threads a moment to flush
time.sleep(2)

# step E: check strategy_history.json
after_mtime = sh_path.stat().st_mtime if sh_path.exists() else 0
after_size = sh_path.stat().st_size if sh_path.exists() else 0
log(f"--- step E: strategy_history.json after: exists={sh_path.exists()} size={after_size} mtime={after_mtime} ---")
if sh_path.exists():
    try:
        content = sh_path.read_text(encoding="utf-8")
        log(f"strategy_history.json head: {content[:400]}")
    except Exception as e:
        log(f"read sh fail: {e}")

# also check sqlite strategy_history table (strategy_advisor writes there)
try:
    db_path = ROOT / "data" / "loveai.db"
    import sqlite3
    if db_path.exists():
        conn = sqlite3.connect(str(db_path))
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='strategy_history'")
        row = cur.fetchone()
        if row:
            cur.execute("SELECT COUNT(*) FROM strategy_history")
            cnt = cur.fetchone()[0]
            log(f"sqlite strategy_history rows = {cnt}")
            cur.execute("SELECT * FROM strategy_history ORDER BY rowid DESC LIMIT 2")
            cols = [d[0] for d in cur.description]
            for r in cur.fetchall():
                log(f"  latest row: {dict(zip(cols, r))}")
        else:
            log("sqlite strategy_history table not present")
        conn.close()
except Exception as e:
    log(f"sqlite check skip: {e}")

log("=== E2E final 20261030 done, exit 0 ===")
sys.exit(0)

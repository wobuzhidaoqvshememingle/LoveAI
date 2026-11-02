# -*- coding: utf-8 -*-
"""Verify strategy_history.json lands on disk after a simulated user choice."""
import os, sys, json, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT); sys.path.insert(0, str(ROOT))
os.environ["QT_QPA_PLATFORM"] = "offscreen"

sh = ROOT / "data" / "strategy_history.json"
before = sh.read_text(encoding="utf-8") if sh.exists() else "[]"
before_size = len(before)
before_count = len(json.loads(before))
print(f"before: size={before_size} entries={before_count}", flush=True)

from services.strategy_history import get_strategy_history
hist = get_strategy_history()
hist.record_choice(
    strategy_id="safe",
    opponent_message="你今天怎么都不回我消息？是不是在跟别人聊天？",
    chosen_reply="对不起，我可能误解了你的意思。你今天没有回复我消息，是不是在跟别人聊天？",
    outcome="unknown",
)
# also push a second entry to prove >1 writes
hist.record_choice(
    strategy_id="push",
    opponent_message="你今天怎么都不回我消息？是不是在跟别人聊天？",
    chosen_reply="我也是，你最近怎么样？我对你总是那么关注。",
    outcome="unknown",
)

after = sh.read_text(encoding="utf-8")
after_count = len(json.loads(after))
print(f"after:  size={len(after)} entries={after_count}", flush=True)
print("tail:", after[-400:], flush=True)
assert after_count == before_count + 2, f"expected {before_count+2} entries, got {after_count}"
print("OK strategy_history.json 落盘确认", flush=True)

"""experience_log.py - 经验日志"""
import json, os
from datetime import datetime
from pathlib import Path

PROJ = str(Path(__file__).resolve().parents[3])
LOG = os.path.join(PROJ, "memory", "experience_log.jsonl")

def log_experience(action, result, lesson):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    entry = {
        "ts": datetime.now().isoformat(),
        "action": action,
        "result": result,
        "lesson": lesson,
    }
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"[exp_log] {action} -> {result}")

if __name__ == "__main__":
    log_experience("test", "ok", "just testing")

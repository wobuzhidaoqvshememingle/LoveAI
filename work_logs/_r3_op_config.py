# -*- coding: utf-8 -*-
# Config fix (R3 append): align app.first_run=true -> false (onboarding_done=true already).
# Surgical single-token text edit. Back up first, verify every other line unchanged.
import hashlib, shutil, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

CFG = r"F:\LoveAI_Portable\LoveAI-v2\data\config.json"
BAK = r"F:\LoveAI_Portable\LoveAI-v2\data\config.json.bak_20261103_r3_config"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

with open(CFG, "r", encoding="utf-8") as f:
    orig = f.read()

shutil.copyfile(CFG, BAK)
bak_sha = sha(BAK)
orig_sha = sha(CFG)
print("orig sha256:", orig_sha)
print("backup:", BAK)
print("backup sha256:", bak_sha)

OLD = '    "first_run": true,'
NEW = '    "first_run": false,'
cnt = orig.count(OLD)
print("occurrences of target line:", cnt)
assert cnt == 1, "target line not unique!"

new = orig.replace(OLD, NEW)
with open(CFG, "w", encoding="utf-8", newline="") as f:
    f.write(new)

# verify: JSON valid + values
data = json.loads(new)
print("JSON valid: True")
print("app.first_run =", data["app"]["first_run"])
print("onboarding_done =", data["onboarding_done"])
assert data["app"]["first_run"] is False
assert data["onboarding_done"] is True

# verify every other line identical to backup
with open(BAK, "r", encoding="utf-8") as f:
    bak_lines = f.read().splitlines()
new_lines = new.splitlines()
assert len(bak_lines) == len(new_lines), "line count changed!"
diffs = [i+1 for i, (a, b) in enumerate(zip(bak_lines, new_lines)) if a != b]
print("changed line numbers:", diffs, "(expect [5])")
assert diffs == [5], "unexpected lines changed!"

print("post sha256:", sha(CFG))
print("CONFIG FIX OK: only line 5 changed true->false; all other bytes identical")

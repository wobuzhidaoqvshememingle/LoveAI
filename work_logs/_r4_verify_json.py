# -*- coding: utf-8 -*-
# Verify refreshed persona JSON: no b'\x garbage, fields present, total=11608.
import json, sys, io, re, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
P = r"F:\LoveAI_Portable\LoveAI-v2\data\persons\0d3d74cd\persona_extraction_full.json"

raw = open(P, "rb").read()
print("file bytes:", len(raw))
print("sha256:", hashlib.sha256(raw).hexdigest())

# scan for byte-literal garbage patterns
text = raw.decode("utf-8")
patterns = [r"b'\\x[0-9a-fA-F]{2}", r'b"\\x[0-9a-fA-F]{2}', r"\\x[0-9a-fA-F]{2}'", r"\\x[0-9a-fA-F]{2}\""]
for pat in patterns:
    hits = re.findall(pat, text)
    print(f"  pattern {pat!r}: {len(hits)} hits")

data = json.loads(text)
print("\ntop-level keys:", list(data.keys()))
print("person_id:", data["person_id"])
print("total_messages:", data["total_messages"])
print("received_count:", data["received_count"])
ob = data["occupation_birthday"]
print("\noccupation_birthday.occupation:", ob.get("occupation"))
print("occupation_birthday.birthday:", ob.get("birthday"))
print("occupation_birthday.user_birthday:", ob.get("user_birthday"))

# dump all notes-like strings and check for garbage
def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f"{path}[{i}]")
    elif isinstance(o, str):
        yield path, o

garbage_hits = []
for path, s in walk(data):
    if re.search(r"\\x[0-9a-fA-F]{2}", s) or s.startswith("b'") or s.startswith('b"'):
        garbage_hits.append((path, s[:80]))
print("\nnotes/str garbage hits:", len(garbage_hits))
for p, s in garbage_hits[:10]:
    print("  ", p, "->", s)

# show L1 notes
l1 = data.get("persona_6layer", {}).get("layers", {}).get("1", {})
print("\nL1.notes:", repr(l1.get("notes")))

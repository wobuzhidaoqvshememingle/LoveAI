# -*- coding: utf-8 -*-
"""一致性备份 loveai.db（sqlite backup API，处理 WAL）。"""
import sqlite3, hashlib, os
SRC = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
DST = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r2_paths"
src = sqlite3.connect(SRC)
dst = sqlite3.connect(DST)
src.backup(dst)
dst.close()
src.close()
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()
print("backup dst:", DST)
print("bak SHA256:", sha(DST))
print("src SHA256:", sha(SRC))

# -*- coding: utf-8 -*-
"""R3 复现：_FAMILY_SUBJECT_WORDS 句子级过滤误伤。
「我爸是医生，我是学生」改前整句被丢→occ=None；改后应保留「学生」。
同时守住回归：家人职业仍排除、学生场景误报仍排除、蛋卷专升本仍命中。"""
import sys, os
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, ROOT)
from services.chat_importer import _extract_occupation_birthday

def occ_of(texts):
    r = _extract_occupation_birthday(texts, all_messages=[])
    return r.get("occupation")

print("="*70)
print("R3. 「我爸是医生，我是学生」——改前整句被丢(None)，改后应=学生")
got = occ_of(["我爸是医生，我是学生"])
print(f"[R3 occ] got={got!r}   expect~'学生'")
print("="*70)
print("回归F. 「我爸职业是医生」——家人职业仍应排除=None")
got = occ_of(["我爸职业是医生"])
print(f"[F occ] got={got!r}   expect~None")
print("="*70)
print("回归G. 「我在上课的时候不能玩手机」——场景描述仍不判学生=None")
got = occ_of(["我在上课的时候不能玩手机"])
print(f"[G occ] got={got!r}   expect~None")
print("="*70)
print("回归H. 蛋卷真实「我的专升本是网课」——应=学生（专升本在读）")
got = occ_of(["我的专升本是网课"])
print(f"[H occ] got={got!r}   expect~'学生（专升本在读）'")
print("="*70)
print("回归. 「我妈在医院上班，我是学生」——妈妈职业排除，学生保留")
got = occ_of(["我妈在医院上班，我是学生"])
print(f"[R3b occ] got={got!r}   expect~'学生'")
print("DONE")

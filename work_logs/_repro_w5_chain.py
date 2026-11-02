# -*- coding: utf-8 -*-
"""W5#2 复现：分句级亲属过滤的 all 连坐。
修法 any→all：仅当候选词出现的每一个分句都绑亲属主体才排除；
只要有一个含候选的分句是自述（无亲属词）就保留。"""
import sys
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, ROOT)
from services.chat_importer import _extract_occupation_birthday, _occupation_candidate_ok

def occ(t):
    return _extract_occupation_birthday([t], all_messages=[]).get("occupation")

print("="*70)
print("a. 「我爸是医生，我是学生」——应提取 学生（R3 已过，守回归）")
print("   occ =", repr(occ("我爸是医生，我是学生")))
print("="*70)
print("b. 「我爸职业是医生」——应 None（家人职业仍排除）")
print("   occ =", repr(occ("我爸职业是医生")))
print("="*70)
print("c. 「我爸和我妈都是老师，我也是老师」——候选'老师'不应被连坐")
print("   filter(c, '老师') =", repr(_occupation_candidate_ok("我爸和我妈都是老师，我也是老师", "老师")),
      "  (改前 False，改后 True=自述分句保留)")
print("   occ(字面句) =", repr(occ("我爸和我妈都是老师，我也是老师")),
      "  (注：现有正则不捕获'都是老师/也是老师'，提取层本就 None，与过滤无关)")
print("   [端到端变体] '我爸职业是老师，我职业也是老师' occ =",
      repr(occ("我爸职业是老师，我职业也是老师")), "  (改前 None/被连坐，改后 老师)")
print("="*70)
print("回归. 「我的专升本是网课」——应 学生（专升本在读）")
print("   occ =", repr(occ("我的专升本是网课")))
print("回归. 「我在上课的时候不能玩手机」——应 None（场景误报仍排除）")
print("   occ =", repr(occ("我在上课的时候不能玩手机")))
print("DONE")

# Fix 2026-11-03 W5#2：分句级亲属过滤 any→all 连坐修复

所有权：仅 `services/chat_importer.py`。冻结区未碰，未跑 GUI / 全量 pytest。

## 问题
R3 分句级过滤用 `any()`：候选词只要在**任一**分句里和亲属主体共现就排除。
「我爸和我妈都是老师，我也是老师」中，亲属分句「我爸和我妈都是老师」也提到「老师」，
导致自述分句「我也是老师」里的候选「老师」被**连坐丢弃**。

## 修复（services/chat_importer.py:121-130）
`any(...)` → `all(...)`：仅当候选词出现的**每一个**分句都绑亲属主体才排除；
只要有一个含候选的分句是自述（无亲属词），就保留该候选。
```python
if cand_clauses and all(any(w in cl for w in fam_words) for cl in cand_clauses):
    return False
```

## SHA256
- 改前（=R4-nickts 后）：`9C80645E5E49912EB34CCD246312011C3D9E7AA2B6C48192E7E9A800B4A2186B`
- 改后（当前）：`F8B017B790B0DEE60E9A5E71BA4F50B95BE16882175C15142BE2B223911F6901`
- 备份：`services/chat_importer.py.bak_20261103_r4_family_chain`（SHA=改前值）

## 复现证据（work_logs/_repro_w5_chain.py，before/after 留痕）

| 用例 | 改前 | 改后 |
|---|---|---|
| a. 「我爸是医生，我是学生」 | `学生` | `学生` ✅（守回归） |
| b. 「我爸职业是医生」 | `None` | `None` ✅（家人职业仍排除） |
| c. filter(「我爸和我妈都是老师，我也是老师」, "老师") | `False` ❌ | `True` ✅（自述分句不再连坐） |
| c 端到端变体「我爸职业是老师，我职业也是老师」 | `None` ❌ | `老师` ✅ |
| 回归「我的专升本是网课」 | `学生（专升本在读）` | `学生（专升本在读）` ✅ |
| 回归「我在上课的时候不能玩手机」 | `None` | `None` ✅ |

> 注：字面句「我爸和我妈都是老师，我也是老师」现有 occupation 正则不捕获「都是/也是老师」
> （无「职业是/我在…上班」前缀），故提取层本就 None，与本次过滤改动无关；本次修的是
> **候选一旦出现就不被连坐**。端到端变体（含「职业是」可被捕获）证明改后自述职业正确提取。

## 全量回归（蛋卷 _rerun_persona_full.py）
```
总消息: 11608（红线未动）
occupation: 学生（专升本在读）
birthday: 10月（具体日期未提及）
user_birthday: 10月5号
```
与前序一致，occupation/birthday/user_birthday 均未变。`py_compile` 通过。

## 产物
- 复现：`work_logs/_repro_w5_chain.py`(+before/after)
- 本记录：`work_logs/fix_20261103_r4_family_chain.md`

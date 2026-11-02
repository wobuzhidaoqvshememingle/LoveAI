# Fix 2026-11-03 R3/R4：occupation 亲属分句级过滤 + _WX_NICK_TS 短消息误匹配

所有权：仅 `services/chat_importer.py`。冻结区未碰，未跑 GUI / 全量 pytest。

## SHA256 链（chat_importer.py）

| 阶段 | SHA256 | 备份路径 |
|---|---|---|
| R2 后 / R3 前 | `23BCF498CCDF11EAC7AC0C6A0EF04890AEDE37E57AEDED51EC8209A4F7E84EA7` | `services/chat_importer.py.bak_20261103_r3_family` |
| R3 后 / R4 前 | `E257DB24FCFE5601F111D9A0A292B40EB38D06D89812EF0923DECE4575151AA7` | `services/chat_importer.py.bak_20261103_r4_nickts` |
| R4 后（当前） | `9C80645E5E49912EB34CCD246312011C3D9E7AA2B6C48192E7E9A800B4A2186B` | — |

---

## R3：_FAMILY_SUBJECT_WORDS 句子级过滤误伤（P1，WorkBuddy 第4轮）

### 问题
改前 `_occupation_candidate_ok`（:121-125）是**整句过滤**：`text` 里出现任一亲属主体词（我爸/我妈…）就 `return False`。
导致「我爸是医生，我是学生」整句被丢——学生身份自述也被连坐丢弃（occ=None）。

### 修复（services/chat_importer.py:121-130）
改为**分句级词判断**：
```python
fam_words = [w for w in _FAMILY_SUBJECT_WORDS if w in text]
if fam_words:
    clauses = [cl for cl in re.split(r"[，。,；;、!！?？\n]+", text) if cl]
    cand_clauses = [cl for cl in clauses if c in cl]
    if cand_clauses and any(any(w in cl for w in fam_words) for cl in cand_clauses):
        return False
```
仅当**候选词所在分句**也含亲属主体词才排除该候选；候选在独立分句（「我是学生」）则保留。

### 复现证据（work_logs/_repro_r3_family.py，before/after 留痕）

| 用例 | 改前 | 改后 |
|---|---|---|
| 「我爸是医生，我是学生」 | `None` ❌ | `学生` ✅ |
| 「我妈在医院上班，我是学生」 | `None` ❌ | `学生` ✅ |
| 「我爸职业是医生」（家人职业） | `None` | `None` ✅（仍排除） |
| 「我在上课的时候不能玩手机」（场景） | `None` | `None` ✅（仍不误报） |
| 「我的专升本是网课」（蛋卷真实） | `学生（专升本在读）` | `学生（专升本在读）` ✅ |

---

## R4：_WX_NICK_TS 误匹配短消息（P2，WorkBuddy 第4轮 #6）

### 问题
`_WX_NICK_TS`（:41，`^昵称\s+(日期\s+)?时间$`）对「好的 12:30」这类**正文末尾带裸时间**的短消息也匹配——把「好的」当昵称、content 丢失（整行被当说话人行）。

### 修复（services/chat_importer.py:565-577，解析分支加守卫）
```python
speaker = nick_ts.group(1).strip()
known_dir = self._classify(speaker, me_set, other_set)
has_date = bool(nick_ts.group(2))   # group2=可选日期前缀
if known_dir or has_date:          # 已知联系人 或 完整日期才认昵称行
    flush(); ...; continue
# 否则落回 content 续行处理
```
仅当「昵称」是已知联系人（`_classify` 命中 me/other）**或**时间带完整日期时才认作「昵称 时间」行；否则像「好的 12:30」落回 content。

### 复现证据（work_logs/_repro_r4_nickts.py，before/after 留痕）

| 用例 | 改前 | 改后 |
|---|---|---|
| 正文行「好的 12:30」 | **NO MESSAGE（content 丢失）** ❌ | sent / content=`好的 12:30` / ts=2026-10-04 ✅ |
| 同昵称行「蛋卷 2026-10-05 00:00:03」 | received/生日快乐/2026-10-05 | 同上 ✅（完整日期，不回归） |
| 三行格式「蛋卷/时间/生日快乐」(R2) | received/生日快乐/2026-10-05 | 同上 ✅ |
| 已知联系人「我 12:30」 | sent/明天见 | 同上 ✅（known_dir，不回归） |

---

## 回归（蛋卷全量重跑 _rerun_persona_full.py）
```
总消息: 11608（红线未动）
occupation: 学生（专升本在读）
birthday: 10月（具体日期未提及）
user_birthday: 10月5号
```
与 R2 后一致，occupation/birthday/user_birthday 均未变。`py_compile` chat_importer.py 通过。

## 产物
- 复现：`work_logs/_repro_r3_family.py`(+before/after)、`work_logs/_repro_r4_nickts.py`(+before/after)
- 本记录：`work_logs/fix_20261103_r3_family_subject.md`

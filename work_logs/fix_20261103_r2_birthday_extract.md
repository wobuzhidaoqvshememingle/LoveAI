# Fix 2026-11-03 R2：生日提取系 5 bug + 第3轮扩展 6 项

所有权范围：`services/chat_importer.py` + 根 `_rerun_persona_full.py` + `persons` 表 schema/回填（`models/database.py` DDL）。
未碰：game_system / dual_track / affection_engine / deception_detector / chat_retention / service_facade。未跑 GUI、未跑全量 pytest。

## 一、备份与 SHA256

| 文件 | 备份路径 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|---|
| services/chat_importer.py | `services/chat_importer.py.bak_20261103_r2_birthday` | `4ACE1B0032DD5469B1EC5924AE0F018C212DCD25D80A1163632BD51BA0A606DA` | `23BCF498CCDF11EAC7AC0C6A0EF04890AEDE37E57AEDED51EC8209A4F7E84EA7` |
| _rerun_persona_full.py | `_rerun_persona_full.py.bak_20261103_r2_rerun` | `F9C894F6FC6FFCAC7025D95567502DF6EEF30398DF5612E562903AEF55869EEB` | `D0DEAA07874AD110092602824C8A9CF361DEE4FA7457D85216CC59EB651865CB` |
| data/loveai.db | `data/loveai.db.bak_20261103_r2_user_birthday` | `79A5FBF78B6438C3E4628D05C674CF039F9732C51F572B744C50B000D201EC04` | `1357A80C7D64EF483396C081094CBF056A3960683DD1317A228529BD56F3BC3D` |
| models/database.py（DDL 加列） | 未单独备份（仅加 1 行 `user_birthday TEXT`） | — | `8E7C12688FA20A3B2A2E27668F317586470063B9D05D8099C483F7BB1C7E2ECA` |

> 备份 SHA256 与改前一致（已校验）：`4ACE1B00…` / `F9C894F6…` / `79A5FBF7…`。

## 二、改动摘要（文件:行号）

### R2-1 user_birthday 落地（P1）
- `models/database.py:26`：建表 DDL 在 `birthday TEXT` 后加 `user_birthday TEXT`（供新库）。
- `services/chat_importer.py:401-414`：`_extract_occupation_birthday` 新增 `user_bd/user_bd_ev`，把 `_extract_birthday_smart` 返回的 `user_birthday` 透出（此前被丢弃），return dict 新增 `user_birthday`/`user_birthday_evidence`。
- `services/chat_importer.py:757-780`：`_run_post_import_persona` 写回段 SELECT 增加 `user_birthday`，非空且原值为空才 UPDATE。
- DB 迁移（`work_logs/_migrate_user_birthday.py`，busy_timeout=10000，短事务）：`ALTER TABLE persons ADD COLUMN user_birthday TEXT` + 回填蛋卷 `user_birthday='10月5号'`。

### R2-2 _rerun_persona_full.py 补 all_messages
- `_rerun_persona_full.py:12`：SELECT 增加 `created_at`（此前缺列导致智能提取拿不到日期）。
- `_rerun_persona_full.py:23-30`：构造 `all_messages`（direction/content/created_at），调用改为 `_extract_occupation_birthday(received_texts, all_messages=all_messages)`；打印并写回 `user_birthday`。

### R2-3 「我X号过生日」月份交叉修正 + 12月回绕
- `services/chat_importer.py:259-270`：day_only 信号，`target_day < 发送日 day` → `inferred_month = month+1`，`>12` 回卷为 1；否则用发送月。不再直接用发送月。

### R2-4 「明天我生日」精确进位
- `services/chat_importer.py:209-220`：改用 `date(year,month,day)+timedelta(days=1)`，正确处理月末/12月→1月回卷；杜绝 `next_day>30→1` 粗判产生的「13月」「31号」无效日期。

### R2-5 「你生日」mention_other 有贡献
- `services/chat_importer.py:244-253`：mention_other 信号 `month` 由 `None` 改为填充发送上下文月份（`day=None`），使其进入 `month_signals` 决策，不再被 `month is None` 过滤成零贡献。

## 三、第3轮扩展 6 项

### 扩1 微信导出 txt 解析（P1）
- `services/chat_importer.py:36-42`：旧 `_TS_RE`（要求行首时间、且 group(2) 取到的是秒）替换为三个正则：`_WX_TS_ONLY`（纯时间行）、`_WX_TS_TAIL`（时间在前昵称在后）、`_WX_NICK_TS`（昵称在前时间在后）。
- `services/chat_importer.py:507-608`：parse_text 行循环重写，引入 `pending_nick` 缓冲，支持三行格式「昵称/时间/内容」；纯时间行完整拼接日期+时间（修复 group 取秒丢时间戳）。
- `services/chat_importer.py:532`：守卫——整行是纯时间戳时跳过冒号分支（否则时间里的 ASCII 冒号被误当「说话人:内容」分隔，把昵称灌进正文）。
- 注：data 下无真实微信 txt 导出样例（chat_exports 是 .jsonl、wechat_decrypted 是 .db），按父任务描述的「昵称/时间/内容分行」格式实现，并用构造样例测试覆盖。

### 扩2 occupation 亲属前缀过滤（P1）
- `services/chat_importer.py:95-99`：新增 `_FAMILY_SUBJECT_WORDS`（我爸/我妈/我老公/我老婆/我对象/我哥/我姐/我弟/我妹/我儿子/我女儿/我爷爷/我奶奶/我家人）。
- `services/chat_importer.py:121-124`：`_occupation_candidate_ok` 在问句判断后无条件扫描亲属词，命中即拒——堵住「我爸职业是医生」含「我」绕过旧 `_OCC_EXCLUDE_WORDS` 门（旧门仅在「我」不在句中时生效）。

### 扩3 「明天我生日」12月回卷（P1，与 R2-4 同一处）
- 同 R2-4，`date+timedelta(days=1)` 一处处理，12/31→1/1 正确。

### 扩4 学生模式误报（P2）
- `services/chat_importer.py:71-76`：`_STUDENT_SELF_PATTERNS` 把裸「我在上课」拆出独立规则并加否定前瞻 `(?![的时间])`——「我在上课的时候/上课的…」是场景描述不判学生；「我在上课」独立短句仍判学生。专升本/我是学生等身份规则不变。

### 扩5 import_file 编码回退（P2）
- `services/chat_importer.py:446-470`：`import_file` 改调新增 `_read_text_auto`——先 utf-8 严格解码，`UnicodeDecodeError` 回退 gb18030，再失败 utf-8+replace 兜底。GBK 微信导出不再乱码。

### 扩6 二进制 repr 垃圾登记（P2，只登记不改）
- 现场：蛋卷 `chat_messages` 中 content 形如 `b'(\xb5/\xfd`…` 的行（精确 `b'\x` 开头命中 600 行；父任务宽口径 1,755 行），`msg_type` 为 `8594229559345`/`25769803825`/`47`/`3` 等微信 protobuf 大整数。
- 定位：写入方是微信解密库导入路径 `app/service_facade.py:4012-4024` 批量 INSERT（以及 `scripts/danjuan_incremental_import.py`），上游对 protobuf blob 做了 `str(bytes)`。**不是 `chat_importer.py`**（它只写 `msg_type="text"`）。
- 处置：service_facade 属他组冻结边界，未改；现有行**一律未删未改**，蛋卷全量 11,608 条红线保持（已核验 COUNT=11608）。仅登记数量与样例。

## 四、TDD 复现 / 验证证据

复现脚本：`work_logs/_repro_r2_birthday.py`（改前 `_repro_before.txt`，改后 `_repro_after.txt`）。

| 用例 | 改前 | 改后 |
|---|---|---|
| A. 9/28 收到「我15号过生日」 | `9月15号（推断）` ❌ | `10月15号（推断）` ✅ |
| B. 12/31 收到「明天我生日」 | `13月1号`（非法日期）❌ | `1月1号` ✅ |
| C. 只有「你生日」信号 | `None`（决策空）❌ | `10月（具体日期未提及）` ✅ |
| E. 微信三行格式解析 | 合并成 1 条、时间戳=now ❌ | 2 条：received/`生日快乐`/2026-10-05、sent/`明天我生日`/2026-10-04 ✅ |
| E2. 旧冒号格式回归 | — | 仍正常解析（count=1, sent）✅ |
| F. 「我爸职业是医生」 | `医生`（家人职业误植）❌ | `None` ✅ |
| G. 「我在上课的时候不能玩手机」 | `学生`（场景误报）❌ | `None` ✅ |
| H. 蛋卷真实信号回归 | birthday=`10月（具体日期未提及）`、user_birthday=`10月5号` | 同上，未回归 ✅ |

### 全量重跑（`_rerun_persona_full.py`，输出 `_rerun_after.txt`）
```
occupation: 学生（专升本在读）
occupation_evidence: 我的专升本是网课
birthday: 10月（具体日期未提及）
birthday_evidence: [2026-10-07 21:15:14] 蛋卷说: 我这个月生日
user_birthday: 10月5号
user_birthday_evidence: [2026-10-05 00:00:03] 蛋卷说: 生日快乐
```
DB persons（0d3d74cd 蛋卷）：
`occupation='学生（专升本在读）', birthday='10月（具体日期未提及）', user_birthday='10月5号'` —— JSON 与 DB 一致，birthday 非 null。

### 其他核验
- `py_compile` chat_importer.py / _rerun_persona_full.py / models/database.py：通过。
- GBK 文件 `_read_text_auto` 回退：读回 `蛋卷: 你好\n我: 在干嘛` 无乱码。
- `chat_messages` 蛋卷 COUNT = 11,608（红线守住，扩6 未删行）。
- `persona_extraction_full.json` 的 `occupation_birthday` 现含 6 键（含 user_birthday）。

## 五、产物/脚本清单
- 复现：`work_logs/_repro_r2_birthday.py`、`_repro_before.txt`、`_repro_after.txt`
- 迁移：`work_logs/_migrate_user_birthday.py`
- 终验：`work_logs/_verify_final.py`、`_rerun_after.txt`
- 本修复记录：`work_logs/fix_20261103_r2_birthday_extract.md`

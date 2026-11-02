# Fix 2026-11-03 r1：接通 LoveAI GUI「从文本文件导入」通道

## 目标
让 `settings_dialog.py` 的「从文本文件导入」真正调用 `ChatImporter.import_file`，
走完「解析文本 → 入库 chat_messages → 自动画像提取（occupation/birthday 写回 persons）」链路，
并弹结果框告知导入条数与画像提取情况。

## 改动文件
仅改 1 个文件：`F:\LoveAI_Portable\LoveAI-v2\app\widgets\settings_dialog.py`
（`services\chat_importer.py` 未改，公开方法 `import_text/import_json/import_csv/import_file` 已满足对接需求）。

### 改前 SHA256
- settings_dialog.py：`3799EE4980A783D35B765DEB3A023E074235B7D172E5966C7F56029883217C78`

### 改后 SHA256
- settings_dialog.py：`530F3D4C63CD0152A68208F323CDDF0517DD19440735A46C6883459D950820A3`

### 备份（.bak 绝对路径）
- `F:\LoveAI_Portable\LoveAI-v2\app\widgets\settings_dialog.py.bak_20261103_r1_import`
  备份 SHA256 = `3799EE4980A783D35B765DEB3A023E074235B7D172E5966C7F56029883217C78`（与改前一致，校验通过）
- chat_importer.py 未改动，SHA256 仅记录参考：`747C9A053C7B89E4F0EB509F5ADA588C873D691D761DA2ED46B3AB2A6136CCB0`

## 改动 diff 摘要

### 1) import 行（:12）
`QButtonGroup,` → `QButtonGroup, QInputDialog,`
（新增 QInputDialog 用于无激活对象时选择/新建导入目标对象）

### 2) `_import_from_file`（:888–:961）— 原「数行统计弹框桩」替换为真实导入
- 保留原 UI 入口：`QFileDialog.getOpenFileName` 选 .txt/.csv/.json。
- 取 `self._facade._db`；空则弹框。
- 确定目标对象：
  - 有激活对象（`_get_active_person_id`）→ 直接用，并查 nickname。
  - 无激活对象 → `QInputDialog.getItem` 列出已有对象供选，或选「＋新建对象」后再 `getText` 输昵称、生成 `person_<uuid12>`。
- 后台线程（沿用本文件既有的 `threading.Thread` + `QTimer.singleShot(0, ...)` 回主线程模式）：
  - `from services.chat_importer import ChatImporter`
  - `ChatImporter(db).import_file(path, person_id, person_nickname)`
  - 成功 → `_on_text_import_done`；异常 → `_on_text_import_error`。

### 3) 新增 `_on_text_import_done`（:963–:1000）
- 从 result 取 `inserted/me/other/skipped` 与 `persona_extraction.occupation_birthday / occupation_written / birthday_written`。
- 弹 `QMessageBox.information`：对象、文件、入库条数（我发/对方/重复跳过）、职业与生日写回情况（已写入 / 档案已有未覆盖 / 未提取到）。

### 4) 新增 `_on_text_import_error`（:1002–:1008）
- 独立错误框，不复用 `_on_import_error`（后者文案是「请检查微信是否已打开」，对文本导入场景误导）。
- 提示文件格式：每行一条，形如 `我: xxx` / `对方: xxx`。

### 未触碰
- `application.py`、`wechat_*.py`、`knowledge\`、`services\boost_glide_planner.py`（冻结区）。
- 未改任何 UI 布局/样式；仅新增 1 个 import 名、替换 1 个方法体、新增 2 个回调方法。

## 验证证据（副本 DB，不污染主库）

### py_compile
```
py_compile settings_dialog.py: OK
py_compile chat_importer.py: OK
```

### 验证方法
1. 复制 `data\loveai.db` → `data\_verify_r1_import.db`（主库 -wal 为 0 字节，无未提交数据）。
2. 直接 `Database(VERIFY_DB)` 实例化（不走单例，确保不连主库）。
3. 样例文本 `_verify_r1_import_sample.txt`（7 行，格式 `YYYY-MM-DD HH:MM 说话人: 内容`）：
   ```
   2024-10-01 10:00 我: 今天忙不忙？
   2024-10-01 10:01 对方: 还行吧，刚开完会
   2024-10-01 10:02 我: 你是做什么工作的呀？
   2024-10-01 10:03 对方: 我是做程序员的，天天加班
   2024-10-01 10:04 我: 哇，那你生日什么时候？
   2024-10-01 10:05 对方: 我生日是10月5号，每年都吃蛋糕
   2024-10-01 10:06 我: 提前祝你生日快乐呀
   ```
4. 调 `ChatImporter(db).import_file(sample, "verify_r1_person", "验证对象")`。

### 导入前后计数（person_id=verify_r1_person）
- 导入前 chat_messages 行数：**0**
- `import_file` 返回：`parsed=7, inserted=7, me=4, other=3, skipped=0`
- 导入后 chat_messages 行数：**7**（4 sent / 3 received，方向与时间戳均正确解析）

### persons 字段自动写回
```
{"id": "verify_r1_person", "nickname": "验证对象",
 "occupation": "程序员", "birthday": "10月5号", "is_active": 0}
```
- occupation 证据句：`我是做程序员的，天天加班`
- birthday 证据句：`我生日是10月5号，每年都吃蛋糕`
- `occupation_written=程序员`、`birthday_written=10月5号`
- `six_layer_error=None`、`family_error=None`、`update_persons_error=None`
- `data\persons\verify_r1_person\persona_extraction.json` 正常写出

### 主库无污染确认
- 验证副本 `data\_verify_r1_import.db*` 已删除。
- 测试画像目录 `data\persons\verify_r1_person\` 已删除。
- 临时样例/脚本已删除。
- 直接查主库 `SELECT id FROM persons WHERE id='verify_r1_person'` → **None**（主库未被写入测试数据）。

## 交付
- 改后文件：`F:\LoveAI_Portable\LoveAI-v2\app\widgets\settings_dialog.py`
- 备份：`F:\LoveAI_Portable\LoveAI-v2\app\widgets\settings_dialog.py.bak_20261103_r1_import`
- 本日志：`F:\LoveAI_Portable\LoveAI-v2\work_logs\fix_20261103_r1_gui_import.md`

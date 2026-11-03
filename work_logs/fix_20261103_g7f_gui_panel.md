# R7-G7f-GUI-PANEL：v4 好感度定性面板（2026-11-03）

## 结论
人物档案页新增「v4 定性报告」面板，数据源为 facade `get_affection_v4_report()` 读 `affection_v4_report` 最新行。截图可见：依恋类型 unknown · 趋势 **升温 ↑**（橙色）· 严重度/优先级 · 正信号 Top3 · 负信号 Top3 · 一句话总结。当前值为 hardcode_only 模式真实落库内容（LLM judge 通道 rate-limit/上下文溢出，定性字段未产出，面板忠实展示而非编造）。

## 1. 新增展示组件（main_window.py，人物档案页右侧栏）
- `:943-948` 新增标题 `v4 定性报告` + `self._v4_report_label = QLabel("暂无报告")`（wordwrap，深色底透明）。
- `:2160` `_apply_v4_data()` 刷完双值后调 `self._apply_v4_report_panel(person_id)`。
- `:2166-2215` `_apply_v4_report_panel()`：经 `self._facade.get_affection_v4_report(person_id)` 读最新行，富文本渲染：
  - 依恋类型（attachment_type）
  - 趋势箭头：rising→**升温 ↑** 橙(#ff9f43) / stable→平稳→ 灰 / falling→降温↓ 蓝
  - 正信号 Top3 / 负信号 Top3（dict/str 兼容，空显"· 无"）
  - 严重度 seriousness / 优先级 priority / 一句话 one_line_summary / computed_at · mode 小字
  - 无数据 fail-soft：显示"暂无报告"。

## 2. 数据源（service_facade.py）
- `:1309` `get_affection_v4_report(person_id)`：`SELECT ... FROM affection_v4_report WHERE person_id=:pid ORDER BY id DESC LIMIT 1`，解析 top_positive_json/top_negative_json/protection_risks_json，fail-soft 全降级（异常也返回 data=None，不崩界面）。
- `:1280` `get_affection_v4()` 内 analyze() 后顺手 `v4.persist_report(person_id, res, {})`：此前 persist_report 只被一次性脚本调过，表不会随运行更新；现在每次 analyze 落最新快照（60s TTL 缓存防重复写），面板数据持续新鲜。验证：表内已有 id=1（recalc 05:58）+ id=2（本轮 GUI 运行 14:07 自动落库）。

## 3. 截图证据
`work_logs\gui_verify_20261103_g7f_panel.png`（最大化人物档案页）：
- 好感度 v4 卡：基准 心理 39.24·行为 100.00 / 近500 心理 55.15·行为 80.60 / 趋势 rising·模式 hardcode_only。
- v4 定性报告卡：依恋类型 unknown · 趋势 **升温 ↑**（橙）· 严重度 unknown · 优先级 unknown · 正信号 Top3：·无 · 负信号 Top3：·无 · 一句话：hardcode_only 模式（prompt缺失或LLM不可用，基于硬编码指标粗算）。
- 说明：信号为空/unknown 是 hardcode_only 的真实状态（LLM judge 当前不可用：openrouter 429、ollama 12k tokens 超 8k 上下文），面板如实展示；LLM 通道恢复后落库新行即自动变真。

## 4. 备份与 SHA256
| 文件 | 备份 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|---|
| app/service_facade.py | .bak_20261103_g7f_gui_panel | 327ADB04318416D785F0C67748C7C62C942EA5BAE1593DEAFD9B28292259A99D | 52CF720D5B5943CC338B6B62213037953C3764383B91501B24C0CCE740CB3FE5 |
| app/widgets/main_window.py | .bak_20261103_g7f_gui_panel | D95A16539AA1ECBB30AC841615C43C04833B3A00788AE8D8FA28223362B7EE36 | 1E95581E4C55FC86D35C34CB0F5E115A135201E5F75C3AEC5A5B8C906F55510E |

备份与改前哈希一致后才改；py_compile 通过。冻结区零改动。

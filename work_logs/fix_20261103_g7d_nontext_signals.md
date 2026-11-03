# R7-G7d：非文本消息作为独立信号维度（一条不许删）落地记录

- 日期：2026-11-03
- 用户原话："图片、表情包、语音这些都是真有用的东西，你说算不准那是你没加入这些维度"
- 本轮：把图片/语音/表情/红包/转账/系统消息从"分母稀释项"改为"独立有效信号维度"
- 约束遵守：未碰 v4 文件（只读核查）；生产库 current_affection 不动；蛋卷 11,608 全量保留；18 维键集合 / WEIGHT_SUM / get_total 公式未动

---

## 1. 改动文件与 SHA256

| 文件 | 改前 SHA256 | 改后 SHA256 | 备份 |
|---|---|---|---|
| `services/affection_engine.py` | `BA89D2BA9F8DE0FDE2AC48CBF778782B8FAD0D7B5E99D95AA7A44055122AB459` | `5D40ED6B97B0FA6A75515EFA03E7F45583AE04C02F6247C3AE45895F52914F79` | `.bak_20261103_g7d` |
| `tests/test_affection_r7_philosophy.py` | （+4 用例） | — | — |

---

## 2. 核查结论：v3 是否稀释

**是，v3 确实稀释**（`_b_signals`，改前）：
- 文本派生比率（B1 探索提问率 / B2 接话率 / B4 自我披露 / B5 垃圾桶 / B10 无实质 / B13 升温）分母 `n = len(recv)` = **全部 received（含图片/表情/语音二进制 content）**。
- 后果 1：图片/表情/语音无中文关键词 → 分母被撑大，文本比率被稀释。
- 后果 2：图片 content 是二进制串（如 `b'(\xb5/\xfd...'` 常 >15 字），被 `len(content)>15` **误计为"认真接话"（substantive_rate 虚高）**。

**微信 msg_type 实测分布（蛋卷 received）**：1=文本 3680；3=图片 157；34=语音 65；43=视频 8；47=表情 91；10000=系统 87；49系大包码=link/红包/转账等（本轮回落 other，子分类映射表留后续）。

---

## 3. 按类型加权方式（改动）

### 3.1 新增 `_r7d_classify_type(msg_type, content)`
微信 msg_type → 语义类型（同时兼容 `"1"` / `"text"` / 空 = 文本）：
`text / image(3) / voice(34) / video(43) / emoji(47) / location(48) / call(50) / system(10000) / link(49系) / other`。

### 3.2 分母去稀释
- 文本派生比率（B1/B2/B4/B5/B6/B9/B10/B13）分母改用 **`n = len(recv_text)`（纯文本 received）**，非文本不再稀释、图片二进制串不再误判接话。
- 跨类型指标（B11 夜间粘人）分母保留全量 `n_all = len(recv)`。

### 3.3 非文本作为独立信号（扩展键 r7d_*，落 scores_json，**不喂 get_total**，沿用 r7* 惯例）
| 键 | 含义 |
|---|---|
| r7d_image_recv / r7d_voice_recv / r7d_video_recv / r7d_emoji_recv | 她发来的图片/语音/视频/表情数 |
| r7d_link_recv / r7d_system_recv | 链接分享 / 系统消息数 |
| r7d_nontext_recv / r7d_text_recv | 非文本 / 文本 received 总数 |
| r7d_imagevoice_ratio | (图片+语音)/全量 received |
| r7d_emoji_freq | 表情/全量 received |

### 3.4 非文本亲密投入加权（走既有 offsets，有界小幅）
- `intimacy += min(2.0, (emoji+image+voice)/120)`
- `chat_resonance += min(1.5, (image+voice)/180)`
正向/中性语义：她主动给你发表情/图片/语音 = 投入，不再当垃圾。

---

## 4. v4 只读核查结论（交接 v4 会话，未碰文件）

`services/affection_engine_v4.py` `compute_hardcoded_metrics` **已先行一步**：
- 已有独立 `emoji_freq`（每条平均 emoji 数）、`image_voice_ratio`、`talk_share = n_their/total`、`instant_reply_ratio`。
- 非文本按 msg_type 分类计数，**未发现 v3 那种"图片二进制串 >15 字误判接话"的稀释**。
- 结论：v4 在此维度已合格；v3 本轮对齐到同等处理。`talk_share` 用全量分母（发言占比语义合理，非稀释）。无需 v4 侧改动，登记备查。

---

## 5. 副本库验证输出

副本 `_scratch\_r7g7_copy.db`（= 生产 recalc 后快照），真实 recalc：
```
副本库改前总分 = 67.8
改码后 recalc total_score = 67.9   stage = 6
  r7b_quadrant        = short_term
  r7d_text_recv       = 3680
  r7d_image_recv      = 157
  r7d_voice_recv      = 65
  r7d_emoji_recv      = 91
  r7d_video_recv      = 8
  r7d_system_recv     = 87
  r7d_nontext_recv    = 510
  r7d_imagevoice_ratio= 0.05
  r7d_emoji_freq      = 0.02
```
- **蛋卷 67.8 → 67.9（Δ+0.1）**，在 67.8±2 内，无暴涨暴跌。
- 1,755 条非文本消息全量保留（不删一条），蛋卷 11,608 基线不动。

---

## 6. 单测

- affection 全套：**83 passed, 0 failed**（3.9s）
- G7d 新增 4 用例：
  - `test_classify_type`（msg_type 分类）
  - `test_nontext_counted_as_signals`（图片/表情计入 r7d_*）
  - `test_image_binary_not_counted_as_substantive`（图片二进制串不再误判接话）
  - `test_18_dim_keys_unchanged_g7d`（18 维键集合 / WEIGHT_SUM 不受影响）

---

## 7. 生产库处置

- 本轮**未动生产库 current_affection**（保持 67.8）。
- 49 系大包码（红包/转账/链接）目前回落 `other`，r7d_link_recv=0；后续补微信 type-code 映射表可细分（不影响当前分数）。
- 待用户拍板是否对生产库再跑 recalc。

**交付：v3 稀释已修（文本分母去稀释 + 非文本 r7d_* 独立信号）+ 蛋卷 67.9（±0.1）+ 单测 83 绿 + v4 只读核查登记 + 备份/SHA256 齐备。**

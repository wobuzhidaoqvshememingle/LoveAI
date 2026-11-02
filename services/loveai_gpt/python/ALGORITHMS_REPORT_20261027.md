# LoveAI Python 算法层落库清单报告

> 日期：2026-10-27
> 子代理：B（Python 算法层）
> 目标：从 749 个恋爱竞品深挖文档中提炼 5 类信号检测/生成算法，写成独立可 import 的 .py 模块。
> 红线复核：
> - weights_c_v4.bin SHA1 = `4EA9E82CD2823EA193AF327D0C8F49959FE5BB09` ✅ 未动
> - `knowledge\` 目录 LastWriteTime = 2026/10/17 ✅ 未碰
> - 只在 `services/loveai_gpt/python/` 下新增 5 个 .py，未修改任何现有 .py

---

## 一、新增文件清单

| # | 文件 | 大小 | 一句话职责 |
|---|------|------|-----------|
| 1 | `ioi_iod_detector.py` | 7756 B | IOI/IOD 兴趣信号检测（情圣体系） |
| 2 | `four_color_signal_density.py` | 6286 B | 绿/黄/红/朋友区四色信号密度（simp） |
| 3 | `no_contact_timer.py` | 6617 B | 断联计时器 + 90 天四阶段（After Us / Echo） |
| 4 | `draft_killer.py` | 6758 B | 草稿破坏法去 AI 味（WingAI） |
| 5 | `reply_quality_scorer.py` | 7314 B | 话术五维质量评分（现有 batch_generate_select 扩展） |

全部通过 `python -m py_compile`，且每个文件末尾 `if __name__ == "__main__":` 自测实跑通过。

---

## 二、各模块输入输出签名

### 1. ioi_iod_detector.py

```python
def detect_signals(history: list[dict]) -> IOIReport
# history: [{"speaker":"me"|"other", "text":str, "ts":float|None}, ...]
# 返回 IOIReport:
#   .ioi_score    float 0-1
#   .iod_score    float 0-1
#   .label        "ioi" / "iod" / "neutral"
#   .signals      list[Signal(label, reason, weight)]
#   .avg_latency_s  平均回复延迟秒
#   .avg_len_ratio  对方回复长度/我方发言长度（沟通不对称）
```

**测试实跑输出**：
- 高兴趣对话（5s 秒回+长句+提问）→ label=ioi, ioi=0.722
- 冷淡对话（"哦"/"呵呵"+1h+延迟）→ label=iod, iod=0.769
- 中性寒暄 → label=neutral

**来源依据**：
- `docs/竞品借鉴深挖_代码级_20261027.md` P0-3 评分公式
- `docs/_dig4parts/part01_中文军师.md` #1 情圣 qingsheng-skill
- `docs/_dig4parts/part02_Rizz僚机.md` Interessent Test（信号检测理论）

---

### 2. four_color_signal_density.py

```python
def color_one_message(text: str) -> str   # "green"/"yellow"/"red"/"friendzone"/"neutral"
def density(messages: list[str]) -> ColorDensity
# messages: 对方消息列表
# 返回 ColorDensity:
#   .green/.yellow/.red/.friendzone  各密度 0-1
#   .dominant   主导色（朋友区一旦出现即硬锁定）
#   .ratio      四色占比
#   .hits       每色命中的具体词
```

**测试实跑输出**：
- 4 条主动/邀约消息 → green=1.0, dominant=green
- 5 条"哦/嗯/呵呵/忙/随便" → red=1.0, dominant=red
- "你是个好人"+"我在追一个男生" → friendzone=0.5, dominant=friendzone（硬锁定）
- "好的/谢谢/不错" → yellow=1.0, dominant=yellow

**来源依据**：
- `docs/_dig4parts/part01_中文军师.md` #5 simp / Love Strategist (BeamusWayne)
- 四色定义：绿=主动开启/延长/邀约/撒娇；黄=礼貌回应/偶尔主动；红=短句/转移话题/已读不回；朋友区="你是个好人"/聊别的异性

---

### 3. no_contact_timer.py

```python
def evaluate(last_contact: str, today: str|None = None) -> NCReport
# last_contact: "YYYY-MM-DD"
# 返回 NCReport:
#   .days              断联天数
#   .stage_name        阶段名（冷静期/恢复期/重建期/复盘期/已完成）
#   .stage_days_left   本阶段剩余天数
#   .milestone         今日里程碑（如"第14天情绪反弹高峰"）
#   .next_action       下一步建议
#   .urge_cooldown_min 想联系时的冷静时长建议
```

**测试实跑输出**：
- 断联 3 天 → 冷静期，建议"禁止主动联系，想发先写不发送草稿等 20 分钟"
- 断联 14 天 → 触发"第14天情绪反弹高峰（Echo 预期）"里程碑
- 断联 45 天 → 恢复期，"对方若主动联系延迟 2h 回，回复长度不超对方 80%"
- 断联 70 天 → 重建期，"准备复联测试：发一条低压力中性消息"
- 断联 95 天 → 已完成 90 天周期

**来源依据**：
- `docs/_dig4parts/part05_失恋恢复.md` #11 After Us（计时器+里程碑+破功不清零）
- #12 Echo：90 天四阶段（1-30 stabilize / 31-60 routines / 61-80 identity / 81-90 reappraisal）
- #4 NoContact App：Gottman/CBT/依恋每日练习
- #7 noexes：urge surfing 冲动冲浪；#1 ExBack：草稿不发送 20-30 分钟延迟

---

### 4. draft_killer.py

```python
def detect_ai_tells(text: str) -> list[str]   # AI 特征命中列表
def ruin_it(text: str, seed: int|None = None) -> str  # 破坏后人味文本
```

**测试实跑输出**：
- 原 AI 草稿（"非常感谢…我完全理解你的感受…希望能够…期待你的回复"）
  → 破坏后："嗯挺感谢你今天分享这么多。我觉得吧我们可以找一个时间，说到这个进行更深入的交流…说出来有点丢人"
- 三排比长句 → 砍半句加省略号+小自嘲
- 短文本基本保留，仅加口头禅

**破坏器手段（中文版）**：
1. 书面词→口语词（非常→挺/然而→不过/此外→对了/我认为→我觉得吧）
2. 删除 AI 套话（"我完全理解你的感受"/"这真的很不容易"）
3. 长句砍短（>25 字随机在中间标点处截断）
4. 加口头禅（哈哈/好吧/其实/怎么说呢）
5. 30% 概率加小自嘲（"说出来有点丢人"/"我这脑子"）

**来源依据**：
- `docs/_dig4parts/part02_Rizz僚机.md` #27 WingAI 草稿-破坏法（Draft-Then-Ruin-It）
- 理论：Aronson 出丑效应（pratfall effect）；语域错位 register mismatch

---

### 5. reply_quality_scorer.py

```python
def score_reply(her_text: str, candidate: str) -> ScoreReport
# 返回 ScoreReport:
#   .relevance       与上下文相关性 0-1
#   .emotion_match   情绪匹配度 0-1
#   .push_pull       推拉平衡 0-1
#   .progression     推进度 0-1
#   .replyability    可回复性 0-1
#   .total           五维平均 0-1
#   .advice          list[str] 具体改进建议
```

**测试实跑输出**：
- 好回复（"我靠也太惨了，吃饭了吗？周末带你去吃那家日料"）→ total=0.74
- 跪舔回复（"你别生气都是我的错…"）→ total=0.58, push_pull=0.2
- 冷漠"哦" → total=0.48, 触发 4 条改进建议
- 断言：好 > 跪舔 > 冷漠 ✅

**五维依据**：
1. relevance — 字符共享率（粗粒度，可后续换 embedding）
2. emotion_match — POS/NEG 词典情绪对齐（她 neg 你 pos 扣分）
3. push_pull — 跪舔词表 -0.5 / 冷漠词表 -0.4
4. progression — 邀约/未来词命中（周末/一起/吃饭/电影）
5. replyability — 句尾提问/留钩子得分

**来源依据**：
- 现有 `python/batch_generate_select.py`（长度 30-100 / 情感词命中 / 禁忌词扣分）
- `LoveAI-统一实施总纲-v3.0.md` 六维对比+不回风险+3 候选归一化权重
- `_dig4parts/part02_Rizz僚机.md` #25 五阶段推进判据
- `_dig4parts/part01_中文军师.md` #5 注意/感受/希望三层话术结构

---

## 三、主系统接入方式示例

```python
from ioi_iod_detector import detect_signals
from four_color_signal_density import density
from no_contact_timer import evaluate as nc_evaluate
from draft_killer import ruin_it
from reply_quality_scorer import score_reply

# 1. 分析对方兴趣
report = detect_signals(chat_history)
if report.label == "iod":
    # 降低投入，别追

# 2. 四色信号密度
d = density([m["text"] for m in other_msgs])
if d.dominant == "friendzone":
    # 切朋友区突围策略

# 3. 断联阶段
nc = nc_evaluate("2026-10-24")
print(nc.stage_name, nc.next_action)

# 4. 生成回复后去 AI 味
raw = llm.generate(prompt)
human = ruin_it(raw)

# 5. 选最优候选
best = max(candidates, key=lambda c: score_reply(her_text, c).total)
```

---

## 四、未做/边界声明

- 所有打分都是**规则/词典可复现**，未调 LLM（遵循 DSM 工程纪律：敢下结论的分不让 LLM 打）。
- 相关性维度用字符集合粗匹配，未来可换 embedding，但当前零依赖可跑。
- 词典是初版，上线后应从真实微信语料里迭代扩词。
- 未修改任何现有 .py，未碰 weights_c_v4.bin，未碰 knowledge\。

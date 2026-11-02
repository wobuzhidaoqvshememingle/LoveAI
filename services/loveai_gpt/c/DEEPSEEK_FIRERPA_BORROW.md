# 深度借鉴：DeepSeek Bot + FIRERPA

> 生成时间：2026-10-25
> 来源：dsbot.app 多角色分工 + FIRERPA 安卓自动化布局树

---

## 一、DeepSeek Bot（dsbot.app）借鉴

### 核心思路
一个 Bot 不是单线程跑，而是**多角色分工**——分析、生成、检查分开，共享一套能力池。

### 功能借鉴清单

| # | dsbot 功能 | 怎么做的 | LoveAI 怎么用 | 优先级 | 落地文件 |
|---|---|---|---|---|---|
| 1 | **多角色分工**（一个分析对方、一个生成回复、一个检查风险） | 三个独立 agent 各管一摊 | LoveAI 三角色：分析模块（implied_meaning）→ 生成模块（reply_pipeline）→ 风控模块（counter） | ✅ 已有雏形 | `c/rules/implied_meaning.c` + `c/reply_pipeline.c` + `c/counter/counter.c` |
| 2 | **定时任务每天自动跑** | cron 触发 bot 跑 | LoveAI 每天自动复盘昨天的对话，更新贝叶斯概率 | **P0** | `python/daily_review.py`（新建） |
| 3 | **共享能力池**（一次加规则，所有模块都能用） | 全局 tool registry | LoveAI 写个 `c/registry.c`，所有规则/工具注册到这里，三角色共享调用 | **P0** | `c/registry.c`（新建） |
| 4 | **权限控制**（每个模块能做什么不能做什么） | role-based ACL | 分析模块只读，生成模块只读+写回复，风控模块能熔断 | **P1** | `c/registry.c` 扩展加权限字段 |
| 5 | **可视化谁在做什么** | dashboard 显示每个 agent 当前任务 | LoveAI 桌宠上显示当前在分析/在生成/在检查 | P2 | 桌宠状态栏扩展 |
| 6 | **Bot 间互相调用** | A bot 可以调 B bot | LoveAI 分析模块发现问题自动调风控模块介入 | **P1** | `c/registry.c` 加 call 接口 |

### 三角色分工详细映射

```
[对方发消息进来]
    ↓
角色1：分析官（Analyst）
    - implied_meaning.c：读懂对方话里话外
    - bayesian_state.c：更新"她喜欢我"概率
    - fsm.c：判断当前关系阶段
    - 输出：结构化情报 {意图/概率/状态}
    ↓
角色2：生成官（Generator）
    - reply_pipeline.c：3 候选
    - ev_rank.c：期望值排序
    - detour.c / global_optimum.c：选最优路径
    - 输出：3 条候选回复
    ↓
角色3：风控官（Guardian）
    - counter.c：检查有没有冒犯风险
    - risk_control.c：止损线检查
    - fail-closed：不确定就拒发
    - 输出：批准 / 打回重写 / 熔断
    ↓
[批准 → 发送；打回 → 回角色2重写]
```

### 落地文件（新建）
- `c/registry.c` — 全局工具注册中心（三角色共享）
- `python/daily_review.py` — 每天自动复盘（cron）

---

## 二、FIRERPA 安卓自动化借鉴

### 核心思路
不只 OCR，要拿**布局树（UI 结构）**——比 OCR 准得多。层层兜底：树 → OCR → 图像匹配。

### 功能借鉴清单

| # | FIRERPA 功能 | 怎么做的 | LoveAI 怎么用 | 优先级 | 落地文件 |
|---|---|---|---|---|---|
| 1 | **布局树获取**（不只 OCR，拿 UI 结构） | 安卓 Accessibility 树 | Windows 上对应：UI Automation API（UIAutomationCore.dll）拿控件树 | **P0** | `python/ui_tree.py`（新建） |
| 2 | **观察→决策→操作→再观察循环** | RPA 主循环 | LoveAI 已有 safe_operation.py 雏形，扩展完整循环 | ✅ 已有 | `python/safe_operation.py` |
| 3 | **层层兜底**（树拿不到→OCR→图像匹配） | 三级 fallback | LoveAI 三级：UI Automation 树 → OCR → 像素模板匹配 | **P0** | `python/screen_read.py` 统一调度 |
| 4 | **远程桌面浏览器就能控** | Web 前端 | LoveAI P2：以后做网页版控制台 | P2 | 暂缓 |
| 5 | **MCP——AI 直接操作** | 工具调用，不写死脚本 | LoveAI L1 小模型调工具：read_tree / click / type | **P1** | `c/router/tool_router.c` |
| 6 | **不用写死脚本** | AI 决策路径 | LoveAI 不用预录操作路径，AI 看树自己决定点哪 | **P1** | `c/router/tool_router.c` |

### 关键修正（用户红线）

**读**：三级 fallback（UI 树 → OCR → 图像匹配），**只读不写**。
**写**：**模拟人工操作**（一个字一个字敲、鼠标曲线移动），**绝不直接 SetWindowText / PostMessage**。

原因：微信能检测到 API 直接操作（SetWindowText/PostMessage 发消息 = 自动化特征），会封号。
远程桌面模拟真人操作 = 安全。

### 三级 fallback 详细设计（FIRERPA 核心值钱点，只读）

```
[要读微信聊天内容]
    ↓
第1级（最快最准）：UI Automation 树
    - 调 UIAutomationCore.dll
    - 直接拿到控件 {text, rect, type}
    - 只读，不操作
    - 失败原因：控件是自绘的（微信就是）→ 下一级
    ↓
第2级（中等）：OCR
    - PrintWindow 抓帧 → image_b_channel.py → OCR
    - 拿到文字 + 坐标
    - 失败原因：字体太小/模糊 → 下一级
    ↓
第3级（兜底）：图像匹配
    - 预存红点/按钮模板 → cv2.matchTemplate
    - 找按钮位置（只读位置，不点击）
    - 失败：报错给 AI 让它决策下一步
```

### 发消息方案（写 = 模拟人工，不用 API）

```
[要发一条消息]
    ↓
1. 找到输入框位置（用 UI 树或图像匹配，只读）
2. 鼠标曲线移动到输入框中心（pyautogui.moveTo，带贝塞尔曲线）
3. 点击输入框（pyautogui.click，随机抖动 ±2px）
4. 一个字一个字敲（pyautogui.typewrite，每字间隔 100-300ms 随机）
5. 鼠标曲线移动到发送按钮
6. 点击发送
7. 截图确认消息发出去了（safe_operation）
```

**硬约束（防封号）**：
- ❌ 禁止 SetWindowText / SendMessage / PostMessage 发消息（**当前主方案禁用**）
- ❌ 禁止直线鼠标移动（贝塞尔曲线）
- ❌ 禁止打字间隔固定（100-300ms 随机）
- ✅ 允许用 UI Automation / OCR / 图像匹配**只读**
- ✅ 允许 pyautogui 模拟真人键鼠

### 备选方案（P2，以后万一需要）

**当前主方案禁用的 API 直接操作，留作备选**：
- SetWindowText / PostMessage / SendMessage 直接写控件
- 优点：快、稳、不依赖键鼠焦点
- 缺点：有封号风险
- **什么时候启用**：测试阶段快速原型 / 微信行为检测规则变了 / 离线环境不涉及真微信号
- **当前状态**：不做，记下来备用

### 落地文件（新建）
- `python/ui_tree.py` — UIAutomation 拿标准控件（输入框/发送按钮）
- `python/screen_read.py` — 三级 fallback 统一调度

---

## 三、优先级总表

### P0（现在做）
1. `c/registry.c` — 全局工具注册中心（三角色共享）
2. `python/ui_tree.py` — UIAutomation 拿标准控件
3. `python/screen_read.py` — 三级 fallback 调度（树→OCR→模板）
4. `python/daily_review.py` — 每天自动复盘

### P1（本周做）
5. `c/router/tool_router.c` — L1 小模型调工具（MCP 思路）
6. 权限控制写进 registry.c
7. 三角色互调（分析→风控自动介入）

### P2（以后做）
8. 桌宠可视化面板（谁在做什么）
9. 网页远控控制台
10. 安卓控制

---

## 四、对现有代码的改动

| 现有文件 | 改什么 |
|---|---|
| `python/wechat_ocr_reader.py` | 加前置：先查 ui_tree.py 拿输入框，拿不到再 OCR |
| `python/safe_operation.py` | 扩展成完整观察-决策-操作-再观察循环 |
| `python/image_b_channel.py` | 保留作 OCR 通道（第2级） |
| `c/counter/counter.c` | 加进 registry 注册，被三角色共享调用 |
| `c/rules/implied_meaning.c` | 加进 registry |
| `c/reply_pipeline.c` | 加进 registry |

---

## 五、一句话总结

**dsbot 借鉴 = 三角色分工（分析/生成/风控）+ 全局 registry 共享能力 + 每天自动复盘 + 权限控制**。
**FIRERPA 借鉴 = 三级 fallback（UI 树 → OCR → 图像匹配）+ 观察-决策-操作-再观察循环 + AI 直接操作不写死脚本**。
**最大落地价值**：UI Automation 只读拿屏幕信息比 OCR 准；但发消息必须模拟真人键鼠（贝塞尔曲线+随机间隔），绝不直接 API 写控件——防封号。

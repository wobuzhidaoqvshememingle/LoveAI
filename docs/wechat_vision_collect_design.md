# 纯视觉微信采集模块设计（LoveAI · 通宵活6）

> 目标：为微信 4.0 设计零注入零改动的纯视觉自动采集/回复模块，靠截屏+OCR 识别消息，靠底层消息投递回复。
> 现状基线：`services\loveai_gpt\python\wechat_ocr_reader.py` 已有 PrintWindow 抓帧 + 红点检测 + pytesseract 雏形（针对 RDP 客户端窗口）；C 侧已有 DXGI/解码试验（test_dxgi.c、test_capture.c、test_gdiplus_decode.c）。
> 本设计 = 在现有资产上升级为任务包要求的 6 机制完整方案，并与 LoveAI 对话链路对接。

---

## 1. 模块架构

```
┌─────────────────────────────────────────────────────────────┐
│ 采集层（纯视觉，零注入零改动）                                 │
│   [离屏画布] 微信窗口 → SetWindowPos(-30000,-30000)           │
│       └─ PrintWindow(PW_RENDERFULLCONTENT) 或 DXGI Desktop    │
│            Duplication → 帧缓冲                                │
│   [双轨感知] 左轨=未读红点检测 / 右轨=聊天区 OCR                │
│   [RapidOCR] 本地识别（0.8s/轮，不上服务器）                    │
│   [DPI 自适应] 每会话校准 scale = dpi/96，坐标按比例换算         │
└──────────────────────────┬──────────────────────────────────┘
                           │ 事件总线 events.log.jsonl（现有）
┌──────────────────────────▼──────────────────────────────────┐
│ 聚合层                                                       │
│   [消息连发聚合] 沉降窗口 5s：多条消息合并成完整上下文           │
│   [上下文组装] user_ctx → prompt（对齐 LoveAI 对话格式）        │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│ 决策层（复用现有 LoveAI 链路）                                 │
│   loveai_gpt 推理（C 侧/Python 侧）→ 回复文本                  │
│   skill_grown/honcho/clip_dispatcher 联动（可选）              │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│ 执行层（Windows 消息投递，不动鼠标）                            │
│   [消息投递] SendMessage/PostMessage → 输入框 → 粘贴 → Enter   │
└─────────────────────────────────────────────────────────────┘
```

## 2. 六个核心机制的落地设计

### 2.1 离屏画布（Off-screen Canvas）
- **目标**：微信窗口不打扰用户，但 PrintWindow 仍能截到完整内容。
- **实现**：
  1. `user32.SetWindowPos(hwnd, HWND_BOTTOM, -30000, -30000, 0, 0, SWP_NOSIZE|SWP_NOZORDER|SWP_SHOWWINDOW)` 移到屏幕外。
  2. 抓帧首选 `PrintWindow(hwnd, hdc_mem, PW_RENDERFULLCONTENT)`（现有 wechat_ocr_reader.print_window 已实现，可复用）；若微信 4.0 渲染走 DXGI 导致 PrintWindow 黑屏，则回退 **DXGI Desktop Duplication** 全屏采集再按窗口 rect 裁剪（C 侧 test_dxgi.c 已有原型）。
  3. 帧率：仅事件驱动（检测到红点变化才抓聊天区），空闲不抓，省 CPU。
- **与现有代码关系**：把 `wechat_ocr_reader.py::print_window` 抽象为 `frame_grabber` 接口（PrintWindow / DXGI 两种后端可切换）。

### 2.2 双轨感知（Dual-Track Perception）
- **左轨（未读红点）**：聊天列表区 ROI 扫描。红点 RGB≈(250,81,81) 容差 40（现有 `has_red_dot` 可直接用）。左轨变化 → 触发右轨。
- **右轨（聊天内容）**：聊天消息区 ROI，OCR 整段文本 → 得到"最近 N 条消息"。
- **状态机**：
  ```
  IDLE → (左轨红点出现) → CAPTURE → (右轨 OCR) → AGGREGATE → (沉降窗口结束) → DECIDE → ACT
  ```
- **与现有代码关系**：现有 `listen()` 是单轨（红点→OCR 首行），升级为双轨：左轨只负责"有没有新消息"（快、省），右轨只在有变化时 OCR 全文（慢、贵）。

### 2.3 RapidOCR 本地识别
- **选型**：RapidOCR（onnxruntime，paddle/ppocr 模型）——纯本地、0.8s/轮、中文效果好。替代现有 pytesseract（tesseract 中文精度差、依赖系统安装）。
- **落地**：
  1. `pip install rapidocr_onnxruntime`（F 盘 Python 环境）。
  2. 封装 `services\loveai_gpt\python\rapid_ocr.py`：`ocr_text(image, region) -> str`，缓存 engine 实例。
  3. 精度兜底：OCR 置信度 < 0.6 的行丢弃；整段 < 2 字视为识别失败，下一轮重试。
- **性能预算**：左轨红点检测 ≈ 5ms/帧（每 2s 一次）；右轨 OCR ≈ 0.8s（仅状态跳变时触发）。

### 2.4 DPI 自适应
- **问题**：硬编码像素坐标在 96/120/144 DPI 下全错位（现有 wechat_ocr_reader 的 config region 是绝对像素）。
- **落地**：
  1. 启动时 `GetDpiForWindow(hwnd)` 或 `GetDeviceCaps(hdc, LOGPIXELSX)` 取 dpi。
  2. 坐标统一存**逻辑坐标**（以 96dpi 为基准），运行时 `px = logical * (dpi/96)`。
  3. 提供 `--calibrate` 升级：用户框选 3 个锚点（聊天列表顶、聊天区顶、输入框），程序自动算 ROI 矩形（现有 calibrate 是 1 个框，升级为 3 锚点+自动推导）。
- **接口**：`ROI` 结构 = `{logical_x, logical_y, logical_w, logical_h}` + `to_px(dpi)` 方法。

### 2.5 消息连发聚合（Burst Aggregation）
- **目标**：好友连发多条时，等沉降合并成完整上下文，避免逐条触发、上下文割裂。
- **落地**：
  1. 左轨红点出现 → 记录 `burst_start`。
  2. 沉降窗口 **5s**：期间右轨 OCR 增量追加到 `pending_msgs`；每轮 OCR 与上一轮 diff（新增行才保留）。
  3. 沉降结束（5s 无新红点/无 OCR 增量）→ 把 `pending_msgs` 组装成一条上下文交给决策层。
  4. 防御：沉降窗口上限 30s 强制出包；单包消息数上限 20 条，超长截断。
- **格式**（对齐 LoveAI 训练/推理格式）：
  ```
  用户: <好友第1条>
  用户: <好友第2条>
  ...
  蛋卷:  <AI 回复>
  ```

### 2.6 Windows 消息投递（Message Delivery）
- **目标**：回复发送不碰鼠标（避免遮挡用户、避免失败）。
- **落地**：
  1. 激活窗口：`SendMessage(hwnd, WM_SETFOCUS, 0, 0)` + `SetForegroundWindow`（仅当离屏窗口，不影响用户）。
  2. 输入：`SendMessage(hwnd_input, WM_SETTEXT)` 不可靠（微信 4.0 输入框是自绘控件）→ 用 **剪贴板 + WM_PASTE**：`OpenClipboard/SetClipboardData` 放 UTF-8 文本 → `SendMessage(hwnd, WM_PASTE)`。
  3. 发送：`PostMessage(hwnd, WM_KEYDOWN, VK_RETURN, ...)` / 回车键；若微信 4.0 是 Ctrl+Enter 发送则发 Ctrl+Return。
  4. 关键控件的窗口定位：微信 4.0 输入框/发送按钮句柄可枚举子窗口（EnumChildWindows），但**只读定位，不 Hook 不注入**（符合红线）。
- **失败兜底**：发送后 2s 内右轨 OCR 无变化 → 标记 send_failed，重试 1 次，仍失败写事件日志（不循环轰炸）。

---

## 3. 与现有 LoveAI 模块对接

| LoveAI 模块 | 对接方式 |
|---|---|
| `events.log.jsonl`（事件总线） | 采集层只往事件总线写：`wechat_new_message`（含 sender/preview/msgs[]/ts）。现有 emit_event 直接复用 |
| `loveai_gpt` 推理（C 侧/Python 侧） | 聚合层把 msgs[] 组装成 `用户: ...` 上下文 → 调推理 → 得回复 → 执行层发送 |
| `skill_grown.py` | 每轮对话结束可调用 should_distill/extract 沉淀话术（与采集链路解耦，异步） |
| `honcho_user_profile.py` | 重大事件（吵架/表白词命中）→ on_event 更新画像 |
| `clip_dispatcher.py` | 情感标签（从 OCR 文本分类）→ 数字人片段选择（若桌宠在跑） |
| `config.json` | 新增 `enable_vision_wechat_collect` 开关（对齐现有 enable_safe_wechat_listener 风格） |

## 4. 与现有 wechat_ocr_reader.py 的迁移路径

1. **短期（不改架构）**：把 pytesseract 换成 RapidOCR；region 加 DPI scale；listen() 加 5s 沉降聚合——3 项改动即可用。
2. **中期**：抽 `frame_grabber`（PrintWindow/DXGI 双后端）、`dual_track`（左/右轨）、`aggregator`（沉降）、`sender`（消息投递）四个组件，替换 wechat_ocr_reader.py 的单文件结构。
3. **长期**：与活12（解密数据库主方案）并存——视觉方案只做"写"通道和"读"兜底。

## 5. 安卓备选方案（评论区参考：uxplay 投屏 + zxtouch 控制）

- **适用场景**：微信在安卓手机、PC 不便安装客户端时。
- **链路**：uxplay（AirPlay 接收器，把 iPhone/安卓画面镜像到 PC 窗口）→ PC 端 PrintWindow 抓 uxplay 窗口 → 同一套 OCR 管道；控制走 zxtouch（无障碍点击）或 scrcpy 反向控制。
- **差异点**：离屏画布改为"uxplay 窗口移到屏幕外"；消息投递从 WM_PASTE 改为 zxtouch 的 touch 指令（坐标 DPI 自适应同样适用）。
- **定位**：PC 微信为主方案，uxplay+zxtouch 为 PC 不可用时的备选。

## 6. 风险与边界

| 风险 | 缓解 |
|---|---|
| 微信 4.0 自绘控件 PrintWindow 黑屏 | DXGI 桌面采集回退（C 侧已有试验） |
| OCR 误识别（表情/图片/撤回） | 置信度过滤 + 聚合 diff + 撤回消息靠"消失行"检测（可选） |
| 发送失败（Enter 键不响应） | WM_PASTE + Ctrl+Enter 双路径 + 2s OCR 回读校验 |
| 性能（OCR 0.8s/轮 × 高频） | 事件驱动：红点无变化不 OCR；沉降窗口内增量 diff |
| 合规红线 | 本方案零注入零 Hook，仅读窗口像素 + 发消息；与「微信零触碰」红线一致（不读写微信 db/内存） |

## 7. 交付清单（建议实现顺序）

1. `services\loveai_gpt\python\rapid_ocr.py`（RapidOCR 封装 + DPI scale）
2. `services\loveai_gpt\python\vision_collector.py`（双轨 + 沉降聚合 + 事件总线输出）
3. `services\loveai_gpt\python\vision_sender.py`（WM_PASTE + Enter 发送 + OCR 回读校验）
4. `wechat_ocr_reader.py` 迁移到新组件（保留 --calibrate 升级为 3 锚点）
5. uxplay+zxtouch 备选适配（文档化，代码延后）

## 留痕
- 本设计基于任务包活6 的 6 机制 + 评论区安卓方案，全部给出 LoveAI 落地设计
- 与现有资产核对：wechat_ocr_reader.py（PrintWindow/红点/事件总线）、C 侧 DXGI 试验、config.json 开关风格
- 本活只出设计文档，未改代码

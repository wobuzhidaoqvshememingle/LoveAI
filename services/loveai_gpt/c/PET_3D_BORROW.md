# 数字人桌宠方案 — 本地 LivePortrait 帧驱动（已纠正方向）

> 纠正时间：2026-10-25
> **原方向作废**：调腾讯混元 3D / Tripo Studio / Meshy 等外部 API 生成 .glb 模型。
> 用户明确拒绝第三方 3D API，要求"手动自己生成"。

---

## 一、正确方向（一句话）

不是"AI 输入文字 → 调外部 API → 出 3D 模型"，而是：

**用用户已有的角色原型图，本地 LivePortrait 参数化渲染一套关键帧，桌宠按音频/情绪切帧播放。**

本质 = **2D 立绘 + 参数驱动变形**（不是真 3D 模型）：
- 嘴型 5 档随说话振幅切
- 眨眼/呼吸自动循环
- 表情 6 种随情绪切
- 角色轮廓不变，只动脸部肌肉

---

## 二、技术链路（本机已实测）

```
character.png（用户角色原型，1773×2364）
    ↓ LivePortrait 本地驱动（.venv-liveportrait）
    ↓ rig_render_frames.py 参数化渲染
15 帧 PNG（RGBA 透明）
    ├── base / breath_up（呼吸）
    ├── eye_half / eye_closed（眨眼）
    ├── mouth_01 ~ mouth_05（嘴型 5 档）
    └── expr_happy / surprised / thinking / sleeping / shy / angry（6 表情）
    ↓ 写入 assets/models/cybergf/frames/
renderer 侧 PetFrameAnimator（pet-frames.js）
    ├── 音频 RMS 振幅（audio-player.js AnalyserNode）→ mouthAmp 0..1 → 切嘴型帧
    ├── 眨眼倒计时自动切 eye 帧
    └── idle 时 base↔breath_up 正弦混合（呼吸）
```

---

## 三、本机实测数据

| 项 | 实测值 |
|---|---|
| 源图 | character.png 1773×2364，RGBA |
| 显存 | GTX 1050 4GB，torch 峰值 3041MB |
| 内存门槛 | 渲染时系统可用内存 ≥1.8GB |
| 渲染速度 | 首帧预热 27s，后续 1.5~4.4s/帧，15 帧总 53s |
| 帧对齐 | alpha bbox 跨帧 (35,136)-(1747,2364)，差 0px |
| 嘴型递进 | mouth_01→03 像素差 0.26%，03→05 0.35%，01→05 0.47% |

---

## 四、渲染命令（可复跑）

```powershell
$py = "C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2\.venv-liveportrait\Scripts\python.exe"
$src = "C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2\desktop-pet-electron\assets\models\cybergf\character.png"
& $py "<loveai-pet-digital-human skill>/scripts/rig/render_frames.py" --source $src --out "<输出目录>"
```

输出帧复制到 `desktop-pet-electron/assets/models/cybergf/frames/` 覆盖旧帧，`manifest.json` 不改。

---

## 五、验证方法

桌宠启动后，用 pet_capture.ps1 间隔 1.5s 抓 ≥3 帧：
- 帧间像素差 >0 = 在动（呼吸/眨眼）
- 说话时嘴部区域变化 >3% = 嘴型跟随

本机已验证：frame0-vs-1 差 1.618%、vs-2 差 4.218%、vs-3 差 1.456% → 真在动。

---

## 六、为什么不走外部 3D API

1. 用户明确拒绝："为什么要走第三方 API？手动自己生成。"
2. 外部 3D API 出 .glb 模型 ≠ 桌宠会动——模型还需要绑骨/绑 blendshape/接动画系统，工作量更大
3. 本地 LivePortrait 方案已经在本机跑通，零 API 依赖、零费用、零网络
4. 用户已有角色原型图，不需要 AI 重新生成角色

---

## 七、与 LoveAI 主架构的关系

数字人不是独立工具，是桌宠的"身体"：
- 声音 → audio-player.js 播放 + RMS 取样 → pet-frames.js 切嘴型
- 情绪 → emotion.js 输出表情名 → pet-frames.js 切表情帧
- 对话节奏 → 文本切分 → TTS 合成音频 → 嘴型跟随

TTS 引擎（BreezeTTS2 等）后续按"融入"架构接入，不做外挂 API 调用。

# 桌宠 Live2D 验证证据（2026-10-31 22:45）

## 结论
桌宠内置 Live2D 引擎（pixi-live2d-display + Cubism4 运行时）**真实可跑**。
将共享配置 pet.currentModel 从 cybergf 改为 ninghai 后，桌宠窗口渲染出
**紫发耳机麦克风少女（ninghai 舰娘模型）全身 Live2D 立绘**，帧间持续 5.8%~7.4%
变化 = 连贯待机动画（呼吸/身体摆动/表情），不是照片切换。

## 关键证据文件
- pet_printwindow.png —— PrintWindow 直接抓桌宠窗口(hwnd=28052124)自身渲染内容：紫发少女全身立绘
- pet_window/frame_1..4.png + run_log.txt —— 精确标题"LoveAI 桌宠"抓帧：6.557%/5.836%/5.896%，moving=true
- run_log2.txt —— 共享配置切换 ninghai 后窗口自适应 500x754，6.224%/7.016%/7.443%
- enum_windows.py 输出 —— 全屏枚举：仅一个 "LoveAI 桌宠" 窗口 hwnd=28052124 pid=27160 rect=[1076,94,400,603]

## 对比（帧间像素变化率）
| 模式 | 帧间变化 | 说明 |
|---|---|---|
| cybergf 照片帧 | 2.3%/0.08%/1.7% | 几乎静止，呼吸/眨眼小动 |
| ninghai Live2D | 6.6%/5.8%/5.9% | 连贯待机动画，骨骼驱动 |

## 改了哪些文件（均已备份 .bak_live2d_20261031）
- F:\LoveAI_Portable\LoveAI-v2\data\pet_shared.json（**单一事实源**，settings-store.js:117-130 R3.3-76 覆盖逻辑）
- F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\config\characters.json（current=ninghai）
- %APPDATA%\Electron\settings.json（pet.currentModel=ninghai，会被 pet_shared.json 覆盖，非效验点）

## 遗留矛盾（待用户拍板）
1. cybergf 半身立绘 ≠ 全身：不论哪条动画路线，身体部分缺源。
2. WorkBuddy 两个免费模型是文字 LLM，不能生成 .moc3 骨骼动画资产。
3. ninghai 形象是舰娘（紫发），不是 cybergf 古风红黑形象——要 cybergf 形象需另行建模。
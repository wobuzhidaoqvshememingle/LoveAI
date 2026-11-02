"""skill_3d_generate.py - 已纠正方向（2026-10-25）

【纠正记录】
原方向（错）：调 Tripo Studio / 腾讯混元 3D 外部 API，文字描述 → .glb 模型。
用户明确拒绝："为什么要走第三方 API？我不是让你直接手动的自己生成吗？"

【正确方向】
LoveAI 数字人不走外部 3D 生成 API。走本地 LivePortrait 参数驱动预渲染帧：
  1. 源图：desktop-pet-electron/assets/models/cybergf/character.png
  2. 渲染：.venv-liveportrait/Scripts/python.exe 调
     <loveai-pet-digital-human skill>/scripts/rig/rig_render_frames.py
     对 character.png 参数化渲染 15 帧（base/breath_up/eye_half/eye_closed/
     mouth_01~05/6 表情）
  3. 落地：帧写入 assets/models/cybergf/frames/（manifest.json 不改）
  4. 驱动：renderer/js/pet-frames.js 的 PetFrameAnimator 按音频 RMS 振幅
     （audio-player.js AnalyserNode）切嘴型帧，眨眼/呼吸自动循环。

【本机实测门槛】
  - GTX 1050 4GB 显存，渲染时系统可用内存需 ≥1.8GB
  - 15 帧总耗时 ~53s（首帧 CUDA 预热 27s，后续 1.5~4.4s/帧）
  - 帧尺寸 1773×2364 RGBA，alpha bbox 跨帧对齐差 0px

本文件仅作方向纠正记录保留，不再作为可调用 skill 入口。
真正的渲染入口见 loveai-pet-digital-human skill 的 rig_render_frames.py。
"""

if __name__ == "__main__":
    print("[纠正] 数字人走本地 LivePortrait 帧驱动，不调外部 3D API。")
    print("       渲染入口：rig_render_frames.py --source character.png --out <输出目录>")

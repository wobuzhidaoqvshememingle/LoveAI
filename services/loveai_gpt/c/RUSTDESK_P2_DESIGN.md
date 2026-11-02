# RUSTDESK P2 设计文档：H.264 硬编 + 本地回环

## 背景
P1 已完成：DXGI Desktop Duplication 截屏（CPU 0%，60fps）+ 贝塞尔鼠标移动（模拟真人）。
P2 目标：把截屏帧编码成 H.264 硬编，通过本地回环传输到解码端，渲染到桌宠透明窗口。

## 核心判断：本地回环不需要 WebRTC
- rustdesk 跨机器：DXGI 截屏 → NVENC H.264 → UDP/WebRTC → 远端硬解 → 渲染
- 我们本地回环：DXGI 截屏 → H.264 硬编 → **named pipe** → 本地硬解 → D3D11 渲染
- **结论**：不引入 WebRTC（跨机器才需要），用 named pipe 传 H.264 NAL 单元就够。本地内存拷贝比 UDP 快 10 倍，且不需要 NAT 穿透。

## H.264 硬编选型
### 方案 A：Windows Media Foundation（MF）H.264 编码器
- 优点：Windows 自带，不需要装 NVENC SDK
- 缺点：API 复杂，异步回调嵌套深
- 初始化：MFStartup → CreateDeviceSource → AddEffect(MFVideoProcessor) → AddTransform(CLSID_MFH264Encoder)
- 回调：IMFSourceReaderCallback::OnReadSample

### 方案 B：NVENC（NVIDIA 专用）
- 优点：性能最好，延迟最低
- 缺点：需要 NVIDIA 显卡 + CUDA SDK
- 初始化：cuInit → nvenc::NvEncoder::Create → RegisterCallbacks

### 决策：先用方案 A（MF），兼容所有 Windows 机器
- 落地代码：c/pet/h264_encode.c
- 接口：h264_encode_init(width, height) / h264_encode_frame(BYTE *yuv, BYTE *out, int *out_len) / h264_encode_shutdown()

## P2 落地步骤
### Step 1：H.264 硬编（MF）
- 产出：c/pet/h264_encode.c/h，能把 BGRA 帧编码成 H.264 NAL 单元
- 验证：编码一帧 1920x1080，贴 NAL 大小（预期 50KB-200KB）

### Step 2：named pipe 传输
- 产出：python/local_rdp_server.py 扩展，把 H.264 NAL 写入 named pipe
- 验证：pipe 读写延迟 < 1ms

### Step 3：本地硬解
- 产出：c/pet/h264_decode.c，用 MF 硬解 H.264 NAL → D3D11 纹理
- 验证：解码后渲染到桌宠窗口

### Step 4：端到端跑通
- 产出：截屏 → 编码 → pipe → 解码 → 渲染，60fps 稳定运行
- 验证：CPU 占用 < 5%，延迟 < 50ms

## P2 不做什么
- 不做 WebRTC（本地回环不需要）
- 不做 UDP 传输（named pipe 够快）
- 不做跨机器（我们只在本机桌宠显示）
- 不做音频（先视频，音频后面再说）

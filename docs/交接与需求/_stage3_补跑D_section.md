
---

## 2026-10-27 05:24–05:31 D 补跑 · LivePortrait 单张图推理（训练已结束，机器空闲）

**前置状态**：PID 14172 已结束（CPU 占用 1.4%）；.workbuddy python 一次 pip 装 insightface 成功（随带 imageio）；权重 628MB 已在本地。

### 路径与耗时（真实测量）
- 模型加载：5 个 .pth + stitching = **10.1s**；Cropper 就绪（FaceAnalysisDIY warmup 0.07s + LandmarkRunner warmup 0.05s）
- 人脸检测+裁剪：**0.22s**（insightface + landmark.onnx 走 onnxruntime CPU，CUDAExecutionProvider 不可用自动降级 CPUExecutionProvider）
- 源特征/关键点提取：0.52s
- **单帧推理（lip 0.4 + eye retarget，CPU fp32）：mean=7268ms，p50=7376ms，min=6627ms，max=7538ms ≈ 0.14 fps**
- 进程 RSS 峰值 ≈ 1.5GB（采样于推理中途）
- 输出帧：`docs/交接与需求/_evidence_167812/lp_frame_out.png`（440362B，嘴部张开态真实人脸渲染，非垃圾图）SHA1 `5C0611EF00F9276A359EC4E8ACA97B8ED9392E95`
- 结果 JSON：`lp_min_infer_result.json` SHA1 `AA117DE6EEFA48D75FC4F6EE6918E1BD10DC9D5F`；脚本 `lp_min_infer.py` SHA1 `E3FDCC970EA90F613AD63D1D2590C980C10513F1`

### 帧率受限结论（如实）
- CPU-only fp32 = **7.3 秒/帧，0.14 fps**——不可实时，仅证明管线通
- 目标实时路径 = GTX1050 CUDA：需重建 .venv-liveportrait（CUDA torch 约 2.5GB 下载），且历史有 CUDA OOM 记录；i7-8750H/8GB 内存下即便 GPU 可用，8GB 内存 + ~1.5GB 模型驻留仍偏紧
- 结论：叠加层接线已完成（mode=local），但本机硬件跑实时数字人不现实；真要用应走 cloud 轨或降档预览

### 顺带发现的真接线缺陷（记录，未改生产）
- `driver.py:100` 计算的 `self.device` 被 `live_portrait_wrapper.py:32-41` 忽略——wrapper 只读 `flag_force_cpu`/`device_id`；CPU-only torch 机器必须显式 `flag_force_cpu=True`，否则必抛 "Torch not compiled with CUDA enabled"。本次靠测试脚本显式设 force_cpu+fp32 跑通。
- 两次脚本级修正（calc_combined_lip_ratio 误用为 eye 输入、cv2.imwrite 不支持中文路径改 imencode+python 写）已记入 lp_min_infer.py。

### 未做（红线+纪律）
未重建 venv-liveportrait、未下 CUDA torch、未改 driver.py 生产行为、未碰 weights_c_v4.bin/knowledge\/boost_glide_planner.py。

# -*- coding: utf-8 -*-
"""167812 D补跑：LivePortrait CPU 单张图最小推理验证（.workbuddy python, fp32, force_cpu）
实测：模型加载耗时 / 人脸检测 / 单帧推理耗时（identity motion 10帧）/ 输出帧落盘"""
import os, sys, time, json, os.path as osp
import cv2
import numpy as np
import torch

HERE = r'F:\LoveAI_Portable\LoveAI-v2\desktop-pet-electron\digital-human\local'
LP_ROOT = osp.join(HERE, 'LivePortrait')
sys.path.insert(0, LP_ROOT)
cv2.setNumThreads(0); cv2.ocl.setUseOpenCL(False)

from src.config.inference_config import InferenceConfig
from src.config.crop_config import CropConfig
from src.live_portrait_wrapper import LivePortraitWrapper
from src.utils.cropper import Cropper
from src.utils.io import load_image_rgb, resize_to_limit
from src.utils.camera import get_rotation_matrix

OUT = r'F:\LoveAI_Portable\LoveAI-v2\docs\交接与需求\_evidence_167812'

t_all = time.perf_counter()
t0 = time.perf_counter()
inf = InferenceConfig()
inf.flag_force_cpu = True
inf.flag_use_half_precision = False
inf.flag_do_crop = True
inf.flag_pasteback = True
inf.flag_stitching = True
inf.flag_eye_retargeting = True
inf.flag_lip_retargeting = True
inf.flag_relative_motion = True
crop = CropConfig()
wrapper = LivePortraitWrapper(inference_cfg=inf)
print(f'[t={time.perf_counter()-t0:.1f}s] 模型加载完成(5个.pth+stitching)')
cropper = Cropper(crop_cfg=crop)
print(f'[t={time.perf_counter()-t0:.1f}s] Cropper 就绪(insightface+landmark.onnx)')

img = load_image_rgb(osp.join(HERE, 'assets', 'master.png'))
img = resize_to_limit(img, inf.source_max_dim, inf.source_division)
print('source img:', img.shape)
t0 = time.perf_counter()
crop_info = cropper.crop_source_image(img, crop)
print(f'[t={time.perf_counter()-t0:.2f}s] 人脸检测+裁剪 ->', 'OK' if crop_info else 'FAIL')
assert crop_info is not None, 'NO FACE DETECTED'

img_crop = crop_info['img_crop_256x256']
t0 = time.perf_counter()
I_s = wrapper.prepare_source(img_crop)
x_s_info = wrapper.get_kp_info(I_s)
x_c_s = x_s_info['kp']
R_s = get_rotation_matrix(x_s_info['pitch'], x_s_info['yaw'], x_s_info['roll'])
f_s = wrapper.extract_feature_3d(I_s)
x_s = wrapper.transform_keypoint(x_s_info)
print(f'[t={time.perf_counter()-t0:.2f}s] 源特征/关键点提取完成')

# 单帧推理（identity motion，嘴动幅度0.5的一次 lip retarget）
from src.utils.retargeting_utils import calc_eye_close_ratio, calc_lip_close_ratio
lmk = crop_info['lmk_crop']
timings = []
out_frame = None
for i in range(10):
    t0 = time.perf_counter()
    c_d_lip = [0.4]
    combined_lip = wrapper.calc_combined_lip_ratio(c_d_lip, lmk)
    lip_delta = wrapper.retarget_lip(x_s, combined_lip)
    c_s_eye_mean = float(calc_eye_close_ratio(lmk[None])[0, :2].mean())
    combined_eye = wrapper.calc_combined_eye_ratio([[c_s_eye_mean]], lmk)
    eye_delta = wrapper.retarget_eye(x_s, combined_eye)
    x_d_i_new = wrapper.stitching(x_s, x_s + lip_delta + eye_delta)
    out = wrapper.warp_decode(f_s, x_s, x_d_i_new)
    I_p_crop = wrapper.parse_output(out['out'])[0]
    dt = time.perf_counter() - t0
    timings.append(dt)
    if i == 9:
        out_frame = I_p_crop

arr = np.array(timings)
print(f'单帧推理: mean={arr.mean()*1000:.0f}ms p50={np.median(arr)*1000:.0f}ms min={arr.min()*1000:.0f}ms max={arr.max()*1000:.0f}ms')

# 落盘输出帧（RGB uint8 256x256）；cv2.imwrite 不支持中文路径 -> imencode+python写
out_path = osp.join(OUT, 'lp_frame_out.png')
ok, buf = cv2.imencode('.png', cv2.cvtColor(out_frame, cv2.COLOR_RGB2BGR))
with open(out_path, 'wb') as f:
    f.write(buf.tobytes())
print('FRAME_SAVED:', out_path, 'bytes=', osp.getsize(out_path))
result = {
    'device': 'cpu fp32',
    'mean_ms': round(float(arr.mean() * 1000), 1),
    'fps_equiv': round(1.0 / max(float(arr.mean()), 1e-6), 1),
    'source_img': list(img.shape),
    'frame_saved': out_path,
    'total_wall_s': round(time.perf_counter() - t_all, 1),
}
with open(osp.join(OUT, 'lp_min_infer_result.json'), 'w', encoding='utf-8') as f:
    json.dump(result, f, indent=2, ensure_ascii=False)
print('RESULT:', json.dumps(result, ensure_ascii=False))

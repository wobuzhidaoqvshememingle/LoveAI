import sys
sys.path.insert(0, '.')
from services.fourier_outline import FourierOutline, PoseInterpolator, PetMicroMotion

# 测试1：矩形轮廓
print('=== 测试1：矩形轮廓 ===')
rect = FourierOutline.rectangle_contour(100, 60, 20)
fo = FourierOutline()
fo.set_points(rect, 50)
print(f'  频率分量数：{len(fo.frequencies)}')

# 测试2：姿势插值器
print()
print('=== 测试2：姿势插值器 ===')
pose_a = FourierOutline.circle_contour(30, 80)  # 小圆形
pose_b = FourierOutline.rectangle_contour(100, 60, 20)  # 矩形

pi = PoseInterpolator(num_circles=50)
pi.set_poses(pose_a, pose_b)

# 生成过渡动画（10帧）
frames = pi.generate_transition(frames=10)
print(f'  生成帧数：{len(frames)}')
print(f'  第0帧点数：{len(frames[0])}')
print(f'  第5帧点数：{len(frames[5])}')

# 测试3：微动
print()
print('=== 测试3：桌宠微动 ===')
pmm = PetMicroMotion()
print(f'  t=0.5s 呼吸缩放：{pmm.get_breath_scale(0.5):.3f}')
print(f'  t=1.0s 摇摆偏移：{pmm.get_sway_offset(1.0)}')

print()
print('=== 全部通过 ===')

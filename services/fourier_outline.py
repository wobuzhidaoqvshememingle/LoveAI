#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
傅里叶可视化模块
原理：闭合轮廓 → DFT旋转圆链 → 端点轨迹复现轮廓
用途：桌宠轮廓微动、照片线稿通道、粒子特效
借鉴：抖音「傅里叶可视化第一期：六百个圆，共同绘制出了一幅小狗」
"""
import math
import numpy as np
from typing import List, Tuple, Optional


class FourierOutline:
    """傅里叶圆链绘制器：给定一组复数点，生成旋转圆链动画参数。

    用法：
        fo = FourierOutline()
        fo.set_points(complex_contour)  # 输入闭合轮廓（复数数组）
        circles = fo.get_circles(n=200)  # 取前200个圆
        # 每帧 t∈[0,1)：
        #   每个圆绕前一个圆旋转，半径=振幅，角度=频率*2π*t
        #   最外层圆的端点轨迹就是复现的轮廓
    """

    def __init__(self):
        self.points: np.ndarray = None  # 复数轮廓点
        self.frequencies: np.ndarray = None  # 频率分量
        self.amplitudes: np.ndarray = None  # 振幅
        self.phases: np.ndarray = None  # 相位

    def set_points(self, contour: List[complex], num_circles: int = 300) -> None:
        """设置闭合轮廓点（复数数组），自动做DFT分解。

        Args:
            contour: 闭合轮廓的复数点序列
            num_circles: 保留前N个频率分量（默认300个圆）
        """
        self.points = np.array(contour, dtype=complex)
        n = len(self.points)
        if n == 0:
            return

        # DFT（离散傅里叶变换）
        # 对轮廓点做FFT，得到频率分量
        fft = np.fft.fft(self.points) / n

        # 按振幅排序，保留前 num_circles 个
        amplitudes = np.abs(fft)
        frequencies = np.fft.fftfreq(n) * n  # 频率（整数）
        phases = np.angle(fft)

        # 按振幅降序排列
        order = np.argsort(-amplitudes)
        self.frequencies = frequencies[order][:num_circles]
        self.amplitudes = amplitudes[order][:num_circles]
        self.phases = phases[order][:num_circles]

    def get_circles(self) -> List[dict]:
        """获取所有圆的参数（按振幅降序，第一个是基线圆）。

        Returns:
            [{frequency, amplitude, phase}, ...]
        """
        if self.frequencies is None:
            return []
        return [
            {
                "frequency": float(f),
                "amplitude": float(a),
                "phase": float(p),
            }
            for f, a, p in zip(self.frequencies, self.amplitudes, self.phases)
        ]

    def trace_point(self, t: float) -> complex:
        """计算时刻 t（0~1）最外层圆的端点位置。

        Args:
            t: 时间参数，0~1（一整圈）

        Returns:
            端点的复数坐标（x+iy）
        """
        if self.frequencies is None:
            return 0j
        z = 0j
        for f, a, p in zip(self.frequencies, self.amplitudes, self.phases):
            angle = 2 * math.pi * f * t + p
            z += a * complex(math.cos(angle), math.sin(angle))
        return z

    def generate_trace(self, steps: int = 1000) -> List[Tuple[float, float]]:
        """生成完整轨迹点列表（供绘图用）。

        Args:
            steps: 采样点数

        Returns:
            [(x, y), ...]
        """
        if self.frequencies is None:
            return []
        result = []
        for i in range(steps):
            t = i / steps
            z = self.trace_point(t)
            result.append((z.real, z.imag))
        return result

    @staticmethod
    def rectangle_contour(width: float = 100, height: float = 60,
                          points_per_side: int = 20) -> List[complex]:
        """生成矩形轮廓（测试用）。"""
        pts = []
        # 上边
        for i in range(points_per_side):
            x = -width/2 + width * i / points_per_side
            pts.append(complex(x, -height/2))
        # 右边
        for i in range(points_per_side):
            y = -height/2 + height * i / points_per_side
            pts.append(complex(width/2, y))
        # 下边
        for i in range(points_per_side):
            x = width/2 - width * i / points_per_side
            pts.append(complex(x, height/2))
        # 左边
        for i in range(points_per_side):
            y = height/2 - height * i / points_per_side
            pts.append(complex(-width/2, y))
        return pts

    @staticmethod
    def circle_contour(radius: float = 50, points: int = 100) -> List[complex]:
        """生成圆形轮廓（测试用）。"""
        return [
            complex(radius * math.cos(2 * math.pi * i / points),
                    radius * math.sin(2 * math.pi * i / points))
            for i in range(points)
        ]


class PoseInterpolator:
    """人体姿势插值器：用傅里叶参数化做两个姿势之间的平滑过渡。

    原理：
        1. 姿势A轮廓 → DFT分解 → (频率A, 振幅A, 相位A)
        2. 姿势B轮廓 → DFT分解 → (频率B, 振幅B, 相位B)
        3. 对每个频率分量做线性插值：mix(t) = A + (B-A)*t
        4. 重建出中间姿势轮廓

    用途：
        - 桌宠动作过渡（从站着→坐下）
        - 数字人姿势混合
        - 动画关键帧插值

    借鉴：抖音「开源人体姿势线稿合集」+ 傅里叶可视化
    """

    def __init__(self, num_circles: int = 200):
        self.num_circles = num_circles
        self.pose_a: FourierOutline = None
        self.pose_b: FourierOutline = None

    def set_poses(self, contour_a: List[complex], contour_b: List[complex]) -> None:
        """设置两个姿势轮廓。"""
        self.pose_a = FourierOutline()
        self.pose_a.set_points(contour_a, self.num_circles)
        self.pose_b = FourierOutline()
        self.pose_b.set_points(contour_b, self.num_circles)

    def get_interpolated(self, t: float, steps: int = 100) -> List[Tuple[float, float]]:
        """获取 t∈[0,1] 处的插值姿势轮廓。"""
        if self.pose_a is None or self.pose_b is None:
            return []
        freqs_a = self.pose_a.frequencies
        amps_a = self.pose_a.amplitudes
        phases_a = self.pose_a.phases
        freqs_b = self.pose_b.frequencies
        amps_b = self.pose_b.amplitudes
        phases_b = self.pose_b.phases
        n = min(len(freqs_a), len(freqs_b))
        interp_amps = amps_a[:n] * (1 - t) + amps_b[:n] * t
        interp_phases = phases_a[:n] * (1 - t) + phases_b[:n] * t
        interp_freqs = freqs_a[:n]
        result = []
        for i in range(steps):
            ti = i / steps
            z = 0j
            for f, a, p in zip(interp_freqs, interp_amps, interp_phases):
                angle = 2 * math.pi * f * ti + p
                z += a * complex(math.cos(angle), math.sin(angle))
            result.append((z.real, z.imag))
        return result

    def generate_transition(self, frames: int = 30) -> List[List[Tuple[float, float]]]:
        """生成从姿势A到姿势B的完整过渡动画帧序列。"""
        result = []
        for i in range(frames):
            t = i / (frames - 1) if frames > 1 else 0
            frame = self.get_interpolated(t, steps=80)
            result.append(frame)
        return result


# 桌宠轮廓微动：用傅里叶分量做呼吸/眨眼等细微动作
class PetMicroMotion:
    """桌宠轮廓微动：用低阶傅里叶分量做呼吸、眨眼、摇摆等动作。

    不需要完整复现轮廓，只用前几阶低频分量做细微变形。
    """

    def __init__(self):
        self.breath_freq = 0.5   # 呼吸频率（Hz）
        self.breath_amp = 2.0    # 呼吸幅度（像素）
        self.sway_freq = 0.2     # 摇摆频率
        self.sway_amp = 1.5      # 摇摆幅度

    def get_breath_scale(self, t: float) -> float:
        """呼吸缩放系数（1.0 = 正常大小）。"""
        return 1.0 + self.breath_amp * 0.01 * math.sin(2 * math.pi * self.breath_freq * t)

    def get_sway_offset(self, t: float) -> Tuple[float, float]:
        """摇摆偏移量（x, y）。"""
        x = self.sway_amp * math.sin(2 * math.pi * self.sway_freq * t)
        y = 0.0
        return x, y


if __name__ == "__main__":
    # 测试：用矩形轮廓生成傅里叶圆链
    fo = FourierOutline()
    rect = FourierOutline.rectangle_contour(200, 120, 30)
    fo.set_points(rect, num_circles=50)

    circles = fo.get_circles()
    print(f"矩形轮廓 → {len(circles)} 个圆")
    print(f"前5个圆（振幅最大）：")
    for c in circles[:5]:
        print(f"  freq={c['frequency']:.1f}, amp={c['amplitude']:.1f}, phase={c['phase']:.2f}")

    # 验证轨迹端点
    trace = fo.generate_trace(200)
    print(f"\n轨迹点数量：{len(trace)}")
    print(f"首点：{trace[0]}")
    print(f"末点：{trace[-1]}")

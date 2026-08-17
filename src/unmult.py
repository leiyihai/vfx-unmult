"""去底算法：Alpha 估计、直通颜色恢复、Black/White UnMult、Defringe。

设计说明（开发计划 §8/§9/§25）：
目标是与 AE UnMult（Video Copilot Unmult 的经典算法）视觉效果一致，
因此 Black 采用 `alpha = max(R,G,B)`，White 采用 `alpha = 1-min(R,G,B)`，
颜色恢复为 premultiplied → straight 的反解。

备选方案对比（经测试后未选用）：
- 亮度法 `alpha = (R+G+B)/3`：对彩色火焰/粒子会系统性低估最高亮度通道，
  导致恢复色偏亮、饱和度丢失，彩色光效边缘发灰。
- max/min 通道法对黑底火焰、暗色烟雾、彩色粒子均与 AE UnMult 输出一致
  （9 张真实素材实测 alpha 差异 ≤ 1 个 8bit 级别）。

白底对纯灰度前景（白烟/白云）数学上无法同时恢复颜色与 Alpha（欠定），
Alpha 轮廓正确但恢复色偏暗，这是所有白底 UnMult 的固有特性。
"""

from __future__ import annotations

import numpy as np


# ---------- 基础操作 ----------

def clamp01(x: np.ndarray) -> np.ndarray:
    return np.clip(x, 0.0, 1.0)


def safe_divide(numerator: np.ndarray, denominator: np.ndarray, eps: float) -> np.ndarray:
    """按元素相除，denominator <= eps 处输出 0，避免除零放大噪声。"""
    den = np.maximum(denominator, eps)
    out = numerator / den
    return np.where(denominator > eps, out, 0.0)


# ---------- Alpha 估计 ----------

def estimate_alpha_black(rgb: np.ndarray) -> np.ndarray:
    """黑底素材：不透明度 ≈ max(R,G,B)。"""
    return clamp01(rgb.max(axis=-1))


def estimate_alpha_white(rgb: np.ndarray) -> np.ndarray:
    """白底素材：不透明度 ≈ 1 - min(R,G,B)。"""
    return clamp01(1.0 - rgb.min(axis=-1))


# ---------- 颜色恢复 ----------

# Alpha 低于该值视为背景噪声，不参与颜色恢复（8bit 下的 1 级）。
_EPS = 1.0 / 255.0


def recover_from_black(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """黑底：C_straight = C_premult / Alpha。"""
    return safe_divide(rgb, alpha[..., None], _EPS)


def recover_from_white(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """白底：C_straight = (C_premult - (1-Alpha)) / Alpha。"""
    numerator = rgb - (1.0 - alpha[..., None])
    return safe_divide(numerator, alpha[..., None], _EPS)


# ---------- Defringe ----------

def defringe(rgb: np.ndarray, alpha: np.ndarray, strength: float) -> np.ndarray:
    """清理边缘的黑色/白色描边（开发计划 §14）。

    对半透明边缘像素，把颜色向 3×3 邻域内“更实”（Alpha 更高）像素的颜色靠拢，
    去掉背景色残留形成的黑边 / 白边。strength ∈ [0, 1]。
    """
    if strength <= 0.0:
        return rgb

    strength = float(min(max(strength, 0.0), 1.0))
    h, w = alpha.shape
    rgb_p = np.pad(rgb, ((1, 1), (1, 1), (0, 0)), mode="edge")
    a_p = np.pad(alpha, 1, mode="edge")

    acc = np.zeros_like(rgb, dtype=np.float32)
    weight_sum = np.zeros((h, w), dtype=np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            wgt = a_p[1 + dy : 1 + dy + h, 1 + dx : 1 + dx + w]
            acc += rgb_p[1 + dy : 1 + dy + h, 1 + dx : 1 + dx + w] * wgt[..., None]
            weight_sum += wgt
    weight_sum = np.maximum(weight_sum, 1e-6)
    neighbor_color = acc / weight_sum[..., None]

    edge_mask = (alpha > 0.02) & (alpha < 0.98)
    edge_mask = edge_mask[..., None]
    return np.where(edge_mask, rgb + strength * (neighbor_color - rgb), rgb)


# ---------- UnMult ----------

def black_unmult(
    rgb: np.ndarray,
    alpha: np.ndarray | None = None,
    defringe_strength: float = 0.0,
    rebuild_alpha: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """去黑底。返回 (straight_rgb, alpha)，均为 [0,1] float。

    alpha 为输入自带 Alpha（None 表示无）；默认保留，除非 rebuild_alpha=True。
    """
    if alpha is None or rebuild_alpha:
        alpha = estimate_alpha_black(rgb)
    rgb_out = defringe(recover_from_black(rgb, alpha), alpha, defringe_strength)
    return clamp01(rgb_out), clamp01(alpha)


def white_unmult(
    rgb: np.ndarray,
    alpha: np.ndarray | None = None,
    defringe_strength: float = 0.0,
    rebuild_alpha: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """去白底。返回 (straight_rgb, alpha)，均为 [0,1] float。"""
    if alpha is None or rebuild_alpha:
        alpha = estimate_alpha_white(rgb)
    rgb_out = defringe(recover_from_white(rgb, alpha), alpha, defringe_strength)
    return clamp01(rgb_out), clamp01(alpha)

"""通用工具：图片读写、背景色判断。"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

# 支持的输入扩展名（第一阶段）
SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp"}

# Auto 模式背景判断阈值（8bit 值）
BLACK_BG_THRESHOLD = 32.0
WHITE_BG_THRESHOLD = 223.0


def load_image(path: str | Path) -> tuple[np.ndarray, np.ndarray | None]:
    """读取图片，返回 (rgb_float, alpha_float_or_None)。

    rgb / alpha 均为 float32，取值 [0, 1]。
    alpha 只在原图本身带 Alpha 通道且存在透明像素时返回（即“已有 Alpha”的图片）。
    """
    with Image.open(path) as im:
        had_alpha = "A" in im.getbands()
        rgba = im.convert("RGBA")
        arr = np.asarray(rgba, dtype=np.float32) / 255.0

    rgb = arr[..., :3]
    alpha = arr[..., 3] if had_alpha else None

    # 原图虽有 Alpha 通道但完全不透明（例如 RGB 转存的 PNG），视为无 Alpha。
    if alpha is not None and alpha.min() >= 0.999:
        alpha = None

    return rgb, alpha


def save_png(rgba: np.ndarray, path: str | Path) -> None:
    """将 [0,1] 的 RGBA float 数组保存为 8bit PNG。"""
    rgba8 = np.clip(np.round(rgba * 255.0), 0, 255).astype(np.uint8)
    Image.fromarray(rgba8, mode="RGBA").save(path, format="PNG")


def estimate_background(rgb: np.ndarray) -> str:
    """根据四角与边缘像素判断背景是黑还是白。

    返回 "black" / "white" / "unknown"。
    """
    edge = np.concatenate(
        [
            rgb[:5].reshape(-1, 3),
            rgb[-5:].reshape(-1, 3),
            rgb[:, :5].reshape(-1, 3),
            rgb[:, -5:].reshape(-1, 3),
        ]
    )
    mean = float(edge.mean())
    if mean < BLACK_BG_THRESHOLD / 255.0:
        return "black"
    if mean > WHITE_BG_THRESHOLD / 255.0:
        return "white"
    return "unknown"

"""Black UnMult 单元测试：合成黑底 premultiplied 图，验证 Alpha 与颜色恢复。"""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.unmult import black_unmult  # noqa: E402
from src.utils import estimate_background  # noqa: E402

# 纯橙色前景（straight color）：R=1.0 保证 max(C)=1，黑底可精确恢复原色
FIRE = np.array([1.0, 0.5, 0.2], dtype=np.float32)
ALPHA = 0.8


def make_black_premult(h: int = 16, w: int = 16) -> np.ndarray:
    """黑底上的 premultiplied 橙色圆。"""
    yy, xx = np.mgrid[0:h, 0:w]
    inside = (xx - w / 2) ** 2 + (yy - h / 2) ** 2 < (min(h, w) / 3) ** 2
    alpha = np.where(inside, ALPHA, 0.0).astype(np.float32)
    rgb = (alpha[..., None] * FIRE).astype(np.float32)
    return rgb, alpha


class TestBlackUnmult(unittest.TestCase):
    def test_alpha_is_max_channel(self):
        rgb, _ = make_black_premult()
        out_rgb, out_alpha = black_unmult(rgb)
        np.testing.assert_allclose(out_alpha, rgb.max(axis=-1), atol=1e-6)

    def test_color_recovery(self):
        rgb, alpha = make_black_premult()
        out_rgb, out_alpha = black_unmult(rgb)
        # 背景区域颜色必须为 0（无黑边残留）
        np.testing.assert_allclose(out_rgb[alpha == 0], 0.0, atol=1e-6)
        # 前景区域恢复直通颜色（numpy 2.x assert_allclose 不支持广播，先广播期望值）
        fg = alpha > 0
        expected = np.broadcast_to(FIRE, out_rgb[fg].shape)
        np.testing.assert_allclose(out_rgb[fg], expected, atol=1e-3)

    def test_alpha_preserved(self):
        rgb, alpha = make_black_premult()
        _, out_alpha = black_unmult(rgb, alpha=alpha)
        np.testing.assert_allclose(out_alpha, alpha, atol=1e-6)

    def test_rebuild_alpha(self):
        rgb, alpha = make_black_premult()
        _, out_alpha = black_unmult(rgb, alpha=np.ones_like(alpha), rebuild_alpha=True)
        np.testing.assert_allclose(out_alpha, rgb.max(axis=-1), atol=1e-6)


class TestBlackBackgroundDetect(unittest.TestCase):
    def test_black_detected(self):
        rgb, _ = make_black_premult()
        self.assertEqual(estimate_background(rgb), "black")

    def test_white_detected(self):
        rgb, _ = make_black_premult()
        white = 1.0 - rgb  # 反色后边缘接近白色
        self.assertEqual(estimate_background(white), "white")


if __name__ == "__main__":
    unittest.main()

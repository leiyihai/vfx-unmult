"""White UnMult 单元测试：合成白底图，验证 Alpha 与颜色恢复。"""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.unmult import white_unmult  # noqa: E402

# 品红前景（straight color）：B=0.0 保证 min(C)=0，白底可精确恢复原色。
# 注意：白底 unmult 对灰度前景（如白烟）数学上无法同时恢复颜色与 Alpha，
# 恢复色 = (C-minC)/(1-minC)，见 test_gray_foreground_behavior。
SMOKE = np.array([0.9, 0.0, 0.2], dtype=np.float32)  # 品红，min 通道为 0
ALPHA = 0.7


def make_white_premult(h: int = 16, w: int = 16) -> tuple[np.ndarray, np.ndarray]:
    """白底上的 premultiplied 灰圆：pixel = C*a + (1-a)*1。"""
    yy, xx = np.mgrid[0:h, 0:w]
    inside = (xx - w / 2) ** 2 + (yy - h / 2) ** 2 < (min(h, w) / 3) ** 2
    alpha = np.where(inside, ALPHA, 0.0).astype(np.float32)
    bg = 1.0  # 白底
    rgb = SMOKE * alpha[..., None] + bg * (1.0 - alpha)[..., None]
    rgb = np.broadcast_to(rgb, (h, w, 3)).copy()
    return rgb, alpha


class TestWhiteUnmult(unittest.TestCase):
    def test_alpha_is_one_minus_min(self):
        rgb, _ = make_white_premult()
        _, out_alpha = white_unmult(rgb)
        np.testing.assert_allclose(out_alpha, 1.0 - rgb.min(axis=-1), atol=1e-6)

    def test_color_recovery(self):
        rgb, alpha = make_white_premult()
        out_rgb, _ = white_unmult(rgb)
        # 背景区域（白底）颜色应为 0（无白色描边残留）
        np.testing.assert_allclose(out_rgb[alpha == 0], 0.0, atol=1e-3)
        # 前景恢复直通颜色（numpy 2.x assert_allclose 不支持广播，先广播期望值）
        fg = alpha > 0
        expected = np.broadcast_to(SMOKE, out_rgb[fg].shape)
        np.testing.assert_allclose(out_rgb[fg], expected, atol=1e-3)

    def test_alpha_preserved(self):
        rgb, alpha = make_white_premult()
        _, out_alpha = white_unmult(rgb, alpha=alpha)
        np.testing.assert_allclose(out_alpha, alpha, atol=1e-6)

    def test_gray_foreground_behavior(self):
        """灰度前景（如白烟）：Alpha 形状正确（=1-L），恢复色按公式为 0。
        这是白底 unmult 的数学固有行为，颜色恢复仅对含纯黑通道的彩色前景精确。"""
        gray = np.full((8, 8, 3), 0.85, dtype=np.float32)  # 近白灰烟
        a = 0.5
        rgb = gray * a + 1.0 * (1.0 - a)  # 白底合成
        out_rgb, out_alpha = white_unmult(rgb)
        np.testing.assert_allclose(out_alpha, 1.0 - rgb.min(axis=-1), atol=1e-6)
        np.testing.assert_allclose(out_rgb, 0.0, atol=1e-3)


if __name__ == "__main__":
    unittest.main()

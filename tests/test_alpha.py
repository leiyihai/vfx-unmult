"""Alpha 估计与背景判断单元测试。"""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.unmult import estimate_alpha_black, estimate_alpha_white  # noqa: E402
from src.utils import estimate_background  # noqa: E402


class TestAlphaEstimate(unittest.TestCase):
    def test_black_max_channel(self):
        rgb = np.array(
            [[[0.1, 0.2, 0.3], [0.0, 0.0, 0.0], [1.0, 0.5, 0.25]]], dtype=np.float32
        )
        np.testing.assert_allclose(estimate_alpha_black(rgb), [[0.3, 0.0, 1.0]])

    def test_white_one_minus_min(self):
        rgb = np.array(
            [[[0.7, 0.8, 0.9], [1.0, 1.0, 1.0], [0.0, 0.4, 0.6]]], dtype=np.float32
        )
        np.testing.assert_allclose(estimate_alpha_white(rgb), [[0.3, 0.0, 1.0]])


class TestBackgroundDetect(unittest.TestCase):
    def test_black(self):
        rgb = np.zeros((10, 10, 3), dtype=np.float32)
        self.assertEqual(estimate_background(rgb), "black")

    def test_white(self):
        rgb = np.ones((10, 10, 3), dtype=np.float32)
        self.assertEqual(estimate_background(rgb), "white")

    def test_unknown(self):
        # 边缘为中性灰：无法判断
        rgb = np.full((10, 10, 3), 0.5, dtype=np.float32)
        self.assertEqual(estimate_background(rgb), "unknown")


if __name__ == "__main__":
    unittest.main()

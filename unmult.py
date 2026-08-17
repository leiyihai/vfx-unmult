#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""VFX UnMult 独立批处理工具 — 命令行入口。

用法示例：
    python unmult.py --mode black
    python unmult.py --mode white
    python unmult.py --mode auto
    python unmult.py --mode black --defringe 0.5

把图片放进 input/，输出写到 output/（自动创建）。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.processor import MODES, run_batch

DEFAULT_INPUT = Path(__file__).resolve().parent / "input"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "output"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="unmult",
        description="VFX 图片批处理：去黑底 / 去白底，输出透明 PNG。",
    )
    parser.add_argument(
        "--mode",
        choices=MODES,
        default="auto",
        help="处理模式：black=去黑底, white=去白底, auto=自动判断（默认 auto）",
    )
    parser.add_argument(
        "--defringe",
        type=float,
        default=0.0,
        metavar="0.0-1.0",
        help="边缘描边清理强度，0.0 关闭（默认 0.0）；遇到黑边/白边可调大",
    )
    parser.add_argument(
        "--rebuild-alpha",
        action="store_true",
        help="忽略输入自带 Alpha，重新计算",
    )
    parser.add_argument(
        "--no-overwrite",
        action="store_true",
        help="输出文件已存在时跳过，不覆盖（默认覆盖）",
    )
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="输入文件夹（默认 ./input）")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="输出文件夹（默认 ./output）")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    ok, failed = run_batch(
        args.input,
        args.output,
        args.mode,
        defringe_strength=args.defringe,
        rebuild_alpha=args.rebuild_alpha,
        no_overwrite=args.no_overwrite,
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

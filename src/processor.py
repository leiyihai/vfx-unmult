"""批处理编排：单文件处理、目录批处理、日志（开发计划 §17-§19）。"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from pathlib import Path

import numpy as np

from .unmult import black_unmult, white_unmult
from .utils import SUPPORTED_EXTENSIONS, estimate_background, load_image, save_png

logger = logging.getLogger("unmult")

MODES = ("black", "white", "auto")


def process_file(
    src_path: Path,
    out_path: Path,
    mode: str,
    defringe_strength: float = 0.0,
    rebuild_alpha: bool = False,
    no_overwrite: bool = False,
) -> tuple[bool, str]:
    """处理单张图片，返回 (成功?, 说明)。失败抛出前已被捕获，错误不中断批处理。"""
    if no_overwrite and out_path.exists():
        return True, "SKIP (already exists)"

    rgb, input_alpha = load_image(src_path)

    # Auto 模式：先根据边缘判断背景色
    if mode == "auto":
        bg = estimate_background(rgb)
        if bg == "unknown":
            return False, "无法自动判断背景颜色，请使用 --mode black 或 --mode white"
        effective = bg
    else:
        effective = mode

    if effective == "black":
        rgb_out, alpha = black_unmult(
            rgb, input_alpha, defringe_strength, rebuild_alpha
        )
    else:
        rgb_out, alpha = white_unmult(
            rgb, input_alpha, defringe_strength, rebuild_alpha
        )

    rgba = np.concatenate([rgb_out, alpha[..., None]], axis=-1)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_png(rgba, out_path)
    return True, f"OK ({effective})"


def run_batch(
    input_dir: Path,
    output_dir: Path,
    mode: str,
    defringe_strength: float = 0.0,
    rebuild_alpha: bool = False,
    no_overwrite: bool = False,
    write_log: bool = True,
) -> tuple[int, int]:
    """处理 input_dir 下全部支持的图片，返回 (成功数, 失败数)。"""
    if mode not in MODES:
        raise ValueError(f"未知模式: {mode!r}，可选 {MODES}")

    files = sorted(
        p
        for p in Path(input_dir).iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    total = len(files)
    ok = 0
    failed = 0

    log_path = Path(output_dir) / "process.log"
    if write_log:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n=== {datetime.now():%Y-%m-%d %H:%M:%S} | mode={mode} ===\n")

    if total == 0:
        print(f"input 文件夹中未找到支持的图片（{', '.join(sorted(SUPPORTED_EXTENSIONS))}）")
        if write_log:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write("no files found\n")
        return 0, 0

    for i, src in enumerate(files, 1):
        out = Path(output_dir) / (src.stem + ".png")
        start = time.perf_counter()
        name_disp = src.name + " " * max(0, 16 - len(src.name))
        try:
            success, msg = process_file(
                src,
                out,
                mode,
                defringe_strength=defringe_strength,
                rebuild_alpha=rebuild_alpha,
                no_overwrite=no_overwrite,
            )
            elapsed = time.perf_counter() - start
            if success:
                ok += 1
                status = "OK"
                print(f"[{i}/{total}] {name_disp} {status}")
            else:
                failed += 1
                status = "ERROR"
                print(f"[{i}/{total}] {name_disp} {status}  {msg}")
            if write_log:
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(f"{src.name} | {mode} | {elapsed:.3f}s | {status}"
                            + (f" | {msg}" if msg != "OK" else "") + "\n")
        except Exception as exc:  # noqa: BLE001 —— 单张失败不允许中断整个批处理
            failed += 1
            elapsed = time.perf_counter() - start
            status = "ERROR"
            print(f"[{i}/{total}] {name_disp} {status}  {exc}")
            if write_log:
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(f"{src.name} | {mode} | {elapsed:.3f}s | ERROR | {exc}\n")

    print()
    print("Done.")
    print(f"{ok} succeeded, {failed} failed")
    print(f"Output: {Path(output_dir).resolve()}/")
    return ok, failed

"""Automatic peak-motion highlight detector for arbitrary local clips."""

import glob
import os
import subprocess

from PIL import Image, ImageChops, ImageStat
from .builder import get_ffmpeg


def find_peak_motion_second(video_path: str, work_dir: str, clip_len: float = 9.0) -> tuple[float, float, float]:
    """Sample 1fps frames and return (start_sec, duration, peak_sec)."""
    os.makedirs(work_dir, exist_ok=True)
    for f in glob.glob(os.path.join(work_dir, "*.jpg")):
        os.remove(f)

    cmd = [
        get_ffmpeg(), "-y", "-hide_banner", "-loglevel", "error",
        "-i", video_path,
        "-vf", "fps=1,scale=160:-1",
        "-q:v", "6",
        os.path.join(work_dir, "f_%04d.jpg"),
    ]
    subprocess.run(cmd, check=False)
    frames = sorted(glob.glob(os.path.join(work_dir, "f_*.jpg")))
    total_sec = len(frames)
    if total_sec <= clip_len:
        return 0.0, max(3.0, float(total_sec)), max(0.0, total_sec * 0.5)

    best_sec = total_sec // 2
    best_diff = -1.0
    prev = None
    for idx, fp in enumerate(frames):
        im = Image.open(fp).convert("L")
        if prev is not None and 2 <= idx <= total_sec - 2:
            diff = ImageChops.difference(im, prev)
            score = sum(ImageStat.Stat(diff).mean)
            if score > best_diff:
                best_diff = score
                best_sec = idx
        prev = im

    start = max(0.0, min(float(total_sec - clip_len), best_sec - 4.0))
    return round(start, 1), clip_len, round(float(best_sec), 1)

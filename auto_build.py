"""
Drop 5 video files into ./my_clips/ and run:
    python auto_build.py --theme default
    python auto_build.py --theme aori
    python auto_build.py --theme kamikaihi
"""

import argparse
import glob
import json
import os
import sys

from src.auto_highlight import find_peak_motion_second
from src.builder import build_video

BASE = os.path.dirname(os.path.abspath(__file__))
MY_CLIPS_DIR = os.path.join(BASE, "my_clips")

THEMES = {
    "default": {
        "header_line1": "ドラレコが捉えた",
        "header_line2": "衝撃の瞬間 TOP5",
        "caption_sub": "衝撃の瞬間を見逃すな！",
        "narration_tpl": "第{rank}位！ドラレコが捉えた衝撃の瞬間をご覧ください！",
        "replay_lines": ["スローでもう一度！", "この一瞬がヤバすぎる…"],
    },
    "aori": {
        "header_line1": "ドラレコが捉えた",
        "header_line2": "ヤバいあおり運転 TOP5",
        "caption_sub": "危険すぎる割り込み・幅寄せ！",
        "narration_tpl": "第{rank}位！これは完全にアウト、危険すぎるあおり運転の瞬間です！",
        "replay_lines": ["0.5倍速でもう一度！", "あまりにも危険すぎる運転…"],
    },
    "kamikaihi": {
        "header_line1": "ドラレコが捉えた",
        "header_line2": "奇跡の神回避 TOP5",
        "caption_sub": "あと1秒遅ければ大事故だった…",
        "narration_tpl": "第{rank}位！一瞬の判断が命を救った、奇跡の神回避をご覧ください！",
        "replay_lines": ["スローで神回避を確認！", "紙一重のスーパー判断！"],
    },
}


def main():
    parser = argparse.ArgumentParser(description="Auto-detect highlights from ./my_clips/ and build TOP5 Shorts.")
    parser.add_argument("--theme", choices=list(THEMES.keys()), default="default", help="Theme preset")
    parser.add_argument("--clips-dir", default=MY_CLIPS_DIR, help="Directory containing 5 video files")
    parser.add_argument("-o", "--output", default=os.path.join(BASE, "auto_output_top5.mp4"), help="Output MP4 path")
    parser.add_argument("--config-only", action="store_true", help="Only generate auto_config.json without rendering")
    args = parser.parse_args()

    os.makedirs(args.clips_dir, exist_ok=True)
    exts = ("*.mp4", "*.webm", "*.mov", "*.mkv", "*.ogv")
    files = []
    for e in exts:
        files.extend(glob.glob(os.path.join(args.clips_dir, e)))
    files = sorted(files)[:5]

    if len(files) < 5:
        print(f"[INFO] {args.clips_dir} に動画ファイルを5本入れてください（現在 {len(files)} 本）。")
        print("ファイル名の昇順が 5位 → 4位 → 3位 → 2位 → 1位 になります（例: 5_xxx.mp4 〜 1_xxx.mp4）。")
        sys.exit(1)

    theme = THEMES[args.theme]
    scan_dir = os.path.join(BASE, "work_auto_scan")
    items = []

    for idx, fp in enumerate(files):
        rank = 5 - idx
        name = os.path.splitext(os.path.basename(fp))[0]
        print(f"Scanning rank {rank}: {os.path.basename(fp)} ...")
        clip_len = 8.5 if rank <= 3 else 9.0
        start, dur, peak = find_peak_motion_second(fp, scan_dir, clip_len=clip_len)

        item = {
            "rank": rank,
            "clip": fp,
            "start": start,
            "duration": dur,
            "crop_x": 0.5,
            "short_label": name[:10],
            "caption_lines": [f"第{rank}位：{name[:14]}", theme["caption_sub"]],
            "narration": theme["narration_tpl"].format(rank=rank),
        }
        if rank <= 3 and peak >= 1.0:
            item["replay"] = {
                "start": max(start, peak - 0.8),
                "duration": 1.5,
                "speed": 0.5,
            }
            item["replay_caption_lines"] = theme["replay_lines"]
        items.append(item)

    cfg = {
        "header_line1": theme["header_line1"],
        "header_line2": theme["header_line2"],
        "voice": "ja-JP-KeitaNeural",
        "voice_rate": "+18%",
        "bgm_volume": 0.16,
        "items": items,
    }
    cfg_path = os.path.join(BASE, "auto_config.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    print(f"Saved auto config -> {cfg_path}")

    if not args.config_only:
        build_video(cfg_path, args.output, base_dir=BASE)


if __name__ == "__main__":
    main()

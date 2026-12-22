"""CLI entry point to build a 9:16 TOP5 YouTube Shorts video from a JSON config."""

import argparse
import os
from src.builder import build_video

BASE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser(description="Build a TOP5 YouTube Shorts MP4 from config JSON.")
    parser.add_argument(
        "config",
        nargs="?",
        default=os.path.join(BASE, "templates", "demo_wikimedia.json"),
        help="Path to JSON configuration file",
    )
    parser.add_argument(
        "-o", "--output",
        default=os.path.join(BASE, "output_top5_shorts.mp4"),
        help="Output MP4 path",
    )
    args = parser.parse_args()
    build_video(args.config, args.output, base_dir=BASE)


if __name__ == "__main__":
    main()

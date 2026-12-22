"""FFmpeg video assembly pipeline for 9:16 TOP5 Shorts."""

import json
import os
import subprocess
import imageio_ffmpeg

from .audio import generate_tension_bgm, generate_transition_sfx, synthesize_tts
from .renderer import H, HEADER_H, VIDEO_H, W, create_overlay_png

FPS = 30


def get_ffmpeg() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def run_ffmpeg(args: list[str]):
    cmd = [get_ffmpeg(), "-y", "-hide_banner", "-loglevel", "error"] + args
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed:\n{proc.stderr}")


def validate_config(cfg: dict):
    for key in ("header_line1", "header_line2", "items"):
        if key not in cfg:
            raise ValueError(f"Missing required config key: {key}")
    if not isinstance(cfg["items"], list) or len(cfg["items"]) == 0:
        raise ValueError("Config 'items' must be a non-empty list.")
    ranks = [item["rank"] for item in cfg["items"]]
    if len(set(ranks)) != len(ranks):
        raise ValueError("Duplicate rank values found in config.")


def build_video(config_path: str, out_mp4: str, base_dir: str | None = None):
    base_dir = base_dir or os.path.dirname(os.path.abspath(config_path))
    with open(config_path, encoding="utf-8") as f:
        cfg = json.load(f)
    validate_config(cfg)

    work = os.path.join(base_dir, "work_v2")
    os.makedirs(work, exist_ok=True)
    ffmpeg_exe = get_ffmpeg()

    sfx_normal = generate_transition_sfx(os.path.join(work, "sfx_normal.wav"), duration=0.30, freq_start=520, freq_end=780)
    sfx_rank1 = generate_transition_sfx(os.path.join(work, "sfx_rank1.wav"), duration=0.45, freq_start=440, freq_end=1040)
    sfx_replay = generate_transition_sfx(os.path.join(work, "sfx_replay.wav"), duration=0.32, freq_start=760, freq_end=340)

    items = sorted(cfg["items"], key=lambda x: x["rank"], reverse=True)
    seg_files = []
    total_duration = 0.0

    for item in items:
        r = item["rank"]
        clip_path = item["clip"]
        if not os.path.isabs(clip_path):
            clip_path = os.path.join(base_dir, clip_path)

        start = float(item["start"])
        dur = float(item["duration"])
        crop_x_ratio = float(item.get("crop_x", 0.5))

        ov_png = create_overlay_png(cfg, r, os.path.join(work, f"overlay_{r}.png"), is_replay=False)
        tts_mp3 = synthesize_tts(
            item["narration"],
            os.path.join(work, f"tts_{r}.mp3"),
            ffmpeg_exe=ffmpeg_exe,
            voice=cfg.get("voice", "ja-JP-KeitaNeural"),
            rate=cfg.get("voice_rate", "+18%"),
        )

        seg_mp4 = os.path.join(work, f"seg_{r}_main.mp4")
        sfx_path = sfx_rank1 if r == 1 else sfx_normal

        vf = (
            f"[0:v]scale=w=-2:h={VIDEO_H}:flags=lanczos,"
            f"crop={W}:{VIDEO_H}:'(iw-{W})*{crop_x_ratio:.3f}':0,"
            f"pad={W}:{H}:0:{HEADER_H}:black,fps={FPS},setsar=1[bg];"
            f"[bg][1:v]overlay=0:0:format=auto[vout]"
        )
        af = (
            f"[2:a]volume=0.85,aresample=44100[sfx];"
            f"[3:a]adelay=180|180,volume=1.40,aresample=44100[tts];"
            f"[sfx][tts]amix=inputs=2:duration=longest:dropout_transition=0,"
            f"apad,atrim=0:{dur:.2f}[aout]"
        )

        run_ffmpeg(
            [
                "-ss", f"{start:.2f}",
                "-t", f"{dur:.2f}",
                "-i", clip_path,
                "-loop", "1", "-t", f"{dur:.2f}", "-i", ov_png,
                "-i", sfx_path,
                "-i", tts_mp3,
                "-filter_complex", f"{vf};{af}",
                "-map", "[vout]",
                "-map", "[aout]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                "-t", f"{dur:.2f}",
                seg_mp4,
            ]
        )
        print(f"Built rank {r} main ({dur:.1f}s)")
        seg_files.append(seg_mp4)
        total_duration += dur

        rep = item.get("replay")
        if rep:
            rep_start = float(rep["start"])
            rep_src_dur = float(rep["duration"])
            rep_speed = float(rep.get("speed", 0.5))
            rep_out_dur = rep_src_dur / rep_speed

            ov_rep = create_overlay_png(cfg, r, os.path.join(work, f"overlay_{r}_replay.png"), is_replay=True, replay_speed=rep_speed)
            rep_mp4 = os.path.join(work, f"seg_{r}_replay.mp4")
            pts_factor = 1.0 / rep_speed
            vf_rep = (
                f"[0:v]setpts={pts_factor:.3f}*PTS,"
                f"scale=w=-2:h={VIDEO_H}:flags=lanczos,"
                f"crop={W}:{VIDEO_H}:'(iw-{W})*{crop_x_ratio:.3f}':0,"
                f"pad={W}:{H}:0:{HEADER_H}:black,fps={FPS},setsar=1[bg];"
                f"[bg][1:v]overlay=0:0:format=auto[vout]"
            )
            af_rep = f"[2:a]volume=0.80,aresample=44100,apad,atrim=0:{rep_out_dur:.2f}[aout]"

            run_ffmpeg(
                [
                    "-ss", f"{rep_start:.2f}",
                    "-t", f"{rep_src_dur:.2f}",
                    "-i", clip_path,
                    "-loop", "1", "-t", f"{rep_out_dur:.2f}", "-i", ov_rep,
                    "-i", sfx_replay,
                    "-filter_complex", f"{vf_rep};{af_rep}",
                    "-map", "[vout]",
                    "-map", "[aout]",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                    "-t", f"{rep_out_dur:.2f}",
                    rep_mp4,
                ]
            )
            print(f"  + Built rank {r} slow-mo replay ({rep_out_dur:.1f}s @ {rep_speed}x)")
            seg_files.append(rep_mp4)
            total_duration += rep_out_dur

    concat_txt = os.path.join(work, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for s in seg_files:
            f.write(f"file '{s.replace(chr(92), '/')}'\n")

    raw_concat = os.path.join(work, "concat_no_bgm.mp4")
    run_ffmpeg(["-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", raw_concat])

    bgm_path = None
    for cand in ("bgm.mp3", "bgm.wav", "bgm.m4a"):
        p = os.path.join(base_dir, cand)
        if os.path.exists(p):
            bgm_path = p
            break
    if not bgm_path:
        bgm_path = generate_tension_bgm(os.path.join(work, "auto_bgm.wav"), duration=total_duration + 3.0)

    bgm_vol = float(cfg.get("bgm_volume", 0.16))
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    run_ffmpeg(
        [
            "-i", raw_concat,
            "-stream_loop", "-1", "-i", bgm_path,
            "-filter_complex",
            f"[1:a]volume={bgm_vol:.2f},aresample=44100,atrim=0:{total_duration:.2f}[bgm];"
            f"[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=0[aout]",
            "-map", "0:v",
            "-map", "[aout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            out_mp4,
        ]
    )
    print(f"SUCCESS: Final {total_duration:.1f}s Shorts video saved -> {out_mp4}")
    return out_mp4

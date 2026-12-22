"""Unit tests for overlay rendering, procedural audio, and config validation."""

import json
import os
import wave
from PIL import Image
import pytest

from src.audio import generate_tension_bgm, generate_transition_sfx
from src.builder import validate_config
from src.renderer import H, W, create_overlay_png

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_all_templates_are_valid():
    tpl_dir = os.path.join(BASE, "templates")
    files = [f for f in os.listdir(tpl_dir) if f.endswith(".json")]
    assert len(files) >= 3
    for fn in files:
        with open(os.path.join(tpl_dir, fn), encoding="utf-8") as f:
            cfg = json.load(f)
        validate_config(cfg)
        assert len(cfg["items"]) == 5


def test_validate_config_rejects_duplicates():
    bad = {
        "header_line1": "A",
        "header_line2": "B",
        "items": [{"rank": 1}, {"rank": 1}],
    }
    with pytest.raises(ValueError):
        validate_config(bad)


def test_overlay_png_normal_and_replay(tmp_path):
    with open(os.path.join(BASE, "templates", "theme_aori_top5.json"), encoding="utf-8") as f:
        cfg = json.load(f)

    normal_png = tmp_path / "ov_normal.png"
    replay_png = tmp_path / "ov_replay.png"

    create_overlay_png(cfg, current_rank=3, out_path=str(normal_png), is_replay=False)
    create_overlay_png(cfg, current_rank=1, out_path=str(replay_png), is_replay=True, replay_speed=0.5)

    for p in (normal_png, replay_png):
        assert p.exists()
        im = Image.open(p)
        assert im.size == (W, H)
        assert im.mode == "RGBA"


def test_sfx_and_bgm_wav_generation(tmp_path):
    sfx = tmp_path / "sfx.wav"
    bgm = tmp_path / "bgm.wav"

    generate_transition_sfx(str(sfx), duration=0.3)
    generate_tension_bgm(str(bgm), duration=2.0)

    with wave.open(str(sfx), "r") as wf:
        assert wf.getframerate() == 44100
        assert wf.getnframes() > 10000

    with wave.open(str(bgm), "r") as wf:
        assert wf.getframerate() == 44100
        assert wf.getnframes() >= 88000

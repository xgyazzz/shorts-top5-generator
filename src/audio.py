"""Procedural SFX, dark-pulse BGM synthesizer, and resilient Japanese TTS."""

import asyncio
import math
import os
import struct
import subprocess
import wave

import edge_tts


def generate_transition_sfx(out_wav: str, duration: float = 0.35, freq_start: float = 520, freq_end: float = 880):
    sr = 44100
    n = int(sr * duration)
    os.makedirs(os.path.dirname(os.path.abspath(out_wav)), exist_ok=True)
    with wave.open(out_wav, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(n):
            t = i / sr
            env = math.exp(-t * 11.0)
            freq = freq_start + (freq_end - freq_start) * (t / duration)
            val = (
                0.55 * math.sin(2 * math.pi * freq * t)
                + 0.25 * math.sin(2 * math.pi * freq * 1.5 * t)
                + 0.20 * math.sin(2 * math.pi * 110 * t) * math.exp(-t * 20.0)
            )
            sample = max(-32767, min(32767, int(val * env * 22000)))
            frames += struct.pack("<h", sample)
        wf.writeframes(frames)
    return out_wav


def generate_tension_bgm(out_wav: str, duration: float = 65.0, bpm: int = 124):
    """Synthesize a clean, punchy dark-pulse BGM loop for TOP5 Shorts."""
    sr = 44100
    n = int(sr * duration)
    beat_sec = 60.0 / bpm
    bass_notes = [55.0, 55.0, 65.41, 49.0]  # A1, A1, C2, G1
    arp_notes = [220.0, 261.63, 329.63, 261.63, 246.94, 293.66, 329.63, 293.66]

    os.makedirs(os.path.dirname(os.path.abspath(out_wav)), exist_ok=True)
    with wave.open(out_wav, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(n):
            t = i / sr
            beat_idx = int(t / beat_sec)
            beat_pos = (t % beat_sec) / beat_sec
            bar_idx = (beat_idx // 4) % len(bass_notes)
            eighth_idx = int(t / (beat_sec / 2.0)) % len(arp_notes)
            eighth_pos = (t % (beat_sec / 2.0)) / (beat_sec / 2.0)

            kick_env = math.exp(-beat_pos * 18.0)
            kick_freq = 45.0 + 95.0 * math.exp(-beat_pos * 28.0)
            kick = 0.42 * math.sin(2 * math.pi * kick_freq * beat_pos * beat_sec) * kick_env

            bf = bass_notes[bar_idx]
            bass_env = 0.4 + 0.6 * math.exp(-eighth_pos * 5.0)
            bass = 0.30 * (math.sin(2 * math.pi * bf * t) + 0.35 * math.sin(4 * math.pi * bf * t)) * bass_env

            af = arp_notes[eighth_idx]
            arp_env = math.exp(-eighth_pos * 7.5)
            arp = 0.16 * math.sin(2 * math.pi * af * t) * arp_env

            val = kick + bass + arp
            sample = max(-32767, min(32767, int(val * 16000)))
            frames += struct.pack("<h", sample)
        wf.writeframes(frames)
    return out_wav


async def _synth_edge_tts(text: str, out_mp3: str, voice: str, rate: str, ffmpeg_exe: str):
    if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 1000:
        return
    last_err = None
    for attempt in range(4):
        try:
            comm = edge_tts.Communicate(text, voice=voice, rate=rate)
            await comm.save(out_mp3)
            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 1000:
                return
        except Exception as e:
            last_err = e
            await asyncio.sleep(1.5 * (attempt + 1))

    if os.name == "nt":
        print(f"  [WARN] Edge-TTS unavailable ({last_err}), falling back to Windows SAPI5 TTS...")
        tmp_wav = out_mp3 + ".wav"
        safe_txt = text.replace("'", "''").replace('"', "")
        ps_cmd = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$s.Rate = 2; "
            f"$s.SetOutputToWaveFile('{tmp_wav}'); "
            f"$s.Speak('{safe_txt}'); "
            "$s.Dispose();"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], check=True)
        subprocess.run(
            [ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error", "-i", tmp_wav, "-c:a", "libmp3lame", "-b:a", "128k", out_mp3],
            check=True,
        )
        if os.path.exists(tmp_wav):
            os.remove(tmp_wav)
        return

    raise RuntimeError(f"TTS failed after retries: {last_err}")


def synthesize_tts(text: str, out_mp3: str, ffmpeg_exe: str, voice: str = "ja-JP-KeitaNeural", rate: str = "+18%"):
    if os.name == "nt":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(_synth_edge_tts(text, out_mp3, voice=voice, rate=rate, ffmpeg_exe=ffmpeg_exe))
    return out_mp3

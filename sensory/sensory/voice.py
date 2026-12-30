"""Spoken lines for the code-made kids videos: Kokoro (local, Apache-2.0) voice af_heart, cached as WAV.

ensure({"one": "One!", ...}, "train") -> {"one": Path(.../train/one.wav), ...}
Missing lines are synthesized in one batch with the Kokoro model of history_channel (its venv has kokoro_onnx).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOICE_ROOT = ROOT / "assets" / "audio" / "voiceover" / "en"
HC = ROOT / "history_channel"
VOICE, SPEED = "af_heart", 0.72      # 30.12.2026 owner: 0.92 too fast for toddlers (~5 syllables/s); owner chose 0.72

_SCRIPT = r"""
import json, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
jobs = json.loads(sys.argv[1])
k = Kokoro(sys.argv[2], sys.argv[3])
for text, out in jobs:
    s, sr = k.create(text, voice=sys.argv[4], speed=float(sys.argv[5]), lang="en-us")
    s = np.asarray(s, np.float32)
    s = s / max(1e-6, float(np.abs(s).max())) * 0.89          # same peak level for every line
    pad = np.zeros(int(sr * 0.05), np.float32)
    sf.write(out, np.concatenate([pad, s, pad]), sr)
"""


def ensure(lines: dict[str, str], folder: str) -> dict[str, Path]:
    d = VOICE_ROOT / (folder if SPEED == 0.92 else f"{folder}_s{round(SPEED * 100)}")   # old 0.92 cache stays for old videos
    d.mkdir(parents=True, exist_ok=True)
    out = {k: d / f"{k}.wav" for k in lines}
    todo = [(lines[k], str(p)) for k, p in out.items() if not p.exists()]
    if todo:
        subprocess.run([str(HC / ".venv/bin/python"), "-c", _SCRIPT, json.dumps(todo),
                        str(HC / "models/kokoro-v1.0.onnx"), str(HC / "models/voices-v1.0.bin"), VOICE, str(SPEED)],
                       check=True)
    return out


def duration(p: Path) -> float:
    import soundfile as sf
    return sf.info(str(p)).duration


def mix(music_wav: Path, cues: list[tuple[Path, float, float]], total: float, out_wav: Path, music_vol=0.5):
    """music + [(wav, start_s, volume)] → loudness-normalized WAV."""
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(music_wav)]
    for f, _, _ in cues:
        cmd += ["-i", str(f)]
    parts = [f"[0:a]aresample=44100,volume={music_vol}[m]"]
    for k, (_, t, v) in enumerate(cues, start=1):
        ms = int(max(0, t) * 1000)
        parts.append(f"[{k}:a]aresample=44100,adelay={ms}|{ms},volume={v}[v{k}]")
    parts.append("[m]" + "".join(f"[v{k}]" for k in range(1, len(cues) + 1)) +
                 f"amix=inputs={len(cues) + 1}:normalize=0,atrim=0:{total:.2f},loudnorm=I=-16:TP=-1.5[a]")
    script = out_wav.with_suffix(".filter.txt")
    script.write_text(";".join(parts))          # long filter graphs: pass via file
    cmd += ["-filter_complex_script", str(script), "-map", "[a]", "-ar", "44100", "-ac", "2", str(out_wav)]
    subprocess.run(cmd, check=True)
    script.unlink(missing_ok=True)

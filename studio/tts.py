"""Narration providers. Each writes one 48 kHz mono WAV per scene.

  file   - human-recorded WAVs dropped into narration/<scene_id>.wav (production)
  flite  - CMU Flite built into many FFmpeg builds; classic (non-neural) synthesis,
           permissive licence; robotic, suitable for drafts / timing
  sapi   - Windows built-in speech (System.Speech) via PowerShell; drafts only
           until the voice licence is confirmed for commercial publishing

Generated narration is cached by text+voice hash, so edits only re-synthesise
the scenes that changed.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .util import StudioError, media_duration, read_json, run_ffmpeg, sha1, write_json

SAMPLE_RATE = 48000


def _post(raw: Path, out: Path, tempo: float) -> None:
    """Normalise any provider's output to 48 kHz mono, optional tempo, light padding trim."""
    filters = [f"aresample={SAMPLE_RATE}"]
    if tempo and abs(tempo - 1.0) > 1e-3:
        filters.append(f"atempo={tempo}")
    filters += ["silenceremove=start_periods=1:start_threshold=-50dB",
                "areverse", "silenceremove=start_periods=1:start_threshold=-50dB", "areverse",
                "highpass=f=70", "acompressor=threshold=-20dB:ratio=3:attack=5:release=120"]
    run_ffmpeg(["-i", str(raw), "-af", ",".join(filters), "-ac", "1", str(out)])


def _flite(text: str, voice: dict, workdir: Path, raw: Path) -> None:
    txt = workdir / "_tts.txt"
    txt.write_text(text, encoding="utf-8")
    # Relative filenames avoid FFmpeg filter-graph escaping problems with Windows paths.
    run_ffmpeg(["-f", "lavfi", "-i", f"flite=textfile={txt.name}:voice={voice.get('voice', 'slt')}",
                raw.name], cwd=workdir)
    txt.unlink(missing_ok=True)


def _sapi(text: str, voice: dict, workdir: Path, raw: Path) -> None:
    ps = shutil.which("powershell") or shutil.which("pwsh")
    if not ps:
        raise StudioError("SAPI provider needs Windows PowerShell.")
    txt = workdir / "_tts.txt"
    txt.write_text(text, encoding="utf-8")
    script = (
        "Add-Type -AssemblyName System.Speech;"
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "if ($env:STUDIO_VOICE) { $s.SelectVoice($env:STUDIO_VOICE) };"
        "$s.Rate = [int]$env:STUDIO_RATE;"
        "$s.SetOutputToWaveFile($env:STUDIO_OUT);"
        "$s.Speak([IO.File]::ReadAllText($env:STUDIO_TXT));"
        "$s.Dispose()"
    )
    env = dict(os.environ, STUDIO_TXT=str(txt), STUDIO_OUT=str(raw),
               STUDIO_VOICE=voice.get("voice", ""), STUDIO_RATE=str(voice.get("rate", -1)))
    proc = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", script],
                          env=env, capture_output=True, text=True)
    txt.unlink(missing_ok=True)
    if proc.returncode != 0 or not raw.exists():
        raise StudioError(f"SAPI synthesis failed: {proc.stderr.strip()}")


PROVIDERS = {"flite": _flite, "sapi": _sapi}


def narrate(project, script: dict, force: bool = False) -> dict:
    """Produce narration/<scene>.wav for every scene; return {scene_id: seconds}."""
    voice = script.get("voice") or {"provider": "file"}
    provider = voice.get("provider", "file")
    ndir: Path = project.narration_dir
    ndir.mkdir(parents=True, exist_ok=True)
    cache_file = ndir / "cache.json"
    cache = read_json(cache_file) if cache_file.exists() else {}
    durations = {}

    for sc in script["scenes"]:
        text = sc.get("narration", "").strip()
        out = ndir / f"{sc['id']}.wav"
        if not text:
            durations[sc["id"]] = 0.0
            continue
        if provider == "file":
            if not out.exists():
                raise StudioError(f"Missing recording {out} (voice.provider is 'file').")
        else:
            key = sha1(provider, voice, text)
            if force or cache.get(sc["id"]) != key or not out.exists():
                fn = PROVIDERS.get(provider)
                if not fn:
                    raise StudioError(f"Unknown voice provider '{provider}'.")
                raw = ndir / f"_{sc['id']}_raw.wav"
                fn(text, voice, ndir, raw)
                _post(raw, out, float(voice.get("tempo", 1.0)))
                raw.unlink(missing_ok=True)
                cache[sc["id"]] = key
                print(f"  narrated {sc['id']}")
        durations[sc["id"]] = media_duration(out)
    write_json(cache_file, cache)
    return durations

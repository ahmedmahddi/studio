"""Generate the studio's sound effects in-house with FFmpeg's audio synthesis (no samples, no
downloads), so every effect is owned outright. Deterministic: the noise sources are seeded.

    python tools/make_sfx.py projects/<id>/assets/sfx

Each effect is a short 48 kHz stereo WAV, peak-normalised to about -3 dBFS; the edit plan's
`sfx` list sets the level of each placement.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.util import run_ffmpeg  # noqa: E402

# name -> (duration s, lavfi source, filter chain), described in plain words for the register
SFX = {
    "whoosh": (1.4, "anoisesrc=d={d}:c=pink:r=48000:s=11:a=0.9",
               "highpass=f=180,lowpass=f=2600,afade=t=in:d=0.85:curve=exp,afade=t=out:st=0.85:d=0.55:curve=exp",
               "soft air whoosh for chapter transitions (filtered pink noise, swelling and falling)"),
    "impact": (3.2, "aevalsrc='0.9*sin(2*PI*48*t)*exp(-1.6*t)+0.35*sin(2*PI*96*t)*exp(-2.6*t)':s=48000:d={d}",
               "lowpass=f=400,aecho=0.8:0.6:60|130:0.35|0.22,afade=t=out:st=2.4:d=0.8",
               "deep, soft cinematic hit under the title (decaying low sine with a short room echo)"),
    "shutter": (0.35, "aevalsrc='(random(0)*2-1)*(exp(-260*t)+0.8*gte(t,0.075)*exp(-300*(t-0.075)))':s=48000:d={d}",
                "highpass=f=1400,lowpass=f=9000",
                "camera shutter click (two filtered noise transients)"),
    "page": (0.9, "aevalsrc='(random(0)*2-1)*pow(0.5+0.5*sin(2*PI*11*t+2*sin(2*PI*3*t)),2)*sin(PI*t/0.9)':s=48000:d={d}",
             "bandpass=f=3800:width_type=q:w=0.8,highpass=f=900",
             "paper rustle / page turn (band-passed noise with an irregular flutter)"),
    "tick": (4.2, "aevalsrc='(random(0)*2-1)*exp(-500*mod(t,0.6))*0.8+0.25*sin(2*PI*2400*t)*exp(-900*mod(t,0.6))':s=48000:d={d}",
             "highpass=f=700,afade=t=out:st=3.0:d=1.2",
             "slow clock ticks (once every 0.6 s, fading)"),
    "chime": (4.5, "aevalsrc='(0.32*sin(2*PI*880*t)+0.22*sin(2*PI*1318.5*t)+0.12*sin(2*PI*1760*t))"
                   "*(1-exp(-6*t))*exp(-0.7*t)*(0.85+0.15*sin(2*PI*5*t))':s=48000:d={d}",
              "aecho=0.8:0.7:180|340:0.3|0.2,afade=t=out:st=3.4:d=1.1",
              "warm shimmering chime for the 'golden thread' reveal (A major triad with tremolo)"),
    "hum": (5.0, "aevalsrc='0.5*sin(2*PI*110*t)*(0.6+0.4*gt(sin(2*PI*1.7*t),0))+0.2*sin(2*PI*220*t)':s=48000:d={d}",
            "lowpass=f=900,afade=t=in:d=0.8,afade=t=out:st=3.8:d=1.2",
            "low pulsing machine hum for the brain-scanner scene"),
    "wind": (9.0, "anoisesrc=d={d}:c=brown:r=48000:s=23:a=0.9",
             "lowpass=f=700,highpass=f=60,tremolo=f=0.25:d=0.5,afade=t=in:d=2.5,afade=t=out:st=6.0:d=3.0",
             "soft wind over the fog for the ending (brown noise with a slow swell)"),
}


def _peak_db(path: Path) -> float:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"max_volume: (-?[\d.]+) dB", r.stderr)
    return float(m.group(1)) if m else 0.0


def make(out_dir: Path) -> dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    made = {}
    for name, (d, src, chain, desc) in SFX.items():
        out = out_dir / f"{name}.wav"
        tmp = out_dir / f"_{name}.wav"
        run_ffmpeg(["-f", "lavfi", "-i", src.format(d=d), "-af", f"{chain},aformat=channel_layouts=stereo",
                    "-ar", "48000", "-t", str(d), str(tmp)])
        peak = _peak_db(tmp)                       # peak-normalise to -3 dBFS
        run_ffmpeg(["-i", str(tmp), "-af", f"volume={-3.0 - peak:.2f}dB", "-c:a", "pcm_s16le", str(out)])
        tmp.unlink()
        made[name] = desc
    return made


if __name__ == "__main__":
    for k, v in make(Path(sys.argv[1])).items():
        print(f"{k}: {v}")

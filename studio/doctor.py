"""`python -m studio doctor`: inspect this machine's tools and configuration."""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys

from .util import FONTS_DIR, PROJECTS_DIR, free_disk_gb


def doctor() -> bool:
    ok = True

    def line(good, name, detail=""):
        nonlocal ok
        ok = ok and good is not False
        print(f"  [{ {True: 'OK  ', False: 'FAIL', None: 'INFO'}[good] }] {name}  {detail}")

    line(sys.version_info >= (3, 10), "Python >= 3.10", platform.python_version())
    line(None, "OS", platform.platform())
    line(None, "CPU cores", str(os.cpu_count()))
    disk = free_disk_gb(PROJECTS_DIR)
    line(disk > 10, "free disk > 10 GB", f"{disk:.0f} GB")
    ff = shutil.which(os.environ.get("FFMPEG", "ffmpeg"))
    line(bool(ff), "ffmpeg on PATH", ff or "install: winget install Gyan.FFmpeg")
    line(bool(shutil.which(os.environ.get("FFPROBE", "ffprobe"))), "ffprobe on PATH")
    if ff:
        filters = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        encoders = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        for name in ["xfade", "zoompan", "subtitles", "sidechaincompress", "loudnorm", "gradients",
                     "colorbalance", "vignette", "tpad"]:
            line(f" {name} " in filters, f"ffmpeg filter '{name}'")
        for enc in ["libx264", "qtrle"]:
            line(f" {enc} " in encoders, f"ffmpeg encoder {enc}")
        line(True if " flite " in filters else None, "preview voice 'flite' (optional)",
             "available" if " flite " in filters else "missing: set voice.preview_provider to 'sapi'")
    try:
        import PIL
        line(True, "Pillow", PIL.__version__)
    except ImportError:
        line(False, "Pillow", "pip install -r requirements.txt")
    line(all((FONTS_DIR / f).exists() for f in ("Inter-SemiBold.otf", "Inter-Bold.otf")), "bundled fonts")
    for var in ("DEEPGRAM_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"):
        line(None, f"env {var}", "set" if os.environ.get(var) else "not set")
    if not (os.environ.get("DEEPGRAM_API_KEY") or os.environ.get("CLOUDFLARE_API_TOKEN")):
        print("        -> no production voice configured; only draft (watermarked) renders are possible. "
              "See docs/TTS.md.")
    print("Environment OK" if ok else "Fix the FAIL items above.")
    return ok

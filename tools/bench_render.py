"""Benchmark the FFmpeg compositor against the Remotion backend on the same sequence.

    python tools/bench_render.py <project> --until 15 --plan cinematic_demo.json

Each engine runs in a child process; this parent samples the whole process tree's resident
memory every 100 ms (peak RSS) and reads CPU time of all reaped descendants. Both renders use
the preview narration, 1920x1080, and are watermarked; neither is a deliverable.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


CLK = os.sysconf("SC_CLK_TCK")


def _session_procs(sid: int) -> dict[int, tuple[int, int]]:
    """Every process in the render's session (Chrome helpers detach from the parent tree but
    stay in the session): pid -> (cpu ticks, rss kB)."""
    out = {}
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            stat = (d / "stat").read_text()
            f = stat[stat.rindex(")") + 2:].split()
            if int(f[3]) != sid:                  # field 6 (session) after pid and comm
                continue
            ticks = int(f[11]) + int(f[12])       # utime + stime
            rss = int(f[21]) * os.sysconf("SC_PAGE_SIZE") // 1024
            out[int(d.name)] = (ticks, rss)
        except (OSError, ValueError, IndexError):
            pass
    return out


def measure(cmd: list[str], clean: list[Path]) -> dict:
    import shutil
    for c in clean:                               # cold start: no cached clips or bundles
        shutil.rmtree(c, ignore_errors=True)
    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            start_new_session=True)
    peak, cpu = 0, {}
    while proc.poll() is None:
        snap = _session_procs(proc.pid)
        peak = max(peak, sum(r for _, r in snap.values()))
        for pid, (ticks, _) in snap.items():
            cpu[pid] = max(cpu.get(pid, 0), ticks)
        time.sleep(0.1)
    wall = time.perf_counter() - t0
    out = proc.stdout.read()
    if proc.returncode:
        raise SystemExit(f"{cmd} failed:\n{out[-2000:]}")
    cpu_s = sum(cpu.values()) / CLK
    return {"wall_s": round(wall, 1), "cpu_s": round(cpu_s, 1), "avg_cores_busy": round(cpu_s / wall, 2),
            "peak_rss_mb": round(peak / 1024), "processes_seen": len(cpu), "log_tail": out.strip().splitlines()[-2:]}


def probe(path: Path) -> dict:
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                   "format=duration,size,bit_rate:stream=codec_type,width,height,avg_frame_rate,nb_frames",
                                   "-of", "json", str(path)], capture_output=True, text=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    # Smoothness: share of frames identical to the previous one (held/frozen frames).
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-vf", "mpdecimate=hi=64*4:lo=64*2:frac=0.5",
                        "-loglevel", "info", "-f", "null", "-"], capture_output=True, text=True).stderr
    kept = [l for l in r.splitlines() if "frame=" in l]
    import re
    m = re.findall(r"frame=\s*(\d+)", kept[-1]) if kept else []
    total = int(v.get("nb_frames") or 0)
    distinct = int(m[-1]) if m else total
    return {"file": path.name, "size_mb": round(int(j["format"]["size"]) / 2**20, 2),
            "bitrate_kbps": round(int(j["format"]["bit_rate"]) / 1000), "duration_s": float(j["format"]["duration"]),
            "resolution": f"{v['width']}x{v['height']}", "frames": total,
            "held_frames_pct": round(100 * (1 - distinct / total), 1) if total else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--until", type=float, default=15.0)
    ap.add_argument("--plan", default="cinematic_demo.json")
    ap.add_argument("--concurrency", type=int)
    a = ap.parse_args()
    out_dir = ROOT / "projects" / a.project / "output"
    ff = f"bench_ffmpeg_{int(a.until)}s.mp4"
    rm = f"bench_remotion_{int(a.until)}s.mp4"
    ff_code = ("from studio.project import Project; from studio.render import render; from studio.tts import load_timings;"
               f"p=Project({a.project!r}); s=p.load_script(); t=load_timings(p,s,'preview');"
               f"render(p,s,t,'draft','preview',until={a.until},out_name={ff!r})")
    rm_cmd = [sys.executable, "-m", "studio", "remotion-render", a.project, "--plan", a.plan, "--preview-voice",
              "--until", str(a.until), "--out", rm] + ([f"--concurrency={a.concurrency}"] if a.concurrency else [])
    res = {"machine": {"cpus": os.cpu_count(), "platform": sys.platform,
                       "mem_gb": round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1)}}
    print("FFmpeg compositor ...", flush=True)
    res["ffmpeg"] = measure([sys.executable, "-c", ff_code], [ROOT / "projects" / a.project / "build" / "scenes"]) | probe(out_dir / ff)
    print("Remotion ...", flush=True)
    res["remotion"] = measure(rm_cmd, [ROOT / "projects" / a.project / "build" / "remotion", ROOT / "remotion" / "node_modules" / ".cache"]) | probe(out_dir / rm)
    (out_dir / "benchmark.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()

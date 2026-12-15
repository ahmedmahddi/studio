"""Narration engine and provider adapters.

Each scene is synthesised sentence by sentence and the pieces are joined with
measured pauses, so we always know exactly when every sentence starts. Where a
provider also returns word timestamps we keep those too. The result per scene:

  narration/<scene>.wav   48 kHz mono PCM
  narration/<scene>.json  {provider, voice, text, duration, sentences[], words[]|null}

Providers are classed as PRODUCTION (natural neural voices, allowed in final
renders) or PREVIEW (robotic/test voices, allowed only in preview renders).
There is no fallback between the two classes: if the production provider is
unavailable, narration fails loudly.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import wave
from pathlib import Path
from .util import StudioError, now_iso, read_json, run_ffmpeg, sha1, write_json

SAMPLE_RATE = 48000
ENGINE_VERSION = 2
SENTENCE_PAUSE = 0.28
PARAGRAPH_PAUSE = 0.5        # between chunks in paragraph mode
CHUNK_CHARS = 1800           # under the providers' 2,000-character request limit


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[\"'“‘(A-Z0-9])", text.strip())
    return [p.strip() for p in parts if p.strip()]


def chunk_paragraphs(text: str, max_chars: int = CHUNK_CHARS) -> list[tuple[int, list[str]]]:
    """Paragraph mode: group sentences into chunks voiced in one request each, so the voice keeps
    its natural flow across sentences. Blank lines in the narration mark paragraph breaks; a
    paragraph longer than `max_chars` is split at sentence boundaries. Returns
    (paragraph index, sentences) pairs."""
    chunks = []
    for p, para in enumerate(re.split(r"\n\s*\n", text.strip())):
        cur: list[str] = []
        for sent in split_sentences(para):
            if cur and len(" ".join(cur + [sent])) > max_chars:
                chunks.append((p, cur))
                cur = []
            cur.append(sent)
        if cur:
            chunks.append((p, cur))
    return chunks


def chunk_text(text: str, max_chars: int = CHUNK_CHARS) -> list[list[str]]:
    return [sents for _, sents in chunk_paragraphs(text, max_chars)]


def scene_voice(voice: dict, scene: dict) -> dict:
    """The voice settings for one scene. A scene's `speed` (0.7 to 1.3, sent to the provider, not a
    tempo change) and `expressivity` (Flux voices only) override the voice default. Expressivity is
    an integer for the whole scene, or a list with one value per paragraph, so the delivery
    follows the emotion of each passage."""
    sp = scene.get("speed")
    if sp is not None:
        if not isinstance(sp, (int, float)) or isinstance(sp, bool) or not 0.7 <= sp <= 1.3:
            raise StudioError(f"scene {scene.get('id')}: speed must be a number from 0.7 to 1.3")
        voice = dict(voice, speed=sp)
    expr = scene.get("expressivity")
    if expr is None:
        return voice
    paras = len(re.split(r"\n\s*\n", scene.get("narration", "").strip()))
    if isinstance(expr, list) and len(expr) != paras:
        raise StudioError(f"scene {scene.get('id')}: expressivity lists {len(expr)} values "
                          f"but the narration has {paras} paragraphs")
    for e in (expr if isinstance(expr, list) else [expr]):
        if not isinstance(e, int) or isinstance(e, bool) or not -2 <= e <= 2:
            raise StudioError(f"scene {scene.get('id')}: expressivity must be integers from -2 to 2")
    return dict(voice, scene_expressivity=expr)


def _chunk_voice(voice: dict, para: int) -> dict:
    expr = voice.get("scene_expressivity")
    if expr is None:
        return voice
    v = {k: x for k, x in voice.items() if k != "scene_expressivity"}
    v["expressivity"] = expr[para] if isinstance(expr, list) else expr
    return v


def _sentence_spans(sents: list[str], words: list[dict] | None, dur: float) -> list[tuple[float, float]]:
    """Start/end of each sentence inside one voiced chunk: from word timings when present
    (each sentence's first and last word), otherwise in proportion to characters."""
    counts = [len(s.split()) for s in sents]
    if words and len(words) == sum(counts):
        out, i = [], 0
        for n in counts:
            out.append((words[i]["start"], words[i + n - 1]["end"]))
            i += n
        return out
    total = sum(len(s) for s in sents) or 1
    out, t = [], 0.0
    for s in sents:
        d = dur * len(s) / total
        out.append((t, t + d))
        t += d
    return out


# ------------------------------------------------------------- providers ----
class Provider:
    name = "base"
    production = False
    raw_ext = ".wav"          # container the provider writes; FFmpeg picks its muxer from this
    metered = False           # spends a free credit/allowance: guarded by credits.py
    min_interval = 0.0          # seconds between API calls (free-tier rate limits)

    def synth(self, text: str, voice: dict, raw: Path, workdir: Path) -> list[dict] | None:
        """Write audio for `text` to `raw`; return word timings [{w,start,end}] or None."""
        raise NotImplementedError


class FliteProvider(Provider):
    """CMU Flite inside FFmpeg. Permissive licence, robotic: previews only."""
    name = "flite"

    def synth(self, text, voice, raw, workdir):
        txt = workdir / "_tts.txt"
        txt.write_text(text, encoding="utf-8")
        run_ffmpeg(["-f", "lavfi", "-i", f"flite=textfile={txt.name}:voice={voice.get('preview_voice', 'slt')}",
                    raw.name], cwd=workdir)
        txt.unlink(missing_ok=True)
        return None


class SapiProvider(Provider):
    """Windows System.Speech. Licence for commercial publishing unconfirmed: previews only."""
    name = "sapi"

    def synth(self, text, voice, raw, workdir):
        ps = shutil.which("powershell") or shutil.which("pwsh")
        if not ps:
            raise StudioError("SAPI provider needs Windows PowerShell.")
        txt = workdir / "_tts.txt"
        txt.write_text(text, encoding="utf-8")
        script = ("Add-Type -AssemblyName System.Speech;"
                  "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                  "$s.SetOutputToWaveFile($env:STUDIO_OUT);"
                  "$s.Speak([IO.File]::ReadAllText($env:STUDIO_TXT)); $s.Dispose()")
        env = dict(os.environ, STUDIO_TXT=str(txt), STUDIO_OUT=str(raw))
        proc = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", script],
                              env=env, capture_output=True, text=True)
        txt.unlink(missing_ok=True)
        if proc.returncode != 0 or not raw.exists():
            raise StudioError(f"SAPI synthesis failed: {proc.stderr.strip()}")
        return None


class TestProvider(Provider):
    """Deterministic tone-per-word voice with exact word timings, for automated
    tests. Production-class only when STUDIO_TEST_MODE=1."""
    name = "test"

    @property
    def production(self):
        return os.environ.get("STUDIO_TEST_MODE") == "1"

    def synth(self, text, voice, raw, workdir):
        import math
        import struct
        words, frames, t, timings = text.split(), bytearray(), 0.0, []
        sr = 16000
        for i, w in enumerate(words):
            d = 0.12 + 0.045 * len(w)
            n = int(d * sr)
            f = 180 + 40 * (i % 5)
            for k in range(n):
                env = min(1, k / 200, (n - k) / 200)
                frames += struct.pack("<h", int(9000 * env * math.sin(2 * math.pi * f * k / sr)))
            timings.append({"w": w, "start": round(t, 3), "end": round(t + d, 3)})
            gap = int(0.06 * sr)
            frames += b"\0\0" * gap
            t += d + 0.06
        with wave.open(str(raw), "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
            wf.writeframes(bytes(frames))
        return timings


PROVIDERS: dict[str, Provider] = {p.name: p for p in (FliteProvider(), SapiProvider(), TestProvider())}


def register(provider: Provider) -> None:
    PROVIDERS[provider.name] = provider


def get_provider(name: str) -> Provider:
    from . import tts_cloud  # noqa: F401  (registers production providers)
    if name not in PROVIDERS:
        raise StudioError(f"Unknown voice provider {name!r}. Known: {sorted(PROVIDERS)}")
    return PROVIDERS[name]


# ------------------------------------------------------------ audio utils ----
def _read_pcm(path: Path) -> bytes:
    with wave.open(str(path), "rb") as wf:
        assert wf.getframerate() == SAMPLE_RATE and wf.getnchannels() == 1 and wf.getsampwidth() == 2
        return wf.readframes(wf.getnframes())


def _normalise(raw: Path, out: Path, words: list[dict] | None, total_hint: float | None = None):
    """Resample to 48 kHz mono and trim silence. With word timings we trim to the
    first/last word exactly and shift the timings; without them we use
    FFmpeg's silence detector."""
    if words:
        start = max(0.0, words[0]["start"] - 0.04)
        end = words[-1]["end"] + 0.12
        run_ffmpeg(["-i", str(raw), "-af", f"atrim={start:.3f}:{end:.3f},asetpts=N/SR/TB,"
                    f"aresample={SAMPLE_RATE}", "-ac", "1", "-sample_fmt", "s16", str(out)])
        return [{"w": w["w"], "start": round(w["start"] - start, 3), "end": round(w["end"] - start, 3)}
                for w in words]
    trim = "silenceremove=start_periods=1:start_threshold=-50dB"
    run_ffmpeg(["-i", str(raw), "-af", f"aresample={SAMPLE_RATE},{trim},areverse,{trim},areverse",
                "-ac", "1", "-sample_fmt", "s16", str(out)])
    return None


def _master(path: Path, tempo: float) -> None:
    """Gentle voice processing, optional tempo; keeps duration semantics simple."""
    tmp = path.with_name("_m_" + path.name)
    chain = ["highpass=f=70", "acompressor=threshold=-20dB:ratio=2.5:attack=5:release=120"]
    if tempo and abs(tempo - 1.0) > 1e-3:
        chain.insert(0, f"atempo={tempo}")
    run_ffmpeg(["-i", str(path), "-af", ",".join(chain), "-ar", str(SAMPLE_RATE), "-ac", "1",
                "-sample_fmt", "s16", str(tmp)])
    os.replace(tmp, path)


# ----------------------------------------------------------------- engine ----
def _cache_key(name, voice, text, tempo, mode) -> str:
    settings = {k: v for k, v in voice.items() if k != "preview_provider" and not k.startswith("_")}
    return sha1(ENGINE_VERSION, name, settings, text, tempo, mode)


def _preflight(project, script, voice, name, outdir, mode, tempo, force, only) -> None:
    """Estimate the whole run's credit use (uncached scenes only) and refuse before sending anything."""
    from . import credits
    chars = 0
    for sc in script["scenes"]:
        text = sc.get("narration", "").strip()
        if not text or (only and sc["id"] not in only):
            continue
        key = _cache_key(name, scene_voice(voice, sc), text, tempo, mode)
        meta_path = outdir / f"{sc['id']}.json"
        if not force and meta_path.exists() and (outdir / f"{sc['id']}.wav").exists() \
                and read_json(meta_path).get("cache_key") == key:
            continue
        chars += len(text)
    if chars:
        kind = "tts_flux" if str(voice.get("voice", "")).startswith("flux-") else "tts"
        est = credits.preflight(name, project.id, chars, speech_seconds=chars / 14.0,
                                align=voice.get("align", True) and name == "deepgram", kind=kind)
        print(f"Credit pre-flight OK: {chars} characters, estimated ${est['usd']:.4f}"
              + (f" / {est['neurons']:.0f} neurons" if est["neurons"] else "") + " of free allowance.")


def narrate(project, script: dict, mode: str = "production", force: bool = False,
            only: list[str] | None = None, outdir_override=None) -> dict:
    """Produce narration for every scene; return {scene_id: timing dict}."""
    voice = dict(script.get("voice") or {})
    if mode == "production":
        name, outdir = voice.get("provider", "azure"), project.narration_dir
        provider = get_provider(name)
        if not provider.production:
            raise StudioError(
                f"Voice provider {name!r} is preview-only and cannot narrate a production render. "
                "Set voice.provider to a production provider (see docs/TTS.md).")
    elif mode == "preview":
        name, outdir = voice.get("preview_provider", "flite"), project.preview_narration_dir
        provider = get_provider(name)
    else:
        raise StudioError(mode)
    if outdir_override is not None:          # auditions: never the project's narration folders
        outdir = outdir_override
    outdir.mkdir(parents=True, exist_ok=True)
    work = project.build_dir / "tts"
    work.mkdir(parents=True, exist_ok=True)
    tempo = float(voice.get("tempo", 1.0)) if not provider.production else 1.0
    results = {}
    voice["_project"] = project.id                     # for the credit ledger; not part of cache keys
    if provider.metered:
        _preflight(project, script, voice, name, outdir, mode, tempo, force, only)

    for sc in script["scenes"]:
        if only and sc["id"] not in only:
            continue
        text = sc.get("narration", "").strip()
        wav, meta_path = outdir / f"{sc['id']}.wav", outdir / f"{sc['id']}.json"
        if not text:
            continue
        sv = scene_voice(voice, sc)
        if sv.get("scene_expressivity") is not None and voice.get("chunking") != "paragraph":
            raise StudioError(f"scene {sc['id']}: per-scene expressivity needs voice.chunking 'paragraph'")
        key = _cache_key(name, sv, text, tempo, mode)
        if not force and wav.exists() and meta_path.exists():
            meta = read_json(meta_path)
            if meta.get("cache_key") == key:
                results[sc["id"]] = meta
                continue
        pcm, sentences, words, t = bytearray(), [], [], 0.0
        any_words = True
        if voice.get("chunking") == "paragraph":
            for i, (para, sents) in enumerate(chunk_paragraphs(text)):
                raw, norm = work / f"{sc['id']}_p{i}_raw{provider.raw_ext}", work / f"{sc['id']}_p{i}.wav"
                raw.unlink(missing_ok=True)
                w = provider.synth(" ".join(sents), _chunk_voice(sv, para), raw, work)
                w = _normalise(raw, norm, w)
                chunk = _read_pcm(norm)
                dur = len(chunk) / 2 / SAMPLE_RATE
                for sent, (a, b) in zip(sents, _sentence_spans(sents, w, dur)):
                    sentences.append({"text": sent, "start": round(t + a, 3), "end": round(t + min(b, dur), 3)})
                if w:
                    words += [{"w": x["w"], "start": round(x["start"] + t, 3), "end": round(x["end"] + t, 3)}
                              for x in w]
                else:
                    any_words = False
                pcm += chunk + b"\0\0" * int(PARAGRAPH_PAUSE * SAMPLE_RATE)
                t += dur + PARAGRAPH_PAUSE
                raw.unlink(missing_ok=True); norm.unlink(missing_ok=True)
            pcm = pcm[: len(pcm) - 2 * int(PARAGRAPH_PAUSE * SAMPLE_RATE)]   # no trailing pause
        for i, sent in enumerate([] if voice.get("chunking") == "paragraph" else split_sentences(text)):
            raw, norm = work / f"{sc['id']}_{i}_raw{provider.raw_ext}", work / f"{sc['id']}_{i}.wav"
            raw.unlink(missing_ok=True)
            w = provider.synth(sent, voice, raw, work)
            w = _normalise(raw, norm, w)
            chunk = _read_pcm(norm)
            dur = len(chunk) / 2 / SAMPLE_RATE
            sentences.append({"text": sent, "start": round(t, 3), "end": round(t + dur, 3)})
            if w:
                words += [{"w": x["w"], "start": round(x["start"] + t, 3), "end": round(x["end"] + t, 3)}
                          for x in w]
            else:
                any_words = False
            pcm += chunk
            pause = int(SENTENCE_PAUSE * SAMPLE_RATE)
            pcm += b"\0\0" * pause
            t += dur + SENTENCE_PAUSE
            raw.unlink(missing_ok=True); norm.unlink(missing_ok=True)
        if voice.get("chunking") != "paragraph":
            pcm = pcm[: len(pcm) - 2 * int(SENTENCE_PAUSE * SAMPLE_RATE)]   # no trailing pause
        tmp = wav.with_name("_tmp_" + wav.name)
        with wave.open(str(tmp), "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SAMPLE_RATE)
            wf.writeframes(bytes(pcm))
        _master(tmp, tempo)
        scale = 1.0 / tempo if tempo else 1.0
        for item in sentences + (words if any_words else []):
            item["start"] = round(item["start"] * scale, 3)
            item["end"] = round(item["end"] * scale, 3)
        with wave.open(str(tmp), "rb") as wf:
            duration = wf.getnframes() / wf.getframerate()
        os.replace(tmp, wav)
        meta = {"provider": name, "production": bool(provider.production), "mode": mode,
                "voice": {k: v for k, v in sv.items() if k not in ("preview_provider",)},
                "text": text, "duration": round(duration, 3), "sentences": sentences,
                "words": words if any_words else None, "cache_key": key}
        write_json(meta_path, meta)
        print(f"  narrated {sc['id']} with {name} ({duration:.1f}s"
              f"{', word timings' if any_words else ', sentence timings'})")
        results[sc["id"]] = meta
    return results


def load_timings(project, script: dict, mode: str = "production") -> dict:
    outdir = project.narration_dir if mode == "production" else project.preview_narration_dir
    out = {}
    for sc in script["scenes"]:
        if not sc.get("narration", "").strip():
            continue
        meta_path, wav = outdir / f"{sc['id']}.json", outdir / f"{sc['id']}.wav"
        if not (meta_path.exists() and wav.exists()):
            raise StudioError(f"Missing {mode} narration for scene {sc['id']}; run narrate first.")
        meta = read_json(meta_path)
        if meta.get("text") != sc["narration"].strip():
            raise StudioError(f"Narration for {sc['id']} is out of date with the script; re-run narrate.")
        if mode == "production" and not meta.get("production"):
            raise StudioError(f"Narration for {sc['id']} was made with preview voice "
                              f"{meta.get('provider')!r}; production renders need a production voice.")
        out[sc["id"]] = meta
    return out


__all__ = ["narrate", "load_timings", "register", "Provider", "PROVIDERS", "split_sentences"]


def audition(project, script: dict, voices: list[str], scenes: list[str]) -> list[dict]:
    """Narrate the same passage with several production voices so the owner can choose a narrator.

    Output goes to projects/<id>/auditions/<voice>/ plus one joined <voice>.mp3 per voice. These files
    are never used for rendering. Credit use goes through the same safeguards as narration;
    word alignment is skipped (not needed to judge a voice)."""
    for name in voices:                 # validate every id before spending anything
        if not re.fullmatch(r"(aura-2|flux)-[a-z]+-en", name):
            raise StudioError(f"Not an Aura-2 or Flux English voice id: {name!r}")
    root = project.dir / "auditions"
    out = []
    for name in voices:
        v = dict(script.get("voice") or {}, voice=name, align=False)
        res = narrate(project, dict(script, voice=v), mode="production", only=scenes,
                      outdir_override=root / name)
        parts = [root / name / f"{sid}.wav" for sid in scenes if sid in res]
        mp3 = root / f"{name}.mp3"
        inputs, filt = [], []
        for i, wav in enumerate(parts):
            inputs += ["-i", str(wav)]
            filt.append(f"[{i}:a]apad=pad_dur=0.45[a{i}]")
        graph = ";".join(filt) + ";" + "".join(f"[a{i}]" for i in range(len(parts))) + \
            f"concat=n={len(parts)}:v=0:a=1[out]"
        run_ffmpeg([*inputs, "-filter_complex", graph, "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "192k",
                    str(mp3)])
        out.append({"voice": name, "file": str(mp3.relative_to(project.dir)).replace("\\", "/"),
                    "seconds": round(sum(res[sid]["duration"] for sid in scenes if sid in res), 2),
                    "characters": sum(len(sc.get("narration", "")) for sc in script["scenes"] if sc["id"] in scenes)})
    write_json(root / "auditions.json", {"scenes": scenes, "voices": out, "created_at": now_iso()})
    return out

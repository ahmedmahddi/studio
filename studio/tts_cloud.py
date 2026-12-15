"""Production (natural neural) voice adapters. See docs/TTS.md for the
provider evaluation and why these were chosen.

deepgram    Deepgram Aura-2 via api.deepgram.com. Free $200 credit, no card
            required, credit does not expire; output rights stay with you
            (Deepgram ToS s.3.4). Must not be presented as human (s.3.5) ->
            disclose "AI-generated narration" in the video description.
            Word timestamps: the audio is transcribed with Deepgram /v1/listen
            and the timings are aligned back onto the script's own words.
cloudflare  Deepgram Aura voices served by Cloudflare Workers AI. Free plan:
            10,000 neurons/day, hard stop with an error (free accounts cannot
            be billed), no card. aura-1 ~7.3k chars/day, aura-2-en ~3.6k/day.

Keys come from the environment (never from files in the repo):
  DEEPGRAM_API_KEY
  CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN
In a cloud session whose proxy injects the key, set the variable to any
placeholder (e.g. DEEPGRAM_API_KEY=proxy); the proxy replaces it.
"""
from __future__ import annotations

import base64
import difflib
import json
import os
import re
import urllib.parse
from pathlib import Path

from . import credits, http
from .tts import Provider, register
from .util import NoRetryError, StudioError

DEEPGRAM = "https://api.deepgram.com"
CLOUDFLARE = "https://api.cloudflare.com/client/v4"


def _env(name: str) -> str:
    val = os.environ.get(name, "").strip()
    if not val:
        raise StudioError(f"{name} is not set. Production narration needs a key for this provider "
                          f"(see docs/TTS.md). Refusing to fall back to a preview voice.")
    return val


def _call(provider: str, url: str, **kw):
    """HTTP call that turns account-level refusals into a halt (no retries, no further spending)."""
    try:
        return http.request(url, **kw)
    except http.HTTPError as exc:
        if exc.status == 402:
            credits.halt(provider, "HTTP 402: free credit exhausted")
            raise credits.BudgetError(f"{provider}: free credit exhausted (HTTP 402). All further requests are "
                                      "halted. Do NOT add a payment method; see docs/TTS.md.") from None
        if exc.status in (401, 403):
            credits.halt(provider, f"HTTP {exc.status}: credentials rejected")
            raise NoRetryError(f"{provider}: credentials rejected (HTTP {exc.status}). Halted; check the key.") \
                from None
        raise


def _norm(tok: str) -> str:
    return re.sub(r"[^a-z0-9]", "", tok.lower().replace("’", "'"))


def align_words(script_text: str, asr_words: list[dict]) -> list[dict] | None:
    """Transfer ASR word timings onto the script's own words (so subtitles show
    the script, not the recogniser's spelling). Unmatched script words are
    interpolated between matched neighbours. Returns None if alignment is poor."""
    tokens = script_text.split()
    if not tokens or not asr_words:
        return None
    a = [_norm(t) for t in tokens]
    b = [_norm(w.get("word", "")) for w in asr_words]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    times: list[tuple[float, float] | None] = [None] * len(tokens)
    matched = 0
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            w = asr_words[blk.b + k]
            times[blk.a + k] = (float(w["start"]), float(w["end"]))
            matched += 1
    if matched < 0.6 * len(tokens):
        return None
    # interpolate gaps (numbers spelled differently, names, etc.)
    i = 0
    while i < len(tokens):
        if times[i] is None:
            j = i
            while j < len(tokens) and times[j] is None:
                j += 1
            t0 = times[i - 1][1] if i > 0 else (times[j][0] if j < len(tokens) else 0.0)
            t1 = times[j][0] if j < len(tokens) else t0 + 0.3 * (j - i)
            step = (t1 - t0) / (j - i)
            for k in range(i, j):
                times[k] = (t0 + step * (k - i), t0 + step * (k - i + 1))
            i = j
        else:
            i += 1
    return [{"w": tok, "start": round(s, 3), "end": round(e, 3)} for tok, (s, e) in zip(tokens, times)]


class DeepgramProvider(Provider):
    name = "deepgram"
    production = True
    min_interval = 0.2

    metered = True

    def synth(self, text, voice, raw: Path, workdir):
        key = _env("DEEPGRAM_API_KEY")
        project = voice.get("_project", "_unassigned")
        model = voice.get("voice", "aura-2-thalia-en")
        flux = model.startswith("flux-")            # Flux TTS (/v2/speak): supports `expressivity`
        kind = "tts_flux" if flux else "tts"
        credits.guard("deepgram", kind, len(text), project, chars=len(text))
        params = {"model": model, "encoding": "linear16",
                  "container": "wav", "sample_rate": 48000}
        if voice.get("speed"):
            params["speed"] = voice["speed"]
        if flux and voice.get("expressivity") is not None:
            e = int(voice["expressivity"])
            if not -2 <= e <= 2:
                raise StudioError("voice.expressivity must be an integer from -2 (calm) to 2 (animated)")
            params["expressivity"] = e
        if voice.get("mip_opt_out", True):
            params["mip_opt_out"] = "true"
        endpoint = "v2/speak" if flux else "v1/speak"
        body, headers = _call("deepgram", f"{DEEPGRAM}/{endpoint}?{urllib.parse.urlencode(params)}", method="POST",
                                     headers={"Authorization": f"Token {key}", "Content-Type": "application/json"},
                                     data=json.dumps({"text": text}).encode(), min_interval=self.min_interval)
        if not body[:4] == b"RIFF":
            raise StudioError(f"Deepgram returned non-WAV audio ({headers.get('Content-Type')})")
        raw.write_bytes(body)
        credits.record("deepgram", kind, len(text), project, model)
        if not voice.get("align", True):
            return None
        return align_words(text, self.transcribe(raw, key, voice))

    @staticmethod
    def transcribe(wav: Path, key: str, voice: dict) -> list[dict]:
        project = voice.get("_project", "_unassigned")
        seconds = max(0.0, (wav.stat().st_size - 44) / (48000 * 2))     # linear16 mono 48 kHz
        credits.guard("deepgram", "stt", seconds, project)
        params = {"model": voice.get("align_model", "nova-3"), "language": "en", "punctuate": "true"}
        if voice.get("mip_opt_out", True):
            params["mip_opt_out"] = "true"
        body, _ = _call("deepgram", f"{DEEPGRAM}/v1/listen?{urllib.parse.urlencode(params)}", method="POST",
                        headers={"Authorization": f"Token {key}", "Content-Type": "audio/wav"},
                        data=wav.read_bytes())
        credits.record("deepgram", "stt", round(seconds, 2), project, params["model"])
        data = json.loads(body)
        try:
            return data["results"]["channels"][0]["alternatives"][0]["words"]
        except (KeyError, IndexError):
            return []


class CloudflareProvider(Provider):
    name = "cloudflare"
    production = True
    raw_ext = ".mp3"
    min_interval = 0.5

    metered = True

    def synth(self, text, voice, raw: Path, workdir):
        account, token = _env("CLOUDFLARE_ACCOUNT_ID"), _env("CLOUDFLARE_API_TOKEN")
        project = voice.get("_project", "_unassigned")
        credits.guard("cloudflare", "tts", len(text), project, chars=len(text))
        if not re.fullmatch(r"[0-9a-f]{32}", account):
            raise StudioError("CLOUDFLARE_ACCOUNT_ID should be a 32-character hex id")
        model = voice.get("model", "@cf/deepgram/aura-1")
        payload = {"text": text, "speaker": voice.get("voice", "orion"), "encoding": "mp3"}
        body, headers = _call("cloudflare", f"{CLOUDFLARE}/accounts/{account}/ai/run/{model}", method="POST",
                              headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                              data=json.dumps(payload).encode(), min_interval=self.min_interval)
        if "json" in (headers.get("Content-Type") or ""):
            data = json.loads(body)
            if not data.get("success", True):
                raise StudioError(f"Cloudflare Workers AI error: {data.get('errors')}")
            audio = (data.get("result") or {}).get("audio")
            if not audio:
                raise StudioError("Cloudflare Workers AI returned no audio")
            body = base64.b64decode(audio)
        raw.write_bytes(body)          # MP3; the engine's FFmpeg step decodes it
        credits.record("cloudflare", "tts", len(text), project, model)
        return None                    # sentence-level timings (exact) are used


register(DeepgramProvider())
register(CloudflareProvider())

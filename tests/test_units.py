"""Fast unit tests (no FFmpeg, no network)."""
import json
import unittest
from pathlib import Path
from unittest import mock

from studio.licensing import canonical, check_entry
from studio.subtitles import cues_for_scene, polish
from studio.tts_cloud import CloudflareProvider, DeepgramProvider, align_words
from studio.util import StudioError, check_project_id, check_scene_id, safe_path


class LicensingTest(unittest.TestCase):
    def test_canonical(self):
        ok = {"Public domain": "Public domain", "PD-US": "Public domain", "CC0": "CC0", "CC BY 4.0": "CC BY 4.0",
              "cc-by-2.0": "CC BY 2.0", "No known restrictions on publication.": "No known restrictions on publication"}
        for raw, want in ok.items():
            self.assertEqual(canonical(raw), want, raw)
        for bad in ("CC BY-SA 4.0", "CC BY-NC 2.0", "CC BY-ND 3.0", "GFDL", "All rights reserved", "Fair use", "", None,
                    "Publication may be restricted"):
            self.assertIsNone(canonical(bad), bad)

    def test_register_entry_requirements(self):
        e = {"license": "CC BY 4.0", "commercial_use": True, "source": "Wikimedia Commons",
             "retrieved_at": "2026-01-01", "source_url": "https://x"}
        self.assertIn("attribution required but none recorded", check_entry(e))
        e["attribution"] = "Someone / CC BY 4.0"
        self.assertEqual(check_entry(e), [])
        self.assertTrue(check_entry(dict(e, license="CC BY-SA 4.0")))


class PathSafetyTest(unittest.TestCase):
    def test_rejects_traversal(self):
        base = Path("/tmp/proj")
        for bad in ("../x", "a/../../x", "/etc/passwd", "C:\\Windows\\x", "\\\\server\\share", "a\\..\\..\\x", ""):
            with self.assertRaises(StudioError, msg=bad):
                safe_path(base, bad)
        self.assertEqual(safe_path(base, "assets/a.png"), Path("/tmp/proj/assets/a.png").resolve())

    def test_ids(self):
        for bad in ("../x", "A B", "x/y", "", "-x"):
            with self.assertRaises(StudioError):
                check_project_id(bad)
        for bad in ("a/b", "..", "x" * 40):
            with self.assertRaises(StudioError):
                check_scene_id(bad)
        check_project_id("why-life-feels-shorter")
        check_scene_id("s01_intro")


class AlignmentTest(unittest.TestCase):
    def test_transfers_timings_and_interpolates(self):
        asr = [{"word": w, "start": i * 0.5, "end": i * 0.5 + 0.4}
               for i, w in enumerate(["in", "eighteen", "seventy", "seven", "paul", "janet", "proposed"])]
        out = align_words("In 1877, Paul Janet proposed.", asr)
        self.assertEqual([w["w"] for w in out], ["In", "1877,", "Paul", "Janet", "proposed."])
        self.assertEqual(out[2]["start"], 2.0)
        self.assertTrue(out[0]["end"] <= out[1]["start"] <= out[2]["start"])

    def test_poor_alignment_returns_none(self):
        asr = [{"word": "completely", "start": 0, "end": 1}, {"word": "different", "start": 1, "end": 2}]
        self.assertIsNone(align_words("nothing matches here at all", asr))


class SubtitleTimingTest(unittest.TestCase):
    def test_word_timed_cues(self):
        words = [{"w": w, "start": i * 0.4, "end": i * 0.4 + 0.3} for i, w in
                 enumerate("One two three. Four five six seven eight nine ten eleven twelve.".split())]
        cues = cues_for_scene("", {"words": words}, offset=10.0)
        self.assertAlmostEqual(cues[0][0], 10.0)
        self.assertEqual(cues[0][2], "One two three.")
        self.assertAlmostEqual(cues[1][0], 11.2)

    def test_sentence_timed_cues_and_polish(self):
        t = {"sentences": [{"text": "Short one.", "start": 0.0, "end": 0.5},
                           {"text": "A longer second sentence here.", "start": 0.8, "end": 3.0}]}
        cues = polish(cues_for_scene("", t, offset=1.0))
        self.assertAlmostEqual(cues[1][0], 1.8)
        self.assertTrue(all(b - a >= 0.5 for a, b, _ in cues))
        self.assertTrue(all(c2[0] >= c1[1] - 1e-9 for c1, c2 in zip(cues, cues[1:])))


class ProviderAdapterTest(unittest.TestCase):
    """Adapters exercised against mocked HTTP responses."""

    def test_deepgram_request_and_alignment(self):
        calls = []

        def fake(url, **kw):
            calls.append((url, kw))
            if "/v1/speak" in url:
                return b"RIFF....WAVEfmt ", {"Content-Type": "audio/wav"}
            words = [{"word": w, "start": i * 0.3, "end": i * 0.3 + 0.25} for i, w in enumerate(["hello", "world"])]
            return json.dumps({"results": {"channels": [{"alternatives": [{"words": words}]}]}}).encode(), {}

        with mock.patch.dict("os.environ", {"DEEPGRAM_API_KEY": "k"}), \
                mock.patch("studio.tts_cloud.http.request", side_effect=fake):
            import tempfile
            raw = Path(tempfile.mkdtemp()) / "a.wav"
            words = DeepgramProvider().synth("Hello world.", {"voice": "aura-2-orion-en"}, raw, raw.parent)
        speak_url, speak_kw = calls[0]
        self.assertIn("model=aura-2-orion-en", speak_url)
        self.assertIn("encoding=linear16", speak_url)
        self.assertIn("mip_opt_out=true", speak_url)
        self.assertEqual(speak_kw["headers"]["Authorization"], "Token k")
        self.assertEqual(json.loads(speak_kw["data"]), {"text": "Hello world."})
        self.assertEqual([w["w"] for w in words], ["Hello", "world."])

    def test_missing_key_fails_loudly(self):
        with mock.patch.dict("os.environ", {"DEEPGRAM_API_KEY": ""}):
            with self.assertRaisesRegex(StudioError, "Refusing to fall back"):
                DeepgramProvider().synth("x", {}, Path("/tmp/x.wav"), Path("/tmp"))

    def test_cloudflare_json_base64_audio(self):
        import base64
        payload = json.dumps({"success": True, "result": {"audio": base64.b64encode(b"ID3audio").decode()}}).encode()
        env = {"CLOUDFLARE_ACCOUNT_ID": "0" * 32, "CLOUDFLARE_API_TOKEN": "t"}
        with mock.patch.dict("os.environ", env), \
                mock.patch("studio.tts_cloud.http.request", return_value=(payload, {"Content-Type": "application/json"})) as m:
            import tempfile
            raw = Path(tempfile.mkdtemp()) / "a.mp3"
            CloudflareProvider().synth("Hi.", {"voice": "orion"}, raw, raw.parent)
        self.assertEqual(raw.read_bytes(), b"ID3audio")
        self.assertIn("/ai/run/@cf/deepgram/aura-1", m.call_args[0][0])


if __name__ == "__main__":
    unittest.main()

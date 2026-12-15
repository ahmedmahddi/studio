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
              "cc-by-2.0": "CC BY 2.0", "No known restrictions on publication.": "No known restrictions on publication",
              "No known restriction on publication.": "No known restrictions on publication"}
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

    def test_public_domain_needs_documented_basis(self):
        from studio.licensing import pd_basis
        e = {"license": "Public domain", "commercial_use": True, "source": "Library of Congress",
             "retrieved_at": "2026-01-01", "source_url": "https://x"}
        self.assertIn("public-domain claim has no documented 'rights_basis'", check_entry(e))
        self.assertTrue(check_entry(dict(e, license="No known restrictions on publication", rights_basis="x")))
        self.assertEqual(check_entry(dict(e, rights_basis="created 1890: more than 120 years ago")), [])
        self.assertIsNotNone(pd_basis("c1905.", today=2026))
        self.assertIsNone(pd_basis("[between 1900 and 1910]", today=2026))   # latest year counts
        self.assertIsNone(pd_basis("[1919 or 1920]", today=2026))
        self.assertIsNone(pd_basis("no date recorded on caption card", today=2026))
        self.assertIsNotNone(pd_basis(None, author_death=1891, today=2026))
        self.assertIsNone(pd_basis(None, author_death=1960, today=2026))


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


class TempStudioDB(unittest.TestCase):
    """Point studio.db and budget.json at a throwaway directory (never the real ledger)."""

    def setUp(self):
        import tempfile
        self.tmp = Path(tempfile.mkdtemp())
        for target, value in (("studio.db.DB_PATH", self.tmp / "studio.db"), ("studio.credits.ROOT", self.tmp)):
            p = mock.patch(target, value)
            p.start()
            self.addCleanup(p.stop)


class ProviderAdapterTest(TempStudioDB):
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


class CreditSafeguardTest(TempStudioDB):
    def test_caps_refuse_before_sending(self):
        from studio import credits
        credits.record("deepgram", "tts", 60_000, "p1")                    # $1.80
        credits.guard("deepgram", "tts", 5_000, "p1")                      # $0.15 -> $1.95 ok
        with self.assertRaisesRegex(credits.BudgetError, "project 'p1'"):
            credits.guard("deepgram", "tts", 10_000, "p1")                 # $0.30 -> $2.10 > $2.00
        credits.guard("deepgram", "tts", 10_000, "p2")                     # other project fine
        with self.assertRaisesRegex(credits.BudgetError, "per-request cap"):
            credits.guard("deepgram", "tts", 2500, "p2", chars=2500)
        (self.tmp / "budget.json").write_text(json.dumps({"deepgram": {"per_day_usd": 1.0}}))
        with self.assertRaisesRegex(credits.BudgetError, "today"):
            credits.guard("deepgram", "tts", 100, "p3")

    def test_lifetime_reserve_and_halt(self):
        from studio import credits
        (self.tmp / "budget.json").write_text(json.dumps({"deepgram": {
            "credit_usd": 1.0, "reserve_usd": 0.5, "per_project_usd": 99, "per_day_usd": 99}}))
        credits.record("deepgram", "tts", 15_000, "p1")                    # $0.45
        with self.assertRaisesRegex(credits.BudgetError, "lifetime"):
            credits.guard("deepgram", "tts", 3_000, "p2")                  # $0.54 > $0.50 ceiling
        credits.halt("deepgram", "HTTP 402: free credit exhausted")
        with self.assertRaisesRegex(credits.BudgetError, "halted"):
            credits.guard("deepgram", "tts", 1, "p2")
        self.assertEqual(credits.clear_halt("deepgram"), 1)
        self.assertAlmostEqual(credits.summary()["deepgram"]["estimated_credit_remaining_usd"], 0.55)

    def test_402_halts_and_is_not_retried(self):
        from studio import credits, http
        from studio.util import NoRetryError
        err = http.HTTPError(402, "insufficient credits")
        with mock.patch.dict("os.environ", {"DEEPGRAM_API_KEY": "k"}), \
                mock.patch("studio.tts_cloud.http.request", side_effect=err) as m:
            import tempfile
            raw = Path(tempfile.mkdtemp()) / "a.wav"
            with self.assertRaises(NoRetryError):
                DeepgramProvider().synth("Hello.", {"_project": "p"}, raw, raw.parent)
            self.assertEqual(m.call_count, 1)
            with self.assertRaisesRegex(credits.BudgetError, "halted"):   # refused locally, nothing sent
                DeepgramProvider().synth("Hello.", {"_project": "p"}, raw, raw.parent)
            self.assertEqual(m.call_count, 1)
        self.assertEqual(credits.summary()["deepgram"]["lifetime"]["requests"], 0)


class _FakeProject:
    def __init__(self, root: Path):
        self.dir = root
        self.assets_path = root / "assets.json"

    def path(self, rel):
        return safe_path(self.dir, rel)


class AcquisitionTest(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.proj = _FakeProject(Path(tempfile.mkdtemp()))

    def _cand(self, cid, source="Library of Congress"):
        from studio.acquire import Candidate
        return Candidate(id=cid, source=source, title=cid, file_url=f"https://x.test/{cid}", source_url="https://x.test",
                         width=2000, height=1200, media="image", license="Public domain", attribution="x", meta={})

    def test_url_normalisation_encodes_only_unsafe(self):
        from studio.http import normalise_url
        self.assertEqual(normalise_url("https://a.b/v/Earth Views/x~large.mp4"), "https://a.b/v/Earth%20Views/x~large.mp4")
        same = "https://u.b/a/X_%281185%29.jpg?utm_source=x&b=1"
        self.assertEqual(normalise_url(same), same)

    def test_falls_through_to_next_source_when_downloads_fail(self):
        from studio import acquire
        searchers = {"loc": lambda q, m: ([self._cand("loc:1")], []), "commons": lambda q, m: ([self._cand("commons:1")], [])}

        def fake_download(c, dest, clip=None):
            if c["id"].startswith("loc"):
                raise StudioError("blocked")
            out = dest.with_suffix(".jpg"); out.write_bytes(b"img")
            return out, {"size": [2000, 1200]}
        scene = {"id": "s1", "background": {"type": "image", "acquire": {"query": "q", "sources": ["loc", "commons"]}}}
        with mock.patch.dict(acquire.SEARCHERS, searchers), mock.patch.object(acquire, "_download", fake_download):
            acquire.acquire_scene(self.proj, scene, 16 / 9)
        self.assertIn("commons", scene["background"]["src"])
        log = json.loads((self.proj.dir / "assets/provenance/s1_search.json").read_text())
        self.assertTrue(any(r["id"] == "loc:1" and "download failed" in r["reason"] for r in log["rejected"]))

    def test_reacquire_retires_previous_file_for_same_slot(self):
        from studio.acquire import register_asset
        old = self.proj.dir / "assets/visuals/s1_old.jpg"; old.parent.mkdir(parents=True); old.write_bytes(b"a")
        other = self.proj.dir / "assets/visuals/s2.jpg"; other.write_bytes(b"b")
        register_asset(self.proj, {"path": "assets/visuals/s1_old.jpg", "provenance_file": "assets/provenance/s1.json"})
        register_asset(self.proj, {"path": "assets/visuals/s2.jpg", "provenance_file": "assets/provenance/s2.json"})
        register_asset(self.proj, {"path": "assets/visuals/s1_new.jpg", "provenance_file": "assets/provenance/s1.json"})
        paths = [a["path"] for a in json.loads(self.proj.assets_path.read_text())["assets"]]
        self.assertEqual(paths, ["assets/visuals/s2.jpg", "assets/visuals/s1_new.jpg"])
        self.assertFalse(old.exists())
        self.assertTrue(other.exists())

    def test_commons_small_original_uses_standard_thumbnail_width(self):
        from studio import acquire
        c = self._cand("commons:File:A.jpg", source="Wikimedia Commons")
        c["width"], c["meta"] = 1317, {"title": "File:A.jpg"}
        reply = {"query": {"pages": {"1": {"imageinfo": [{"thumburl": "https://thumb.test/1280px-A.jpg"}]}}}}
        with mock.patch.object(acquire.http, "get_json", return_value=reply) as m:
            acquire._commons_standard_thumb(c)
        self.assertEqual(m.call_args[0][1]["iiurlwidth"], 1280)
        self.assertEqual(c["file_url"], "https://thumb.test/1280px-A.jpg")


class SoundEffectsMixTest(unittest.TestCase):
    """remotion_bridge.mix_audio places the plan's sound effects on their cues."""

    def test_effect_lands_on_its_cue(self):
        import tempfile
        import wave
        from types import SimpleNamespace
        from studio.remotion_bridge import mix_audio
        from studio.util import run_ffmpeg
        root = Path(tempfile.mkdtemp())
        (root / "assets").mkdir()
        run_ffmpeg(["-f", "lavfi", "-i", "sine=frequency=220:duration=6", "-af", "volume=1.0",
                    str(root / "assets" / "bed.wav")])
        run_ffmpeg(["-f", "lavfi", "-i", "anoisesrc=d=0.3:a=0.8", str(root / "assets" / "hit.wav")])
        proj = SimpleNamespace(narration_dir=root / "n", preview_narration_dir=root / "n",
                               path=lambda rel: root / rel)
        timeline = {"scenes": [{"id": "s1", "start": 0.0, "duration": 6.0, "speech_start": 0.3,
                                "speech_duration": 0.0}]}
        import array

        def mixed(effects):
            out = root / f"mix{len(effects)}.wav"
            self.assertTrue(mix_audio(proj, {"music": {"file": "assets/bed.wav", "volume": 1.0}}, timeline, {},
                                      "preview", 6.0, out, root / "log.txt",
                                      scoring={"fade_in": 0.1, "fade_out": 0.1}, sfx=effects))
            with wave.open(str(out)) as w:
                sr, ch = w.getframerate(), w.getnchannels()
                a = array.array("h", w.readframes(w.getnframes()))
            def crossings(t0, t1):      # zero crossings per second, left channel: a 220 Hz tone ~440, noise far more
                seg = a[int(t0 * sr) * ch:int(t1 * sr) * ch:ch]
                return sum((x < 0) != (y < 0) for x, y in zip(seg, seg[1:])) / (t1 - t0)
            return crossings
        plain = mixed([])
        fx = mixed([{"file": "assets/hit.wav", "cue": {"scene": "s1", "at": "start", "offset": 3.0}}])
        self.assertGreater(fx(3.05, 3.25), 4 * plain(3.05, 3.25))     # the burst sits on its cue
        self.assertLess(fx(2.0, 2.9), 2 * plain(2.0, 2.9))           # and nowhere before it


if __name__ == "__main__":
    unittest.main()


class Milestone21Test(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.proj = _FakeProject(Path(tempfile.mkdtemp()))

    def _loc_item(self, date, medium="photographic print", url="https://tile.loc.gov/x/1v.jpg"):
        return {"item": {"title": "t", "rights_information": "No known restrictions on publication.",
                         "created_published_date": date, "medium": medium, "creators": []},
                "resources": [{"larger": url}]}

    def test_loc_item_requires_basis_and_rejects_stereographs(self):
        from studio import acquire
        with mock.patch.object(acquire.http, "get_json", return_value=self._loc_item("c1902")):
            cand, rej = acquire.loc_item("1")
        self.assertIsNone(rej)
        self.assertEqual(cand["license"], "Public domain")
        self.assertIn("1902", cand["rights_basis"])
        with mock.patch.object(acquire.http, "get_json", return_value=self._loc_item("1925")):
            cand, rej = acquire.loc_item("2")
        self.assertIsNone(cand)
        self.assertIn("basis", rej["reason"])
        with mock.patch.object(acquire.http, "get_json",
                               return_value=self._loc_item("1901", medium="1 photographic print on stereo card")):
            cand, rej = acquire.loc_item("3")
        self.assertIsNone(cand)
        self.assertIn("stereograph", rej["reason"])

    def test_prune_removes_only_unused_acquired_visuals(self):
        from studio.acquire import prune_unused
        from studio.util import write_json
        vis = self.proj.dir / "assets/visuals"
        vis.mkdir(parents=True)
        for n in ("a.jpg", "b.jpg"):
            (vis / n).write_bytes(b"x")
        write_json(self.proj.assets_path, {"assets": [{"path": "assets/visuals/a.jpg"}, {"path": "assets/visuals/b.jpg"},
                                                      {"path": "assets/fonts/Inter.ttf"}]})
        script = {"scenes": [{"background": {"src": "assets/visuals/a.jpg"}, "layers": []}]}
        self.assertEqual(prune_unused(self.proj, script), ["assets/visuals/b.jpg"])
        self.assertFalse((vis / "b.jpg").exists())
        kept = [a["path"] for a in json.loads(self.proj.assets_path.read_text())["assets"]]
        self.assertEqual(kept, ["assets/visuals/a.jpg", "assets/fonts/Inter.ttf"])

    def test_dots_chart_reveals_progressively(self):
        from studio.graphics import Chart
        c = Chart({"kind": "dots", "total": 120, "title": "T"}, 640, 360)

        def ink(img):
            return sum(1 for px in img.getdata() if px[3] > 200)
        self.assertLess(ink(c.frame(0.1)), ink(c.frame(1.0)))
        self.assertEqual(c.frame(1.0).size, (640, 360))

    def test_audition_rejects_unknown_voice_ids(self):
        from studio.tts import audition
        with self.assertRaises(StudioError):
            audition(None, {"scenes": []}, ["aura-2-x-en; rm -rf /"], None)


class ImageImportTest(unittest.TestCase):
    def setUp(self):
        import shutil
        import tempfile
        root = Path(tempfile.mkdtemp())
        shutil.copy(Path("projects/why-life-feels-shorter/image_manifest.json"), root / "image_manifest.json")
        self.proj = _FakeProject(root)
        self.proj.output_dir = root / "output"

    def test_retouch_clone_covers_box_and_rejects_out_of_bounds(self):
        from PIL import Image
        from studio.imagebrief import _retouch
        im = Image.new("RGB", (200, 100), (0, 0, 255))
        im.paste((255, 0, 0), (120, 20, 180, 80))          # the "anachronism"
        out = _retouch(im, [{"op": "clone", "box": [110, 10, 190, 90], "from": [-100, 0], "feather": 2}])
        self.assertEqual(out.getpixel((150, 50)), (0, 0, 255))
        self.assertEqual(im.getpixel((150, 50)), (255, 0, 0))   # original untouched
        with self.assertRaises(StudioError):
            _retouch(im, [{"op": "clone", "box": [110, 10, 190, 90], "from": [-150, 0]}])

    def _png(self, w=1536, h=1024, transparent=False):
        import io
        from PIL import Image
        im = Image.new("RGBA" if transparent else "RGB", (w, h), (0, 0, 0, 0) if transparent else (200, 150, 60))
        if transparent:
            im.paste((230, 160, 60, 255), (500, 300, 700, 900))
        buf = io.BytesIO()
        im.save(buf, "PNG")
        return buf.getvalue()

    def _zip(self, members):
        import zipfile
        z = self.proj.dir / "in.zip"
        with zipfile.ZipFile(z, "w") as zf:
            for name, data in members:
                zf.writestr(name, data)
        return z

    def test_matches_codes_then_download_order_and_registers(self):
        from studio.imagebrief import import_zip
        z = self._zip([
            ("WL-04 watch.png", self._png()),                                   # by code
            ("ChatGPT Image Dec 14, 2026, 03_10_05 PM.png", self._png()),       # 1st plate -> WL-01
            ("ChatGPT Image Dec 14, 2026, 03_12_00 PM.png", self._png(transparent=True)),  # -> WL-02
            ("ChatGPT Image Dec 14, 2026, 03_11_00 PM.png", self._png()),       # 2nd plate -> WL-03
            ("../escape.png", self._png()),                                     # traversal: ignored
            ("notes.txt", b"hello"),
        ])
        rep = import_zip(self.proj, z)
        by = {r["code"]: r for r in rep["results"]}
        self.assertEqual(by["WL-04"]["matched_by"], "code in filename")
        self.assertEqual(by["WL-01"]["source_file"], "ChatGPT Image Dec 14, 2026, 03_10_05 PM.png")
        self.assertEqual(by["WL-03"]["source_file"], "ChatGPT Image Dec 14, 2026, 03_11_00 PM.png")
        self.assertEqual(by["WL-02"]["status"], "ok")
        self.assertTrue((self.proj.dir / "assets/generated/wl02_child_fg.png").exists())
        self.assertFalse((self.proj.dir.parent / "escape.png").exists())
        reg = json.loads(self.proj.assets_path.read_text())["assets"]
        self.assertTrue(all(a["license"] == "Owned (generated in-house)" and a["commercial_use"] for a in reg))
        self.assertEqual(len(reg), 4)
        self.assertEqual(by["WL-05"]["status"], "missing")
        self.assertTrue((self.proj.dir / "assets/image_import_sheet.jpg").exists())

    def test_rejects_wrong_shape_or_missing_transparency(self):
        from studio.imagebrief import import_zip
        z = self._zip([("wl02.png", self._png()), ("wl01.png", self._png(600, 400))])
        by = {r["code"]: r for r in import_zip(self.proj, z)["results"]}
        self.assertIn("expected a transparent background", by["WL-02"]["problems"])
        self.assertTrue(any("too small" in p for p in by["WL-01"]["problems"]))
        self.assertFalse(self.proj.assets_path.exists())

    def test_every_prompt_is_self_contained(self):
        from studio.imagebrief import brief, load
        brief(self.proj)
        for s in load(self.proj)["shots"]:
            self.assertIn("STYLE:", s["prompt"])
            self.assertIn("No text", s["prompt"])
            if "THE ADULT" in s["scene_prompt"]:
                self.assertIn("CHARACTER: THE ADULT", s["prompt"])


class RemotionPlanTest(unittest.TestCase):
    """The edit plan is anchored to narration sentences and must tile the timeline exactly."""

    def test_word_cue_uses_word_timings(self):
        from studio.remotion_bridge import _cue_time
        timeline = {"scenes": [{"id": "s1", "start": 0.0, "duration": 5.0, "speech_start": 0.35}]}
        timings = {"s1": {"sentences": [{"start": 0.0, "end": 2.0}],
                          "words": [{"start": 0.0, "end": 0.3}, {"start": 0.4, "end": 0.9}]}}
        self.assertAlmostEqual(_cue_time({"scene": "s1", "word": 1}, timeline, timings), 0.75)
        self.assertAlmostEqual(_cue_time({"scene": "s1", "word": 1, "edge": "end", "offset": 0.1}, timeline, timings), 1.35)
        with self.assertRaises(StudioError):
            _cue_time({"scene": "s1", "word": 5}, timeline, timings)

    def test_camera_move_names(self):
        from studio.remotion_bridge import _camera_move
        self.assertEqual(_camera_move(None), "locked")
        self.assertEqual(_camera_move([{"t": 0, "scale": 1.0}, {"t": 3, "scale": 1.1, "x": -1}]), "push-in+pan-left")
        self.assertEqual(_camera_move([{"t": 0, "scale": 1.1}, {"t": 3, "scale": 1.0}]), "pull-out")
        self.assertEqual(_camera_move([{"t": 0, "scale": 1.0}, {"t": 3, "scale": 1.005}]), "locked")

    def test_extra_inputs_change_the_manifest_digest(self):
        import tempfile
        from studio.project import Project
        root = Path(tempfile.mkdtemp())
        proj = Project.__new__(Project)
        proj.id, proj.dir = "x", root
        for f in ("script.json", "sources.json", "assets.json", "plan.json"):
            (root / f).write_text("{}", encoding="utf-8")
        script = {"scenes": []}
        base = proj.input_manifest(script)["digest"]
        with_plan = proj.input_manifest(script, ["plan.json"])
        self.assertNotEqual(base, with_plan["digest"])
        (root / "plan.json").write_text('{"changed": 1}', encoding="utf-8")
        self.assertNotEqual(with_plan["digest"], proj.input_manifest(script, ["plan.json"])["digest"])

    def _project(self):
        import tempfile
        from studio.util import write_json
        root = Path(tempfile.mkdtemp())
        p = _FakeProject(root)
        p.id = "t"
        p.narration_dir = root / "narration"
        p.preview_narration_dir = root / "narration" / "preview"
        p.preview_narration_dir.mkdir(parents=True)
        script = {"id": "t", "format": {"width": 1920, "height": 1080, "fps": 30},
                  "transition": {"type": "fade", "duration": 0.6},
                  "scenes": [{"id": "s1", "narration": "One. Two."}, {"id": "s2", "narration": "Three."}]}
        p.load_script = lambda: script
        write_json(p.preview_narration_dir / "s1.json", {"duration": 4.0, "sentences": [
            {"text": "One.", "start": 0.0, "end": 1.5}, {"text": "Two.", "start": 2.0, "end": 4.0}]})
        write_json(p.preview_narration_dir / "s2.json", {"duration": 3.0, "sentences": [
            {"text": "Three.", "start": 0.0, "end": 3.0}]})
        __import__("PIL.Image").Image.new("RGB", (32, 18)).save(root / "a.jpg")
        return p

    def test_shots_follow_sentences_and_tile_the_timeline(self):
        from studio.remotion_bridge import build_props
        p = self._project()
        plan = {"shots": [
            {"id": "a", "scene": "s1", "src": "a.jpg"},
            {"id": "b", "scene": "s1", "src": "a.jpg", "start": {"scene": "s1", "sentence": 1},
             "transition": {"kind": "zoomThrough", "duration": 0.5},
             "texts": [{"text": "T", "style": "title", "cue": {"scene": "s1", "sentence": 1, "offset": 0.5}}]},
            {"id": "c", "scene": "s2", "kind": "diagram", "start": {"scene": "s2", "at": "start"},
             "transition": {"kind": "filmDissolve", "duration": 0.6}}]}
        props, timeline, _ = build_props(p, plan, "preview", None, None)
        s = props["shots"]
        # sentence 1 of s1 starts at speech_start (0.8) + 2.0 = 2.8 s
        self.assertAlmostEqual(s[0]["duration"], 2.8 + 0.5, places=3)
        self.assertAlmostEqual(s[1]["texts"][0]["at"], 0.5, places=3)
        overlaps = sum(x.get("transitionIn", {}).get("duration", 0) for x in s)
        self.assertAlmostEqual(sum(x["duration"] for x in s) - overlaps, timeline["total"], places=2)
        self.assertEqual([c["kind"] for c in props["cues"]], ["sentence"] * 3)
        self.assertTrue(props["subtitles"])

    def test_until_truncates_and_unknown_code_is_refused(self):
        from studio.remotion_bridge import build_props
        p = self._project()
        plan = {"shots": [{"id": "a", "scene": "s1", "src": "a.jpg"},
                          {"id": "c", "scene": "s2", "start": {"scene": "s2", "at": "start"}, "src": "a.jpg"}]}
        props, _, _ = build_props(p, plan, "preview", 3.0, "DRAFT")
        self.assertEqual(len(props["shots"]), 1)
        self.assertEqual(props["duration"], 3.0)
        self.assertEqual(props["watermark"], "DRAFT")
        with self.assertRaises(StudioError):
            build_props(p, {"shots": [{"id": "a", "scene": "s1", "src": "missing.jpg"}]}, "preview", None, None)


class NaturalNarrationTest(TempStudioDB):
    """Paragraph mode (voice.chunking = "paragraph") and Flux TTS voices."""

    def test_flux_request_uses_v2_expressivity_and_its_own_price(self):
        from studio import credits
        calls = []

        def fake(url, **kw):
            calls.append(url)
            if "/speak" in url:
                return b"RIFF....WAVEfmt ", {"Content-Type": "audio/wav"}
            return json.dumps({"results": {"channels": [{"alternatives": [{"words": []}]}]}}).encode(), {}

        with mock.patch.dict("os.environ", {"DEEPGRAM_API_KEY": "k"}), \
                mock.patch("studio.tts_cloud.http.request", side_effect=fake):
            import tempfile
            raw = Path(tempfile.mkdtemp()) / "a.wav"
            DeepgramProvider().synth("Hello there.", {"voice": "flux-cliff-en", "expressivity": 1,
                                                      "_project": "p", "align": False}, raw, raw.parent)
            with self.assertRaisesRegex(StudioError, "expressivity"):
                DeepgramProvider().synth("Hi.", {"voice": "flux-cliff-en", "expressivity": 3}, raw, raw.parent)
            DeepgramProvider().synth("Hello there.", {"voice": "aura-2-pluto-en", "expressivity": 1,
                                                      "_project": "p", "align": False}, raw, raw.parent)
        self.assertIn("/v2/speak?", calls[0])
        self.assertIn("model=flux-cliff-en", calls[0])
        self.assertIn("expressivity=1", calls[0])
        self.assertIn("/v1/speak?", calls[1])                 # Aura-2 never gets expressivity
        self.assertNotIn("expressivity", calls[1])
        self.assertAlmostEqual(credits.summary()["deepgram"]["lifetime"]["usd"],
                               12 * 0.045 / 1000 + 12 * 0.030 / 1000, places=8)

    def test_chunks_follow_paragraphs_and_the_request_limit(self):
        from studio.tts import chunk_text
        text = "One is here. Two is here.\n\nThree starts a paragraph. Four ends it."
        self.assertEqual(chunk_text(text), [["One is here.", "Two is here."],
                                            ["Three starts a paragraph.", "Four ends it."]])
        long = " ".join(f"Sentence number {i} is a little longer than the others." for i in range(60))
        chunks = chunk_text(long, max_chars=400)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(" ".join(c)) <= 400 for c in chunks))
        self.assertEqual(sum(len(c) for c in chunks), 60)

    def test_paragraph_mode_keeps_exact_sentence_and_word_timings(self):
        import tempfile
        from types import SimpleNamespace
        from studio.tts import PARAGRAPH_PAUSE, narrate, split_sentences
        root = Path(tempfile.mkdtemp())
        proj = SimpleNamespace(id="p", narration_dir=root / "n", preview_narration_dir=root / "pn",
                               build_dir=root / "build")
        text = "First line here. Second line follows.\n\nA new paragraph begins. It ends now."
        script = {"voice": {"provider": "test", "preview_provider": "test", "chunking": "paragraph"},
                  "scenes": [{"id": "s1", "narration": text}]}
        meta = narrate(proj, script, mode="preview")["s1"]
        sents, words = meta["sentences"], meta["words"]
        self.assertEqual([s["text"] for s in sents], split_sentences(text))
        self.assertEqual(len(words), len(text.split()))
        self.assertEqual(sents[0]["start"], words[0]["start"])
        self.assertEqual(sents[2]["start"], words[6]["start"])             # first word of paragraph two
        self.assertTrue(all(a["start"] < b["start"] for a, b in zip(sents, sents[1:])))
        # within a paragraph there is no inserted pause; between paragraphs there is one
        self.assertLess(sents[1]["start"] - sents[0]["end"], PARAGRAPH_PAUSE)
        self.assertGreaterEqual(sents[2]["start"] - sents[1]["end"], PARAGRAPH_PAUSE - 0.01)
        self.assertLessEqual(sents[-1]["end"], meta["duration"] + 0.01)

    def test_scene_expressivity_follows_each_paragraph(self):
        import tempfile
        from types import SimpleNamespace
        from studio import tts
        root = Path(tempfile.mkdtemp())
        proj = SimpleNamespace(id="p", narration_dir=root / "n", preview_narration_dir=root / "pn",
                               build_dir=root / "build")
        seen, orig = [], tts.TestProvider.synth

        def spy(self, text, voice, raw, workdir):
            seen.append(voice.get("expressivity"))
            return orig(self, text, voice, raw, workdir)
        text = "Calm words here.\n\nNow something urgent!\n\nAnd quiet again."
        script = {"voice": {"provider": "test", "preview_provider": "test", "chunking": "paragraph",
                            "expressivity": 1},
                  "scenes": [{"id": "s1", "narration": text, "expressivity": [0, 2, -1]}]}
        with mock.patch.object(tts.TestProvider, "synth", spy):
            tts.narrate(proj, script, mode="preview")
        self.assertEqual(seen, [0, 2, -1])
        # a changed delivery is a new take, not a cache hit
        script["scenes"][0]["expressivity"] = [0, 1, -1]
        with mock.patch.object(tts.TestProvider, "synth", spy):
            tts.narrate(proj, script, mode="preview")
        self.assertEqual(seen[3:], [0, 1, -1])
        script["scenes"][0]["expressivity"] = [0, 1]
        with self.assertRaises(StudioError):
            tts.narrate(proj, script, mode="preview")
        self.assertEqual(tts.scene_voice({"voice": "x"}, {"id": "s", "narration": "a", "speed": 0.9})["speed"], 0.9)
        with self.assertRaises(StudioError):
            tts.scene_voice({}, {"id": "s", "narration": "a", "speed": 2})


class FinalDeliverableTest(unittest.TestCase):
    def test_short_is_approved_on_its_vertical_render(self):
        from studio.project import Project
        p = Project("demo-short")
        self.assertEqual(p.final_kind({"kind": "short"}), "shorts")
        self.assertEqual(p.final_mp4({"kind": "short"}).name, "demo-short_shorts.mp4")
        self.assertEqual(p.final_kind({"kind": "long"}), "final")
        self.assertEqual(p.final_mp4({}).name, "demo-short.mp4")

"""Fast unit tests (no FFmpeg needed):  python -m unittest discover tests"""
import unittest

from studio.render import build_timeline
from studio.subtitles import _chunks, cues_for


def script(n, t=0.7, fps=30):
    return {"format": {"width": 1920, "height": 1080, "fps": fps},
            "transition": {"type": "fade", "duration": t},
            "scenes": [{"id": f"s{i}", "narration": "x"} for i in range(n)]}


class TimelineTest(unittest.TestCase):
    def test_scenes_overlap_by_transition(self):
        tl = build_timeline(script(3), {"s0": 4.0, "s1": 5.0, "s2": 3.0})
        a, b, c = tl["scenes"]
        self.assertAlmostEqual(b["start"], a["start"] + a["duration"] - 0.7, places=2)
        self.assertAlmostEqual(tl["total"], c["start"] + c["duration"], places=6)

    def test_speech_never_overlaps_a_transition(self):
        tl = build_timeline(script(4), {f"s{i}": 3.3 for i in range(4)})
        sc = tl["scenes"]
        for cur, nxt in zip(sc, sc[1:]):
            speech_end = cur["speech_start"] + cur["speech_duration"]
            self.assertLessEqual(speech_end, nxt["start"])           # ends before next fade starts
            self.assertGreaterEqual(nxt["speech_start"], nxt["start"] + nxt["transition_in_duration"])

    def test_min_duration_respected(self):
        s = script(1)
        s["scenes"][0]["min_duration"] = 12
        self.assertGreaterEqual(build_timeline(s, {"s0": 1.0})["total"], 12)


class SubtitleTest(unittest.TestCase):
    def test_chunks_respect_length(self):
        text = "The quick brown fox jumps over the lazy dog. " * 4
        self.assertTrue(all(len(c) <= 50 for c in _chunks(text, 42)))

    def test_cues_cover_speech_exactly(self):
        cues = cues_for("One two three. Four five six seven eight nine ten eleven.", 2.0, 6.0)
        self.assertAlmostEqual(cues[0][0], 2.0)
        self.assertAlmostEqual(cues[-1][1], 8.0)


if __name__ == "__main__":
    unittest.main()

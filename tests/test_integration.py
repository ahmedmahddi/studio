"""End-to-end tests through the real CLI (FFmpeg required; no network).

    python -m unittest tests.test_integration
"""
import contextlib
import json
import shutil
import sqlite3
import subprocess
import sys
import unittest

from tests.helpers import Studio

HAVE_FFMPEG = shutil.which("ffmpeg") is not None
HAVE_FLITE = HAVE_FFMPEG and " flite " in subprocess.run(
    ["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout


@unittest.skipUnless(HAVE_FFMPEG, "FFmpeg not installed")
class ProductionFlowTest(unittest.TestCase):
    def setUp(self):
        self.s = Studio()

    def tearDown(self):
        self.s.cleanup()

    def test_full_flow_render_qc_final_approval(self):
        s = self.s
        d = s.make_project("flow")
        s.produce_final("flow")
        qc = s.cli("qc", "flow")
        self.assertEqual(qc.returncode, 0, qc.stdout + qc.stderr)
        report = json.loads((d / "output" / "qc_final.json").read_text())
        self.assertTrue(report["passed"])
        self.assertIn("words", report["checks"][[c["check"] for c in report["checks"]].index("subtitle timing source")]["detail"])
        s.cli("approve", "flow", "final", "--by", "test", check=0)
        self.assertIn("ready_to_publish", s.cli("list").stdout)
        s.cli("report", "flow", check=0)
        for f in ("licensing_report.md", "research_report.md", "production_report.md"):
            self.assertTrue((d / "output" / f).exists(), f)

    def test_approval_invalidated_by_edit(self):
        s = self.s
        d = s.make_project("edit")
        s.produce_final("edit")
        script = json.loads((d / "script.json").read_text())
        script["scenes"][0]["narration"] = "A different sentence now."
        (d / "script.json").write_text(json.dumps(script))
        r = s.cli("render", "edit")
        self.assertEqual(r.returncode, 3, r.stderr)                 # waiting for re-approval
        self.assertIn("changed since approval: script", r.stderr)

    def test_final_approval_rejects_tampered_output_and_inputs(self):
        s = self.s
        d = s.make_project("tamper")
        s.produce_final("tamper")
        s.cli("qc", "tamper", check=0)
        mp4 = d / "output" / "tamper.mp4"
        original = mp4.read_bytes()
        mp4.write_bytes(original + b"\0")
        r = s.cli("approve", "tamper", "final")
        self.assertEqual(r.returncode, 1)
        self.assertIn("sha256 mismatch", r.stderr)
        mp4.write_bytes(original)
        # change an input asset after QC: final approval must refuse
        (d / "assets" / "visuals" / "pattern.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"x" * 64)
        r = s.cli("approve", "tamper", "final")
        self.assertNotEqual(r.returncode, 0)
        self.assertRegex(r.stderr, r"inputs changed|changed since approval")

    def test_preview_voice_cannot_be_final(self):
        s = self.s
        s.make_project("draft", voice="flite")
        s.approve_inputs("draft")
        r = s.cli("narrate", "draft")
        self.assertEqual(r.returncode, 1)
        self.assertIn("preview-only", r.stderr)
        r = s.cli("render", "draft", "--draft")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("PREVIEW voice", r.stdout)
        r = s.cli("qc", "draft", "--draft")
        self.assertEqual(r.returncode, 2)
        self.assertIn("[FAIL] production (natural) voice", r.stdout)

    @unittest.skipUnless(HAVE_FLITE, "FFmpeg built without libflite")
    def test_ungated_preview_with_real_preview_voice(self):
        """Owner-free technical preview: real Flite voice, watermark, QC fails honestly."""
        s = self.s
        d = s.make_project("pv", voice="deepgram", preview="flite")
        r = s.cli("render", "pv", "--preview")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        meta = json.loads((d / "narration" / "preview" / "a.json").read_text())
        self.assertEqual(meta["provider"], "flite")
        self.assertFalse(meta["production"])
        self.assertTrue((d / "output" / "pv_preview.mp4").exists())
        r = s.cli("qc", "pv", "--preview")
        self.assertEqual(r.returncode, 2)
        self.assertIn("[FAIL] production (natural) voice", r.stdout)
        self.assertIn("[FAIL] upstream approvals", r.stdout)

    def test_qc_fails_closed_when_measurement_unparsable(self):
        s = self.s
        s.make_project("closed")
        s.produce_final("closed")
        code = ("import studio.qc as q; q._ffmpeg_measure = lambda path, args: (0, 'garbage');"
                "from studio.project import Project; p = Project('closed');"
                "r = q.run_qc(p, p.load_script(), 'final');"
                "print([c['check'] for c in r['checks'] if not c['ok']]); print(r['passed'])")
        out = s.py(code)
        self.assertIn("loudness measurable", out.stdout, out.stderr)
        self.assertTrue(out.stdout.strip().endswith("False"))

    def test_path_traversal_and_bad_ids_rejected(self):
        s = self.s
        self.assertEqual(s.cli("new", "../evil", "--title", "x").returncode, 1)
        d = s.make_project("trav")
        script = json.loads((d / "script.json").read_text())
        script["scenes"][0]["background"]["src"] = "../../../etc/passwd"
        script["scenes"][1]["id"] = "b/../../x"
        (d / "script.json").write_text(json.dumps(script))
        r = s.cli("render", "trav", "--preview")
        self.assertEqual(r.returncode, 1)
        self.assertIn("must be relative", r.stderr)
        self.assertIn("Invalid scene id", r.stderr)

    def test_stale_lock_is_recovered(self):
        s = self.s
        d = s.make_project("lock")
        dead = subprocess.Popen([sys.executable, "-c", "pass"]); dead.wait()
        import socket
        (d / "build").mkdir(exist_ok=True)
        (d / "build" / ".render.lock").write_text(json.dumps(
            {"pid": dead.pid, "host": socket.gethostname(), "time": 0}))
        r = s.cli("render", "lock", "--preview")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("recovering stale lock", r.stdout)
        self.assertFalse((d / "build" / ".render.lock").exists())


@unittest.skipUnless(HAVE_FFMPEG, "FFmpeg not installed")
class JobQueueTest(unittest.TestCase):
    def setUp(self):
        self.s = Studio()

    def tearDown(self):
        self.s.cleanup()

    @contextlib.contextmanager
    def db(self):
        conn = sqlite3.connect(self.s.root / "studio.db")
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def jobs(self, pid):
        with self.db() as c:
            return {r["kind"]: dict(r) for r in c.execute("SELECT * FROM jobs WHERE project_id=?", (pid,))}

    def test_parallel_pipelines_gates_and_failures(self):
        s = self.s
        for pid in ("p1", "p2"):
            s.make_project(pid)
            s.approve_inputs(pid)
        s.make_project("p3")                     # nothing approved: must wait, not fail
        for pid in ("p1", "p2", "p3"):
            s.cli("enqueue", pid, check=0)
        # p1/p2 need narration approval after narrate; run until narrate done
        s.cli("worker", "--concurrency", "2", "--min-free-gb", "0.1", "--max-cpu", "100",
              "--until-idle", "--max-seconds", "240", check=0)
        for pid in ("p1", "p2"):
            j = self.jobs(pid)
            self.assertEqual(j["narrate"]["status"], "done")
            self.assertEqual(j["render"]["status"], "waiting")       # narration not yet approved
            s.cli("approve", pid, "narration", check=0)
        self.assertEqual(self.jobs("p3")["narrate"]["status"], "waiting")
        with self.db() as c:                     # make waiting jobs due now
            c.execute("UPDATE jobs SET next_run_at='2000-01-01T00:00:00+00:00' WHERE status='waiting'")
            c.execute("UPDATE jobs SET status='cancelled' WHERE project_id='p3'")
        s.cli("worker", "--concurrency", "2", "--min-free-gb", "0.1", "--max-cpu", "100",
              "--until-idle", "--max-seconds", "400", check=0)
        for pid in ("p1", "p2"):
            j = self.jobs(pid)
            self.assertEqual({k: v["status"] for k, v in j.items()},
                             {"acquire": "done", "narrate": "done", "render": "done", "qc": "done"})
            self.assertTrue((s.project_dir(pid) / "output" / f"{pid}.mp4").exists())

    def test_retry_backoff_then_fail_and_dependants_cancelled(self):
        s = self.s
        d = s.make_project("bad", voice="nonexistent")
        s.approve_inputs("bad")
        s.cli("enqueue", "bad", check=0)
        with self.db() as c:
            c.execute("UPDATE jobs SET backoff_s=0.1, max_attempts=2 WHERE project_id='bad'")
        s.cli("worker", "--min-free-gb", "0.1", "--until-idle", "--max-seconds", "120", check=0)
        j = self.jobs("bad")
        self.assertEqual(j["narrate"]["status"], "failed")
        self.assertEqual(j["narrate"]["attempts"], 2)
        self.assertEqual(j["render"]["status"], "cancelled")
        self.assertEqual(j["qc"]["status"], "cancelled")
        # fix the cause and retry with cascade: the pipeline resumes
        script = json.loads((d / "script.json").read_text())
        script["voice"]["provider"] = "test"
        (d / "script.json").write_text(json.dumps(script))
        s.cli("retry", str(j["narrate"]["id"]), "--cascade", check=0)
        s.cli("worker", "--min-free-gb", "0.1", "--until-idle", "--max-seconds", "120", check=0)
        self.assertEqual(self.jobs("bad")["narrate"]["status"], "done")
        self.assertEqual(self.jobs("bad")["render"]["status"], "waiting")

    def test_credit_cap_refuses_before_any_request_and_never_retries(self):
        s = self.s
        s.make_project("cap", voice="deepgram")
        s.approve_inputs("cap")
        (s.root / "budget.json").write_text(json.dumps({"deepgram": {"per_project_usd": 0.0001}}))
        s.env["DEEPGRAM_API_KEY"] = "dummy-never-sent"
        s.env["HTTPS_PROXY"] = s.env["https_proxy"] = "http://127.0.0.1:9"     # any network use would fail loudly
        r = s.cli("narrate", "cap")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("over the cap", r.stderr)
        s.cli("enqueue", "cap", "narrate", check=0)
        s.cli("worker", "--min-free-gb", "0.1", "--until-idle", "--max-seconds", "60", check=0)
        j = self.jobs("cap")["narrate"]
        self.assertEqual((j["status"], j["attempts"]), ("failed", 1))
        self.assertIn("deepgram", s.cli("credits", check=0).stdout)

    def test_interrupted_job_is_recovered_and_resumed(self):
        s = self.s
        s.make_project("crash")
        s.approve_inputs("crash")
        s.cli("enqueue", "crash", "narrate", check=0)
        dead = subprocess.Popen([sys.executable, "-c", "pass"]); dead.wait()
        import socket
        with self.db() as c:                      # simulate a worker that died mid-job
            c.execute("UPDATE jobs SET status='running', attempts=1, lease_owner=?, pid=?, "
                      "lease_expires_at='2000-01-01T00:00:00+00:00'",
                      (f"{socket.gethostname()}:{dead.pid}", dead.pid))
        r = s.cli("worker", "--min-free-gb", "0.1", "--until-idle", "--max-seconds", "120", check=0)
        self.assertIn("recovered 1", r.stdout)
        j = self.jobs("crash")["narrate"]
        self.assertEqual(j["status"], "done")
        self.assertEqual(j["attempts"], 1)       # interruption did not consume an attempt

    def test_heavy_jobs_held_when_resources_low(self):
        s = self.s
        s.make_project("res")
        s.approve_inputs("res")
        s.cli("enqueue", "res", "render", "--", "--preview", check=0)
        r = s.cli("worker", "--min-free-gb", "100000", "--until-idle", "--max-seconds", "8", check=0)
        self.assertIn("holding heavy job", r.stdout)
        self.assertEqual(self.jobs("res")["render"]["status"], "queued")


if __name__ == "__main__":
    unittest.main()

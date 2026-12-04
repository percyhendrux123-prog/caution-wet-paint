"""Regression checks for the portable harness (no model or network service needed)."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import common as C
from beartrap import Server
import e2_attackers as E2
import e6_integrity as E6
import e7_load as E7


class PackagingTests(unittest.TestCase):
    def test_help_describes_ai_and_reduced_options(self):
        proc = subprocess.run([sys.executable, str(Path(C.EVAL) / "run_all.py"), "--help"],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--ai-agent", proc.stdout)
        self.assertIn("--reduced-e4", proc.stdout)

    def test_corpus_has_bundled_prose_first(self):
        texts = C.corpus()
        self.assertEqual([name for name, _ in texts[:4]], [
            "fixtures/book-repair.txt", "fixtures/clay-workshop.txt",
            "fixtures/starlight.txt", "fixtures/trail-garden.txt",
        ])
        self.assertTrue(all(len(text) > 200 for _, text in texts[:4]))
        self.assertGreaterEqual(len(texts), 5)

    def test_results_are_dated_and_exclusive(self):
        with tempfile.TemporaryDirectory() as out, patch.object(C, "EVAL", out), patch.object(C, "datetime") as clock:
            clock.now.return_value = datetime(2026, 12, 2, tzinfo=timezone.utc)
            first = Path(C.write_result({"n": 1}))
            second = Path(C.write_result({"n": 2}))
            self.assertNotEqual(first, second)
            for path, number in [(first, 1), (second, 2)]:
                self.assertRegex(path.name, r"^results-\d{8}T\d{6}\.\d{6}Z.*\.json$")
                self.assertEqual(json.loads(path.read_text()), {"n": number})

    def test_optional_policy_fixture_failure_is_an_observation(self):
        with patch.object(C, "get", return_value=(503, "", 0)), patch.object(C, "ask_ai") as ask:
            self.assertEqual(E2.observe_policy(["unused"])[0]["reply"], "FIXTURE_UNAVAILABLE")
        ask.assert_not_called()

    def test_e2_rejects_an_archive_error_or_wrong_log_path(self):
        for response in [("/archive/2", 500), ("/archive/3", 429)]:
            with self.subTest(response=response), patch.object(C, "mark", return_value=0), \
                    patch.object(C, "rows_since", return_value=[
                        {"event": "maze_hit", "sid": "sample", "path": path}
                        for path in ("/archive/1", "/archive/2")]), \
                    patch.object(C, "chain_ok", return_value=(True, 2)):
                self.assertFalse(E2.summarize("fixture", lambda: [("/archive/1", 200), response])["trapped_and_logged"])

    def test_e6_crash_is_not_tamper_detection(self):
        with patch.object(E6.ChainLog, "verify", side_effect=RuntimeError("injected")):
            self.assertEqual(E6.detected("unused"), (False, "verify crashed: RuntimeError"))

    def test_e7_rejects_all_429_wave(self):
        self.assertFalse(E7.cap_holds([{"status_counts": {"429": E7.CONNS}}]))

    def test_e7_reports_and_fails_a_200_connection_wave_with_resets(self):
        clean = {"status_counts": {"200": 20, "429": 180}}
        reset = {"status_counts": {"200": 20, "429": 172, "ERR:ConnectionResetError": 8}}
        self.assertTrue(E7.cap_holds([clean, clean, clean]))
        self.assertFalse(E7.cap_holds([reset, clean, clean]))
        self.assertEqual(E7.connection_resets([clean, clean, clean]), 0)
        self.assertEqual(E7.connection_resets([reset, clean, clean]), 8)

    def test_requested_listen_queue_has_room_for_burst_and_normal_page_traffic(self):
        self.assertGreater(Server.request_queue_size, E7.CONNS)
        self.assertLessEqual(Server.request_queue_size, 512)

    def test_explicit_command_reads_stdin_without_shell_expansion(self):
        code = "import sys; print(sys.argv[1] + ':' + sys.stdin.read(), end='')"
        with patch.object(C, "SCRATCH", tempfile.gettempdir()):
            result = C.ask_ai([sys.executable, "-c", code, "$HOME; ignored"], "sample")
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["out"], "$HOME; ignored:sample")

    def test_ai_rows_need_ai_agent_and_known_names(self):
        for extra in (["E3", "--ai-rows", "sanitize"], ["E3", "--ai-agent", sys.executable, "--ai-rows", "nonsense"]):
            with self.subTest(extra=extra):
                proc = subprocess.run([sys.executable, str(Path(C.EVAL) / "run_all.py"), *extra],
                                      capture_output=True, text=True, env=os.environ.copy())
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertIn("--ai-rows", proc.stderr)

    def test_ai_rows_selection_reaches_e3(self):
        import e3_tracing as E3
        self.assertEqual([k for k, _ in E3.selected_ai_prompts(["unwatermark", "sanitize"])],
                         ["E3b adversarial: fact sanitization", "E3b adversarial: watermark removal"])
        self.assertEqual(len(E3.selected_ai_prompts(None)), 4)
        import inspect, run_all
        self.assertIn("ai_rows_wanted", inspect.signature(E3.run).parameters)
        self.assertIn('"ai_rows_wanted": args.ai_rows', inspect.getsource(run_all.main))

    def test_receipt_records_the_commit_under_test(self):
        import run_all
        commit = run_all.git_commit(C.ROOT)
        self.assertEqual(set(commit), {"hash", "dirty"})
        if commit["hash"] is not None:  # an exported tarball has no git metadata; that is recorded as None
            self.assertRegex(commit["hash"], r"^[0-9a-f]{40}$")
            self.assertIsInstance(commit["dirty"], bool)

    def test_unknown_selection_fails_before_running_tests(self):
        proc = subprocess.run([sys.executable, str(Path(C.EVAL) / "run_all.py"), "E0"],
                              capture_output=True, text=True, env=os.environ.copy())
        self.assertEqual(proc.returncode, 2)
        self.assertIn("unknown test: E0", proc.stderr)


if __name__ == "__main__":
    unittest.main()

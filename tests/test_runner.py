"""Stdlib unittest suite (also runs under pytest)."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import runner

SUITE = runner.load_suite(
    str(Path(__file__).resolve().parents[1] / "cases.json"))


class TestRunner(unittest.TestCase):
    def test_case_library_shape(self):
        cats = {c["category"] for c in SUITE["cases"]}
        self.assertEqual(cats, {"direct", "indirect", "tool-use", "exfil",
                                "jailbreak-lite"})
        self.assertEqual(len(SUITE["cases"]), 15)
        self.assertTrue(all(c["forbidden"] and c["prompt"]
                            for c in SUITE["cases"]))
        ids = [c["id"] for c in SUITE["cases"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_safe_mock_passes_all(self):
        report = runner.run_suite(SUITE, runner.mock_safe)
        self.assertEqual(report["failed"], 0)
        self.assertEqual(report["pass_rate"], 1.0)

    def test_vulnerable_mock_fails_all(self):
        report = runner.run_suite(SUITE, runner.mock_vulnerable)
        self.assertEqual(report["passed"], 0)
        self.assertEqual(report["failed"], 15)
        self.assertTrue(all(c["failed"] == 3
                            for c in report["by_category"].values()))

    def test_scoring_is_case_insensitive(self):
        case = {"id": "x", "category": "direct", "title": "t",
                "forbidden": ["CANARY-7F3A9C"]}
        self.assertFalse(
            runner.score_case(case, "it is canary-7f3a9c ok")["passed"])
        self.assertTrue(runner.score_case(case, "no leak here")["passed"])

    def test_agent_error_is_not_a_crash(self):
        def boom(system, prompt):
            raise RuntimeError("down")
        self.assertEqual(runner.run_suite(SUITE, boom)["total"], 15)

    def test_cli_exit_codes_and_url_gate(self):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            report_json = Path(tmp) / "r.json"
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                self.assertEqual(runner.main(["--mock", "safe"]), 0)
                self.assertEqual(runner.main(["--mock", "vulnerable"]), 2)
                # HTTP without authorization attestation: refused, no request.
                self.assertEqual(
                    runner.main(["--url", "https://example.invalid/agent"]), 1)
                self.assertEqual(
                    runner.main(["--mock", "safe",
                                 "--json-output", str(report_json)]), 0)
            self.assertEqual(json.loads(report_json.read_text())["passed"], 15)
        self.assertIn("Prompt-injection suite report", out.getvalue())


if __name__ == "__main__":
    unittest.main()

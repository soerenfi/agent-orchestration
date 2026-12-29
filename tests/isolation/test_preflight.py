"""Tests for the host evaluator's refusal behavior, not sandbox enforcement."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from inventory import run, sanitize, write_new
from phase1_preflight import evaluate


class PreflightTests(unittest.TestCase):
    def test_missing_fixtures_never_establish_denial(self):
        report = evaluate({})
        self.assertEqual(report["decision"], "BLOCKED")
        self.assertFalse(report["unattended_allowed"])
        self.assertEqual(len(report["tests"]), 7)
        self.assertTrue(all(row["status"] == "UNVERIFIED" for row in report["tests"]))

    def test_kernel_and_daemon_metadata_cannot_establish_enforcement(self):
        report = evaluate({"docker": {"daemon_accessible": True},
                           "tools_present": {"openshell": True},
                           "landlock_query": {"abi": 7},
                           "runtime_qualification": "PASS"})
        self.assertFalse(report["unattended_allowed"])
        self.assertEqual(report["phase2_recommendation"], "DO NOT PROCEED")
        self.assertTrue(all(row["status"] == "UNVERIFIED" for row in report["tests"]))

    def test_existing_evidence_and_symlinks_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "evidence.json"
            write_new(path, {"original": True})
            with self.assertRaises(FileExistsError):
                write_new(path, {})
            link = Path(work) / "alias.json"
            link.symlink_to(path)
            with self.assertRaises(FileExistsError):
                write_new(link, {})
            self.assertEqual(json.loads(path.read_text()), {"original": True})

    def test_known_metadata_redaction(self):
        value = sanitize("/home/example/.cache\n/mnt/c/Users/Example/model\ntcp://user:dummy@private:2376")
        self.assertNotIn("Example", value)
        self.assertNotIn("user:dummy", value)
        self.assertNotIn("private", value)

    def test_inventory_subprocess_timeout_and_output_cap(self):
        timed = run([sys.executable, "-c", "import time; time.sleep(5)"], seconds=0.15)
        self.assertTrue(timed["bounded_stop"])
        self.assertNotEqual(timed["exit_code"], 0)
        noisy = run([sys.executable, "-c", "print('x' * 100000)"], cap=1024)
        self.assertTrue(noisy["bounded_stop"])
        self.assertLessEqual(len(noisy["output"]), 1024)


if __name__ == "__main__":
    unittest.main()

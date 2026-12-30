"""Setup safety and lifecycle tests; no real service or network calls."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


setup = module("setup", "setup_workstation.py")
forward = module("forward", "run_opencode_forward.py")


def reply(code=0, stdout="", stderr=""):
    return subprocess.CompletedProcess([], code, stdout, stderr)


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.data = setup.load_manifest()

    def test_setup_steps_preview_without_execution(self):
        with patch.object(setup, "run", side_effect=AssertionError("executed")), patch.object(setup, "host_check", side_effect=AssertionError("host queried")):
            for step in ("plan", *setup.STEPS):
                with self.subTest(step=step), contextlib.redirect_stdout(io.StringIO()) as output:
                    setup.main([step])
                    self.assertIn("PREVIEW", output.getvalue())

    def test_remote_docker_host_refused_before_daemon_query(self):
        with patch.dict("os.environ", {"DOCKER_HOST": "tcp://example.invalid:2376"}, clear=True), patch.object(setup, "run") as run:
            with self.assertRaises(RuntimeError):
                setup.native_docker(self.data)
            run.assert_not_called()

    def test_context_precedes_docker_host(self):
        def fake(args, **kwargs):
            if args[:3] == ["docker", "context", "inspect"]:
                return reply(stdout="unix:///var/run/docker.sock\n")
            if args[:2] == ["docker", "info"]:
                return reply(stdout=json.dumps({"OperatingSystem": "Ubuntu 24.04.5 LTS", "ServerVersion": "29.9.1"}))
            return reply(stdout="dockerd\n")
        with patch.dict("os.environ", {"DOCKER_CONTEXT": "default", "DOCKER_HOST": "tcp://example.invalid"}, clear=True), patch.object(setup, "run", side_effect=fake) as run:
            setup.native_docker(self.data)
            self.assertIn("default", run.call_args_list[0].args[0])

    def test_existing_files_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config"
            self.assertTrue(setup.write_same_or_new(path, "original"))
            self.assertFalse(setup.write_same_or_new(path, "original"))
            with self.assertRaises(RuntimeError):
                setup.write_same_or_new(path, "replacement")
            self.assertEqual(path.read_text(), "original")

    def test_symlinks_and_symlink_parents_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "alias").symlink_to(root / "absent")
            with self.assertRaises(RuntimeError):
                setup.write_same_or_new(root / "alias", "data")
            (root / "real").mkdir()
            (root / "parent").symlink_to(root / "real", target_is_directory=True)
            with self.assertRaises(RuntimeError):
                setup.write_same_or_new(root / "parent/file", "data")

    def test_tampered_cached_package_refused_without_network(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(setup, "ROOT", Path(directory)):
            path = Path(directory) / ".local/setup/openshell_0.1.12-1_amd64.deb"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"synthetic corrupted download")
            with patch.object(setup.urllib.request, "urlopen", side_effect=AssertionError("network")):
                with self.assertRaisesRegex(RuntimeError, "SHA-256"):
                    setup.package_file(self.data)

    def test_auth_failure_does_not_create_sandbox(self):
        with patch.object(setup, "native_docker"), patch.object(setup, "gateway_ready", return_value=True), patch.object(setup, "check_model"), patch.object(setup, "run", return_value=reply(1, stderr="unauthorized")) as run:
            with self.assertRaisesRegex(RuntimeError, "other than absence"):
                setup.create_sandbox(self.data)
            self.assertEqual(run.call_count, 1)

    def test_existing_sandbox_is_not_recreated(self):
        with patch.object(setup, "native_docker"), patch.object(setup, "gateway_ready", return_value=True), patch.object(setup, "check_model"), patch.object(setup, "run", return_value=reply(stdout='{"phase":"Ready"}')) as run, contextlib.redirect_stdout(io.StringIO()):
            setup.create_sandbox(self.data)
            self.assertEqual(run.call_count, 1)

    def test_create_command_uses_pin_and_restart_without_mounts(self):
        args = setup.sandbox_command(self.data)
        self.assertIn("@sha256:", args[args.index("--from") + 1])
        self.assertEqual(args[args.index("--restart-policy") + 1], "always")
        self.assertIn("--no-auto-providers", args)
        self.assertNotIn("--upload", args)
        self.assertNotIn("--gpu", args)
        self.assertNotIn("--gateway-insecure", args)

    def test_completed_sandbox_started_once(self):
        responses = [reply(stdout="{}"), reply(stdout='{"phase":"Completed"}'),
                     reply(), reply(stdout="{}"), reply(stdout='{"phase":"Ready"}')]
        with patch.object(forward, "query", side_effect=responses) as query:
            forward.wait_ready(["openshell"], "test", pause=lambda _: None)
            self.assertEqual(sum(call.args[1] == ["sandbox", "start", "test"] for call in query.call_args_list), 1)

    def test_infrastructure_error_is_not_blindly_restarted(self):
        with patch.object(forward, "query", side_effect=[reply(stdout="{}"), reply(stdout='{"phase":"Error","conditions":[{"reason":"RuntimeFailure"}]}')]) as query:
            with self.assertRaises(RuntimeError):
                forward.wait_ready(["openshell"], "test", pause=lambda _: None)
            self.assertEqual(query.call_count, 2)

    def test_gateway_outage_has_deadline_without_creating_resources(self):
        with patch.object(forward, "query", return_value=reply(1)) as query:
            with self.assertRaisesRegex(RuntimeError, "deadline"):
                forward.wait_ready(["openshell"], "test", seconds=3, clock=iter([0, 1, 4]).__next__, pause=lambda _: None)
            self.assertEqual(query.call_count, 1)


if __name__ == "__main__":
    unittest.main()

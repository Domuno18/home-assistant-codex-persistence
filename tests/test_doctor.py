"""TC-034: installation-aware diagnosis, read-only behavior and safe output."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from test_codex_persistence import PersistenceHarness, ROOT
from test_hacp_remote import snapshot


class DoctorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.h = PersistenceHarness(Path(tmp.name))
        self.h.seed_logged_in_state()
        self.paths = self.h.configure_fake_supervisor()
        self.app = {"version": "8.0.0", "version_latest": "8.1.0", "state": "started",
                    "protected": True, "update_available": True, "hostname": "private-fixture"}
        self.env = {f"HACP_TEST_SUPERVISOR_{k.upper()}": str(v) for k, v in self.paths.items()}
        self.env["SUPERVISOR_TOKEN"] = "test.only-token_123"
        self.env["HACP_SKIP_ADDON_CONFIG"] = "NO"
        self.assertEqual(self.h.install(**self.env).returncode, 0)
        self.remote_config = self.h.runtime / "state/remote.json"
        self.helper = self.h.runtime / "bootstrap/hacp_remote.py"
        self.options = json.loads(self.paths["state"].read_text())
        self.options["init_commands"].append("echo private-fixture")
        self.save_options()

    def save_options(self):
        self.paths["state"].write_text(json.dumps(self.options))
        self.paths["call_log"].write_text("")

    def diagnose(self, *args, expected=0, **extra):
        env = self.h.env(**self.env)
        env["HACP_TEST_APP_INFO"] = json.dumps(self.app)
        env.update(extra)
        result = subprocess.run(["sh", str(self.h.installed_script), "doctor", *args],
                                text=True, capture_output=True, env=env, timeout=15)
        self.assertEqual(result.returncode, expected, result.stdout)
        for marker in (str(self.h.base), "test-user", "test.only-token", "private-fixture",
                       "hosts.yml", "auth.json", "init_commands", "jsonl", "echo keep"):
            self.assertNotIn(marker, result.stdout + result.stderr)
        if expected != 2:
            self.assertEqual(result.stderr, "")
        return result.stdout

    def test_change_available_share_and_read_only(self):
        before = snapshot(self.h.runtime)
        baseline = self.paths["state"].read_bytes()
        human = self.diagnose()
        self.assertIn("Verify a backup", human)
        data = json.loads(self.diagnose("--json"))
        self.assertEqual(data["result"], "review")
        self.assertEqual(data["addon"]["update"], "available")
        self.assertEqual(data["addon"]["installed"], self.app["version"])
        self.assertEqual(data["hacp"], (ROOT / "VERSION").read_text().strip())
        self.assertEqual(data["access_profile"], "different_or_unset")
        self.assertEqual(data["remote"], "disabled")
        self.assertEqual(data["codex_login"], "recognized")
        self.assertEqual(data["github_login"], "valid")
        support = self.diagnose("--share")
        for marker in ("8.0.0", "8.1.0", data["hacp"], "disabled", "profile", "Remote", "available"):
            self.assertNotIn(marker, support)
        self.assertEqual(support.count("ok"), 5)
        self.assertEqual(self.paths["call_log"].read_text().splitlines(), ["GET"] * 3)
        self.assertEqual(self.paths["state"].read_bytes(), baseline)
        self.assertEqual(before, snapshot(self.h.runtime))

    def test_unknown_and_malformed_fields_are_not_passed_through(self):
        self.app.update(version="8.0.0\nprivate-fixture", version_latest={"value": "private-fixture"},
                        protected=None, update_available="false", state="private-fixture")
        data = json.loads(self.diagnose("--json", expected=1))
        self.assertEqual(data["result"], "blocked")
        self.assertEqual(data["addon"], {"installed": None, "latest": None, "protection": "unknown",
                                         "state": "unknown", "update": "unknown"})
        data = json.loads(self.diagnose("--json", expected=1, HACP_TEST_HTTP_STATUS="302"))
        self.assertEqual(data["startup"], "unknown")
        self.assertEqual(data["persistence"], "ok")

    def test_auth_failure_and_misplaced_startup(self):
        self.options["init_commands"].reverse()
        self.save_options()
        data = json.loads(self.diagnose("--json", expected=1, HACP_TEST_GH_TOKEN_SOURCE="private-fixture"))
        self.assertEqual(data["startup"], "boot_mismatch")
        self.assertEqual(data["github_login"], "failed")
        self.assertIn("Startup       check", self.diagnose("--share", expected=1))
        self.assertEqual(self.paths["call_log"].read_text().splitlines(), ["GET", "GET"])

    def test_unknown_remote_setup_and_unsafe_helper_are_never_executed(self):
        self.remote_config.write_text('{"enabled":true,"cli":"native-managed-current"}')
        self.remote_config.chmod(0o600)
        sentinel = self.h.base / "must-not-exist"
        self.helper.write_text(f"open({str(sentinel)!r},'w').close()")
        self.helper.chmod(0o777)
        data = json.loads(self.diagnose("--json", expected=1))
        self.assertFalse(sentinel.exists())
        self.assertEqual(data["startup"], "remote_mismatch")
        self.assertEqual(data["remote"], "unknown")
        self.remote_config.unlink()
        self.remote_config.symlink_to(self.helper)
        self.assertEqual(json.loads(self.diagnose("--json", expected=1))["remote"], "invalid")
        self.assertFalse(sentinel.exists())

    def test_remote_connection_requires_valid_second_command_and_packages(self):
        self.remote_config.write_text('{"enabled":true,"cli":"native-managed-current"}')
        self.remote_config.chmod(0o600)
        self.helper.write_text('print(\'{"daemon":"running","connection":"connected","id":"private-fixture"}\')')
        self.helper.chmod(0o700)
        command = ("HACP_REMOTE=home-assistant-codex-persistence python3 "
                   f"{self.helper} boot --runtime-root {self.h.runtime}")
        self.options["init_commands"].insert(1, command)
        self.options["packages"].extend(["procps", "python3"])
        self.save_options()
        data = json.loads(self.diagnose("--json"))
        self.assertEqual((data["remote"], data["startup"]), ("connected", "ok"))
        self.options["packages"].remove("procps")
        self.save_options()
        self.assertEqual(json.loads(self.diagnose("--json", expected=1))["startup"], "remote_mismatch")
        self.options["packages"].append("procps")
        self.helper.write_text('print(\'{"daemon":"stale","connection":"unavailable"}\')\nraise SystemExit(1)')
        self.save_options()
        self.assertEqual(json.loads(self.diagnose("--json", expected=1))["remote"], "stale")
        self.remote_config.unlink()
        self.assertEqual(json.loads(self.diagnose("--json", expected=1))["startup"], "remote_mismatch")

    def test_healthy_setup_and_invalid_arguments(self):
        self.assertEqual(self.h.configure_access().returncode, 0)
        self.app.update(version_latest="8.0.0", update_available=False)
        self.assertEqual(json.loads(self.diagnose("--json"))["result"], "ok")
        self.app.update(protected=False)
        self.assertEqual(json.loads(self.diagnose("--json"))["result"], "review")
        self.diagnose("--json", "--share", expected=2)
        self.diagnose("--repair", expected=2)
        self.assertEqual(self.paths["call_log"].read_text().splitlines(), ["GET", "GET"])

    def test_damaged_runtime_blocks_dependent_checks(self):
        (self.h.runtime / "state/active-generation").unlink()
        data = json.loads(self.diagnose("--json", expected=1))
        self.assertEqual(data["persistence"], "failed")
        for key in ("remote", "github_login", "codex_login", "access_profile", "startup"):
            self.assertEqual(data[key], "unknown")

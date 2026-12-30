"""TC-035: exercise offline checks with constructed, nonfunctional examples."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import quote

from scripts.check_disclosure import categories, restricted_path


CHECK = Path(__file__).resolve().parents[1] / "scripts/check_disclosure.py"


class DisclosureTests(unittest.TestCase):
    def test_address_forms_and_credentials_are_detected(self):
        # Use reserved documentation addresses. Do not put live data in fixtures.
        address = ".".join(("203", "0", "113", "10"))
        ipv6 = ":".join(("2001", "db8", "", "2"))
        cloud = ".".join(("example", "ui", "nabu", "casa"))
        for marker in (address, ipv6, ipv6[:-1], "http" + "s://" + cloud,
                       cloud.upper(), cloud.replace(".", "%2E"), "device." + "local",
                       "https:" + "//unknown.example/path", "test" + "@example.org",
                       "Bearer " + "x" * 24, "Bearer " + "test.only-token_1234",
                       "refresh_token" + "=" + "x" * 20,
                       "/api/webhook/" + "x" * 24, "gh" + "p_" + "x" * 36,
                       "-----BEGIN " + "OPENSSH PRIVATE" + " KEY-----",
                       "https:" + "//user" + "@github.com/org/repo"):
            with self.subTest(length=len(marker)):
                self.assertTrue(categories(marker.encode()))
                self.assertTrue(categories(quote(marker, safe="").encode()))

    def test_share_only_has_categories_and_counts(self):
        value = "https:" + "//hidden.example/internal"
        result = subprocess.run([sys.executable, str(CHECK), "--stdin"], input=value,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("unreviewed URL", result.stdout)
        self.assertNotIn("hidden", result.stdout + result.stderr)
        self.assertNotIn("internal", result.stdout + result.stderr)

    def test_public_links_and_synthetic_login_remain_valid(self):
        for value in ("https://github.com/example/project", "http://localhost/addons/self/info",
                      "HACP 1.0.0", "maintainer" + "@users.noreply.github.com",
                      "Bearer test.only-token_123"):
            self.assertFalse(categories(value.encode()))

    def test_private_paths_and_noncanonical_names_are_rejected(self):
        for name in (".StAtE/remote.json", ".ssh/file", "data/.ENV.production", "hosts.yml",
                     "operator/MEMORY.md", "temporary/sessions/note.txt", "log.JsOnL",
                     "data/cache.db-wal", "data/file.sqlite3-shm", "reports/a.log",
                     "data/local.key", "data//name", "./data", r"path\entry", "drive:name",
                     "name\nother", "copy.zip", "state/config.toml", "system/.storage/record"):
            self.assertTrue(restricted_path(name))
        self.assertFalse(restricted_path("examples/memory/MEMORY.md"))
        self.assertFalse(restricted_path("config/secrets.example.yaml"))
        self.assertTrue(categories(b"\x00"))
        self.assertTrue(categories(b"\xff"))

    def test_service_keys_detected_in_standalone_checks(self):
        for value in ("glpat-" + "x" * 20, "AKIA" + "0" * 16, "AIza" + "x" * 30,
                      "xoxb-" + "x" * 10, "0" * 9 + ":AA" + "x" * 30,
                      "eyJ" + "x" * 20, "sk_" + "x" * 20):
            self.assertIn("service credential", categories(value.encode()))

    def test_local_and_full_history_modes_check_annotated_tags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {"PATH": os.environ["PATH"], "HOME": tmp, "GIT_CONFIG_NOSYSTEM": "1"}
            for file in ("scripts/check_disclosure.py", "scripts/security-scan.sh",
                         ".githooks/secret-patterns.sh"):
                (root / file).parent.mkdir(exist_ok=True)
                (root / file).write_bytes((CHECK.parents[1] / file).read_bytes())

            def git(*args):
                subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, check=True)

            def scan(mode):
                return subprocess.run(["bash", "scripts/security-scan.sh", mode], cwd=root,
                                      env=env, capture_output=True, text=True, timeout=15)

            git("init", "-q")
            git("config", "user.name", "HACP Test")
            git("config", "user.email", "test" + "@users.noreply.github.com")
            git("commit", "--allow-empty", "-qm", "Synthetic history")
            modes = ("--history", "--all-history")
            for mode in modes:
                self.assertEqual(scan(mode).returncode, 0)
            marker = "glpat-" + "x" * 21
            git("tag", "-a", "sample", "-m", marker)
            for mode in modes:
                result = scan(mode)
                self.assertEqual(result.returncode, 1)
                self.assertIn("service credential", result.stdout)
                self.assertNotIn(marker, result.stdout + result.stderr)
                self.assertNotIn("sample", result.stdout + result.stderr)

    def test_shell_redacts_matches_and_preserves_exact_placeholders(self):
        def scan(body):
            return subprocess.run(["bash", "-c",
                                   'source .githooks/secret-patterns.sh; scanne_strom "hidden"'],
                                  cwd=CHECK.parents[1], text=True, input=body,
                                  capture_output=True, timeout=10)
        self.assertEqual(scan("-" + "0" * 9).returncode, 0)
        marker = "glpat-" + "x" * 20
        result = scan("-" + "0" * 9 + "\n" + marker)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn(marker, result.stdout + result.stderr)
        self.assertNotIn("hidden", result.stdout + result.stderr)

    def test_staged_bytes_and_old_commits_and_tag_messages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {"PATH": os.environ["PATH"], "HOME": tmp, "GIT_CONFIG_NOSYSTEM": "1"}

            def git(*args):
                subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, check=True)

            def scan(mode):
                result = subprocess.run([sys.executable, str(CHECK), mode], cwd=root,
                                        env=env, capture_output=True, text=True)
                self.assertNotIn("hidden", result.stdout + result.stderr)
                return result

            git("init", "-q")
            git("config", "user.name", "HACP Test")
            git("config", "user.email", "test" + "@users.noreply.github.com")
            path = root / "README.md"
            path.write_text("https:" + "//hidden.example")
            git("add", "README.md")
            path.write_text("clean")
            self.assertEqual(scan("--working-tree").returncode, 0)
            self.assertEqual(scan("--staged").returncode, 1)
            git("commit", "-qm", "Synthetic marker")
            git("add", "README.md")
            git("commit", "-qm", "Clean contents")
            report = scan("--all-history")
            self.assertEqual(report.returncode, 1)
            self.assertIn("unreviewed URL (1)", report.stdout)
            git("tag", "-a", "sample", "-m", "https:" + "//hidden.example")
            self.assertIn("unreviewed URL (2)", scan("--all-history").stdout)

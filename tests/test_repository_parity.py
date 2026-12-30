"""TC-032: equal product sources; limited historical metadata exceptions."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts import check_repository_parity as parity


class RepositoryParityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.private = Path(self.temp.name) / "private"
        self.public = Path(self.temp.name) / "public"
        for root, private in ((self.private, True), (self.public, False)):
            root.mkdir()
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "scripts").mkdir()
            (root / "scripts/product.py").write_text("print('synthetic')\n")
            (root / "VERSION").write_text("synthetic-version\n")
            (root / "docs").mkdir()
            (root / "docs/BACKLOG.md").write_text(
                ("- [x] BL-008 — Fixture provenance" if private else parity.PUBLIC_ORIGIN) + "\nShared rules\n")
            data = {"meta": {"status": "private-development-archive" if private else "approved",
                             "confirmed": True},
                    "project": {"name": "example-product", "owner": "ExampleOwner",
                                "repository_name": "archive-fixture" if private else "example-product",
                                "repository_visibility": "private" if private else "public",
                                "public_release_allowed": not private, "goal": "Same product"}}
            (root / "project-definition.json").write_text(json.dumps(data))

    def test_explicit_origin_and_metadata_differences_pass(self):
        self.assertEqual(parity.compare(self.private, self.public), 4)

    def test_private_identity_cannot_hide_behind_parity_exceptions(self):
        for line in ("archive-fixture", "internal provenance"):
            path = self.public / "docs/BACKLOG.md"
            path.write_text("- [x] BL-008 — " + line + "\nShared rules\n")
            with self.assertRaises(ValueError):
                parity.compare(self.private, self.public)
        path.write_text(parity.PUBLIC_ORIGIN + "\nShared rules\n")
        for root in (self.private, self.public):
            (root / "scripts/product.py").write_text("ARCHIVE-FIXTURE")
        with self.assertRaises(ValueError):
            parity.compare(self.private, self.public)

    def test_code_version_shared_docs_and_inventory_drift_block(self):
        for name in ("scripts/product.py", "VERSION", "docs/BACKLOG.md", "project-definition.json"):
            with self.subTest(name=name):
                path = self.public / name
                old = path.read_bytes()
                if name.endswith(".json"):
                    data = json.loads(old); data["project"]["goal"] = "Different product"
                    path.write_text(json.dumps(data))
                else:
                    path.write_bytes(old + b"unintended change\n")
                with self.assertRaises(ValueError):
                    parity.compare(self.private, self.public)
                path.write_bytes(old)
        (self.public / "extra.py").write_text("extra")
        with self.assertRaises(ValueError):
            parity.compare(self.private, self.public)

    def test_clean_gate_same_root_wrong_line_and_symlink_block(self):
        with self.assertRaises(ValueError):
            parity.compare(self.private, self.public, clean=True)
        with self.assertRaises(ValueError):
            parity.compare(self.private, self.private)
        with self.assertRaises(ValueError):
            parity.compare(self.public, self.private)
        target = self.public / "scripts/product.py"
        target.unlink(); target.symlink_to(self.private / "scripts/product.py")
        with self.assertRaises(ValueError):
            parity.compare(self.private, self.public)

    def test_clean_release_rejects_private_identity_in_annotated_tag(self):
        def git(root, *args):
            subprocess.run(["git", "-c", "user.name=HACP Test", "-c",
                            "user.email=test" + "@users.noreply.github.com", *args],
                           cwd=root, check=True, capture_output=True)

        for root, name in ((self.private, "archive-fixture"), (self.public, "example-product")):
            git(root, "remote", "add", "origin", "https://github.com/ExampleOwner/" + name + ".git")
            git(root, "add", ".")
            git(root, "commit", "-qm", "Synthetic clean release")
        self.assertEqual(parity.compare(self.private, self.public, clean=True), 4)
        git(self.public, "tag", "-a", "sample", "-m", "Archive-Fixture")
        with self.assertRaisesRegex(ValueError, "private data"):
            parity.compare(self.private, self.public, clean=True)

    def test_historical_release_exceptions_leave_behavior_text_compared(self):
        for root, private in ((self.private, True), (self.public, False)):
            repository = "archive-fixture" if private else "example-product"
            digit = "a" if private else "b"
            (root / "docs/BETA-4-ACCEPTANCE.md").write_text(
                f"Release commit: `{digit * 40}`.\nArchive SHA-256: `{digit * 64}`.\n"
                f"https://github.com/ExampleOwner/{repository}/releases/tag/v0.9.0-beta.4\nSame evidence\n")
        self.assertEqual(parity.compare(self.private, self.public), 5)
        path = self.public / "docs/BETA-4-ACCEPTANCE.md"
        original = path.read_text()
        for alternate in ("archive-fixture", "unrelated"):
            path.write_text(original.replace("example-product", alternate))
            with self.assertRaises(ValueError):
                parity.compare(self.private, self.public)
        path.write_text(original.replace("Same evidence", "Unsupported claim"))
        with self.assertRaises(ValueError):
            parity.compare(self.private, self.public)


if __name__ == "__main__":
    unittest.main()

"""TC-036: pin a private publishing operation to one verified destination."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts import repository_target as target


class RepositoryTargetTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.script = Path(target.__file__)
        self.slug = "ExampleOwner/fixture-archive"
        self.origin = "https://github.com/" + self.slug + ".git"
        self.other = "https://github.com/ExampleOwner/example-product.git"
        self.env = {"PATH": str(self.root) + os.pathsep + os.environ["PATH"], "HOME": tmp.name,
                    "GIT_CONFIG_NOSYSTEM": "1", "GH_REPO": "other/repo", "GH_HOST": "ignored",
                    "EXAMPLE_RESULT": self.slug + "\tprivate"}
        self.env.update(EXPECTED_SLUG=self.slug, REAL_GIT=shutil.which("git"))
        # Simulate the server boundary offline. Never contact an external host.
        wrapper = self.root / "git"
        wrapper.write_text("""#!/bin/sh
set -eu
case " $* " in
    *" ls-remote "*)
        if [ -n "${FIXTURE_HEAD:-}" ]; then printf "%s\\tHEAD\\n" "$FIXTURE_HEAD"; fi
        exit 0 ;;
    *" push "*|*" fetch "*) exit 7 ;;
esac
exec "$REAL_GIT" "$@"
""")
        wrapper.chmod(0o700)
        self.git("init", "-q")
        self.git("config", "user.name", "HACP Test")
        self.git("config", "user.email", "test" + "@users.noreply.github.com")
        self.git("remote", "add", "origin", self.origin)
        self.definition = self.root / target.DEFINITION
        self.project = {"name": "example-product", "repository_name": "fixture-archive",
                        "owner": "ExampleOwner", "repository_visibility": "private",
                        "public_release_allowed": False}
        self.commit_definition()
        self.oid = self.git("rev-parse", "HEAD").strip()
        gh = self.root / "gh"
        gh.write_text("""#!/bin/sh
set -eu
[ "$1" = api ] && [ "$2" = --hostname ] && [ "$3" = github.com ] || exit 3
[ "$4" = "repos/$EXPECTED_SLUG" ] || exit 4
if env | grep -Eq "^GH_(REPO|HOST)="; then exit 5; fi
printf "%s\\n" "$EXAMPLE_RESULT"
""")
        gh.chmod(0o700)

    def commit_definition(self):
        self.definition.write_text(json.dumps({"project": self.project}))
        self.git("add", target.DEFINITION)
        self.git("commit", "-qm", "Synthetic metadata")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, env=self.env, text=True,
                                       stderr=subprocess.DEVNULL)

    def check(self, *args, succeeds=False, refs=""):
        result = subprocess.run([sys.executable, "-B", str(self.script), *args],
                                text=True, capture_output=True, input=refs, timeout=10,
                                cwd=self.root, env=self.env)
        self.assertEqual(result.returncode, 0 if succeeds else 1, result.stderr)
        if not succeeds:
            for marker in (self.slug, "fixture-archive", "ExampleOwner", "https:", "other/repo"):
                self.assertNotIn(marker, result.stdout + result.stderr)

    def test_explicit_target_ignores_implicit_cli_repository(self):
        self.check("--private", succeeds=True)
        self.check("--create-name", "fixture-archive", succeeds=True)
        self.check("--create-name", "other/repo")
        self.check("--hook", "origin", self.origin, succeeds=True,
                   refs=f"refs/heads/main {self.oid} refs/heads/main {'0' * 40}\n")
        self.git("tag", "-a", "sample", "-m", "Synthetic tag")
        tag_oid = self.git("rev-parse", "sample").strip()
        self.check("--hook", "origin", self.origin, succeeds=True,
                   refs=f"refs/tags/sample {tag_oid} refs/tags/sample {'0' * 40}\n")

    def test_different_push_destination_and_multiple_destinations_block(self):
        self.git("remote", "set-url", "--push", "origin", self.other)
        self.check("--private")
        self.git("remote", "set-url", "--push", "origin", self.origin)
        self.git("remote", "set-url", "--add", "--push", "origin", self.other)
        self.check("--private")

    def test_different_fetch_or_hook_target_blocks(self):
        self.check("--hook", "origin", self.other)
        self.check("--hook", "different", self.origin)
        self.git("remote", "set-url", "--push", "origin", self.origin)
        self.git("remote", "set-url", "origin", self.other)
        self.check("--private")

    def test_visibility_renamed_repo_and_unavailable_cli_block(self):
        for result in (self.slug + "\tpublic", "other/repo\tprivate", "", self.slug + "\tinternal"):
            self.env["EXAMPLE_RESULT"] = result
            self.check("--private")
        (self.root / "gh").write_text("#!/bin/sh\nexit 3\n")
        self.check("--private")

    def test_public_metadata_cannot_use_private_helper_or_cross_ref_guard(self):
        self.project.update(repository_visibility="public", public_release_allowed=True,
                            repository_name="example-product")
        self.commit_definition()
        other_oid = self.git("rev-parse", "HEAD").strip()
        self.check("--private")
        self.check("--create-name", "")
        self.project.update(repository_visibility="private", public_release_allowed=False,
                            repository_name="fixture-archive")
        self.commit_definition()
        self.check("--hook", "origin", self.origin,
                   refs=f"refs/heads/example {other_oid} refs/heads/example {'0' * 40}\n")

        # A later commit put the original identity back. The intervening
        # commit remains in history, so a transfer of the latest tip must fail.
        restored = self.git("rev-parse", "HEAD").strip()
        self.check("--hook", "origin", self.origin,
                   refs=f"refs/heads/example {restored} refs/heads/example {'0' * 40}\n")

    def public_fixture(self):
        self.env["HACP_PEER_REPO"] = str(self.root)
        self.root = self.root / "public"
        self.root.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "HACP Test")
        self.git("config", "user.email", "test" + "@users.noreply.github.com")
        self.git("remote", "add", "origin", self.other)
        self.definition = self.root / target.DEFINITION
        self.project.update(repository_visibility="public", public_release_allowed=True,
                            repository_name="example-product")
        self.commit_definition()
        self.initial = self.git("rev-parse", "HEAD").strip()
        self.env.update(EXPECTED_SLUG="ExampleOwner/example-product",
                        EXAMPLE_RESULT="ExampleOwner/example-product\tpublic",
                        FIXTURE_HEAD=self.initial)

    def transfer(self, revision="HEAD", ref="refs/heads/main", *, succeeds=False, prior=None):
        oid = self.git("rev-parse", revision).strip()
        self.check("--hook", "origin", self.other, succeeds=succeeds,
                   refs=f"{revision} {oid} {ref} {prior or '0' * 40}\n")

    def test_public_transfer_requires_matching_committed_private_peer(self):
        self.public_fixture()
        self.transfer(succeeds=True)
        peer = self.env.pop("HACP_PEER_REPO")
        self.transfer()
        self.git("config", "--local", "hacp.privatePeer", peer)
        self.transfer(succeeds=True)
        self.env["HACP_PEER_REPO"] = str(self.root)
        self.transfer()
        self.env["HACP_PEER_REPO"] = peer
        self.env["FIXTURE_HEAD"] = "invalid"
        self.transfer()
        self.transfer(succeeds=True, prior=self.initial)
        self.transfer(prior="invalid")
        self.transfer(prior="b" * 40)

    def test_private_identifier_in_earlier_public_version_or_path_blocks(self):
        for name, body in (("sample.txt", "FiXtUrE-Archive"), ("fixture-archive.txt", "sample")):
            with self.subTest(name=name):
                self.public_fixture()
                (self.root / name).write_text(body)
                self.git("add", "--", name)
                self.git("commit", "-qm", "Synthetic earlier version")
                self.git("rm", "-q", "--", name)
                self.git("commit", "-qm", "Remove sample")
                self.transfer(prior=self.initial)
                # Reuse the same clean private peer for the other case.
                self.root = self.root.parent
                shutil.rmtree(self.root / "public")

    def test_public_messages_tags_and_target_names_checked_for_private_metadata(self):
        self.public_fixture()
        self.transfer(ref="refs/heads/Fixture-Archive")
        self.git("tag", "-a", "sample", "-m", "fixture-archive")
        self.transfer("sample", "refs/tags/sample")
        self.git("tag", "-a", "clean", "-m", "Synthetic tag")
        self.transfer("clean", "refs/tags/clean", succeeds=True)
        self.git("commit", "--allow-empty", "-qm", "fixture%2Darchive")
        self.transfer(prior=self.initial)

    def test_stale_tracking_ref_cannot_hide_a_mixed_merge_parent(self):
        self.git("checkout", "-qb", "side")
        self.project.update(repository_visibility="public", public_release_allowed=True,
                            repository_name="example-product")
        self.commit_definition()
        side = self.git("rev-parse", "HEAD").strip()
        self.git("update-ref", "refs/remotes/origin/stale", side)
        self.git("checkout", "-qb", "primary", self.oid)
        self.git("merge", "-q", "--no-ff", "-s", "ours", "-m", "Synthetic merge", "side")
        tip = self.git("rev-parse", "HEAD").strip()
        self.env["FIXTURE_HEAD"] = self.oid
        for previous in ("0" * 40, self.oid):
            self.check("--hook", "origin", self.origin,
                       refs=f"refs/heads/primary {tip} refs/heads/primary {previous}\n")

    def test_history_checks_do_not_use_replacement_objects(self):
        self.public_fixture()
        self.git("commit", "--allow-empty", "-qm", "fixture-archive")
        marked = self.git("rev-parse", "HEAD").strip()
        self.git("replace", marked, self.initial)
        self.transfer(prior=self.initial)

    def test_incomplete_history_is_not_a_clean_publication(self):
        self.public_fixture()
        (self.root / ".git/shallow").write_text(self.initial + "\n")
        self.transfer(prior=self.initial)

    def test_bad_metadata_and_uncommitted_identity_block(self):
        for invalid in ("../unexpected", "other", None, "file.git"):
            self.project["repository_name"] = invalid
            self.definition.write_text(json.dumps({"project": self.project}))
            self.check("--private")

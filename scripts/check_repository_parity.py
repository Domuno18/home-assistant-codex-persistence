#!/usr/bin/env python3
"""Check product parity without copying private history into a public repository."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import stat
import subprocess

if __package__:
    from .repository_target import DEFINITION, Target, check_origin, check_public_history, identity
else:
    from repository_target import DEFINITION, Target, check_origin, check_public_history, identity

PUBLIC_ORIGIN = "- [x] BL-008 — Project initialized with its own publication metadata."


def files(root: Path, *, clean: bool) -> set[str]:
    actual = subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"], cwd=root, text=True, stderr=subprocess.DEVNULL).strip()
    if Path(actual).resolve() != root.resolve():
        raise ValueError("expected a repository root")
    if clean and subprocess.check_output(["git", "status", "--porcelain"], cwd=root, stderr=subprocess.DEVNULL):
        raise ValueError("release parity requires two clean committed trees")
    output = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root, stderr=subprocess.DEVNULL)
    return {name.decode("utf-8") for name in output.split(b"\0") if name}


def normalize(name: str, body: bytes, *, private: bool, target: Target) -> bytes:
    if name == "project-definition.json":
        data = json.loads(body)
        project = data["project"]
        if identity(body) != target or target.visibility != ("private" if private else "public"):
            raise ValueError("repository identity differs from its line")
        project.pop("repository_name")
        project.pop("repository_visibility")
        project.pop("public_release_allowed")
        meta = data["meta"]
        expected_status = "private-development-archive" if private else "approved"
        if meta.pop("status") != expected_status:
            raise ValueError("unexpected publication status")
        for key in ("published_at", "release_approved_at"):
            meta.pop(key, None)
        return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    if name == "docs/BACKLOG.md":
        entries = [line for line in body.splitlines() if line.startswith(b"- [x] BL-008 ")]
        if len(entries) != 1 or (not private and entries[0] != PUBLIC_ORIGIN.encode()):
            raise ValueError("unexpected historical origin entry")
        return body.replace(entries[0], b"BL-008: project origin", 1)
    if name == "docs/BETA-4-ACCEPTANCE.md":
        link = ("https://github.com/" + target.slug + "/releases/tag/v0.9.0-beta.4").encode()
        text = body
        for pattern, replacement in (
            (rb"Release commit: `[0-9a-f]{40}`", b"Release commit: <line-specific>"),
            (rb"Archive SHA-256: `[0-9a-f]{64}`", b"Archive SHA-256: <line-specific>"),
            (re.escape(link) + rb"(?=[)\s]|$)", b"<line-specific beta.4 release>"),
        ):
            text, count = re.subn(pattern, replacement, text)
            if count != 1:
                raise ValueError("unexpected historical release provenance")
        return text
    return body


def compare(private: Path, public: Path, *, clean: bool = False) -> int:
    if private.resolve() == public.resolve():
        raise ValueError("private and public repositories must be different")
    private_files, public_files = files(private, clean=clean), files(public, clean=clean)
    if private_files != public_files:
        raise ValueError("file inventories differ")
    for root in (private, public):
        if DEFINITION not in private_files or (root / DEFINITION).is_symlink():
            raise ValueError("regular project definition required")
    left_target, right_target = (identity((root / DEFINITION).read_bytes()) for root in (private, public))
    if (left_target.visibility != "private" or right_target.visibility != "public"
            or left_target.slug.casefold() == right_target.slug.casefold()):
        raise ValueError("invalid line identity")
    if clean:
        for root, target in ((private, left_target), (public, right_target)):
            check_origin(root, target)

    # Read the private name from the private checkout only. Check it before
    # normalizing any approved metadata differences, including release URLs.
    private_name = left_target.slug.split("/")[1].lower().encode()
    if clean:
        check_public_history(public, private_name)
    for name in sorted(private_files):
        left, right = private / name, public / name
        a, b = left.lstat(), right.lstat()
        if not stat.S_ISREG(a.st_mode) or not stat.S_ISREG(b.st_mode):
            raise ValueError("non-regular product member")
        if bool(a.st_mode & 0o111) != bool(b.st_mode & 0o111):
            raise ValueError("executable mode differs")
        public_bytes = right.read_bytes()
        if private_name in name.lower().encode() or private_name in public_bytes.lower():
            raise ValueError("private identity in public product")
        if normalize(name, left.read_bytes(), private=True, target=left_target) != normalize(
                name, public_bytes, private=False, target=right_target):
            raise ValueError("product content differs")
    return len(private_files)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--public", type=Path, required=True)
    parser.add_argument("--clean", action="store_true", help="require two clean committed trees")
    args = parser.parse_args()
    try:
        count = compare(args.private, args.public, clean=args.clean)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        print("BLOCK repository parity. Review identities, files and provenance locally.")
        return 1
    print(f"OK repository parity: {count} files; only documented provenance/metadata differences")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

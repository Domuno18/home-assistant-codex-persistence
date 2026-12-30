#!/usr/bin/env python3
"""Verify product contents and manifest binding before extracting a HACP release."""
import argparse
import hashlib
from pathlib import Path
import re
import tarfile

if __package__:
    from .check_disclosure import categories, restricted_path
else:
    from check_disclosure import categories, restricted_path

REQUIRED = {"VERSION", "CHANGELOG.md", "docs/DEVELOPMENT-PLAN.md",
            "scripts/ha-codex-persistence.sh", "scripts/hacp_remote.py", "scripts/validate.sh"}


def verify(archive: Path, manifest: Path, version: str, commit: str) -> int:
    if archive.is_symlink() or manifest.is_symlink() or not archive.is_file() or not manifest.is_file():
        raise ValueError("regular release files required")
    text = manifest.read_bytes()
    if categories(text):
        raise ValueError("disclosure indicator in manifest")
    fields, sums = {}, []
    for line in text.decode().splitlines():
        if re.fullmatch(r"[a-f0-9]{64}  .+", line):
            sums.append(line.split(maxsplit=1))
            continue
        key, sep, value = line.partition("=")
        if not sep or key not in {"version", "commit", "source", "project", "created_utc"} or key in fields:
            raise ValueError("ambiguous manifest")
        fields[key] = value
    if (fields.get("version") != version or fields.get("commit") != commit
            or fields.get("source") != "tracked-files-from-HEAD"):
        raise ValueError("release manifest identity mismatch")
    with archive.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    if (len(sums) != 1 or sums[0][0] != checksum
            or sums[0][1] not in {archive.name, "dist/" + archive.name}):
        raise ValueError("archive checksum mismatch")

    names, files = set(), set()
    with tarfile.open(archive, "r:gz") as bundle:
        for member in bundle:
            name = member.name
            key = name.casefold()
            if (restricted_path(name) or key in names or not (member.isfile() or member.isdir())
                    or member.mode & 0o7000 or categories(name.encode())):
                raise ValueError("unsafe or duplicate archive member")
            names.add(key)
            if member.isfile():
                files.add(name)
                with bundle.extractfile(member) as stream:
                    data = stream.read()
                if categories(data):
                    raise ValueError("disclosure indicator in archive")
                if name == "VERSION" and data.decode().strip() != version:
                    raise ValueError("archive version mismatch")
        if not REQUIRED <= files:
            raise ValueError("release archive is incomplete")
    return len(names)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    try:
        count = verify(args.archive, args.manifest, args.version, args.commit)
    except (OSError, ValueError, tarfile.TarError):
        parser.exit(1, "ERROR: release verification failed. Check identity, checksum and contents.\n")
    print(f"Release archive verified: {count} members.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Offline disclosure checks for HACP sources, metadata and release material.

Report categories and counts only. Never print a match or a potentially
sensitive path. This complements the provider-specific credential scanner.
"""
from __future__ import annotations

import argparse
from collections import Counter
import ipaddress
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

# Deliberately narrow. Review new links before adding their exact hostnames.
PUBLIC_HOSTS = frozenset({
    "github.com", "gist.github.com", "cli.github.com", "docs.github.com",
    "learn.chatgpt.com", "www.iso.org", "developers.home-assistant.io",
    "www.home-assistant.io", "support.nabucasa.com",
    "supervisor", "localhost",
    # Git credential helper configuration keys, not links.
    "github.com.helper", "gist.github.com.helper",
})
PRIVATE_PARTS = frozenset({
    ".git", ".runtime", ".state", ".ssh", ".gnupg", ".aws", ".azure",
    ".kube", ".gcloud", ".config", ".storage", ".codex", "codex-home",
    "core-knowledge", "sessions", "archived_sessions", "memories",
    "node_modules", "__pycache__", "dist", "auth.json", "hosts.yml",
    "config.toml", "secrets.yaml", "secrets.yml", "configuration.yaml",
    ".gitconfig", ".git-credentials", ".netrc", ".npmrc", ".env",
    "credentials", "credentials.json", "remote.json", "id_rsa", "id_ed25519",
})
PRIVATE_SUFFIXES = (".sqlite", ".sqlite3", ".db", ".pyc", ".pyo", ".jsonl", ".log",
                    ".pem", ".key", ".p12", ".pfx", ".jks", ".kdbx", ".bak", ".orig",
                    ".tar", ".gz", ".zip", ".7z")
IPV4 = re.compile(r"(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)")
IPV6 = re.compile(r"(?<![a-fA-F0-9:])[a-fA-F0-9:]{3,}(?![a-fA-F0-9:])")
URL = re.compile(r"""(?i)\b(?:https?|wss?|ssh|ftp)://[^\s/'"<>()[\]{}]+""")
EMAIL = re.compile(r"(?i)\b[\w.+-]+@([\w.-]+\.[a-z]{2,})\b")
SIGNS = {
    "remote host": r"(?:[\w-]+\.)+(?:nabu\.casa|duckdns\.org|tailscale\.net|ts\.net|home\.arpa)\b",
    "hardware address": r"(?<!\w)(?:[0-9a-f]{2}:){5}[0-9a-f]{2}(?!\w)",
    "local host": r"\b(?!(?:config|settings|secrets)\.local\.)(?:[\w-]+\.)+(?:local|lan|internal)\b",
    "webhook": r"/api/(?:webhook|hassio_ingress)/[a-z0-9_-]{10,}",
    "authorization": r"\b(?:bearer|basic)\s+[a-z0-9_~+/=-][a-z0-9._~+/=-]{18,}",
    "credential URL": r"[?&](?:access_token|auth|token|key|api_key|signature|sig)=[a-z0-9._~+/=-]{8,}",
    "private key": r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----",
    "signed credential": r"\beyJ[a-z0-9_-]{8,}\.[a-z0-9_-]{6,}\.[a-z0-9_-]{6,}",
    "assigned credential": r"""(?<!\w)(?:access_token|refresh_token|client_secret|password|api_key|supervisor_token|webhook_id)["']?\s*[:=]\s*["']?[a-z0-9._~+/-]{12,}""",
    "provider credential": r"\b(?:gh[pousr]_[a-z0-9]{36,}|github_pat_[a-z0-9_]{22,}|sk-[a-z0-9_-]{20,})",
    "service credential": (
        r"(?:glpat-[a-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9a-z_-]{30,}|"
        r"xox[baprs]-[a-z0-9_-]{10,}|[0-9]{7,13}:AA[a-z0-9_-]{30,}|"
        r"eyJ[a-z0-9_-]{20,}|sk_[a-z0-9_-]{20,})"
    ),
    "local paths": r"/(?:home|Users)/[a-z0-9_][a-z0-9_.-]+/|[a-z]:[\\/]Users[\\/][^\\/\s]+",
}
PATTERNS = [(label, re.compile(pattern, re.I)) for label, pattern in SIGNS.items()]


def restricted_path(name: str) -> bool:
    folded = name.casefold()
    path = PurePosixPath(folded)
    if (not path.parts or path.is_absolute() or str(path) != folded or ".." in path.parts
            or "\\" in name or ":" in name or any(ord(c) < 32 or ord(c) == 127 for c in name)):
        return True
    if path.name == "memory.md" and folded != "examples/memory/memory.md":
        return True
    return any(part in PRIVATE_PARTS or part.endswith(PRIVATE_SUFFIXES)
               or part.startswith((".env.", "config.local.", "secrets.local."))
               or ".credentials." in part or re.search(r"\.(?:sqlite3?|db)-(?:wal|shm|journal)$", part)
               for part in path.parts)


def categories(data: bytes) -> set[str]:
    """Recognize common disclosure indicators and encoded URL forms."""
    try:
        text = data.decode("utf-8")
    except UnicodeError:
        return {"non-text"}
    if "\x00" in text:
        return {"non-text"}
    # Also handle JSON slash escapes and percent-encoded hostnames.
    text = unquote(unquote(text.replace(r"\/", "/")))
    result = set()
    for label, pattern in PATTERNS:
        for match in pattern.finditer(text):
            # Exact, nonfunctional fixture used in the original curl harness.
            if label == "authorization" and match.group() == "Bearer test.only-token_123":
                continue
            result.add(label)
            break
    if any(all(int(octet) <= 255 for octet in match.split(".")) for match in IPV4.findall(text)):
        result.add("IPv4")
    for match in IPV6.findall(text):
        if match.count(":") < 2:
            continue
        try:
            ipaddress.IPv6Address(match)
        except ValueError:
            continue
        result.add("IPv6")
        break
    if any(host.lower() != "users.noreply.github.com" for host in EMAIL.findall(text)):
        result.add("contact address")
    for link in URL.findall(text):
        try:
            address = link.replace(r"\.", ".").rstrip(".,;`\\")
            if address in ("http://supervisor$path", "http://localhost$path"):
                address = address.removesuffix("$path")
            host = urlsplit(address).hostname
        except ValueError:
            host = None
        if host not in PUBLIC_HOSTS or "@" in link:
            result.add("unreviewed URL")
    return result


def git(*args: str, data: bytes | None = None, root: Path | None = None) -> bytes:
    return subprocess.check_output(["git", "--no-replace-objects", *args],
                                   cwd=root, input=data, stderr=subprocess.DEVNULL)


def history(root: Path | None = None, tips: tuple[str, ...] = ()):
    """Read the exact selected objects, or all reachable objects and ref names."""
    def read(*args: str, data: bytes | None = None) -> bytes:
        return git(*args, data=data, root=root)

    if read("rev-parse", "--is-shallow-repository").strip() != b"false":
        raise ValueError("complete history required")
    grafts = read("rev-parse", "--path-format=absolute", "--git-path", "info/grafts")
    if Path(os.fsdecode(grafts.rstrip(b"\n"))).exists():
        raise ValueError("original history required")
    revisions = tips or ("--all",)
    # Raw commit and annotated tag objects include author/committer/tagger fields.
    ids = read("rev-list", "--objects", "--no-object-names", *revisions).splitlines()
    for pos in range(0, len(ids), 64):
        batch = ids[pos:pos + 64]
        raw = read("cat-file", "--batch", data=b"\n".join(batch) + b"\n")
        offset = 0
        for expected in batch:
            end = raw.index(b"\n", offset)
            oid, kind, size = raw[offset:end].split()
            offset = end + 1
            body = raw[offset:offset + int(size)]
            offset += int(size) + 1
            if oid != expected or len(body) != int(size):
                raise ValueError("incomplete Git object")
            if kind in (b"blob", b"tag", b"commit"):
                yield None, body
        if offset != len(raw):
            raise ValueError("incomplete Git batch")
    # Include historical names and references even for unchanged file contents.
    if not tips:
        yield None, read("for-each-ref", "--format=%(refname)")
    for tree in set(read("log", "--format=%T", *revisions).splitlines()):
        for name in read("ls-tree", "-r", "--name-only", "-z", tree.decode()).split(b"\0"):
            if name:
                yield name.decode(), b""


def source_files(staged: bool):
    try:
        root = git("rev-parse", "--show-toplevel").decode().strip()
    except subprocess.CalledProcessError:
        if staged:
            raise
        for folder, dirs, names in os.walk(".", onerror=raise_error):
            dirs[:] = [d for d in dirs if d not in {".git", "__pycache__", ".venv", "dist"}]
            for name in dirs + names:
                path = Path(folder) / name
                if path.is_symlink():
                    raise ValueError("unexpected link")
                if not path.is_dir():
                    yield str(path), read_source(path)
        return
    if Path(root).resolve() != Path.cwd().resolve():
        raise ValueError("expected repository root")
    if staged:
        names = git("diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z")
    else:
        names = git("ls-files", "-co", "--exclude-standard", "-z")
    for name in names.split(b"\0"):
        if not name:
            continue
        path = Path(name.decode())
        if staged:
            mode = git("ls-files", "--stage", "--", str(path)).split(b" ", 1)[0]
            if mode not in (b"100644", b"100755"):
                raise ValueError("non-regular index entry")
            yield str(path), git("show", ":" + str(path))
        elif path.exists() or path.is_symlink():
            yield str(path), read_source(path)


def raise_error(error):
    raise error


def read_source(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file() or restricted_path(str(path)):
        raise ValueError("private or invalid product path")
    return path.read_bytes()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    for mode in ("working-tree", "staged", "all-history", "stdin"):
        modes.add_argument("--" + mode, action="store_true")
    args = parser.parse_args()
    counts = Counter()
    try:
        if args.stdin:
            entries = [(None, sys.stdin.buffer.read())]
        elif args.all_history:
            entries = history()
        else:
            entries = source_files(args.staged)
        for name, body in entries:
            if name is not None:
                if restricted_path(name):
                    counts["private path"] += 1
                counts.update(categories(name.encode()))
            counts.update(categories(body))
    except (OSError, ValueError, subprocess.SubprocessError):
        print("BLOCK disclosure check incomplete or unsafe source entry")
        return 1
    if counts:
        for category, count in sorted(counts.items()):
            print(f"BLOCK disclosure check — {category} ({count})")
        return 1
    print("Disclosure check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

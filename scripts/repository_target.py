#!/usr/bin/env python3
"""Bind a maintainer transfer to one declared GitHub repository."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import NamedTuple
from urllib.parse import unquote_to_bytes

if __package__:
    from .check_disclosure import categories, history, restricted_path
else:
    from check_disclosure import categories, history, restricted_path

DEFINITION = "project-definition.json"


class Target(NamedTuple):
    slug: str
    visibility: str


def identity(body: bytes) -> Target:
    project = json.loads(body)["project"]
    owner = project["owner"]
    repository = project["repository_name"]
    visibility = project["repository_visibility"]
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", owner)
            or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", repository)
            or repository.endswith(".git")
            or visibility not in ("private", "public")
            or project["public_release_allowed"] is not (visibility == "public")
            or (project["name"].casefold() == repository.casefold()) != (visibility == "public")):
        raise ValueError("invalid repository identity")
    return Target(owner + "/" + repository, visibility)


def git(root: Path, *args: str) -> bytes:
    # A Git hook can export the invoking checkout's paths. Keep peer reads
    # bound to their own repository and ignore replacement objects.
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_SHALLOW_FILE"):
        env.pop(key, None)
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=root,
                                   env=env, stdin=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=30)


def declared_target(root: Path, private_only: bool) -> Target:
    definition = root / DEFINITION
    if definition.is_symlink() or not definition.is_file():
        raise ValueError("regular project definition required")
    target = identity(definition.read_bytes())
    if private_only and target.visibility != "private":
        raise ValueError("private project required")
    if target != identity(git(root, "show", "HEAD:" + DEFINITION)):
        raise ValueError("uncommitted target change")
    return target


def check_origin(root: Path, target: Target, hook: tuple[str, str] | None = None) -> None:
    base = "github.com/" + target.slug
    ssh_user = "git@"
    urls = {prefix + suffix for prefix in ("https://" + base, "ssh://" + ssh_user + base,
                                            ssh_user + "github.com:" + target.slug)
            for suffix in ("", ".git")}
    # Git expands insteadOf and pushInsteadOf. Check every effective URL.
    fetch = git(root, "remote", "get-url", "--all", "origin").decode().splitlines()
    push = git(root, "remote", "get-url", "--push", "--all", "origin").decode().splitlines()
    if len(fetch) != 1 or len(push) != 1 or fetch[0] not in urls or push[0] not in urls:
        raise ValueError("ambiguous or mismatched origin")
    if hook is not None and hook != ("origin", push[0]):
        raise ValueError("unexpected transfer target")


def check_visibility(target: Target) -> None:
    # Query the exact repository independently of current directory and GH_REPO.
    env = {k: v for k, v in os.environ.items() if k not in {"GH_REPO", "GH_HOST"}}
    env["GH_PROMPT_DISABLED"] = "1"
    result = subprocess.check_output(
        ["gh", "api", "--hostname", "github.com", "repos/" + target.slug,
         "--jq", "[.full_name, .visibility] | @tsv"],
        env=env, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30,
    )
    if result.decode().splitlines() != [target.slug + "\t" + target.visibility]:
        raise ValueError("unverified destination")


OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")


def remote_head(root: Path) -> str | None:
    # A new ref has no previous ID. Use the verified server's default branch
    # as a boundary, or inspect the entire history for an empty repository.
    lines = git(root, "ls-remote", "origin", "HEAD").decode().splitlines()
    if not lines:
        return None
    oid, ref = lines[0].split()
    if len(lines) != 1 or ref != "HEAD" or not OID.fullmatch(oid) or not oid.strip("0"):
        raise ValueError("unverified remote boundary")
    return oid


def private_marker(root: Path, target: Target) -> bytes:
    peer = os.environ.get("HACP_PEER_REPO")
    if not peer:
        peer = git(root, "config", "--local", "--get", "hacp.privatePeer").decode().strip()
    if not peer:
        raise ValueError("private peer required")
    other = Path(peer).resolve(strict=True)
    if other == root or Path(git(other, "rev-parse", "--show-toplevel").decode().strip()).resolve() != other:
        raise ValueError("separate peer repository required")
    private = declared_target(other, private_only=True)
    check_origin(other, private)
    owner, name = private.slug.split("/")
    project = json.loads((other / DEFINITION).read_bytes())["project"]["name"]
    if owner + "/" + project != target.slug:
        raise ValueError("unrelated private project")
    return name.lower().encode()


def check_public_data(marker: bytes, body: bytes) -> None:
    once = unquote_to_bytes(body)
    if (marker in body.lower() or marker in once.lower()
            or marker in unquote_to_bytes(once).lower() or categories(body)):
        raise ValueError("private data in public transfer")


def check_public_history(root: Path, marker: bytes, tips: tuple[str, ...] = ()) -> None:
    for name, body in history(root, tips):
        if name is not None:
            if restricted_path(name):
                raise ValueError("private path in public transfer")
            check_public_data(marker, name.encode())
        else:
            check_public_data(marker, body)


def check_refs(root: Path, target: Target, lines) -> None:
    marker = private_marker(root, target) if target.visibility == "public" else None
    tips = set()
    for line in lines:
        local_ref, oid, remote_ref, previous = line.split()
        if not OID.fullmatch(oid) or not OID.fullmatch(previous) or len(oid) != len(previous):
            raise ValueError("invalid object identity")
        if marker:
            check_public_data(marker, remote_ref.encode())
        if local_ref == "(delete)" and not oid.strip("0"):
            continue
        tip = git(root, "rev-parse", "--verify", oid + "^{commit}").decode().strip()
        if target != identity(git(root, "show", tip + ":" + DEFINITION)):
            raise ValueError("ref belongs to a different project line")
        # Inspect every incoming commit, including side parents and commits
        # without an identity. Never trust potentially stale local tracking refs.
        prior = previous if previous.strip("0") else remote_head(root)
        boundary = ["^" + prior] if prior else []
        for commit in git(root, "rev-list", tip, *boundary).splitlines():
            if identity(git(root, "show", commit.decode() + ":" + DEFINITION)) != target:
                raise ValueError("incoming history belongs to another project line")
        # Keep the annotated tag object itself for the disclosure review.
        tips.add(oid)
    if marker and tips:
        check_public_history(root, marker, tuple(sorted(tips)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--private", action="store_true", help="require the private line")
    modes.add_argument("--create-name", metavar="NAME", help="verify private creation identity")
    modes.add_argument("--hook", nargs=2, metavar=("REMOTE", "URL"), help="validate transfer refs on stdin")
    args = parser.parse_args()
    root = Path.cwd()
    try:
        target = declared_target(root, args.private or args.create_name is not None)
        if args.create_name is not None:
            if args.create_name and args.create_name not in (target.slug, target.slug.split("/")[1]):
                raise ValueError("different creation target")
            # Consumed only by the private creation helper, before any push.
            print(target.slug)
            return 0
        check_origin(root, target, tuple(args.hook) if args.hook else None)
        check_visibility(target)
        if args.hook:
            check_refs(root, target, sys.stdin)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        print("BLOCK repository identity, transfer target or visibility unverified", file=sys.stderr)
        return 1
    print("Repository destination and visibility verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

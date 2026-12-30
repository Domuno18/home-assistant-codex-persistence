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
    return subprocess.check_output(["git", *args], cwd=root, stdin=subprocess.DEVNULL,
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


def check_refs(root: Path, target: Target, lines) -> None:
    for line in lines:
        local_ref, oid, _, _ = line.split()
        if not re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", oid):
            raise ValueError("invalid object identity")
        if local_ref == "(delete)" and not oid.strip("0"):
            continue
        if target != identity(git(root, "show", oid + ":" + DEFINITION)):
            raise ValueError("ref belongs to a different project line")
        # A merge may have the expected tip while adding another line's history.
        # Inspect the incoming changes to the identity, including side parents.
        changes = git(root, "log", "--full-history", "--format=%H", oid,
                      "--not", "--remotes=origin", "--", DEFINITION)
        for commit in changes.splitlines():
            if identity(git(root, "show", commit.decode() + ":" + DEFINITION)) != target:
                raise ValueError("incoming history belongs to another project line")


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
        if args.hook:
            check_refs(root, target, sys.stdin)
        check_visibility(target)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        print("BLOCK repository identity, transfer target or visibility unverified", file=sys.stderr)
        return 1
    print("Repository destination and visibility verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

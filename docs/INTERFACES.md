# Interfaces

## Overview

| ID | Interface | Input | Output | Failure behavior |
|---|---|---|---|---|
| IF-001 | persistent filesystem | runtime root below `/data`, `/config`, or `/share` | claimed runtime and immutable generations | reject broad, linked, checked-out, unknown, or unsafe paths |
| IF-002 | Supervisor options | add-on API GET/POST and expected snapshot | selective package and startup-command update | abort on transport, concurrency, or read-back mismatch |
| IF-003 | add-on startup | managed `init_commands` entry | verified links before `code-server` | `BLOCK` without destructive cleanup |
| IF-004 | Codex CLI | resolved executable and file-backed home | verified persistent executable and optional auth status | reject unsupported store, unstable file, bad version, or missing auth |
| IF-005 | GitHub CLI | resolved `gh` and file-backed config | verified executable, auth status, Git credential helper | reject keyring-only, unstable, unauthenticated, or incompatible state |
| IF-006 | workspace and memory | persistent workspace path | neutral missing files and one managed startup block | preserve existing content; reject ambiguous blocks |
| IF-007 | add-on Git configuration | two GitHub helper keys | exact reset-plus-persistent-helper pair | preserve unknown custom values and block |
| IF-008 | Codex container access | explicit operator acknowledgement and active config | exact outer-container profile for new sessions | preserve config and block on missing acknowledgement, ambiguity, unsafe paths, or drift |

## IF-001 — Persistent filesystem

The runtime root must resolve to a narrow persistent directory outside all Git
worktrees. The installer creates a strict ownership marker, mode `0700`,
generation directory, bootstrap copy, manifests, and atomic `current` link.
Special files, hard-link violations, source mutation, or unexpected ownership
block activation.

## IF-002 — Supervisor options

Both clients allow only `GET /addons/self/info` and
`POST /addons/self/options`. An advertised `SUPERVISOR_SOCKET` must resolve
through safe components at `/run/supervisor/api/supervisor.sock`. A missing
variable selects the legacy authenticated connection. No operation follows
redirects or retries on another transport. Responses are limited to 1 MiB.

When a write is needed the installer checks that its baseline still matches,
writes only the desired options and compares the read-back. It preserves
unrelated fields, packages and startup commands, removes only the one-time
GitHub CLI package and exact retired HACP command, and places one managed
boot command first. Boot itself has no Supervisor API dependency.

## IF-003 — Add-on startup

The managed command invokes the persistent bootstrap:

```sh
sh /data/codex-persistence/bootstrap/ha-codex-persistence.sh boot
```

A custom runtime root uses the corresponding absolute path. Startup performs
no APT operation, download, executable upgrade, project mutation, or memory
merge.

## IF-004 — Codex CLI

Installation requires file-backed credential storage and a valid local status.
The resolved regular executable is copied, hashed, version-checked, and linked
from the active generation. Audit may run the supported login-status command
but never prints authentication files.

## IF-005 — GitHub CLI

`GH_CONFIG_DIR` points to file-backed configuration. Installation requires an
active GitHub login, copies and verifies `gh`, removes only its one-time
Supervisor bootstrap package, and configures HTTPS Git through the persistent
executable. Server-side expiration is handled by controlled reauthentication,
not by startup.

## IF-006 — Workspace and manual memory

The workspace is separate from `HACP_RUNTIME_ROOT`. Unless
`HACP_MEMORY_SETUP=NO`, installation creates missing neutral
`Memories/AGENTS.md` and `Memories/MEMORY.md` files and one exact managed
block in the effective global Codex startup instructions. Existing files and
approved legacy blocks remain byte-identical. Modified, duplicated, or mixed
managed blocks fail closed.

## IF-007 — Add-on Git configuration

The add-on owns `/data/git/.gitconfig`; the project never copies or replaces
the whole file. For GitHub and Gist only, missing, empty, or known legacy helper
values may be migrated to:

```text
helper =
helper = !<persistent-gh> auth git-credential
```

Every unrelated key, file mode, and owner remains unchanged.

## IF-008 — Codex container access

The mutating interface is:

```sh
HACP_CODEX_CONTAINER_ACCESS=YES <bootstrap> configure-access
```

It sets only the top-level keys `sandbox_mode`, `approval_policy`, and
`approvals_reviewer`. The exact result is `danger-full-access`, `on-request`,
and `user`. Home Assistant add-on protection is not changed. An already
running Codex session is not reconfigured. The optional read-only interface
`HACP_CHECK_CODEX_ACCESS=YES <bootstrap> audit` reports missing, ambiguous or
different values as `BLOCK`.
With `HACP_CHECK_ADDON_CONFIG=YES`, audit also confirms that exactly one
managed boot command is first and the exact retired HACP `rm -rf` command is
absent. It reports drift but never repairs Supervisor options.

## Diagnostic contract

Use `doctor` for a summary. The JSON schema, reduced support report and
exit codes are specified in the [diagnostic guide](INSTALLATION.md#diagnosing-an-update).

The detailed local audit uses one line per check.

```text
OK <check> <summary>
WARN <check> <summary>
BLOCK <check> <summary>
```

Output contains paths and non-sensitive state only—never tokens, credential
contents, session contents, or populated memory.

# Installation and operation

This guide is for operators who already run the Home Assistant Studio Code
Server community add-on.

This is the canonical installation, normal-operation, troubleshooting, and
recovery guide. The README provides only a concise project introduction.

## Before you start

- Use a non-critical Home Assistant system or make an appropriate backup.
- Confirm that `/data`, `/config`, or `/share` is persistent on your setup.
- Do not place the private runtime inside this or any other Git checkout.
- Close Codex for an initial migration. A healthy existing runtime supports
  the separate [maintenance procedure](#updating-the-hacp-maintenance-scripts-on-an-active-installation).
- Never paste authentication files, session data, or a populated memory file
  into an issue.

## 1. Install the existing components

1. Install and start the Studio Code Server community add-on.
2. Install the OpenAI Codex IDE extension in Studio Code.
3. Add `gh` to the add-on's `packages` option and restart the add-on once.

The package is needed only to bootstrap GitHub CLI. The installer later removes
only `gh` or `github-cli` after a verified persistent executable exists.

## 2. Sign in with device authentication

Use a file-backed Codex credential cache:

```sh
CODEX_HOME=/root/.codex \
codex -c 'cli_auth_credentials_store="file"' login --device-auth

CODEX_HOME=/root/.codex \
codex -c 'cli_auth_credentials_store="file"' login status
```

Use a file-backed GitHub CLI credential:

```sh
(
  unset GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN
  GH_CONFIG_DIR=/root/.config/gh \
    gh auth login \
      --hostname github.com \
      --git-protocol https \
      --web \
      --insecure-storage
  GH_CONFIG_DIR=/root/.config/gh \
    gh auth status --active --hostname github.com
)
```

GitHub's device flow uses <https://github.com/login/device>. Never run
`gh auth status --show-token` when collecting diagnostics.

## 3. Clone the project

```sh
GH_CONFIG_DIR=/root/.config/gh \
gh repo clone Domuno18/home-assistant-codex-persistence \
  /config/home-assistant-codex-persistence

cd /config/home-assistant-codex-persistence
```

## 4. Close Codex and install once

Close every Codex chat and process, then use a normal Studio Code terminal:

```sh
HACP_INSTALL_OK=YES sh ./scripts/ha-codex-persistence.sh install
```

The default runtime is `/data/codex-persistence`. To use a different narrow
persistent location:

```sh
HACP_RUNTIME_ROOT=/config/example-hacp \
HACP_INSTALL_OK=YES \
sh ./scripts/ha-codex-persistence.sh install
```

Installation copies stable local state, verifies it, activates persistent
links, stores verified CLI programs, binds the two GitHub HTTPS credential
helpers, and registers the automatic startup command.

If installation reports `BLOCK`, do not force it and do not delete the
reported path blindly. Read the check name and inspect the conflicting state.

## 5. Enable full Codex use inside the protected add-on container

Use this only when Studio Code Server provides the outer container boundary and
Codex reports that its nested Linux sandbox cannot start. This keeps Home
Assistant add-on protection enabled. It does not disable approvals.

Activate the exact persistent profile:

```sh
HACP_CODEX_CONTAINER_ACCESS=YES \
sh /data/codex-persistence/bootstrap/ha-codex-persistence.sh configure-access
```

For a custom runtime, use its bootstrap path and set `HACP_RUNTIME_ROOT`.
The command requires the explicit acknowledgement above, changes only these
top-level Codex settings, and preserves unrelated configuration:

```toml
sandbox_mode = "danger-full-access"
approval_policy = "on-request"
approvals_reviewer = "user"
```

The protected add-on container is the outer isolation boundary. HACP writes
persistent defaults; it does not change a running chat's effective permission
profile. Treat project instructions and shell commands as trusted-code inputs.

### Required Codex access level: local and remote

For this container workaround, the active execution profile must permit
unrestricted filesystem access: **Full access** (or **unrestricted access**,
depending on the client), corresponding to `danger-full-access`. A restricted
`workspace-write` profile still attempts the unavailable nested sandbox.
This is a permission setting, not a model, reasoning level, or subscription tier.

| Entry point | Operator action | What proves the setting took effect |
|---|---|---|
| Codex IDE chat in Studio Code Server | Select Full access in the active chat's permission control. | A normal command and the file-edit tool both work in that chat. |
| Remote chat connected to the same host | Select Full access for the existing remote task/chat in the controlling client. A host default alone is insufficient evidence. | The next response uses unrestricted access and passes the same tool checks. |
| Codex CLI | Use `codex --sandbox danger-full-access --ask-for-approval on-request`, or the explicitly configured defaults. | The running session reports the intended permissions and tools succeed. |

Finish the current response after changing the permission setting, then send
"Test access" in the **same chat**. Keep its conversation and context. Neither a
new conversation nor a container restart is a prerequisite for this procedure.
The reference remote chat applied the operator's change on its next response.
Other client versions must be checked rather than assumed to behave identically.
If the profile remains restricted, inspect the client selection and any managed
requirements; restarting the container does not prove those overrides changed.

Filesystem access and approval behavior are separate. HACP sets `on-request`
and `approvals_reviewer = "user"` when the optional profile is explicitly
activated. Commands allowed by the client can run without an extra prompt.
Verify effective permissions separately. Technical access never expands the
scope authorized by the operator.

Official background: [Codex approvals and container sandboxing](https://learn.chatgpt.com/docs/agent-approvals-security).

### Verify the running chat, not only the configuration file

Ask the agent in the same chat to:

1. Run `python3 -c 'print("CODEX_ACCESS_TEST_OK")'` through its normal command
   tool, without a per-command escalation.
2. Use its normal file-edit tool to create and modify a uniquely named temporary
   test file; read it back and check the content.
3. Remove its own test file and verify cleanup.

An approved command running outside the sandbox, or a simple command allowed
by an existing rule, is not sufficient evidence that normal tooling works.
A `bwrap: Failed to make / slave: Permission denied` result means the command
path is still trying the unavailable nested sandbox. Report that path as
unresolved even if another tool succeeds.

### Verify the stored access defaults

Run the optional access-profile and startup checks without changing state:

```sh
HACP_CHECK_CODEX_ACCESS=YES \
HACP_CHECK_ADDON_CONFIG=YES \
sh /data/codex-persistence/bootstrap/ha-codex-persistence.sh audit
```

The startup check confirms exactly one managed HACP boot command and checks for
the retired startup command. The access-profile check compares the stored
defaults with the profile written by `configure-access`. A
`codex-access-key` message identifies a missing or conflicting key. Unsupported
file layouts can produce the general access-profile diagnostic instead.

An intentionally different approval policy also makes this optional check
return a nonzero exit status. To verify sign-in, persistence, and startup
independently, rerun the audit with `HACP_CHECK_AUTH=YES` and
`HACP_CHECK_ADDON_CONFIG=YES`, omitting `HACP_CHECK_CODEX_ACCESS`. Review any
profile difference before applying `configure-access`.

### When a background worker reports a sandbox error

A background worker can request its own sandbox for each task. Start with the
[persistence audit](#6-audit) and the startup check above. Then use the
worker's normal entry point to write and read back a disposable marker in its
assigned test workspace. Remove the marker and record the worker's result.

If Bubblewrap reports `Failed to make / slave: Permission denied` before the
command starts, the worker's execution environment denied mount setup. Diagnose
that path separately from persistence, Remote connectivity, and chat
permissions. When the worker requires isolated workspaces, keep that isolation
in place and verify that it can access its own test workspace and cannot access
a second test workspace before enabling concurrent work.

### Service access is checked separately

Full access permits tools to use the container's available files and network.
Each service still validates its own credentials and permissions. GitHub
sign-in and repository permissions are checked independently. File access
under the workspace is verified through the tool checks above.

## 6. Audit

For the default runtime:

```sh
HACP_CHECK_AUTH=YES \
sh /data/codex-persistence/bootstrap/ha-codex-persistence.sh audit
```

A healthy result ends with `OK result active`.

For a custom runtime, invoke the bootstrap script below that root. Audit is
read-only and can be repeated after a restart, host reboot, or add-on update.

## Diagnosing an update

Use the installed 1.x bootstrap in the Studio Code Server terminal. Substitute
your actual runtime root. Keep existing custom workspace, Git configuration
and memory settings. `doctor` needs `timeout` and the normal bootstrap tools.
Remote checks also need Python when Remote startup is enabled.

```sh
export HACP_RUNTIME_ROOT=/data/codex-persistence
sh "$HACP_RUNTIME_ROOT/bootstrap/ha-codex-persistence.sh" doctor
sh "$HACP_RUNTIME_ROOT/bootstrap/ha-codex-persistence.sh" doctor --json
sh "$HACP_RUNTIME_ROOT/bootstrap/ha-codex-persistence.sh" doctor --share
```

Choose one view per invocation. Each runs the same checks. No report is
uploaded or saved. The local view includes actionable advice. The support
view shows only five coarse check results. Review it before sharing.

1. Before an update, verify an encrypted backup and run `doctor`. Inspect
   missing startup commands, failed sign-in checks or unsafe state first.
2. Use Home Assistant's normal Studio Code Server update. Allow startup to
   complete, reconnect and run the same check. HACP never patches the image.
3. Check that the existing session resumes. If Remote is enabled, verify it in
   the controlling client. A connected daemon cannot establish chat permissions.

| Result | Exit | Meaning |
|---|---:|---|
| `ok` | 0 | All required checks passed with no advisory. |
| `review` | 0 | Required checks passed. Check the update, protection, version information or optional profile. |
| `blocked` | 1 | At least one required check failed or could not be completed. Use the local hints and `audit`. |
| Invalid arguments | 2 | Select a single view. |

The JSON object uses `schema: 1`. Its fields are `hacp`, `result`, `persistence`,
`codex_login`, `github_login`, `startup`, `remote`, `access_profile` and `addon`.
The last object contains `installed`, `latest`, `state`, `protection` and `update`.
Unknown versions are null. The Supervisor's explicit update flag determines
availability. Unavailable evidence stays unknown. Consumers should check the
process exit code before parsing. A missing dependency can prevent JSON output.

The Codex check recognizes the local login cache. GitHub status needs a
network connection. Remote status checks only the local native control endpoint.
The profile check compares stored defaults with the optional HACP profile.
A deliberate difference is advisory. Run the separate strict access audit
if that profile is required. Do not change access just to clear a diagnostic.

If the Supervisor advertises a socket, HACP uses only that trusted endpoint.
An unavailable socket blocks the operation. Check that you are in the app
terminal and that the app started correctly. Do not unset the variable to
force a legacy request. On older installations without the variable HACP
uses the legacy Supervisor credential supplied by the app.

## Normal operation

### Updating the HACP maintenance scripts on an active installation

Moving from a healthy 0.9.x installation to 1.0.0 keeps the same layout.
Use the archive and manifest from the same repository and a trusted copy
of the verification scripts. Obtain the expected commit from the reviewed
tag in that repository. Both repositories have their own commit and hash.

```sh
python3 scripts/verify_release.py "$ARCHIVE" "$MANIFEST" \
  --version 1.0.0 --commit "$EXPECTED_COMMIT"
```

For an already-active, healthy HACP runtime, the installer can refresh its bootstrap
and explicitly enabled remote launcher without migrating the runtime or
replacing an upstream CLI. Retain private copies of the old HACP scripts and
Supervisor options outside Git, verify the release archive and manifest, then
run these commands from the extracted release. Substitute your runtime path:

```sh
HACP_RUNTIME_ROOT=/data/codex-persistence HACP_CHECK_AUTH=YES \
  sh /data/codex-persistence/bootstrap/ha-codex-persistence.sh audit
HACP_RUNTIME_ROOT=/data/codex-persistence HACP_INSTALL_OK=YES \
  sh scripts/ha-codex-persistence.sh install
python3 scripts/hacp_remote.py configure --enable \
  --runtime-root /data/codex-persistence \
  --cli /data/codex-persistence/current/codex-home/packages/standalone/current/bin/codex
HACP_RUNTIME_ROOT=/data/codex-persistence HACP_CHECK_AUTH=YES \
  sh /data/codex-persistence/bootstrap/ha-codex-persistence.sh audit
python3 /data/codex-persistence/bootstrap/hacp_remote.py status \
  --runtime-root /data/codex-persistence
```

The remote command is only for an operator who wants remote startup enabled;
skip it when remote is disabled. The existing-install branch verifies the
active generation and preserves persisted tools/state. If that verification
blocks, investigate without bypassing the guard. This maintenance path does
not restart an existing native daemon or claim a new container-lifecycle pass.
Close all Codex processes for initial installation or actual runtime migration.
After maintenance, run [doctor](#diagnosing-an-update) from the installed
bootstrap. For rollback, first compare the current Supervisor options with
the saved baseline and check for other edits. Reapply the prior verified
HACP release through the same active-install procedure when its transport
is supported. On a socket-only installation use a socket-compatible release.
Preserve private runtime data. Never overwrite concurrent option changes.

Existing daemons retain their original environment until a later native
restart; updating HACP alone does not change their advertised home.

### Routine use

After successful installation:

- restart the add-on normally;
- do not run a prepare script;
- do not export or restore chats;
- do not rerun installation before each restart;
- use audit only when you want a health check.

Codex and GitHub CLI continue to use their usual `/root` paths, which now point
to the private persistent runtime.

## Standard manual file-based memory

A normal installation creates missing `core-knowledge/AGENTS.md` and
`core-knowledge/MEMORY.md` files and adds the managed startup instruction to the
effective global Codex `AGENTS` file. Existing memory files are preserved.

Only operators who explicitly do not want this standard setup should add
`HACP_MEMORY_SETUP=NO` to the one-time installation command.

## Optional Codex-managed local Memories

The included Core Knowledge works without enabling the Codex Memories feature.
The installer does not add `[features] memories = true`. `HACP_MEMORY_SETUP`
controls only Core Knowledge; it never enables or disables native Memories.

An operator may enable that separate Codex feature after installation in the persistent `/root/.codex/config.toml`:

```toml
[features]
memories = true
```

If a `[features]` table already exists, add the key to that table instead of
creating a duplicate table. The complete Codex home is persistent, so
Codex-managed memory state remains available across container restarts. It is
not synchronized or merged with Core Knowledge.

The four supported combinations are Core Knowledge on/off crossed with native
Codex Memories on/off. Choose them independently. After changing the native
feature flag, a new Codex process can verify the effective setting with
`codex features list`; the `memories` row must show `true`. Per-chat use and
generation controls remain native Codex settings. Enabling the feature does
not prove that generation or retrieval has already occurred, and neither
memory layer grants permissions.

## Installation feedback

When reporting a result, include only:

- hardware architecture and general hardware model;
- Home Assistant OS and Studio Code Server add-on versions;
- tested lifecycle event;
- final audit status and redacted check names;
- whether sessions and both sign-ins remained usable.

Do not attach the runtime, authentication files, sessions, databases, or real
memory content.

## Verified lifecycle evidence

The reference system has passed:

- initial installation and add-on restart;
- Studio Code Server update from `6.0.1` to `7.0.0`, including container
  replacement;
- Studio Code Server update from `7.0.0` to `7.1.0`, containing
  `code-server 4.137.0` and including container recreation;
- current Studio Code Server `7.1.1` running state and the documented
  post-repair add-on restart; the exact update path to `7.1.1` is unknown;
- Studio Code Server update from `7.1.1` to `7.2.0` with HACP beta.5:
  authenticated persistence/startup/access audits passed, remote connected,
  and continued-chat commands worked without a sandbox or `bwrap` error;
  see [the 7.2.0 acceptance record](REFERENCE-UPDATE-7.2.0.md);
- a subsequent container restart;
- a complete Home Assistant host cold start.

Codex sessions, manual memory, both sign-ins, persisted CLI programs, Git
credential helpers, projects, and the managed startup entry remained
available. Authenticated runtime and network cold-start audits passed after the
host returned.

During the `7.1.0` update, the existing Codex conversation resumed and
projects, GitHub access, sessions, and manual memory remained available. The
authenticated persistence audit passed afterward. See
[the recorded update evidence](REFERENCE-UPDATE-7.1.0.md).

## Troubleshooting

### Smartphone voice cannot find the remote home folder

Follow the [explicit-folder smartphone procedure](REMOTE-STARTUP.md#smartphone-voice-startup-with-an-explicit-folder):
connect to the intended remote host, create a chat in the correct existing remote
folder, establish it with a text message, and start voice inside that chat.
`/config` is the Home Assistant reference example, not a universal path.
The operator confirmed that this new-chat-in-explicit-folder-to-voice sequence
works, as does voice from an existing chat. Automatic home detection remains
unresolved on the reference iPhone client.

### `boot` reports not installed

Do not create links manually. Complete the guarded installation or restore a
separately verified encrypted backup.

### A path or symlink conflicts

Do not delete it blindly. Inventory the path, determine its owner and origin,
and keep it unchanged until a deliberate resolution is approved.

### A persisted executable fails its checksum

Do not run it. Normal startup never upgrades tools; use the future verified
upgrade and rollback workflow tracked as BL-005.

### Startup still requires APT or network access

Inspect unrelated packages in the add-on configuration. The installer removes
only the one-time `gh` or `github-cli` bootstrap package.

### Authentication is invalid

Close affected processes and reauthenticate only the affected CLI through the
documented file-backed device flow.

### `git-helper` reports an unknown value

The project preserves custom helper configuration and blocks automatic
migration. Review the value and decide explicitly whether it may be replaced.

### Supervisor options cannot be updated

Resolve API availability, permission, or concurrent configuration changes
before retrying. The installer must not activate a runtime until read-back
matches the intended narrow update.

## Backup and recovery

The private runtime contains credentials and native sessions. Never place it in
Git or an unencrypted mirror. Backup and restore require a separately reviewed
encrypted workflow, followed by a successful authenticated audit.

## Native remote startup and memory paths

New installations use Core Knowledge in `<workspace>/core-knowledge`. Existing
safe `<workspace>/Memories` stores remain unchanged. Native Codex Memories are
separate; see [MEMORY-COMPATIBILITY.md](MEMORY-COMPATIBILITY.md) before combining
workspace tools. Enable native remote startup explicitly using
[REMOTE-STARTUP.md](REMOTE-STARTUP.md). HACP restores persistence first, then the
separate native remote phase runs. No custom CLI or model override is installed.

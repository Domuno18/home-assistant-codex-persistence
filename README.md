# Home Assistant Codex Persistence

**HACP 1.0.0 · Stable · Self-hosted**

Keep your Codex workspace when Home Assistant replaces the Studio Code Server
container. Update the original editor through Home Assistant as usual. HACP
uses persistent storage and the app's supported startup commands. It leaves
the editor image, source code and update channel under upstream control.

[Install HACP](docs/INSTALLATION.md) · [Upgrade from 0.9.x](docs/INSTALLATION.md#updating-the-hacp-maintenance-scripts-on-an-active-installation) · [Check an update](#check-an-update) · [Security](SECURITY.md) · [Release notes](CHANGELOG.md)

> [!IMPORTANT]
> Keep an encrypted backup that includes your persistent storage. The runtime
> contains sign-ins and private sessions. Keep it outside Git. Test the
> [guarded installation](docs/INSTALLATION.md) on a non-critical system first.

## Check an update

Run this in the Studio Code Server terminal before and after a normal update.
The example uses the default runtime. For a custom location, set the variable
to your installed runtime instead.

```sh
export HACP_RUNTIME_ROOT=/data/codex-persistence
sh "$HACP_RUNTIME_ROOT/bootstrap/ha-codex-persistence.sh" doctor
```

| What you see | What to do |
|---|---|
| `OK` | Required checks passed and no advisory was detected. |
| `REVIEW` | Read the advisory. A pending update or a different optional profile can be intentional. |
| `BLOCKED` | Follow the local recovery hint. Investigate before the next restart. |

`doctor` reads the installed and offered editor versions, checks persistence,
the startup order, Codex login cache and GitHub sign-in, and checks native
Remote when enabled. It never installs an update or changes permissions.
GitHub verification needs network access.

- Use `doctor --json` for local tools. Unknown values stay explicit.
- Use `doctor --share` for a reduced support summary. Review it before sharing.
  No version inventory, paths, command text, hostnames or account names are included.
- See [diagnostic details](docs/INSTALLATION.md#diagnosing-an-update) for exit codes,
  limits and the difference between the optional profile and a running task.

## What survives a restart

| Component | How HACP handles it |
|---|---|
| Codex | Persists the local home, sessions, file-backed sign-in, configuration and verified CLI. |
| GitHub CLI | Persists the signed-in configuration and CLI, then reconnects the managed HTTPS Git helpers. |
| Projects and knowledge | Keeps projects separate from the private runtime. Preserves Core Knowledge and any independently enabled native Memories. |
| Startup | Restores standard paths before the editor starts. Missing or conflicting state stops HACP recovery without merging or deleting it. |
| Native Remote | Optional second startup command uses the original managed CLI. A Remote failure leaves the editor available. |

The bootstrap does not download tools, install packages or contact the
Supervisor. The app may install separately configured packages before startup.
The optional container-access profile requires explicit activation. Review its
[security implications](docs/SECURITY.md) before use.

## Release and verification

HACP 1.0.0 supports the local Supervisor socket and retains the authenticated
legacy connection where the socket is absent. It keeps the 0.9.x runtime format.
[Compatibility contract](docs/RELEASES.md) · [Update record](docs/REFERENCE-UPDATE-8.0.0.md)

| Lifecycle evidence | Scope |
|---|---|
| [Studio Code Server `8.0.0`](docs/REFERENCE-UPDATE-8.0.0.md) | The normal `7.2.0` to `8.0.0` update replaced the container with HACP `0.9.1` installed. The 1.0.0 maintenance and startup checks are separate. |
| [Studio Code Server `7.2.0`](docs/REFERENCE-UPDATE-7.2.0.md) | Earlier `7.1.1` to `7.2.0` update. |
| [Studio Code Server `7.1.1`](docs/REFERENCE-UPDATE-7.1.1.md) | Post-repair restart. The exact incoming update path was unknown. |
| [Older lifecycle checks](docs/EVIDENCE-MATRIX.md) | Initial installation, previous updates, container replacement and an earlier host cold start. |

These observations apply to the tested Home Assistant OS installation. Remote
connectivity does not establish a client's effective permissions or automatic
folder selection. See the [explicit-folder procedure](docs/REMOTE-STARTUP.md#smartphone-voice-startup-with-an-explicit-folder)
for smartphone voice sessions and [worker diagnostics](docs/INSTALLATION.md#when-a-background-worker-reports-a-sandbox-error)
for sandbox issues.

HACP is an independent community project. It distributes its own scripts,
tests, documentation and neutral templates. It does not redistribute the
editor, Home Assistant, Codex or GitHub CLI. See [THIRD_PARTY.md](THIRD_PARTY.md).

## Installation and operation

Use the canonical [installation and operation guide](docs/INSTALLATION.md).
It contains prerequisites, device sign-in, the one-time installation command,
audit, normal operation, memory configuration, lifecycle evidence,
troubleshooting, and recovery guidance.

Do not install from abbreviated commands copied into issues or discussions.
The guarded procedure and its safety conditions belong to that guide.

## Community feedback

Feedback, issues, tested-environment reports, and pull requests are welcome.
Please read [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md)
before sharing logs or diagnostic information.

This software is provided without warranty under the [MIT License](LICENSE).
Use it on non-critical systems first and keep an appropriate Home Assistant
backup.

## Documentation

All public user and engineering documentation is maintained in English.

- [Installation and operations](docs/INSTALLATION.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Project charter](docs/PROJECT-CHARTER.md)
- [Requirements](docs/REQUIREMENTS.md)
- [Domain model](docs/DOMAIN-MODEL.md)
- [Interfaces](docs/INTERFACES.md)
- [Test plan](docs/TEST-PLAN.md)
- [Evidence matrix](docs/EVIDENCE-MATRIX.md)
- [Detailed security model](docs/SECURITY.md)
- [Release policy](docs/RELEASES.md)
- [Native remote startup and smartphone procedure](docs/REMOTE-STARTUP.md)
- [Supervisor transport decision](docs/entscheidungen/ADR-002-SUPERVISOR-TRANSPORT.md)
- [Native remote compatibility decision](docs/entscheidungen/ADR-001-NATIVE-REMOTE-COMPATIBILITY.md)
- [Backlog](docs/BACKLOG.md)
- [Third-party and trademark statement](THIRD_PARTY.md)
- [Changelog](CHANGELOG.md)

## Development and validation

```sh
./scripts/validate.sh
```

The validation checks shell and Python syntax, project structure,
traceability, secrets, and the automated integration test suite. Real add-on and
host lifecycle evidence remains a separate acceptance step.

## Official references

- [Studio Code Server add-on configuration](https://github.com/hassio-addons/addon-vscode/blob/main/vscode/DOCS.md)
- [Codex authentication](https://learn.chatgpt.com/docs/auth)
- [Codex config and state locations](https://learn.chatgpt.com/docs/config-file/config-advanced#config-and-state-locations)
- [Codex `AGENTS.md` guidance](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- [Codex local Memories](https://learn.chatgpt.com/docs/customization/memories#configure-local-memories)
- [GitHub CLI authentication](https://cli.github.com/manual/gh_auth_login)
- [GitHub CLI authentication status](https://cli.github.com/manual/gh_auth_status)

## Development history

The [two-sprint development plan](docs/DEVELOPMENT-PLAN.md) records beta.4
remote recovery and evidence work. The [project plan](docs/PROJECT-PLAN.md) and
[beta.5 acceptance record](docs/BETA-5-ACCEPTANCE.md) record the native compatibility work and remaining client behavior at that time.

## Native remote startup and memory compatibility

[Remote startup](docs/REMOTE-STARTUP.md) uses the original OpenAI CLI and preserves
its native update and model behavior, including Astra where available. No custom
CLI is introduced. [Core Knowledge and Codex Memories](docs/MEMORY-COMPATIBILITY.md)
use separate stores; existing safe memory content remains in place. The current
[update acceptance](docs/REFERENCE-UPDATE-8.0.0.md) distinguishes persistence
from remote connectivity.

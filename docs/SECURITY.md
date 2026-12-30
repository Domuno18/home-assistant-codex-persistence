# Security model and safe publication

## Protected assets

| Asset | Classification | Allowed storage | Never allowed |
|---|---|---|---|
| Codex sign-in and native sessions | secret/confidential | private persistent `codex-home` | Git, public documentation, ordinary mirrors, diagnostic output |
| GitHub CLI sign-in | secret | private persistent `gh` directory | Git, examples, logs, unencrypted backup |
| global Git configuration | internal | add-on-owned `/data/git/.gitconfig` | full copy in the project runtime or replacement by this project |
| real manual memory | internal to confidential | operator's persistent workspace | this repository or its neutral template |
| persisted CLI programs | internal | verified private `tools` directory | unverified activation or silent replacement |
| neutral memory template | public | repository and workspace | real people, projects, credentials, or chat content |
| project code and generic documentation | public after approval | repository | runtime files or identifying private metadata |

## Trust boundaries

```text
source repository
        │ project code, tests, docs, neutral examples only
        X no runtime data
        │
persistent workspace
        │ projects and operator-maintained memory
        X no automatic publication
        │
private persistent runtime
        │ sessions, authentication, configuration, tools
        X no ordinary mirror or unprotected backup
        │
disposable add-on container
        └─ standard paths linked to persistent state

add-on-owned persistent Git configuration
        └─ two managed GitHub helper keys -> persistent gh and gh sign-in
```

## Installation protections

- `HACP_INSTALL_OK=YES` explicitly confirms the mutating installation.
- Installation requires root and a narrow absolute path below `/data`,
  `/config`, or `/share`; broad roots are rejected.
- The runtime must be outside every Git checkout and carry the exact project
  ownership marker. Unknown non-empty targets and symlinked path components
  are rejected before permission or content changes.
- Running Codex processes block initial migration. A healthy active installation
  can refresh the bootstrap without copying session data.
- Codex must use file-backed credentials. External SQLite homes and
  container-local keyrings are rejected.
- GitHub CLI credentials must exist below `GH_CONFIG_DIR` after higher-priority
  environment tokens are removed. Tokens are never printed with
  `--show-token`.
- Source trees are inventoried repeatedly. Only a stable, identical copy can
  become active.
- Sockets, devices, and FIFOs block migration except for the explicitly
  excluded volatile Codex IPC socket.
- Persisted programs require a matching SHA-256 digest and successful version
  output before activation.
- After a verified persistent `gh` copy exists, installation removes only the
  `gh` or `github-cli` bootstrap package. Unrelated add-on packages and startup
  commands remain unchanged.
- The managed startup command is placed before `code-server` and its option
  update is verified through Supervisor read-back.
- Existing unknown tools, links, Git credential helpers, or unclaimed runtime
  data are never overwritten automatically.

## Supervisor boundary

The shell and Python adapters restrict operations to this app's information
and options endpoints. They validate the fixed root-owned Unix socket and
every parent, reject links and group/world-writable components, and send no
bearer header over that socket. An advertised but unusable socket stops the
operation. Only an absent advertisement permits the direct legacy host.
The shell supplies its legacy header through standard input and the POST
body through a separate descriptor. Both clients reject redirects and HTTP
errors. Options stay in memory and never enter diagnostics. A failed
read-back requires inspection before any retry. See
[ADR-002](entscheidungen/ADR-002-SUPERVISOR-TRANSPORT.md).

## Git credential protections

The add-on owns `/data/git/.gitconfig`; this project does not copy or replace
the file. It atomically manages only:

```text
credential.https://github.com.helper
credential.https://gist.github.com.helper
```

Each key must contain an empty reset value followed by the persistent GitHub
CLI credential command. Missing, empty, and known older `gh auth
git-credential` values can be migrated. Any unknown custom helper is preserved
and causes `BLOCK` pending an operator decision.

The private sibling copy used for an atomic update retains every unrelated
setting, file mode, and owner. Concurrent changes prevent publication.

## Startup protections

- Startup requires the installation's active or fully verified ready
  generation. It never creates a new empty state.
- Codex and `code-server` must not already be running.
- Correct links remain untouched. Unknown non-empty paths, conflicting links,
  or unverified program files cause `BLOCK`.
- A checksum mismatch blocks activation before any new container link is set.
- Startup performs no package installation, tool update, or network download.
- The two GitHub credential-helper keys are verified before `code-server`
  starts; unrelated Git configuration remains unchanged.
- Repeated confirmed installation removes only the exact retired HACP `rm -rf`
  startup command; unknown and unrelated commands remain unchanged.

## Container-access protections

`configure-access` is opt-in and requires the exact acknowledgement
`HACP_CODEX_CONTAINER_ACCESS=YES`. It changes only three top-level Codex
settings in the active persistent config, rejects ambiguous or unsafe input,
uses the HACP operation lock, verifies source identity before atomic
publication, preserves unrelated settings and metadata, and is idempotent.

The resulting `danger-full-access` setting means Codex does not attempt a
second Linux `bwrap` sandbox inside Studio Code Server. Home Assistant add-on
protection remains the outer isolation boundary. `approval_policy =
"on-request"` and `approvals_reviewer = "user"` retain the configured approval
route for actions that actually require approval. Full access can allow
commands without an additional prompt; it is not a confirmation gate for every
write. A client may supply its own per-chat access and approval settings.
Check them independently of the stored defaults.
Only trusted repositories and instructions should be used with this profile.
Technical permissions do not replace authorization for the task.

## Read-only audit

`audit` checks markers, metadata, directories, links, permissions, program
checksums, session count, memory guidance, and Git credential helpers without
mutating them. `HACP_CHECK_AUTH=YES` additionally invokes the two CLI status
checks. `HACP_CHECK_ADDON_CONFIG=YES` verifies the managed startup command and
absence of the retired HACP command without changing Supervisor options.
`HACP_CHECK_CODEX_ACCESS=YES` verifies the persisted configuration only.
It cannot attest the permissions or successful tool execution of an active
local or remote chat. Follow the command and file-tool checks in
[the installation guide](INSTALLATION.md#verify-the-running-chat-not-only-the-configuration-file).
Home Assistant API access and GitHub repository permissions are separate
evidence.

Diagnostics include only a level, check name, path or logical target, and a
short result. They must never include file contents, credentials, chat text,
memory content, or the Supervisor token.

For support, prefer `doctor --share`. Its five status categories omit versions,
the optional profile, the Remote mode and raw tool output. Even a reduced
report reveals which checks need attention. Review it before sharing.
Keep `audit` and `doctor --json` output local.

## Permissions, backups, and exclusions

- Runtime root, `current`, `state`, `locks`, and `bootstrap` are regular
  directories with mode `0700` and, in production, owner `root:root`.
- Checksums and state markers are not group- or world-readable.
- A runtime below `/config` must be explicitly excluded from unprotected NAS
  or filesystem mirrors.
- Backups containing sign-ins or sessions must be encrypted, access
  controlled, and covered by documented restore and deletion rules.
- The repository must never contain real session formats, databases, logs,
  populated memory files, or runtime archives.

## Memory safety

`examples/memory` contains only neutral structure and maintenance rules.
Installation creates missing workspace files atomically and preserves existing
`AGENTS.md` and `MEMORY.md` byte-for-byte.

This manual memory setup is part of standard installation and is skipped only
when the operator explicitly uses `HACP_MEMORY_SETUP=NO`.

One managed global instruction block instructs Codex to read the persistent manual rules and memory file. Codex discovers the global guidance at session start; the bootstrap does not read either manual file and no technical include mechanism is implemented. Existing unrelated instructions are preserved. There is no copy-back path from the real workspace memory into this repository.

Codex-managed local Memories are a separate optional feature. The installer does
not enable them. If the operator explicitly enables them, their state remains
inside the persistent Codex home. Generated native memory is private runtime
state and must not enter Git, release artifacts or public diagnostics. There is
no synchronization, deduplication, conflict resolution, import, or merge with
Core Knowledge. Feature activation is not evidence of generation or correct
recall, and neither store authorizes an action.

## Credential incident response

1. Revoke or rotate the affected credential at its provider.
2. Inspect reachable Git history, releases, CI output, logs, mirrors, and
   backups.
3. Remove exposed material without printing it again.
4. If it reached Git, clean the reachable history and re-check every copy.
5. Repeat the full security scan and authentication audit.
6. Document the cause and remediation without the secret value.

Deleting a value from only the latest working-tree file is not sufficient.

## Public release checks

Apply the following checks per release. A previous review is scoped to the
version and reachable references checked at the time.

1. Review the source inventory, staged bytes, changed lines and both repository
   identities. Keep runtime files, account data, logs and populated memories out.
2. Run `./scripts/security-scan.sh --all` in a full checkout. This includes
   a disclosure check of reachable Git objects, names and annotated tags.
   The local `--history` and `--all-history` options both review the entire
   reachable history, including tags and older versions of deleted files.
   Review authorship separately. A public attribution and a GitHub-provided
   no-reply address are intentional publication metadata.
3. Review links, examples, screenshots, release notes, workflow output and
   downloads separately. Check for network addresses, personal remote URLs,
   embedded credentials and operational details that can be combined to
   identify a private host. Use artificial examples only.
4. Check third-party licenses and verify approval for visibility and release.
   Compare both lines with `scripts/check_repository_parity.py`.
5. Build with the [release procedure](RELEASES.md). Verify the manifest against
   a trusted commit, compare the extracted contents with the tag and repeat
   checks on the published downloads. A matching checksum alone does not
   establish who built the package.
6. Stop publication on any unresolved sensitive finding. Review locally without
   copying the matched value into a log or an issue. Use the incident response
   above for a confirmed credential.

### Scope of the 1.0.0 privacy review

The review covers the product tree, prior reachable commits, annotated tags,
release descriptions and downloadable assets. Earlier documentation included
a reference hardware inventory, a custom runtime path and details of a client
configuration. Current documentation uses neutral examples and retains the
editor versions needed to interpret lifecycle evidence. Existing published
commits, tags and downloads remain unchanged. No check can recall prior
copies, cover unreachable forks or prove the absence of every encoded secret.

# Changelog

All notable public changes are documented here. Versions follow Semantic Versioning.

## 1.0.0 — 2026-12-30

- Keep the existing 0.9.x runtime and the standard Studio Code Server update
  channel. See the [8.0.0 update record](docs/REFERENCE-UPDATE-8.0.0.md).
- Prefer the local Supervisor socket during installation, startup checks and
  optional Remote configuration. An invalid advertised socket stops the request.
  The legacy authenticated connection remains available when no socket is advertised.
- Add read-only `doctor`, `doctor --json` and `doctor --share` views. Check
  startup order, pending updates, persistence, sign-in state and optional Remote.
  Local advice distinguishes a different access profile from a persistence failure.
- Review staged data, reachable Git objects and packaged files for disclosure
  indicators. Reject private paths and ambiguous archives before tagging.
  Reduce operator-specific details in shared documentation.
- Check the exact repository and its live visibility before a maintainer
  transfer. Verify release links against their own line. Keep private repository
  identifiers out of the public checker and examples. Check incoming commits
  against the remote and review historical files, messages and tag metadata.
- The [1.x contract](docs/RELEASES.md) defines supported interfaces and
  [maintenance steps](docs/INSTALLATION.md#updating-the-hacp-maintenance-scripts-on-an-active-installation).
  No new login or runtime migration is required for a healthy 0.9.x installation.

## 0.9.1 — 2026-11-23

- Correct the success messages from `configure-access` and the optional access
  audit. They report stored defaults and identify the effective permissions of
  a running task as untested. For a missing or conflicting default, the audit
  identifies the affected key without disclosing configuration values.
- Document how to distinguish a persistence problem from a denied nested
  sandbox operation when troubleshooting an automation worker.

## 0.9.0 — 2026-11-22

- Check the native Remote endpoint with explicit filesystem metadata calls.
  Only an absent entry can be treated as a stopped or stale endpoint.
  Failed inspection continues to prevent automatic startup, including on
  Python 3.14.
- Include the beta.6 runtime-layout diagnostic, archive recovery procedure
  and regression coverage in the regular release.

## 0.9.0-beta.6 — 2026-11-22

- Explain how to resolve a runtime ownership diagnostic caused by files or
  archives placed at the top level of a managed runtime. Preserve the startup
  check and leave operator-managed files untouched.
- Add a regression test for blocked startup and audit, protected archive
  relocation, and successful startup and audit after relocation.
- Record the reference-system running check with Studio Code Server 7.2.0 and
  the authenticated HACP audit after the layout correction.
  See [the maintenance verification](docs/REFERENCE-UPDATE-7.2.0.md#maintenance-verification--2026-11-22).

## 0.9.0-beta.5 — 2026-09-26

### Post-release compatibility acceptance — 2026-09-29

- Confirm Studio Code Server `7.2.0` (`code-server 4.139.1`, Code `1.139.1`)
  support on the reference installation after its real update from `7.1.1`.
- Record passing persistence, authentication, startup and access-profile audits,
  preserved session-file count and native remote `running/connected` state.
- Confirm actual commands in the continued remote chat worked without a sandbox
  or `bwrap` error; interactive approval behavior remains a separate boundary.
- See `docs/REFERENCE-UPDATE-7.2.0.md`. This adds operational evidence to beta.5;
  product code, release tag and existing archives are unchanged.

### Fixed

- Recognize the original Codex CLI `0.157.1` deterministic local socket alias
  without accepting arbitrary symlinks. Validate its exact path hash, ownership,
  private directory modes, and trusted parent paths before connecting.
- Recognize a validated persistent alias whose temporary socket directory or
  socket disappeared during container replacement as stale. Native Codex still
  owns recovery; HACP does not delete endpoints or stop unrelated processes.
- Avoid a redundant `CODEX_HOME` override only when the native default
  `~/.codex` symlink resolves to the same verified persistent home. Otherwise
  retain the explicit persistent home. Start the native command from the runtime
  root's parent instead of inheriting an arbitrary working directory.

### Documentation and acceptance

- Keep both repository lines at the same product state, with a required clean
  peer-checkout parity gate before release build/tag creation. Only explicit
  historical provenance and publication metadata differences are permitted.
- Add the smartphone procedure for selecting the correct remote host and an
  existing remote folder before starting voice inside the chat.
- Record the operator-confirmed workaround of creating a new chat in the
  correct explicitly selected remote folder and then starting voice, alongside
  existing-chat voice. Automatic remote-home selection still fails; an iOS issue is a
  hypothesis, not an established cause or a claim about other platforms.
- Record requirements, rejection cases, and the decision in
  `docs/entscheidungen/ADR-001-NATIVE-REMOTE-COMPATIBILITY.md`.
- Candidate validation, repository parity, release artifacts, and operational
  limits are tracked separately in `docs/BETA-5-ACCEPTANCE.md`; earlier beta
  results do not establish a fresh beta.5 lifecycle pass.

## 0.9.0-beta.4 — 2026-09-19

### Post-release documentation addendum

- Record the current Studio Code Server `7.1.1` running state and post-repair
  restart without inventing its intermediate update path.
- Document the operator-authorized native Codex Memories activation, all four
  independent memory combinations, and the continuing generation/recall limit.
- Clarify that this documentation follow-up does not change released archives.
- Record a detected persistent approval-policy drift, its bounded recovery
  through `configure-access`, and the successful authenticated follow-up audit.
- Confirm that no `bwrap` package, add-on restart or release rebuild was needed;
  the existing outer-container security contract remains unchanged.

- Add explicitly enabled remote startup using the original OpenAI managed CLI;
  preserve native updates and model selection, including Astra where available.
- Add bounded, sanitized remote status and startup failure handling, selective
  Supervisor configuration, concurrency detection and configuration rollback.
- Introduce Core Knowledge for new curated stores, preserve safe legacy stores,
  reject native memory path collisions and preserve shared workspace rules.
- Extend full audit non-mutation, memory-mode, native remote and release archive
  regression coverage through `scripts/validate.sh`.
- Document current HA/Core/Supervisor/OS and Studio Code Server 7.1.1 observations,
  the development sprints, upgrade/disable procedures and remaining evidence
  boundaries in `docs/BETA-4-ACCEPTANCE.md`.

### Included documentation corrections

### Documentation correction for 0.9.0-beta.3

- Explain the nested-sandbox failure, the persisted HACP defaults, and the
  separate effective permissions of local IDE, CLI, and remote chats.
- Document Full access selection and verification in the next response of the
  same chat, without requiring a new conversation or container restart.
- Distinguish configuration audit from real command/file-tool acceptance,
  and HACP's on-request policy from client-selected approval behavior.
- Record the successful Studio Code Server update from `7.0.0` to `7.1.0`,
  including `code-server 4.137.0`, container recreation, resumed Codex
  conversation, and preserved projects, GitHub access, sessions, and memory.
- Correct overbroad access claims; runtime code and existing release archives
  are unchanged. The current guide and release-page clarification supersede
  the access guidance bundled in the original beta.3 archives.

## 0.9.0-beta.3 — 2026-09-13

### Added

- Added an explicit `configure-access` command for protected Studio Code
  Server containers that cannot create Codex's nested Linux sandbox.
- Added optional read-only access-profile verification to `audit` and TC-018
  coverage for acknowledgement, preservation, idempotence, and drift.

### Fixed

- Remove the exact retired HACP `rm -rf` startup command during a confirmed
  install and detect its recurrence through optional read-only audit.

### Security

- Kept Home Assistant add-on protection as the outer isolation boundary.
- Retained `approval_policy = "on-request"` and routed eligible approvals to
  the user; the feature does not enable `--yolo`.
- Rejects unsafe, ambiguous, duplicated, nested, oversized, multiline,
  hard-linked, symlinked, or concurrently changed Codex configuration.


### Documentation

- Converted all remaining public engineering documentation below `docs/` to
  English and removed the obsolete mixed-language disclaimer.
- Consolidated the lifecycle evidence under TC-012 and recorded the completed
  add-on update, container replacement, subsequent restart, and Home Assistant
  host cold start.
- Added regression tests for the English-only public documentation gate and
  lifecycle-backlog status.
- Consolidated each topic into one canonical document, renamed engineering
  records to clear English filenames, removed duplicate guides, obsolete
  publication checklists, and empty non-applicable model/template files, and
  added regression checks for obsolete paths and broken relative links.
- Folded unique operational guidance into `docs/INSTALLATION.md`, assumptions
  into the project charter, and release-note maintenance into the changelog;
  removed the superseded intake, deployment, and release-note documents.
- Accepted the complete Home Assistant host cold start after authenticated
  runtime and network cold-start audits passed.

## 0.9.0-beta.2 — 2026-08-09

### Fixed

- Replaced the direct `rm -rf` startup entry with the guarded persistent
  bootstrap `boot` command.
- Preserved unexpected container state by failing closed while still allowing
  narrowly defined disposable fresh-container paths.
- Allowed explicitly confirmed repeated installation to update an existing
  bootstrap and managed Supervisor startup entry without remigrating private
  runtime data or persisted executables.
- Added exact compatibility for the official legacy manual-memory startup
  block while continuing to reject modified or ambiguous managed blocks.

### Verified

- Added regression coverage for the generated safe startup command and a
  sealed legacy-memory installation upgraded in place.
- Upgraded the reference installation and passed authenticated runtime and
  network cold-start audits before and after a real restart.
- Passed a real Studio Code Server update from `6.0.1` to `7.0.0`, including
  container replacement and a subsequent container restart, with sessions,
  manual memory, both sign-ins, persisted CLI programs, Git credential
  helpers, and the managed startup entry intact.

## 0.9.0-beta.1 — 2026-08-03

### Added

- Restart-safe persistence for Codex sessions, sign-in, configuration, and local state inside the Home Assistant Studio Code Server add-on.
- Persistent GitHub CLI sign-in, HTTPS Git credentials, and verified CLI executables.
- Automatic startup integration after one guarded installation.
- Read-only runtime and authentication audit.
- Standard manual file-based memory through `AGENTS.md` and `MEMORY.md`, with explicit opt-out through `HACP_MEMORY_SETUP=NO`.
- Persistence for separately enabled Codex-managed local Memories.
- English public installation, architecture, security, release, and memory documentation.
- Automated integration, conflict, integrity, authentication, Supervisor, and credential-helper tests.

### Security

- Credentials, native sessions, databases, populated memories, and private runtime data are excluded from Git, examples, diagnostics, and ordinary mirrors.
- Runtime ownership markers, strict permissions, stable-copy verification, SHA-256 checks, and fail-closed conflict handling.
- Unrelated Git configuration, add-on packages, and startup commands remain unchanged.

### Verified

- Installation and a real Studio Code Server add-on restart succeeded on the documented reference environment.
- Sessions, both sign-ins, and persisted CLI programs survived the restart.
- Repository, reachable-history, and staged-content security scans passed.
- The automated validation suite passes 51 tests.

### Known limitations

- Independent installation feedback is still pending.
- Home Assistant host-reboot evidence is still pending.
- Additional add-on updates and container recreations remain regression tests.
- Persisted CLI upgrade/rollback and encrypted runtime backup/restore are not implemented.

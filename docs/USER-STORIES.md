# User stories

## US-001 — Survive container replacement without loss

As a Home Assistant operator, I want the complete Codex workspace and GitHub
access to remain usable after a Studio Code Server restart, update, or
container replacement, so that work can continue without restoration or a new
sign-in.

### Acceptance criteria

- AC-001: Native Codex sessions remain present and resumable.
- AC-002: Codex file-backed authentication remains valid.
- AC-003: GitHub CLI file-backed authentication remains valid.
- AC-004: Projects in the persistent workspace remain unchanged.
- AC-005: Codex and GitHub CLI programs remain available through verified
  persistent copies.
- AC-009: Installation activates only a complete, verified runtime generation.
- AC-010: Automatic startup restores all managed paths and credential helpers.
- AC-012: Existing unrelated Git configuration and add-on options remain
  unchanged.

## US-002 — Audit safely and fail closed

As an operator, I want a read-only health check and safe failure behavior so
that damaged or conflicting state is never hidden or deleted.

### Acceptance criteria

- AC-006: Repeated `boot` runs are idempotent.
- AC-007: Unknown, conflicting, or damaged state causes `BLOCK` without
  destructive cleanup.
- AC-008: Credentials, sessions, and populated memory never enter Git,
  diagnostics, or examples.

## US-003 — Preserve concise long-term memory

As a Codex user, I want neutral manual-memory files in the persistent workspace
so that durable working conventions survive container lifecycle events without
copying private content into the project repository.

### Acceptance criterion

- AC-011: Missing neutral memory files and one managed global startup block are
  created atomically; existing memory content is preserved byte-for-byte and
  ambiguous managed blocks are rejected.

## US-004 — Use Codex fully inside the protected add-on container

As a Home Assistant operator, I want Codex to work on projects, Home Assistant
tasks, automations, voice-chat requests, and approved GitHub operations even
when Studio Code Server cannot create a nested Linux sandbox, while retaining
the add-on container as the outer boundary and keeping approvals with the user.

### Acceptance criteria

- AC-013: After explicit operator activation, the persistent Codex
  configuration uses `sandbox_mode = "danger-full-access"`,
  `approval_policy = "on-request"`, and `approvals_reviewer = "user"` without
  changing add-on protection or unrelated Codex settings. A confirmed install
  removes only the exact retired HACP `rm -rf` startup command, and read-only
  audit detects access-profile or startup-command drift without repairing it.

## US-005 — Keep updating the original editor

As an operator I want to keep using the normal Home Assistant update action
and verify my setup after a container replacement without changing the editor.

- AC-021: Use the advertised Supervisor socket without sending a bearer header.
  A bad socket fails closed. Legacy installations without a socket still work.
- AC-022: One read-only command checks persistence, sign-in state, startup and
  optional remote connectivity. It distinguishes missing evidence from failure,
  offers recovery steps and has a support view with no local identifiers.

## US-006 — Share only product information

As a maintainer I want a repeatable release check that protects operators.

- AC-023: Reject private runtime files in packages. Check current files, Git
  metadata, history and release material separately. Use synthetic examples.

- AC-024: A maintainer can verify an exact destination before transferring a
  ref. Conflicting fetch, push, visibility or release provenance blocks the
  operation without printing the affected private name. A stale local ref
  cannot suppress review of an incoming commit. Private identifiers in
  previous file versions, messages and destination refs block publication.

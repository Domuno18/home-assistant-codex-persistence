# Reference update investigation — 2026-09-19

This record contains sanitized observations, not host identities or private logs.

| Component | Installed | Available when inspected |
|---|---|---|
| Studio Code Server | 7.1.1 | 7.1.1 |
| code-server | 4.137.0 | Not separately assessed |

The values came from read-only Supervisor queries and the installed editor
package. The previous verified Studio Code Server update was 7.0.0 to 7.1.0 on 2026-09-13;
see [that record](REFERENCE-UPDATE-7.1.0.md). Do not infer the precise subsequent
upgrade path from current version numbers.

A later read-only Supervisor query on 2026-09-19 again reported Studio Code
Server `7.1.1` in the `started` state. The post-repair restart evidence therefore
applies to the current installed version, without turning the unknown update
path into an invented migration record.

The operator reported remote access offline after an add-on update. Persistence,
Codex sessions and both sign-ins remained intact. No native remote daemon was
running; its start failed because `ps` was unavailable. Installing `procps` and
starting official Codex remote control restored the connection. This association
does not establish that the update itself removed `ps`. The operator confirmed
remote handover. The native status endpoint later reported `connected`.

The product fix makes remote startup explicit and repeatable after HACP restores
persistent paths. It preserves the official CLI and its native update/model
behavior. Core Knowledge and Codex Memories remain separate. Current lifecycle
and beta acceptance results are tracked in [DEVELOPMENT-PLAN.md](DEVELOPMENT-PLAN.md)
and [BETA-4-ACCEPTANCE.md](BETA-4-ACCEPTANCE.md); historical beta evidence is not
relabelled as a new post-repair restart pass.

The optional native Memories feature was tested separately with operator
approval. Existing Core Knowledge remained in place. No memory contents
were inspected or published. Generation and retrieval were outside this test.

## Container-access profile maintenance

A later audit detected a difference from the optional stored profile. The
operator authorized the guarded repair. The follow-up audit passed. This
check covers persisted defaults. Effective permissions in an existing chat
are a separate observation.

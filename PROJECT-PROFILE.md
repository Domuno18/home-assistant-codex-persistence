# Project profile: Home Assistant Codex Persistence

## Identity

| Field | Value |
|---|---|
| Project | Home Assistant Codex Persistence |
| Repository | `home-assistant-codex-persistence` |
| Users | Home Assistant operators using Studio Code Server, Codex, and GitHub CLI |
| Ownership and priorities | Repository maintainers |
| Operational acceptance | Operator of the Home Assistant reference system |
| First beta target | 2026-07-30 |
| Status | Stable release 1.0.0. Installation, add-on restart, updates `6.0.1` to `7.0.0` and `7.0.0` to `7.1.0`, historical `7.1.1` post-repair restart, update `7.1.1` to `7.2.0` with beta.5, container replacement, and Home Assistant host cold start accepted |
| Visibility | Community project with publicly released source |

## Scope references

- Project purpose, scope, roles, risks, and acceptance:
  [Project charter](docs/PROJECT-CHARTER.md)
- Requirements and acceptance criteria:
  [Requirements](docs/REQUIREMENTS.md)
- System and domain boundaries:
  [System context](docs/SYSTEM-CONTEXT.md) and
  [Domain model](docs/DOMAIN-MODEL.md)
- Architecture and interfaces:
  [Architecture](docs/ARCHITECTURE.md) and
  [Interfaces](docs/INTERFACES.md)
- Work packages, tests, and traceability:
  [Project plan](docs/PROJECT-PLAN.md),
  [Test plan](docs/TEST-PLAN.md), and
  [Evidence matrix](docs/EVIDENCE-MATRIX.md)

ISA-95 and mathematical/control modeling are not applicable to this project;
empty placeholder documents are intentionally not retained.

## Acceptance status

- [x] Scope, requirements, architecture, interfaces, and security documented
- [x] Automated integration, failure, Supervisor, and security tests pass
- [x] Real installation and add-on restart accepted under TC-012
- [x] Real add-on update from `6.0.1` to `7.0.0`, container replacement,
      and subsequent container restart accepted under TC-012
- [x] Real add-on update from `7.0.0` to `7.1.0`, containing
      `code-server 4.137.0`, accepted under TC-012 with Codex sessions,
      projects, GitHub access, and manual memory preserved
- [x] Historical Studio Code Server `7.1.1` running state and post-repair restart
      accepted; the exact intermediate update path remains explicitly unknown
- [x] Studio Code Server `7.1.1` to `7.2.0` update accepted on 2026-09-29
      with HACP beta.5: persistence/authentication/startup/access audits passed,
      remote connected and continued-chat commands worked; see
      [the 7.2.0 record](docs/REFERENCE-UPDATE-7.2.0.md)
- [x] Native Codex Memories explicitly enabled by the operator and reported as
      active by the original Codex CLI; generation and retrieval remain unverified
- [x] Public-beta publication and release controls approved
- [x] Home Assistant host cold start accepted under TC-012

## Historical beta.5 acceptance boundary

The beta.5 scope is native CLI `0.157.1` control-socket and startup-environment
compatibility, with a documented smartphone explicit-folder procedure.
Requirements REQ-I-006/007 and REQ-O-007, rules DOM-R-019–021, and TC-029–031
provide traceability. Fresh release, artifact and installation verification passed; see
[the beta.5 acceptance record](docs/BETA-5-ACCEPTANCE.md).

The operator confirmed the complete new-chat-in-explicit-folder-to-voice
workaround and existing-chat voice on the reference phone. This is client
acceptance reported by the operator, not automated verification. Automatic
remote-home selection remains open; a suspected
iOS client cause and broader platform compatibility are not established.

## First major release

The [8.0.0 record](docs/REFERENCE-UPDATE-8.0.0.md) covers the standard editor
update and distinguishes the installed HACP version during the update from
the subsequent 1.0.0 maintenance checks. The [release contract](docs/RELEASES.md)
defines compatibility and the supported upgrade path.

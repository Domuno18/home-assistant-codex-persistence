# Studio Code Server 8.0.0 update record

## Standard editor update on 2026-12-30

Home Assistant replaced the Studio Code Server 7.2.0 container with the
[official 8.0.0 release](https://github.com/hassio-addons/app-vscode/releases/tag/v8.0.0).
**HACP 0.9.1 was installed during this update.** A verified encrypted backup
entry covered the prior app. No restore was performed.

| Observation | Result |
|---|---|
| Editor | Supervisor reported started at 8.0.0. The installed editor reported code-server 4.151.0 and Code 1.151.0. The editor responded and the health endpoint was live. |
| Startup | The app options, managed startup order and packages were unchanged. The standard update action reported no pending update. |
| Persistence | The active generation, existing session inventory at the check and knowledge-file checksums were preserved. |
| Sign-in and tools | The authenticated audit, managed Git helpers and startup configuration checks passed. The existing remote conversation resumed and command and file operations worked. |
| Native Remote | The original managed daemon reported running and connected. |
| Access | The optional strict profile check reported the same difference before and after the update. No change was made to client or operator permissions. |

## Separate HACP 1.0.0 checks

Both 1.0.0 clients read the live app information using the Supervisor Unix
socket with legacy credential variables removed. Isolated HTTP fixtures
exercise the read and write paths, redirects, invalid sockets and legacy
compatibility. An unchanged live baseline requires no option write.

These checks do not claim a container replacement with HACP 1.0.0 already
installed, a new Home Assistant host reboot, a backup restore, an interactive
approval test or general client compatibility. The [release record](RELEASES.md)
separates build and publication from installation.

## Editor suggestions in 8.0.0

The official release includes the Spook editor extension. Suggestions based
on the operator's own entities, areas and actions also require the Spook
integration in Home Assistant. The upstream release specifies 6.2.1 or later.
This is independent of HACP persistence. HACP never installs a Home Assistant
integration, changes the editor's trust settings or opens remote access.
Only open trusted folders. The editor release treats all folders as trusted by default.

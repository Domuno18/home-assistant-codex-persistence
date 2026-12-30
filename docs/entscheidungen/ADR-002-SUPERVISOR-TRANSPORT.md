# ADR-002 — Select the Supervisor transport by capability

Accepted for HACP 1.0.0.

Studio Code Server runs as a Home Assistant app. The Supervisor can give it a
local API socket. Future changes to the legacy token should not affect the
ability to verify or configure HACP. A version number cannot establish which
transport is present.

When the Supervisor advertises a socket, accept only its standard location
under root-controlled directories. Use the socket without a bearer header.
Fail on an invalid advertisement, request failure or unexpected response.
When the variable is absent, allow the legacy authenticated HTTP endpoint.
Both clients restrict methods and paths, avoid proxies and reject redirects.
A failed write may have reached the Supervisor. Inspect the state before
retrying. The existing compare-before-write and read-back checks still apply.

The bootstrap retains its shell, curl and jq prerequisites. The optional
remote manager uses the Python standard library. Both share behavioral tests.
Boot uses the stored generation without contacting the Supervisor. No app
image, editor source, dependency pin or update mechanism changes.

See the [Supervisor migration](https://github.com/home-assistant/supervisor/issues/7390)
and [app socket support](https://github.com/home-assistant/supervisor/pull/7463).

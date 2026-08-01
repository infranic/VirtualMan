# Default provider: duix-gateway

The default provider is the HTTP gateway in `services/duix-gateway`. Configure
it with `DUIX_GATEWAY_URL` and `DUIX_GATEWAY_TOKEN`; never depend on a local
absolute repository path.

## Contract

| Operation | Endpoint |
| --- | --- |
| Readiness | `GET /health` |
| Render from text | `POST /jobs/talking-head-from-text` |
| Render from audio | `POST /jobs/talking-head-from-audio` |
| Query | `GET /jobs/{job_id}` |
| Download | `GET /preview/result/{filename}` |

Send `Authorization: Bearer <token>` on every request. A health response is
usable only when `ready` is `true`. Job submission is asynchronous. Poll the
query endpoint until `result_file` is non-null or a terminal upstream error is
reported.

The full transport contract is in `contracts/digital-human-provider.openapi.yaml`
at the repository root.

## Deployment

Run the backend only on a Linux host or WSL environment with an NVIDIA GPU,
Docker, Docker Compose, NVIDIA Container Toolkit, and sufficient disk space.
Run `services/duix-gateway/scripts/start.sh`; it checks all configured host ports
before pulling images or starting containers.

The Compose deployment refers to Duix-provided container images. These images
and their model contents are not covered by VirtualMan's Apache-2.0 license.
Read `THIRD_PARTY_NOTICES.md` before use or redistribution.

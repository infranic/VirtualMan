---
name: create-digital-human-video
description: Create and validate authorized digital-human talking-head short videos from a reference video plus text or speech audio. Use for avatar videos, lip-sync generation, TTS-driven presenters, vertical short videos, rerendering through a Duix-compatible gateway, job polling, result download, and media quality checks.
---

# Create Digital Human Video

Generate a talking-head video through a provider API. Use `duix-gateway` by
default while keeping the workflow independent from a particular deployment.

## Workflow

1. Confirm that the user has rights and consent to use the supplied face,
   voice, script, and media. Stop when authorization is unclear.
2. Read `references/provider.md` before configuring or deploying a backend.
3. Validate the reference video and optional audio with
   `scripts/validate_output.py` before submitting expensive work.
4. Prefer one continuous speech audio track. Use text mode only when the user
   wants the reference video's voice cloned by the default backend.
5. Check the gateway health. Require `ready: true`; a `degraded` service is not
   sufficient for an end-to-end render.
6. Run `scripts/render.py` with either `--text` or `--audio`, plus `--video`.
7. Poll until the gateway exposes a result file. Do not report submission as
   completion.
8. Run `scripts/validate_output.py` on the downloaded result. Treat a failed
   required check as a failed render.
9. Return the video path, manifest path, provider, job id, and validation
   summary.

## Commands

Render from text and a reference video:

```bash
python3 scripts/render.py \
  --video ./reference.mp4 \
  --text-file ./script.txt \
  --output ./output/talking-head.mp4
```

Render from an existing continuous speech track:

```bash
python3 scripts/render.py \
  --video ./reference.mp4 \
  --audio ./speech.wav \
  --output ./output/talking-head.mp4
```

Configure the default provider through environment variables:

```bash
export DUIX_GATEWAY_URL=http://127.0.0.1:8787
export DUIX_GATEWAY_TOKEN=replace-with-your-token
```

Use `--submit-only` only when explicitly asked not to wait. Read
`references/quality-gates.md` when changing validation thresholds and
`references/safety.md` for consent and disclosure rules.

## Operational Rules

- Preserve original user media and write generated files to a separate output
  directory.
- Never include tokens in command output, manifests, logs, or URLs.
- Never silently substitute another face, voice, script, or provider.
- Record the provider URL without credentials, job id, input hashes, response,
  and validation result in the manifest.
- Detect occupied ports before starting a local backend. Do not interrupt an
  existing process or silently change client and server ports independently.
- Do not download, bundle, or redistribute model weights unless their license
  explicitly permits it.

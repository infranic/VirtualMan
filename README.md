# VirtualMan

Project page: [infranic.github.io/VirtualMan](https://infranic.github.io/VirtualMan/)

VirtualMan is an open-source Codex Skill and provider contract for producing
authorized digital-human talking-head videos. The repository includes a default
Duix-compatible gateway so the agent workflow and backend evolve together while
remaining separated by HTTP.

> Built with DUIX.COM. The optional default backend uses Duix.Avatar under the
> DUIX.COM Community License. That license is separate from this repository's
> Apache-2.0 license and may require a commercial license above 1,000 monthly
> active users. Read [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Architecture

```text
Codex Skill -> provider HTTP contract -> duix-gateway -> TTS / ASR / Duix.Avatar
```

- `skills/create-digital-human-video`: agent workflow, client, validation, and
  example project configuration.
- `services/duix-gateway`: authenticated FastAPI gateway and Docker Compose
  deployment for the default provider.
- `contracts`: stable provider OpenAPI contract.

## Install the Skill

Once the npm package is published, install directly with `npx`:

```bash
npx -y @infranic-org/virtualman-skill install codex
```

The npm installer can also target other agent CLIs:

```bash
npx -y @infranic-org/virtualman-skill install claude
npx -y @infranic-org/virtualman-skill install gemini
npx -y @infranic-org/virtualman-skill install all
```

Codex and Claude receive the bundled `SKILL.md` skill directory. Gemini receives
a Gemini CLI extension wrapper plus the same workflow files.

If you have cloned this repository, you can install the Codex skill locally:

```bash
make install-skill
```

This creates a symlink in `${CODEX_SKILLS_DIR:-$HOME/.agents/skills}`. If you
prefer a copy instead of a symlink, run `make install-skill-copy`.

Restart Codex if it is already running. Invoke the Skill with
`$create-digital-human-video`.

## Deploy the Default Backend

Requirements: Linux or WSL, NVIDIA GPU and driver, Docker, Docker Compose,
NVIDIA Container Toolkit, FFmpeg, and enough storage for the upstream images.

```bash
cd services/duix-gateway
cp .env.example .env
# Replace GATEWAY_TOKEN and adjust occupied ports in .env.
./scripts/gpu-check.sh
./scripts/start.sh
./scripts/smoke-test.sh
```

`start.sh` checks configured ports before pulling images or starting services.
It never terminates an existing process. Raw model service ports bind only to
localhost; the authenticated gateway defaults to port `8787`.

Configure the Skill client:

```bash
export DUIX_GATEWAY_URL=http://127.0.0.1:8787
export DUIX_GATEWAY_TOKEN=your-token
```

Render from text:

```bash
python3 skills/create-digital-human-video/scripts/render.py \
  --video reference.mp4 \
  --text "你好，这是一次数字人口播测试。" \
  --output output/talking-head.mp4
```

The command waits for completion, downloads the result, runs technical media
validation, and writes a manifest next to the video. You can also run the
bundled validator independently:

```bash
python3 skills/create-digital-human-video/scripts/validate_output.py \
  output/talking-head.mp4
```

## Development

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
make check
```

No model weights, generated media, tokens, or runtime data belong in Git. The
gateway defaults to authenticated result access (`PUBLIC_RESULTS=false`). Only
use faces and voices with affirmative authorization and disclose synthetic
media where viewers could mistake it for authentic footage.

## License

Original code and documentation in this repository are licensed under Apache
License 2.0. Third-party services, images, and models retain their own licenses.

#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -f .env ]; then
  echo "Missing .env. Copy .env.example to .env and set GATEWAY_TOKEN." >&2
  exit 1
fi

if [ -z "$(docker compose ps --status running -q 2>/dev/null)" ]; then
  python3 scripts/preflight_ports.py
fi

mkdir -p \
  data/voice/data/origin_audio \
  data/face2face/temp \
  data/face2face/result

docker compose pull duix-avatar-tts duix-avatar-asr duix-avatar-gen-video
docker compose up -d --build
docker compose ps

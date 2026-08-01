#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
set -a
source .env
set +a

curl -fsS \
  -H "Authorization: Bearer ${GATEWAY_TOKEN}" \
  "http://127.0.0.1:${GATEWAY_PORT:-8787}/health"
echo

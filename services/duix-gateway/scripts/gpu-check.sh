#!/usr/bin/env bash
set -euo pipefail

echo "Checking host NVIDIA driver..."
nvidia-smi

echo
echo "Checking Docker GPU access..."
docker run --rm --gpus all nvidia/cuda:12.5.0-base-ubuntu22.04 nvidia-smi

echo
echo "Docker GPU access is ready."

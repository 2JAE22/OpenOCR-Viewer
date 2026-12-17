#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker compose version >/dev/null
if command -v nvidia-smi >/dev/null && nvidia-smi -L | grep -q NVIDIA; then
    if docker compose -f compose.yaml -f compose.gpu.yaml up -d --build; then
        echo "http://localhost:${PORT:-8501}"
        exit 0
    fi
    echo "GPU setup failed. Trying CPU."
fi
docker compose up -d --build
echo "http://localhost:${PORT:-8501}"

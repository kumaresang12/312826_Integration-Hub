#!/usr/bin/env bash
set -euo pipefail

echo "Starting Local Dev Stack..."
cd "$(dirname "$0")/.."

docker compose up -d --build

echo "Stack started. Use 'docker compose ps' to check status."

#!/usr/bin/env bash
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
# Ephemeral live PostgreSQL 16 (SCRAM-SHA-256) Docker integration test for `rattle-pg`.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${PG_PORT:-15432}"
CONTAINER="rattle-pg-test-${RANDOM}"

cleanup() {
  docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
}
trap cleanup EXIT

cd "$ROOT"
python3 scripts/build.py tests/test_pg_live.rt --target arm64-macos -o build/test_pg_live-arm64-macos

echo "[pg-docker] starting ephemeral postgres:16-alpine (SCRAM-SHA-256) on 127.0.0.1:${PORT}..."
docker run -d --rm --name "$CONTAINER" \
  -e POSTGRES_USER=rattle \
  -e POSTGRES_PASSWORD=rattle_secret_pw \
  -e POSTGRES_DB=rattledb \
  -e POSTGRES_INITDB_ARGS="--auth-host=scram-sha-256" \
  -p "127.0.0.1:${PORT}:5432" \
  postgres:16-alpine \
  -c password_encryption=scram-sha-256 >/dev/null

for _ in $(seq 1 60); do
  if docker exec "$CONTAINER" pg_isready -h 127.0.0.1 -p 5432 -U rattle -d rattledb >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done
sleep 0.5

echo "[pg-docker] running pure-Rattle rattle-pg live SCRAM-SHA-256 + Tx + Pool + SimCluster TLS suite..."
"$ROOT/build/test_pg_live-arm64-macos" live "$PORT"
echo "[pg-docker] PASS: live PostgreSQL 16 SCRAM-SHA-256 + SimCluster TLS 1.3 suite"

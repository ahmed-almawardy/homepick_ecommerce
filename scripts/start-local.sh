#!/usr/bin/env bash
# Local development only. Keep existing credentials and inventory by default.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -f .env ]]; then
  secret="$(od -An -N36 -tx1 /dev/urandom | tr -d ' \n')"
  (umask 077; sed "s/^SECRET_KEY=.*/SECRET_KEY=$secret/" .env.development.example > .env)
fi
compose=(docker compose -f docker-compose.dev.yml)
"${compose[@]}" up -d --build --wait
if [[ "${1:-}" == "--seed" ]]; then
  "${compose[@]}" exec -T api python -m app.seed
fi
"${compose[@]}" exec -T api python -c 'from app.services.accelerator import COMPILED; print("Cython loaded", COMPILED)'
echo "Open http://localhost:3100/en or http://localhost:3100/ar (API: http://localhost:8100/docs)"

#!/usr/bin/env bash
# Revisión local, igual que la CI: validador público de Nexus (solo reglas; no se conecta a nada).
# Uso: ./validar.sh   (requiere Docker)
set -euo pipefail
cd "$(dirname "$0")"
version=$(awk '/^validador:/ {print $2}' nexus.yml)
docker run --rm --network none -v "$PWD:/repo:ro" "ghcr.io/muchoexito/nexus-reglas:$version" /repo

#!/usr/bin/env bash
# Cria o ambiente Python local. Nao usa sudo e nao altera o sistema.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r backend/requirements.lock
python3 experiments/build_json.py
echo "Pronto. Inicie com scripts/start.sh"

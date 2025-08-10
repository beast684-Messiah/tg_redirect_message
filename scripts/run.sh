#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -d .venv ]; then
  echo "Virtualenv not found. Run scripts/install.sh first." >&2
  exit 1
fi
source .venv/bin/activate
python -u -m src.main 
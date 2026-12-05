#!/usr/bin/env bash
# Run the API locally with the in-memory repository.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt

export REPOSITORY="${REPOSITORY:-memory}"
echo "Starting CloudSim Lite on http://localhost:5000 (REPOSITORY=$REPOSITORY)"
python wsgi.py

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/../../src/spatial"
export NODE_PATH="${NODE_PATH:-$HOME/projects/icg-studio-vr/node_modules}" FLIGHT_REEL_DIR="$PWD"
if [[ "${1:-}" == '--samples' ]]; then
 python3 -B setup04.py
 python3 -B record.py --work-dir "$PWD"
fi
node record.cjs "$@"

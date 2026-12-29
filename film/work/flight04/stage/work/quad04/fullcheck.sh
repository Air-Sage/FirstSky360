#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PY="${PY:-$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3}"
if [[ ! -e publish/FirstFlight_04_Quad_4K.mp4 ]];then
  "$PY" -Bu mix.py >mix.log 2>&1
fi
"$PY" -Bu verify.py >verify.log 2>&1
tail -6 verify.log

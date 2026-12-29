#!/bin/bash
set -euo pipefail
export PYTHONPATH="$PWD/../../src/spatial"
export NODE_PATH="${NODE_PATH:-$HOME/projects/icg-studio-vr/node_modules}" FLIGHT_REEL_DIR="$PWD"
python3 -B setup04.py
python3 -B record.py --work-dir "$PWD"
python3 -B - <<'PY'
from pathlib import Path as P
p=P('record.cjs')
P('hand-test.cjs').write_text(p.read_text().replace('const keep=idx<0?', 'if(v<2975||v>3224)continue;const keep=idx<0?'))
PY
node hand-test.cjs --samples
python3 -B sheet.py
sips -c 420 1060 --cropOffset 133 0 sheet2.jpg --out fist.jpg >/dev/null
